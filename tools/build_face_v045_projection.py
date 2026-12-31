"""v0.4.5 face projection revision: front, left-profile, right-profile and back UV panels.
This replaces the failed front-only projection that looked flat from profile views.
"""
from pathlib import Path
import json, math, shutil
import numpy as np, trimesh
from PIL import Image,ImageFilter,ImageEnhance,ImageOps,ImageDraw
from scipy.ndimage import gaussian_filter
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; T=ROOT/'assets/textures'; R=ROOT/'reports'; S=ROOT/'screenshots/developer/character_v045'
REF=Path('/mnt/data/a_hyper_realistic_studio_composite_portrait_sheet.png')
SRC=M/'CHR_OperatorA_World_v042_Refined_Source.glb'; OUT=M/'CHR_OperatorA_World_v045_Face_Source.glb'
img=Image.open(REF).convert('RGB')
# Four orthographic photo-reference panels from the same generated identity.
panels={
 'front':ImageOps.fit(img.crop((48,0,610,625)),(1024,1024),method=Image.Resampling.LANCZOS,centering=(.5,.47)),
 'left':ImageOps.fit(img.crop((0,630,392,1024)),(1024,1024),method=Image.Resampling.LANCZOS,centering=(.48,.48)),
 'right':ImageOps.fit(img.crop((756,630,1148,1024)),(1024,1024),method=Image.Resampling.LANCZOS,centering=(.52,.48)),
 'back':ImageOps.fit(img.crop((392,630,756,1024)),(1024,1024),method=Image.Resampling.LANCZOS,centering=(.5,.48)),
}
# Atlas panels occupy 4 quadrants; leave 144px padding on each panel edge for feathering.
size=2048; atlas=Image.new('RGB',(size,size),(132,94,74))
placements={'front':(0,0),'left':(1024,0),'right':(0,1024),'back':(1024,1024)}
for name,panel in panels.items():
    panel=ImageEnhance.Color(panel).enhance(.93); panel=ImageEnhance.Contrast(panel).enhance(1.02)
    tile=Image.new('RGB',(1024,1024),(132,94,74)); tile.paste(panel,(0,0))
    x,y=placements[name]; atlas.paste(tile,(x,y))
base_path=T/'v045_face_reference_albedo_2048.jpg'; atlas.save(base_path,quality=96,optimize=True,subsampling=0)
# Pore-scale normal with subtle wrinkle flow; avoid baking studio shading into the normal.
rng=np.random.default_rng(45045); noise1=gaussian_filter(rng.normal(0,1,(size,size)).astype(np.float32),.65); noise2=gaussian_filter(rng.normal(0,1,(size,size)).astype(np.float32),2.2)
Y,X=np.mgrid[0:size,0:size].astype(np.float32); wrinkle=(np.sin(X*.08+np.sin(Y*.015)*1.7)+np.sin(X*.037+Y*.011))*.00022
height=noise1*.0010+noise2*.00055+wrinkle; gy,gx=np.gradient(height); nx=-gx*7; ny=-gy*7; nz=np.ones_like(nx); norm=np.sqrt(nx*nx+ny*ny+nz*nz)
normal=np.stack([nx/norm*.5+.5,ny/norm*.5+.5,nz/norm*.5],axis=-1)
normal_path=T/'v045_face_micro_normal_2048.png'; Image.fromarray(np.uint8(np.clip(normal*255,0,255)),'RGB').save(normal_path,optimize=True)
rough=np.full((size,size),.78,np.float32); orm=np.zeros((size,size,3),np.uint8); orm[:,:,0]=245; orm[:,:,1]=np.uint8(rough*255); orm[:,:,2]=0
orm_path=T/'v045_face_orm_2048.png'; Image.fromarray(orm,'RGB').save(orm_path,optimize=True)
face_mat=PBRMaterial(name='v045_reference_derived_skin',baseColorTexture=atlas,normalTexture=Image.open(normal_path).convert('RGB'),metallicRoughnessTexture=Image.open(orm_path).convert('RGB'),roughnessFactor=.78,metallicFactor=0.0)
scene=trimesh.load(SRC,force='scene')
for node in list(scene.graph.nodes_geometry):
    if node.startswith('Head_Sculpt') or node.lower() in ('l_ear','r_ear','l_tragus','r_tragus'):
        _,g=scene.graph[node]
        if g in scene.geometry: scene.delete_geometry(g)
# High-res head mesh with cheek/jaw/nasal/forehead relief and ear bulges.
head=trimesh.creation.uv_sphere(count=[160,112],radius=1.0); vv=np.asarray(head.vertices,dtype=np.float64).copy()
for i,p in enumerate(vv):
    x,y,z=p; jaw=1-.16*max(0,(-z-.25)/.75); X=x*.112*jaw; Z=z*.155+1.82
    front=max(0,-y)**5; side=abs(x)**7
    def g(cx,cz,sx,sz): return math.exp(-(((X-cx)/sx)**2+((Z-cz)/sz)**2)*1.7)
    relief=(.006*g(-.052,1.805,.038,.045)+.006*g(.052,1.805,.038,.045)
            +.004*g(-.04,1.858,.032,.014)+.004*g(.04,1.858,.032,.014)
            +.006*g(0,1.755,.044,.024)+.008*g(0,1.814,.014,.045))
    # restrained ear protrusion blended into the skull silhouette
    ear=math.exp(-(((Z-1.818)/.035)**2))*side*.010
    X += math.copysign(ear,x)
    Y=y*.105-front*relief
    vv[i]=[X,Y,Z]
# Duplicate triangle vertices so each anatomical projection can have its own UV region.
faces=np.asarray(head.faces,dtype=np.int64); srcnorm=head.face_normals
outv=[]; outuv=[]; outf=[]
for fi,face in enumerate(faces):
    pts=vv[face]; n=srcnorm[fi]
    if abs(n[1])>=abs(n[0]):
        if n[1]<0: region='front'
        else: region='back'
    else:
        region='left' if n[0]<0 else 'right'
    tri=[]
    for x,y,z in pts:
        xn=np.clip((x+.125)/.25,0,1); yn=np.clip((y+.11)/.22,0,1); zn=np.clip((z-1.665)/.31,0,1)
        if region=='front': u=.5*xn; v=.5+.5*zn
        elif region=='back': u=.5+.5*xn; v=.5*zn
        elif region=='left': u=1-.5*yn; v=.5+.5*zn
        else: u=.5*yn; v=.5*zn
        tri.append(len(outv)); outv.append([x,y,z]); outuv.append([u,v])
    outf.append(tri)
mesh=trimesh.Trimesh(vertices=np.asarray(outv),faces=np.asarray(outf),process=False)
mesh.visual=TextureVisuals(uv=np.asarray(outuv,dtype=np.float32),material=face_mat)
mesh.fix_normals()
scene.add_geometry(mesh,node_name='Head_Sculpt_v045_MultiProjection',geom_name='Head_Sculpt_v045_MultiProjection')
scene.metadata['asset_quality']='reference-derived four-view face projection; candidate, not scan-grade photoreal'
scene.metadata['face_uv_panels']='front,left-profile,right-profile,back'
scene.export(OUT,file_type='glb')
# panel contact
contact=Image.new('RGB',(1024,1100),(36,40,41));
for i,(name,p) in enumerate(panels.items()):
    p.thumbnail((480,480)); x=(i%2)*512+16; y=(i//2)*540+12; contact.paste(p,(x,y)); ImageDraw.Draw(contact).text((x,y+485),name.upper(),fill='white')
at=atlas.copy(); at.thumbnail((480,480)); contact.paste(at,(520,600))
contact.save(S/'face_reference_uv_atlas_contact.jpg',quality=93)
report={'source':SRC.name,'output':OUT.name,'head_vertices_after_uv_seams':len(mesh.vertices),'head_faces':len(mesh.faces),'uv_projection_regions':{'front':'upper-left quadrant','left_profile':'upper-right quadrant','right_profile':'lower-left quadrant','back':'lower-right quadrant'},'maps':[base_path.name,normal_path.name,orm_path.name],'status':'MULTI_VIEW_FACE_SOURCE_BUILT; NEEDS RIG/VALIDATION; NOT PHOTOREAL PASS'}
(R/'FACE_ART_BUILD_v0.4.5.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
