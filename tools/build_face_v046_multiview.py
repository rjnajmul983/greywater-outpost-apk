"""Build v0.4.6 multi-view UV head candidate. Procedural sculpt + generated reference projections;
not a scan, not an artist sculpt, and not a photoreal acceptance claim."""
from pathlib import Path
import json, math, shutil
import numpy as np
import trimesh
from PIL import Image, ImageOps, ImageEnhance, ImageFilter, ImageDraw
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
from scipy.ndimage import gaussian_filter

ROOT=Path(__file__).resolve().parents[1]
M=ROOT/'assets/models'; T=ROOT/'assets/textures'; REF_DIR=ROOT/'assets/references'
R=ROOT/'reports'; S=ROOT/'screenshots/developer/character_v046'
for p in (M,T,REF_DIR,R,S): p.mkdir(parents=True,exist_ok=True)
SRC=M/'CHR_OperatorA_World_v042_Refined_Source.glb'
OUT=M/'CHR_OperatorA_World_v046_Multiview_Face_Source.glb'
REF=Path('/mnt/data/a_hyper_realistic_studio_composite_portrait_sheet.png')
if not SRC.exists() or not REF.exists(): raise FileNotFoundError('Missing v0.4.2 source GLB or v0.4.5 multi-view face reference')
shutil.copy2(REF,REF_DIR/'Operator_A_face_turnaround_reference_v046.png')
img=Image.open(REF).convert('RGB')
# Source reference panel bounds in the generated 1536x1024 six-view composite.
front=img.crop((0,0,612,630))
left=img.crop((0,634,389,1024))
back=img.crop((392,634,755,1024))
right=img.crop((758,634,1115,1024))
# Square 2x2 atlas: each camera view keeps its natural near-square aspect ratio.
# Top-left=front, top-right=left profile, bottom-left=back, bottom-right=right profile.
atlas=Image.new('RGB',(1024,2048),(137,98,78)); regions=[]
for label,panel,xy in [('front',front,(0,0)),('left_profile',left,(512,0)),('back',back,(0,1024)),('right_profile',right,(512,1024))]:
    fitted=ImageOps.fit(panel,(512,1024),method=Image.Resampling.LANCZOS,centering=(.5,.48))
    fitted=ImageEnhance.Color(fitted).enhance(.94)
    atlas.paste(fitted,xy); regions.append({'name':label,'x':xy[0],'y':xy[1],'size':[512,1024]})
base=T/'v046_face_multiview_albedo_2048.jpg'; atlas.save(base,quality=96,optimize=True,subsampling=0)
# Generate subtle, mobile-friendly micro normal and ORM maps.
rng=np.random.default_rng(46021); gray=np.asarray(atlas.convert('L'),dtype=np.float32)/255
H,W=gray.shape
n1=gaussian_filter(rng.normal(0,1,(H,W)).astype(np.float32),.65)
n2=gaussian_filter(rng.normal(0,1,(H,W)).astype(np.float32),2.0)
height=n1*.00075+n2*.00045; gy,gx=np.gradient(height); nx=-gx*7; ny=-gy*7; nz=np.ones_like(nx); norm=np.sqrt(nx*nx+ny*ny+nz*nz)
normal=np.stack([nx/norm*.5+.5,ny/norm*.5+.5,nz/norm*.5],axis=-1)
normal_path=T/'v046_face_multiview_micro_normal.png'; Image.fromarray(np.uint8(np.clip(normal*255,0,255)),'RGB').save(normal_path,optimize=True)
rough=np.clip(.79+(gray-.5)*.025,.74,.84); orm=np.zeros((H,W,3),dtype=np.uint8); orm[:,:,0]=242; orm[:,:,1]=np.uint8(rough*255); orm[:,:,2]=0
orm_path=T/'v046_face_multiview_orm.png'; Image.fromarray(orm,'RGB').save(orm_path,optimize=True)
skin=PBRMaterial(name='v046_multiview_reference_derived_skin',baseColorTexture=Image.open(base).convert('RGB'),normalTexture=Image.open(normal_path).convert('RGB'),metallicRoughnessTexture=Image.open(orm_path).convert('RGB'),roughnessFactor=.79,metallicFactor=0)
scene=trimesh.load(SRC,force='scene')
# Remove old head and ear nodes; keep helmet, body, neck and all other v0.4.2 assets.
remove=[]
for node in list(scene.graph.nodes_geometry):
    low=node.lower()
    if node.startswith('Head_Sculpt') or low in ('l_ear','r_ear','l_tragus','r_tragus'):
        _,g=scene.graph[node]; remove.append(g)
for g in set(remove):
    if g in scene.geometry: scene.delete_geometry(g)
# Higher-density parametric head. World coordinates match existing skeleton: +Z up, face toward -Y.
head=trimesh.creation.uv_sphere(count=[256,192],radius=1.0)
verts=np.asarray(head.vertices,dtype=np.float64).copy(); uv=[]
for i,p in enumerate(verts):
    nx0,ny0,nz0=p
    z=float(np.clip(nz0,-1,1)); Z=1.82+z*.155
    # Human head silhouette: chin/jaw taper, cheek width, temple and cranial vault.
    width=float(np.interp(z,[-1,-.82,-.55,-.20,.10,.48,.78,1.0],[.064,.073,.084,.101,.111,.105,.090,.050]))
    depth=float(np.interp(z,[-1,-.80,-.45,-.10,.30,.70,1.0],[.070,.083,.099,.111,.108,.094,.064]))
    X=nx0*width
    Y=ny0*depth
    # Subtle ear cartilage/auricle silhouette on both lateral sides.
    ear=math.exp(-(((abs(X)-.103)/.014)**2+((Z-1.805)/.030)**2)*1.25)*max(0,1-abs(ny0)*1.8)
    X += math.copysign(.009*ear,X if X else 1)
    # Front-facing sculpt field; features are broad, anatomically restrained reliefs.
    front=max(0.0,-ny0)**7
    def g(cx,cz,sx,sz): return math.exp(-(((X-cx)/sx)**2+((Z-cz)/sz)**2)*1.6)
    relief=(
        .0050*g(-.052,1.806,.034,.040)+.0050*g(.052,1.806,.034,.040)  # cheek planes
        +.0048*g(-.041,1.862,.030,.014)+.0048*g(.041,1.862,.030,.014) # brow ridge
        -.0030*g(-.041,1.844,.021,.014)-.0030*g(.041,1.844,.021,.014) # orbital recess
        +.0100*g(0,1.842,.011,.030)+.0160*g(0,1.811,.016,.014)         # bridge and tip
        +.0040*g(-.014,1.807,.008,.008)+.0040*g(.014,1.807,.008,.008) # alar wings
        -.0020*g(0,1.787,.027,.006)                                   # mouth line
        +.0035*g(0,1.781,.025,.008)+.0030*g(0,1.773,.026,.008)       # lip volume
        +.0060*g(0,1.748,.034,.019)                                   # chin
    )
    Y -= front*relief
    verts[i]=[X,Y,Z]
    # Cylindrical multi-view UV projection into four square atlas tiles.
    # phi=0 is the face front (-Y); +/-90 degrees are side profiles; +/-180 is back.
    phi=math.atan2(float(nx0),float(-ny0))
    if phi < -3*math.pi/4:
        # back-left sector; unwrap to [135,225] degrees
        theta=phi+2*math.pi; local=(theta-3*math.pi/4)/(math.pi/2); tile=(0.0,0.0)
    elif phi < -math.pi/4:
        local=(phi+3*math.pi/4)/(math.pi/2); tile=(.5,.5)   # left profile, top-right
    elif phi < math.pi/4:
        local=(phi+math.pi/4)/(math.pi/2); tile=(0.0,.5)   # front, top-left
    elif phi < 3*math.pi/4:
        local=(phi-math.pi/4)/(math.pi/2); tile=(.5,0.0)   # right profile, bottom-right
    else:
        local=(phi-3*math.pi/4)/(math.pi/2); tile=(0.0,0.0) # back, bottom-left
    # For the back tile, use bottom-left; the wrapped sector is split at the seam.
    if phi < -3*math.pi/4 or phi >= 3*math.pi/4:
        tile=(0.0,0.0)
    vv=(Z-1.665)/.31
    u=tile[0]+.5*float(np.clip(local,0,1))
    vcoord=tile[1]+.5*float(np.clip(vv,0,1))
    uv.append([float(np.clip(u,0,1)),float(np.clip(vcoord,0,1))])
head.vertices=verts
head.visual=TextureVisuals(uv=np.asarray(uv,dtype=np.float32),material=skin)
scene.add_geometry(head,node_name='Head_Sculpt_v046_MultiView',geom_name='Head_Sculpt_v046_MultiView')
scene.metadata['asset_quality']='v0.4.6 multi-view reference-projected procedural head candidate; NOT scan-grade, NOT photoreal acceptance'
scene.metadata['face_reference']='assets/references/Operator_A_face_turnaround_reference_v046.png'
scene.metadata['face_uv']='four-view square atlas: front, left profile, back, right profile'
scene.export(OUT,file_type='glb')
# Save reference/atlas contact sheet.
thumbs=[]
for im in [img.crop((0,0,612,630)),left,back,right,atlas]:
    im=im.convert('RGB'); im.thumbnail((320,320)); card=Image.new('RGB',(340,350),'white'); card.paste(im,((340-im.width)//2,5)); thumbs.append(card)
sheet=Image.new('RGB',(1020,700),(228,228,228))
for i,im in enumerate(thumbs): sheet.paste(im,((i%3)*340,(i//3)*350))
ImageDraw.Draw(sheet).text((10,680),'v0.4.6: front / left / back / right / multi-view UV atlas',fill='black')
sheet.save(S/'face_multiview_atlas_contact.jpg',quality=94)
report={'build':'v0.4.6','source':SRC.name,'output':OUT.name,'bytes':OUT.stat().st_size,'head_vertices':len(head.vertices),'head_triangles':len(head.faces),'uv_min':np.asarray(uv).min(axis=0).tolist(),'uv_max':np.asarray(uv).max(axis=0).tolist(),'atlas_regions':regions,'maps':[base.name,normal_path.name,orm_path.name],'reference':REF.name,'quality_gate':'PROCEDURAL MULTI-VIEW UV CANDIDATE; NOT PHOTOREAL; REQUIRES LIVE PBR AND ARTIST SCULPT REVIEW'}
(R/'FACE_MULTIVIEW_BUILD_v0.4.6.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
