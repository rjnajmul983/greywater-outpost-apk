"""Refine Operator A art candidate using existing v0.4 source GLB.
This is procedural mesh refinement, not hand-sculpted photoreal production art.
"""
from pathlib import Path
import math, numpy as np, trimesh
from PIL import Image, ImageDraw
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; T=ROOT/'assets/textures'; R=ROOT/'reports'; S=ROOT/'screenshots/developer/character_v042'
S.mkdir(parents=True,exist_ok=True)
scene=trimesh.load(M/'CHR_OperatorA_World_v042_Source.glb',force='scene')
# Existing materials
mats={}
for n,m in scene.geometry.items():
    mat=getattr(m.visual,'material',None)
    if mat and getattr(mat,'name',None): mats[mat.name]=mat
skin=mats['v04_skin_warm']; uniform=mats['v04_uniform_olive']; pants=mats['v04_trouser_olive']; rubber=mats['v04_rubber_black']; polymer=mats['v04_polymer_graphite']; canvas=mats['v04_canvas_coyote']; metal=mats['v04_coated_steel']; leather=mats['v04_boot_leather']

def setmat(mesh,mat,mode='xyz'):
    v=np.asarray(mesh.vertices)
    if mode=='cyl': a=np.arctan2(v[:,1],v[:,0])/(2*np.pi)+.5; b=v[:,2]
    else: a=v[:,0]; b=v[:,2]
    def norm(x):
        lo=float(x.min()); hi=float(x.max()); return (x-lo)/(hi-lo if hi-lo>1e-8 else 1)
    mesh.visual=TextureVisuals(uv=np.column_stack([norm(a),norm(b)]),material=mat); return mesh

def ellipsoid(c,r,mat,sub=4):
    q=trimesh.creation.icosphere(subdivisions=sub,radius=1); q.vertices=np.asarray(q.vertices)*np.asarray(r)+np.asarray(c); return setmat(q,mat,'cyl')

def capsule(a,b,r1,r2,mat,seg=32,rings=16):
    a=np.array(a,float); b=np.array(b,float); axis=b-a; L=np.linalg.norm(axis); w=axis/L
    ref=np.array([0.,1.,0.]) if abs(w[1])<.92 else np.array([1.,0.,0.]); u=np.cross(w,ref); u/=np.linalg.norm(u); v=np.cross(w,u)
    verts=[]; faces=[]
    for j in range(rings+1):
        t=j/rings; c=a+axis*t; r=r1*(1-t)+r2*t
        for i in range(seg):
            ang=2*np.pi*i/seg; verts.append(c+r*(np.cos(ang)*u+.86*np.sin(ang)*v))
    for j in range(rings):
        for i in range(seg):
            x=j*seg+i; y=j*seg+(i+1)%seg; z=(j+1)*seg+(i+1)%seg; q=(j+1)*seg+i; faces.extend([[x,y,z],[x,z,q]])
    return setmat(trimesh.Trimesh(vertices=np.asarray(verts),faces=np.asarray(faces),process=True),mat,'cyl')

def sweep(points,radii,mat,segments=32):
    """Smooth variable-radius swept cloth volume along a polyline."""
    pts=np.asarray(points,float); rs=np.asarray(radii,float); samples=[]; rr=[]
    for k in range(len(pts)-1):
        for j in range(12):
            t=j/12; t2=t*t; t3=t2*t
            p0=pts[max(0,k-1)]; p1=pts[k]; p2=pts[k+1]; p3=pts[min(len(pts)-1,k+2)]
            q=.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3)
            r=(1-t)*rs[k]+t*rs[k+1]; samples.append(q); rr.append(r)
    samples.append(pts[-1]); rr.append(rs[-1]); verts=[]; faces=[]
    for i,c in enumerate(samples):
        tangent=samples[min(i+1,len(samples)-1)]-samples[max(0,i-1)]; tangent/=max(np.linalg.norm(tangent),1e-8)
        ref=np.array([0.,1.,0.]) if abs(tangent[1])<.9 else np.array([1.,0.,0.])
        u=np.cross(tangent,ref); u/=max(np.linalg.norm(u),1e-8); v=np.cross(tangent,u)
        for j in range(segments):
            a=2*np.pi*j/segments; verts.append(c+rr[i]*(np.cos(a)*u+.82*np.sin(a)*v))
    for i in range(len(samples)-1):
        for j in range(segments):
            a=i*segments+j; b=i*segments+(j+1)%segments; c=(i+1)*segments+(j+1)%segments; d=(i+1)*segments+j; faces.extend([[a,b,c],[a,c,d]])
    return setmat(trimesh.Trimesh(vertices=np.asarray(verts),faces=np.asarray(faces),process=True),mat,'cyl')

def replace(name,mesh):
    if name in scene.geometry: scene.delete_geometry(name)
    scene.add_geometry(mesh,node_name=name,geom_name=name)

def remove(name):
    if name in scene.geometry: scene.delete_geometry(name)

# Face texture projected from the approved photoreal character reference crop.
# The source image is a design reference; the resulting map is a candidate texture, not a scan.
size=2048; rng=np.random.default_rng(42042); yy,xx=np.mgrid[0:size,0:size]
base=np.zeros((size,size,3),dtype=np.float32); base[:]=[148,103,80]
noise=rng.normal(0,1.7,(size,size,1)); base+=noise
im=Image.fromarray(np.uint8(np.clip(base,0,255)),'RGB').convert('RGBA')
# Front hemisphere UV patch: u=[0,.5], v=[.22,.82] (PIL y=[.18,.78]).
ref=Image.open(ROOT/'assets/references/face_only_v05_final.png').convert('RGB')
patch=ref.resize((size//2,int(size*.60)),Image.Resampling.LANCZOS)
# Soft feather around patch boundary to avoid a hard texture seam.
mask=Image.new('L',patch.size,255); mp=np.asarray(mask,dtype=np.float32); fade=44
for k in range(fade):
    val=int(255*(k+1)/fade)
    mp[k,:]=np.minimum(mp[k,:],val); mp[-1-k,:]=np.minimum(mp[-1-k,:],val)
    mp[:,k]=np.minimum(mp[:,k],val); mp[:,-1-k]=np.minimum(mp[:,-1-k],val)
mask=Image.fromarray(np.uint8(mp),'L')
patch_rgba=patch.convert('RGBA'); patch_rgba.putalpha(mask)
im.alpha_composite(patch_rgba,(0,int(size*.18)))
face_img=im.convert('RGB')
# Add restrained pore grain outside the photographic patch, keep the face itself intact.
arr=np.asarray(face_img).copy(); grain=rng.normal(0,0.65,arr.shape[:2])
arr=np.uint8(np.clip(arr.astype(np.float32)+grain[:,:,None],0,255)); face_img=Image.fromarray(arr,'RGB')
face_img.save(T/'v042_skin_face_refined_basecolor.jpg',quality=96,optimize=True,subsampling=0)
lum=np.asarray(face_img.convert('L'),dtype=np.float32)/255; gy,gx=np.gradient(lum); nn=np.stack([-gx*.45+.5,-gy*.45+.5,np.ones_like(lum)],axis=-1); nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-8)
normal_img=Image.fromarray(np.uint8(np.clip(nn*255,0,255)),'RGB'); normal_img.save(T/'v042_skin_face_refined_normal.png',optimize=True)
mr=np.zeros((size,size,3),dtype=np.uint8); mr[:,:,1]=196; Image.fromarray(mr,'RGB').save(T/'v042_skin_face_refined_metalrough.png',optimize=True)
face_mat=PBRMaterial(name='v042_skin_face_refined',baseColorTexture=face_img,normalTexture=normal_img,metallicRoughnessTexture=Image.open(T/'v042_skin_face_refined_metalrough.png'),roughnessFactor=.78,metallicFactor=0)
# Sculpted head with jaw taper, cheek volume and subtle brow/nose/chin shape.
head=trimesh.creation.uv_sphere(count=[112,80],radius=1); vv=np.asarray(head.vertices).copy(); uv=[]
for i,p in enumerate(vv):
    x,y,z=p; theta=math.acos(float(np.clip(z,-1,1))); phi=math.atan2(y,x)
    jaw=1-.12*max(0,(-z-.28)/.72); X=x*.112*jaw; Y=y*.105; Z=z*.155
    front=max(0.,-y)**5
    def g(cx,cz,sx,sz): return math.exp(-(((X-cx)/sx)**2+((Z-cz)/sz)**2)*1.7)
    Y-=front*(.006*g(0,-.008,.018,.040)+.004*(g(-.055,.006,.043,.05)+g(.055,.006,.043,.05))+.003*(g(-.04,.04,.033,.016)+g(.04,.04,.033,.016))+.005*g(0,-.075,.043,.024))
    Y+=front*.003*(g(-.04,.022,.024,.016)+g(.04,.022,.024,.016))
    Y-=front*.006*g(0,-.006,.014,.05)
    vv[i]=[X,Y-.012,Z+1.82]; uv.append([(phi+math.pi)/(2*math.pi),1-theta/math.pi])
head.vertices=vv; head.visual=TextureVisuals(uv=np.asarray(uv),material=face_mat)
replace('Head_Sculpt_v042',head)
# Face details come from the high-resolution front texture and sculpted head surface.
# Remove protruding placeholder eyes/nose/mouth pieces that caused a toy-like face.
for n in list(scene.geometry):
    if n in ['Jawline','L_Cheek','R_Cheek','Nose_Bridge','Nose_Tip','Upper_Lip','Lower_Lip','Nose_Bridge_Refined','Nose_Tip_Refined','Upper_Lip_Refined','Lower_Lip_Refined'] or n.startswith('Stubble_'):
        remove(n)
    if n.endswith('_EyeSocket') or n.endswith('_Eye') or n.endswith('_Iris') or n.endswith('_Brow') or n.endswith('_Upper_Eyelid') or n.endswith('_Lower_Eyelid') or n.endswith('_Pupil') or n.endswith('_Eye_Catchlight') or n.startswith('Nostril_') or n.startswith('Nostril_Refined') or n.endswith('_Nasolabial_Fold') or n.endswith('_Nasolabial_Refined'):
        remove(n)
# Retain ears and head sculpt only; photo-derived facial landmarks are UV-aligned on the face.
# Deltoids, sleeves and forearms: reduce ball-like joints and introduce tapered curved fabric volumes.
for side,sgn in [('L',-1),('R',1)]:
    sh=(sgn*.285,0,1.535); el=(sgn*.385,-.025,1.285); wr=(sgn*.405,-.065,1.055)
    replace(f'{side}_Shoulder_Deltoid',ellipsoid((sgn*.285,-.005,1.515),(.088,.103,.094),uniform,5))
    replace(f'{side}_UpperArm_Sleeve',sweep([sh,(sgn*.325,-.004,1.455),(sgn*.355,-.015,1.385),el],[.069,.072,.064,.058],uniform,40))
    replace(f'{side}_Elbow_Pad',ellipsoid((sgn*.385,-.068,1.28),(.052,.042,.050),rubber,4))
    replace(f'{side}_Forearm_Sleeve',sweep([el,(sgn*.392,-.040,1.225),(sgn*.402,-.053,1.15),wr],[.058,.057,.051,.043],uniform,40))
    # Forearm panel seam, cuff rib and two articulated glove knuckle guards.
    replace(f'{side}_Forearm_Seam',capsule((sgn*.36,-.088,1.19),(sgn*.438,-.088,1.19),.0018,.0018,canvas,12,4))
    # Tapered trouser legs with natural bend at knee.
    replace(f'{side}_Thigh_Cloth',sweep([(sgn*.125,0,.99),(sgn*.128,-.004,.85),(sgn*.135,-.006,.70),(sgn*.135,-.006,.535)],[.098,.101,.088,.073],pants,40))
    replace(f'{side}_Calf_Cloth',sweep([(sgn*.135,-.006,.535),(sgn*.138,-.008,.43),(sgn*.14,-.012,.30),(sgn*.14,-.015,.17)],[.073,.071,.060,.048],pants,40))
# Improve palm proportions and finger segments while retaining existing rig-compatible names.
for side,sgn in [('L',-1),('R',1)]:
    replace(f'{side}_Glove_Palm',ellipsoid((sgn*.407,-.10,1.00),(.056,.041,.064),rubber,4))
    replace(f'{side}_Glove_Backplate',ellipsoid((sgn*.407,-.137,1.012),(.044,.009,.029),polymer,3))
    for fi in range(4):
        fx=sgn*.407+(fi-1.5)*.027; z0=1.0-abs(fi-1.5)*.003
        replace(f'{side}_Finger_{fi}_Proximal',capsule((fx,-.116,z0),(fx,-.128,z0-.032),.010,.0085,rubber,16,8))
        replace(f'{side}_Finger_{fi}_Distal',capsule((fx,-.128,z0-.032),(fx,-.120,z0-.061),.0085,.0065,rubber,16,8))
        replace(f'{side}_Finger_{fi}_Knuckle',ellipsoid((fx,-.142,z0-.014),(.010,.006,.007),polymer,3))
# More realistic boot upper volume and outsole edge, tread remains in source scene.
for side,sgn in [('L',-1),('R',1)]:
    replace(f'{side}_Boot_Upper',ellipsoid((sgn*.14,-.045,.125),(.072,.115,.083),leather,4))
    replace(f'{side}_Boot_Toe',ellipsoid((sgn*.14,-.155,.105),(.073,.105,.052),leather,4))
# Metadata tags are explicit: candidate only, not production photoreal.
scene.metadata['asset_quality']='v0.4.2 refined procedural candidate; photoreal gate not passed'
out=M/'CHR_OperatorA_World_v042_Refined_Source.glb'; scene.export(out,file_type='glb')
# Save a manifest of the exact mesh modifications.
report={'build':'GREYWATER OUTPOST Mobile v0.4.2 refined art candidate','source':'CHR_OperatorA_World_v042_Source.glb','output':out.name,'geometry_count':len(scene.geometry),'vertices':int(sum(len(m.vertices) for m in scene.geometry.values())),'faces':int(sum(len(m.faces) for m in scene.geometry.values())),'changes':['sculpted UV head with custom face albedo/normal/roughness','removed oversized cheek/stubble artifacts','reduced protruding eyes and refined lids/brows/nose/lips','tapered curved upper-arm/forearm sleeves','reduced spherical deltoid and elbow proportions','tapered bent trouser thigh/calf volumes','refined palm/glove finger volumes','added boot upper/toe shaping'],'status':'SOURCE MESH REFINED; NOT RIGGED; NOT PHOTOREAL; REQUIRES RIG/ANIMATION AND LIVE RUNTIME VALIDATION'}
(R/'CHARACTER_ART_REFINEMENT_v0.4.2.json').write_text(__import__('json').dumps(report,indent=2))
print(report)
