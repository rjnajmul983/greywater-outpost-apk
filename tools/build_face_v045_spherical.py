"""Spherical equirectangular face atlas: frontal, both profile and rear photo references."""
from pathlib import Path
import json, math, shutil
import numpy as np, trimesh
from PIL import Image,ImageFilter,ImageEnhance,ImageOps,ImageDraw
from scipy.ndimage import gaussian_filter
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; T=ROOT/'assets/textures'; R=ROOT/'reports'; S=ROOT/'screenshots/developer/character_v045'
REF=Path('/mnt/data/a_hyper_realistic_studio_composite_portrait_sheet.png'); SRC=M/'CHR_OperatorA_World_v042_Refined_Source.glb'; OUT=M/'CHR_OperatorA_World_v045_Face_Source.glb'
img=Image.open(REF).convert('RGB')
front=ImageOps.fit(img.crop((48,0,610,625)),(1024,1434),method=Image.Resampling.LANCZOS,centering=(.5,.47))
left=ImageOps.fit(img.crop((0,630,392,1024)),(512,1434),method=Image.Resampling.LANCZOS,centering=(.48,.48))
right=ImageOps.fit(img.crop((756,630,1148,1024)),(512,1434),method=Image.Resampling.LANCZOS,centering=(.52,.48))
back=ImageOps.fit(img.crop((392,630,756,1024)),(1024,1434),method=Image.Resampling.LANCZOS,centering=(.5,.48))
# 2:1 equirectangular atlas, correct for a spherical UV head.
W,H=4096,2048; atlas=Image.new('RGB',(W,H),(130,94,76)); y0=307
panels=[(0,left),(512,front),(1536,right),(2048,right),(2560,back),(3584,left)]
for x,p in panels: atlas.paste(p,(x,y0))
# soft edge blends horizontally between photographic panels
pix=np.asarray(atlas).astype(np.float32).copy()
for x in [512,1536,2048,2560,3584]:
    for d in range(-20,21):
        xx=x+d
        if 0<=xx<W:
            a=abs(d)/20
            pix[:,xx,:]=pix[:,xx,:]*(1-a)+((pix[:,max(0,x-21),:]+pix[:,min(W-1,x+21),:])*.5)*a
atlas=Image.fromarray(np.uint8(np.clip(pix,0,255)),'RGB')
base=T/'v045_face_reference_albedo_4096x2048.jpg'; atlas.save(base,quality=96,optimize=True,subsampling=0)
rng=np.random.default_rng(45046); n1=gaussian_filter(rng.normal(0,1,(H,W)).astype(np.float32),.65); n2=gaussian_filter(rng.normal(0,1,(H,W)).astype(np.float32),2.1)
height=n1*.00095+n2*.0005; gy,gx=np.gradient(height); nx=-gx*7; ny=-gy*7; nz=np.ones_like(nx); norm=np.sqrt(nx*nx+ny*ny+nz*nz)
normals=np.stack([nx/norm*.5+.5,ny/norm*.5+.5,nz/norm*.5],axis=-1)
normal=T/'v045_face_micro_normal_4096x2048.png'; Image.fromarray(np.uint8(np.clip(normals*255,0,255)),'RGB').save(normal,optimize=True)
ormap=np.zeros((H,W,3),np.uint8); ormap[:,:,0]=245; ormap[:,:,1]=199; ormap[:,:,2]=0
orm=T/'v045_face_orm_4096x2048.png'; Image.fromarray(ormap,'RGB').save(orm,optimize=True)
mat=PBRMaterial(name='v045_reference_derived_skin',baseColorTexture=atlas,normalTexture=Image.open(normal).convert('RGB'),metallicRoughnessTexture=Image.open(orm).convert('RGB'),roughnessFactor=.78,metallicFactor=0)
scene=trimesh.load(SRC,force='scene')
for node in list(scene.graph.nodes_geometry):
    if node.startswith('Head_Sculpt') or node.lower() in ('l_ear','r_ear','l_tragus','r_tragus'):
        _,g=scene.graph[node]
        if g in scene.geometry: scene.delete_geometry(g)
head=trimesh.creation.uv_sphere(count=[192,144],radius=1.0); vv=np.asarray(head.vertices,dtype=np.float64).copy()
for i,p in enumerate(vv):
    x,y,z=p; jaw=1-.16*max(0,(-z-.25)/.75); X=x*.112*jaw; Z=z*.155+1.82; frontfac=max(0,-y)**5
    def g(cx,cz,sx,sz): return math.exp(-(((X-cx)/sx)**2+((Z-cz)/sz)**2)*1.7)
    relief=.006*g(-.052,1.805,.038,.045)+.006*g(.052,1.805,.038,.045)+.004*g(-.04,1.858,.032,.014)+.004*g(.04,1.858,.032,.014)+.006*g(0,1.755,.044,.024)+.008*g(0,1.814,.014,.045)
    # natural ear lobes are integrated into skull silhouette rather than separate blobs
    ear=math.exp(-(((Z-1.818)/.034)**2))*abs(x)**7*.006
    X+=math.copysign(ear,x); Y=y*.105-frontfac*relief
    vv[i]=[X,Y,Z]
head.vertices=vv
uv=[]
for x,y,z in vv:
    phi=math.atan2(y,x); theta=math.acos(float(np.clip((z-1.82)/.155,-1,1)))
    u=(phi+math.pi)/(2*math.pi); v=1-theta/math.pi
    uv.append([u,v])
head.visual=TextureVisuals(uv=np.asarray(uv,dtype=np.float32),material=mat)
scene.add_geometry(head,node_name='Head_Sculpt_v045_SphericalUV',geom_name='Head_Sculpt_v045_SphericalUV')
scene.metadata['asset_quality']='reference-derived spherical UV face candidate; not scan-grade photoreal'
scene.metadata['face_reference_panels']='front,left profile,right profile,rear'
scene.export(OUT,file_type='glb')
# contact of source panels and atlas
contact=Image.new('RGB',(1200,900),(34,38,39))
for i,(name,p) in enumerate([('FRONT',front),('LEFT PROFILE',left),('RIGHT PROFILE',right),('BACK',back)]):
    p.thumbnail((280,390)); x=(i%4)*300+10; contact.paste(p,(x,8)); ImageDraw.Draw(contact).text((x,410),name,fill='white')
a=atlas.copy(); a.thumbnail((1180,420)); contact.paste(a,(10,460)); contact.save(S/'face_reference_uv_atlas_contact.jpg',quality=93)
report={'output':OUT.name,'head_vertices':len(head.vertices),'head_faces':len(head.faces),'texture_resolution':[W,H],'uv':'equirectangular spherical','panels':4,'maps':[base.name,normal.name,orm.name],'status':'SPHERICAL_MULTI_VIEW_FACE_CANDIDATE; REQUIRES VISUAL VALIDATION; NOT PHOTOREAL PASS'}
(R/'FACE_ART_BUILD_v0.4.5.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
