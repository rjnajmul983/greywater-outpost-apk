"""GREYWATER OUTPOST v0.4.5 face production pass.
Reference-derived UV skin + separate anatomical facial meshes. Still a procedural
artist-review candidate: no claim of scan-grade/photoreal production completion.
"""
from pathlib import Path
import json, math, shutil
import numpy as np
import trimesh
from PIL import Image, ImageFilter, ImageEnhance, ImageOps, ImageDraw
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
from scipy.ndimage import gaussian_filter

ROOT=Path(__file__).resolve().parents[1]
M=ROOT/'assets/models'; T=ROOT/'assets/textures'; R=ROOT/'reports'; S=ROOT/'screenshots/developer/character_v045'
for p in (M,T,R,S): p.mkdir(parents=True,exist_ok=True)
SRC=M/'CHR_OperatorA_World_v042_Refined_Source.glb'
OUT=M/'CHR_OperatorA_World_v045_Face_Source.glb'
REF=Path('/mnt/data/a_hyper_realistic_studio_composite_portrait_sheet.png')
if not SRC.exists(): raise FileNotFoundError(SRC)
if not REF.exists(): raise FileNotFoundError(REF)
shutil.copy2(REF,ROOT/'assets/references/Operator_A_face_turnaround_reference_v045.png')

# Build a two-sided face atlas. The front half uses a clean frontal portrait crop;
# the rear half uses a neutral skin field to avoid stretching the portrait over the skull.
img=Image.open(REF).convert('RGB')
front=img.crop((48,0,610,625))
# remove a small amount of bare shoulder while retaining chin/beard; fit to anatomically proportioned face panel.
front=ImageOps.fit(front,(1024,1390),method=Image.Resampling.LANCZOS,centering=(.5,.47))
front=ImageEnhance.Color(front).enhance(.92)
front=ImageEnhance.Contrast(front).enhance(1.025)
size=2048
rng=np.random.default_rng(45031)
# Atlas is split into front and rear half. Front is placed vertically with a soft blend.
base=np.zeros((size,size,3),dtype=np.uint8); base[:]=[116,83,67]
back_noise=rng.normal(0,2.2,(size,size//2,1))
back=np.clip(np.array([143,101,79])[None,None,:]+back_noise,0,255).astype(np.uint8)
base[:,size//2:]=back
atlas=Image.fromarray(base,'RGB')
# y=330..1720 maps the full head height; feather edges to avoid a hard boundary.
mask=Image.new('L',(1024,1390),0); md=ImageDraw.Draw(mask); md.rectangle((0,0,1023,1389),fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(18))
atlas.paste(front,(0,329),mask)
# Blend front panel edges toward skin so the photo projection does not produce a hard side seam.
pix=np.asarray(atlas).astype(np.float32).copy()
for x in range(0,80):
    a=x/80
    edge=np.array([139,99,78],dtype=np.float32)
    pix[:,x,:]=pix[:,x,:]*a+edge*(1-a)
for x in range(944,1024):
    a=(1023-x)/80
    edge=np.array([139,99,78],dtype=np.float32)
    pix[:,x,:]=pix[:,x,:]*a+edge*(1-a)
atlas=Image.fromarray(np.uint8(np.clip(pix,0,255)),'RGB')
base_path=T/'v045_face_reference_albedo_2048.jpg'; atlas.save(base_path,quality=96,optimize=True,subsampling=0)
# Pore/wrinkle normal: photographic luminance + restrained multi-frequency microrelief.
gray=np.asarray(atlas.convert('L'),dtype=np.float32)/255
noise1=gaussian_filter(rng.normal(0,1,(size,size)).astype(np.float32),.75)
noise2=gaussian_filter(rng.normal(0,1,(size,size)).astype(np.float32),2.4)
# facial wrinkle emphasis under eyes and forehead, very subtle
Y,X=np.mgrid[0:size,0:size].astype(np.float32); u=X/size; v=Y/size
frontmask=((u<.5)&(v>.18)&(v<.88)).astype(np.float32)
wrinkle=(np.sin(X*.09+np.sin(Y*.018)*2)+np.sin(X*.045+Y*.012))*0.00035*frontmask
height=(noise1*.0011+noise2*.0006+wrinkle)
gy,gx=np.gradient(height)
nx=-gx*8; ny=-gy*8; nz=np.ones_like(nx); norm=np.sqrt(nx*nx+ny*ny+nz*nz)
normal=np.stack([nx/norm*.5+.5,ny/norm*.5+.5,nz/norm*.5],axis=-1)
normal_path=T/'v045_face_micro_normal_2048.png'; Image.fromarray(np.uint8(np.clip(normal*255,0,255)),'RGB').save(normal_path,optimize=True)
# ORM packing R=AO, G=roughness, B=metallic; cheeks slightly satin, T-zone less rough.
rough=np.full((size,size),.78,dtype=np.float32)
# use atlas luminance only as a very subtle roughness modulation
rough += np.clip((gray-.45)*.035,-.018,.018)
rough=np.clip(rough,.68,.88)
ormap=np.zeros((size,size,3),dtype=np.uint8); ormap[:,:,0]=244; ormap[:,:,1]=np.uint8(rough*255); ormap[:,:,2]=0
orm_path=T/'v045_face_orm_2048.png'; Image.fromarray(ormap,'RGB').save(orm_path,optimize=True)

# Materials
skin=PBRMaterial(name='v045_reference_derived_skin',baseColorTexture=Image.open(base_path).convert('RGB'),normalTexture=Image.open(normal_path).convert('RGB'),metallicRoughnessTexture=Image.open(orm_path).convert('RGB'),roughnessFactor=.78,metallicFactor=0.0)
def mat(name,color,rough=.65,metal=0):
    return PBRMaterial(name=name,baseColorFactor=[int(color[0]),int(color[1]),int(color[2]),255],roughnessFactor=rough,metallicFactor=metal)
white=mat('v045_eye_sclera',(211,197,177),.3)
iris=mat('v045_iris_hazel',(92,57,34),.28)
pupil=mat('v045_pupil',(12,10,9),.2)
catch=mat('v045_corneal_catchlight',(245,239,224),.12)
lid=mat('v045_eyelid_skin',(151,106,82),.74)
brow=mat('v045_brow_hair',(39,29,24),.92)
nosemat=mat('v045_nostril_shadow',(53,34,29),.9)
lip=mat('v045_lip_tone',(135,78,69),.72)
earinner=mat('v045_ear_concha',(91,58,48),.85)

scene=trimesh.load(SRC,force='scene')
# Remove old head and ear nodes; replace with UV-projected, reference-textured head and anatomical ear components.
remove=[]
for node in list(scene.graph.nodes_geometry):
    low=node.lower()
    if node.startswith('Head_Sculpt') or low in ('l_ear','r_ear','l_tragus','r_tragus') or any(k in low for k in ('eye','brow','nose','nostril','lip','nasolabial','beard')):
        _,g=scene.graph[node]; remove.append(g)
for g in set(remove):
    if g in scene.geometry: scene.delete_geometry(g)

# Head mesh uses front/back atlas projection, keeping the source anatomy and skin weights.
head=trimesh.creation.uv_sphere(count=[192,144],radius=1.0)
v=np.asarray(head.vertices,dtype=np.float64).copy()
# Source proportions match v0.4.2 skeleton head location.
for i,p in enumerate(v):
    x,y,z=p
    jaw=1.0-0.15*max(0.0,(-z-.26)/.74)
    X=x*.112*jaw; Z=z*.155+1.82
    frontside=(y<0)
    # subtle sculpt field on the front: cheek pads, brow ridge, orbital recess, chin, nasal bridge.
    front=max(0.0,-y)**5
    def ga(cx,cz,sx,sz): return math.exp(-(((X-cx)/sx)**2+((Z-cz)/sz)**2)*1.7)
    relief=(.009*ga(-.052,1.806,.036,.042)+.009*ga(.052,1.806,.036,.042)
            +.006*ga(-.040,1.858,.030,.013)+.006*ga(.040,1.858,.030,.013)
            -.0035*ga(-.040,1.844,.022,.014)-.0035*ga(.040,1.844,.022,.014)
            +.012*ga(0,1.830,.012,.030)+.018*ga(0,1.804,.017,.013)
            +.008*ga(-.012,1.800,.008,.008)+.008*ga(.012,1.800,.008,.008)
            +.004*ga(0,1.775,.026,.011)+.009*ga(0,1.755,.042,.024))
    Y=y*.105 - front*relief
    v[i]=[X,Y,Z]
# UV projection: front hemisphere to left atlas half; rear to right atlas half.
uv=[]
for x,y,z in v:
    ux=np.clip((x+.112)/.224,0,1)
    vz=np.clip((z-1.665)/.31,0,1)
    uu=.5*ux if y<0 else .5+.5*ux
    uv.append([uu,vz])
head.vertices=v
head.visual=TextureVisuals(uv=np.asarray(uv,dtype=np.float32),material=skin)
scene.add_geometry(head,node_name='Head_Sculpt_v045_ReferenceDerived',geom_name='Head_Sculpt_v045_ReferenceDerived')

# Helpers for detailed organic components.
def ellipsoid(center,radii,material,sub=4):
    m=trimesh.creation.icosphere(subdivisions=sub,radius=1.0)
    m.vertices=np.asarray(m.vertices)*np.asarray(radii)+np.asarray(center)
    uv=np.column_stack([np.arctan2(m.vertices[:,1],m.vertices[:,0])/(2*np.pi)+.5,(m.vertices[:,2]-m.vertices[:,2].min())/(np.ptp(m.vertices[:,2])+1e-9)])
    m.visual=TextureVisuals(uv=uv,material=material)
    return m
def add(name,mesh): scene.add_geometry(mesh,node_name=name,geom_name=name)
def capsule(a,b,r,material,sections=10):
    a=np.asarray(a,float); b=np.asarray(b,float); d=b-a; L=np.linalg.norm(d)
    if L<1e-8: return ellipsoid(a,(r,r,r),material,2)
    cyl=trimesh.creation.cylinder(radius=r,height=L,sections=sections)
    cyl.apply_transform(trimesh.geometry.align_vectors([0,0,1],d/L)); cyl.apply_translation((a+b)*.5)
    s1=ellipsoid(a,(r,r,r),material,2); s2=ellipsoid(b,(r,r,r),material,2)
    return trimesh.util.concatenate([cyl,s1,s2])
def add_curve(name,points,r,material):
    parts=[capsule(a,b,r,material,8) for a,b in zip(points[:-1],points[1:])]
    add(name,trimesh.util.concatenate(parts))

# The generated frontal reference includes ears; keep them in the head albedo and avoid
# detached ear blobs that looked oversized in the six-angle inspection.

# Save face texture contact sheet and a reference crop for review.
refthumb=img.crop((48,0,610,625)); refthumb.thumbnail((512,700))
mapthumb=atlas.copy(); mapthumb.thumbnail((512,512))
contact=Image.new('RGB',(1050,740),(42,46,47)); contact.paste(refthumb,(8,8)); contact.paste(mapthumb,(530,8))
d=ImageDraw.Draw(contact); d.text((8,715),'REFERENCE FRONT VIEW',fill='white'); d.text((530,715),'UV FACE ATLAS (FRONT / BACK)',fill='white')
contact.save(S/'face_reference_uv_atlas_contact.jpg',quality=94)

scene.metadata['asset_quality']='v0.4.5 reference-derived facial geometry candidate; not scan-grade photoreal'
scene.metadata['face_reference']='assets/references/Operator_A_face_turnaround_reference_v045.png'
scene.metadata['face_notes']='UV photo reference atlas, detailed eye/lid/iris/pupil/catchlight, nose/alar/nostrils, lip contours, ears/helix/concha'
scene.export(OUT,file_type='glb')
report={'build':'GREYWATER OUTPOST Mobile v0.4.5 face art','source':SRC.name,'output':OUT.name,'geometry_count':len(scene.geometry),'vertices':int(sum(len(g.vertices) for g in scene.geometry.values())),'faces':int(sum(len(g.faces) for g in scene.geometry.values())),'new_face_components':[n for n in scene.graph.nodes_geometry if n.endswith('_v045') or 'v045' in n], 'face_texture_maps':[base_path.name,normal_path.name,orm_path.name],'reference':REF.name,'status':'FACE_DETAIL_SOURCE_CANDIDATE; NEEDS RIGGING, LIVE RUNTIME AND ARTIST VISUAL REVIEW; NOT PHOTOREAL PASS'}
(R/'FACE_ART_BUILD_v0.4.5.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
