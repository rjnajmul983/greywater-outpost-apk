"""GREYWATER OUTPOST v0.4.2 rig/animation reference builder.
Procedural high-detail source meshes + weighted glTF skin + animation clips.
This monolithic builder is retained as a source of rig/animation functions. Its full one-shot build was too slow in this environment; use refine_character_v042_scene.py followed by rig_refined_character_v042.py for the validated v0.4.2 candidate. This is NOT photoreal final art.
"""
from pathlib import Path
import math, json, struct, random
import numpy as np
import trimesh
from PIL import Image, ImageFilter, ImageDraw
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

ROOT=Path(__file__).resolve().parents[1]
MODELS=ROOT/'assets/models'; TEX=ROOT/'assets/textures'; REPORT=ROOT/'reports'; SHOTS=ROOT/'screenshots/developer/character_v04'
for p in [MODELS,TEX,REPORT,SHOTS]: p.mkdir(parents=True,exist_ok=True)
random.seed(20261231); np.random.seed(20261231)

# ---------- PBR material library ----------
def make_tex(name, base, kind='fabric', size=1024, rough=.8, metal=0.0):
    p=TEX/f'{name}_basecolor.jpg'; normal_path=TEX/f'{name}_normal.jpg'; mr_path=TEX/f'{name}_metalrough.png'
    if not p.exists():
        h=w=size; yy,xx=np.mgrid[0:h,0:w]
        base=np.array(base,dtype=float)[None,None,:]
        noise=np.random.normal(0,3.8,(h,w,1))
        if kind=='fabric':
            weave=((xx%7==0)*3.0+(yy%7==0)*2.2)[...,None]
            grain=(np.sin(xx/2.2)*1.2+np.cos(yy/2.6)*1.1)[...,None]
            mottled=(np.sin(xx/37)*1.5+np.cos(yy/31)*1.4)[...,None]
            arr=np.clip(base+noise+weave+grain+mottled,0,255)
        elif kind=='skin':
            pore=np.random.normal(0,2.0,(h,w,1))
            freckles=(np.random.random((h,w,1))>.997)*10
            arr=np.clip(base+noise+pore+freckles,0,255)
        elif kind=='metal':
            scratches=(np.sin((xx+yy*.12)/2.1)*2.6+np.random.normal(0,3.0,(h,w)))[...,None]
            arr=np.clip(base+noise+scratches,0,255)
        elif kind=='rubber':
            grain=(np.sin(xx/5)*1.2+np.cos(yy/6)*1.1)[...,None]
            arr=np.clip(base+noise+grain,0,255)
        else: arr=np.clip(base+noise,0,255)
        Image.fromarray(arr.astype('uint8'),'RGB').save(p,quality=90,optimize=True,subsampling=0)
        # Tangent normal from a subtle height field, not a baked sculpt normal.
        lum=np.asarray(Image.open(p).convert('L'),dtype=float)/255
        if kind=='fabric': hmap=lum+((xx%7==0)*.012)+((yy%7==0)*.009)
        else: hmap=lum
        gy,gx=np.gradient(hmap)
        n=np.stack([-gx*2.0+.5,-gy*2.0+.5,np.ones_like(hmap)],axis=-1)
        n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-8)
        Image.fromarray(np.uint8(np.clip(n*255,0,255)),'RGB').save(normal_path,quality=93,optimize=True,subsampling=0)
        mr=np.zeros((size,size,3),dtype=np.uint8); mr[:,:,1]=int(rough*255); mr[:,:,2]=int(metal*255)
        Image.fromarray(mr,'RGB').save(mr_path,optimize=True)
    rgb=Image.open(p).convert('RGB'); normal=Image.open(normal_path).convert('RGB'); mr=Image.open(mr_path).convert('RGB')
    return PBRMaterial(name=name,baseColorTexture=rgb,normalTexture=normal,metallicRoughnessTexture=mr,roughnessFactor=rough,metallicFactor=metal)

MAT={
 'uniform':make_tex('v04_uniform_olive',(67,76,53),'fabric',1024,.94,0),
 'pants':make_tex('v04_trouser_olive',(61,70,50),'fabric',1024,.96,0),
 'vest':make_tex('v04_plate_carrier',(39,45,40),'fabric',1024,.91,0),
 'canvas':make_tex('v04_canvas_coyote',(112,103,78),'fabric',1024,.95,0),
 'skin':make_tex('v04_skin_warm',(151,107,81),'skin',1024,.77,0),
 'rubber':make_tex('v04_rubber_black',(23,27,26),'rubber',1024,.98,0),
 'polymer':make_tex('v04_polymer_graphite',(39,45,43),'rubber',1024,.78,.05),
 'metal':make_tex('v04_coated_steel',(78,86,82),'metal',1024,.43,.72),
 'steel':make_tex('v04_brushed_steel',(130,135,130),'metal',1024,.28,.88),
 'leather':make_tex('v04_boot_leather',(52,48,39),'rubber',1024,.88,.02),
 'patch':make_tex('v04_patch_muted',(82,91,65),'fabric',1024,.92,0),
 'glass':make_tex('v04_optic_glass',(47,74,70),'rubber',1024,.16,.3),
}

def setmat(mesh, mat, mode='xyz'):
    v=np.asarray(mesh.vertices)
    if mode=='xy': a,b=v[:,0],v[:,1]
    elif mode=='yz': a,b=v[:,1],v[:,2]
    elif mode=='cyl': a=np.arctan2(v[:,1],v[:,0])/(2*np.pi)+.5; b=v[:,2]
    else: a,b=v[:,0],v[:,2]
    def norm(x):
        lo=float(x.min()); hi=float(x.max()); return (x-lo)/(hi-lo if hi-lo>1e-8 else 1)
    mesh.visual=TextureVisuals(uv=np.column_stack([norm(a),norm(b)]),material=mat)
    return mesh

def ellipsoid(center, radii, mat, sub=3):
    m=trimesh.creation.icosphere(subdivisions=sub,radius=1)
    m.vertices=np.asarray(m.vertices)*np.asarray(radii)+np.asarray(center)
    return setmat(m,mat,'cyl')

def make_face_material():
    """High-resolution face albedo/normal/roughness with restrained pores and beard gradient."""
    size=2048; rng=np.random.default_rng(20261231)
    yy,xx=np.mgrid[0:size,0:size]
    base=np.zeros((size,size,3),dtype=np.float32); base[:]=[151,105,82]
    grad=(np.sin(xx/size*math.pi)*2.0 + np.cos(yy/size*math.pi)*1.5)[...,None]
    noise=rng.normal(0,2.0,(size,size,1)); pore_noise=rng.normal(0,1.6,(size,size,1))
    base=np.clip(base+grad+noise+pore_noise,0,255).astype(np.uint8)
    im=Image.fromarray(base,'RGB').convert('RGBA')
    ov=Image.new('RGBA',(size,size),(0,0,0,0)); d=ImageDraw.Draw(ov,'RGBA')
    def px(u,v): return (int(u*size),int((1-v)*size))
    # Soft, diffuse beard shadow follows jaw/chin without visible dot-like artifacts.
    d.ellipse((int(.174*size),int(.635*size),int(.326*size),int(.825*size)),fill=(58,47,42,42))
    d.ellipse((int(.211*size),int(.638*size),int(.289*size),int(.690*size)),fill=(49,40,36,48))
    d.rounded_rectangle((int(.224*size),int(.658*size),int(.276*size),int(.675*size)),radius=14,fill=(55,43,38,46))
    # Subtle orbital shadows and brows; geometry supplies lids/eyes.
    for u in [.193,.307]:
        d.ellipse((int((u-.022)*size),int(.505*size),int((u+.022)*size),int(.558*size)),fill=(83,60,50,20))
        d.arc((int((u-.026)*size),int(.525*size),int((u+.026)*size),int(.566*size)),190,350,fill=(66,48,41,145),width=12)
        d.arc((int((u-.025)*size),int(.532*size),int((u+.025)*size),int(.570*size)),190,350,fill=(190,145,120,70),width=7)
    d.line([px(.25,.60),px(.25,.68)],fill=(105,69,57,24),width=14)
    d.ellipse((int(.239*size),int(.675*size),int(.261*size),int(.697*size)),fill=(112,72,60,25))
    d.line([px(.231,.686),px(.25,.682),px(.269,.686)],fill=(112,67,58,105),width=8)
    d.line([px(.235,.693),px(.25,.696),px(.265,.693)],fill=(177,112,95,75),width=6)
    # Low-density random follicles blended into beard shadow, not raised geometry.
    n=4200; us=rng.uniform(.178,.322,n); vs=rng.uniform(.645,.812,n)
    inside=((us-.25)/.073)**2+((vs-.725)/.095)**2 < 1
    arr=np.asarray(im).copy(); xs=np.clip((us[inside]*size).astype(int),0,size-1); ys=np.clip(((1-vs[inside])*size).astype(int),0,size-1)
    delta=rng.integers(8,24,len(xs),dtype=np.uint8)
    for ch in range(3): arr[ys,xs,ch]=np.maximum(0,arr[ys,xs,ch].astype(np.int16)-delta).astype(np.uint8)
    im=Image.fromarray(arr,'RGBA'); im=Image.alpha_composite(im,ov).convert('RGB')
    base_path=TEX/'v042_skin_face_basecolor.jpg'; im.save(base_path,quality=95,optimize=True,subsampling=0)
    arr=np.asarray(im,dtype=np.float32)/255.0; lum=arr.mean(2); gy,gx=np.gradient(lum)
    # Very subtle micro relief; avoid over-bumpy skin.
    nrm=np.stack([-gx*1.1+.5,-gy*1.1+.5,np.ones_like(lum)],axis=-1); nrm/=np.maximum(np.linalg.norm(nrm,axis=-1,keepdims=True),1e-8)
    normal_path=TEX/'v042_skin_face_normal.png'; Image.fromarray(np.uint8(np.clip(nrm*255,0,255)),'RGB').save(normal_path,optimize=True)
    mr=np.zeros((size,size,3),dtype=np.uint8); mr[:,:,1]=np.uint8(np.clip(194+noise[:,:,0],165,218))
    mr_path=TEX/'v042_skin_face_metalrough.png'; Image.fromarray(mr,'RGB').save(mr_path,optimize=True)
    return PBRMaterial(name='v042_skin_face',baseColorTexture=Image.open(base_path).convert('RGB'),normalTexture=Image.open(normal_path).convert('RGB'),metallicRoughnessTexture=Image.open(mr_path).convert('RGB'),roughnessFactor=.78,metallicFactor=0.0)

FACE_MAT=make_face_material()
def sculpted_head():
    """Anatomical head volume with jaw taper, brow/cheek/chin and nose bridge sculpt."""
    m=trimesh.creation.uv_sphere(count=[96,72],radius=1.0)
    v=np.asarray(m.vertices).copy(); uv=[]
    for i,p in enumerate(v):
        x,y,z=p
        theta=math.acos(float(np.clip(z,-1,1))); phi=math.atan2(y,x)
        # Jaw narrows below the cheek line; cranium remains broader at temples.
        jaw=1.0-0.16*max(0.0,(-z-.28)/.72)
        X=x*.112*jaw; Y=y*.105; Z=z*.155
        # Face plane faces -Y. Sculpt soft cheekbones, brow ridge, nose and chin.
        front=max(0.0,-y)**5
        def g(cx,cz,sx,sz): return math.exp(-(((X-cx)/sx)**2+((Z-cz)/sz)**2)*1.7)
        Y -= front*(.012*g(0,-.006,.020,.043) + .006*(g(-.058,.008,.043,.050)+g(.058,.008,.043,.050)) + .004*(g(-.040,.043,.034,.017)+g(.040,.043,.034,.017)) + .007*g(0,-.075,.045,.025))
        # Eye socket recesses are subtle, keeping the eyes seated naturally.
        Y += front*.004*(g(-.040,.022,.024,.016)+g(.040,.022,.024,.016))
        # Slightly project nasal bridge/tip; keep silhouette plausible.
        Y -= front*.010*g(0,-.006,.015,.055)
        v[i]=[X-.0,Y-.012,Z+1.82]
        u=(phi+math.pi)/(2*math.pi); vv=1-theta/math.pi; uv.append([u,vv])
    m.vertices=v
    m.visual=TextureVisuals(uv=np.asarray(uv),material=FACE_MAT)
    return m

def loft(name, rings, mat, seg=40):
    """Smooth loft. Each ring=(z,cx,cy,rx,ry)."""
    verts=[]; faces=[]
    for z,cx,cy,rx,ry in rings:
        for i in range(seg):
            a=2*np.pi*i/seg
            verts.append([cx+rx*np.cos(a),cy+ry*np.sin(a),z])
    for j in range(len(rings)-1):
        for i in range(seg):
            a=j*seg+i; b=j*seg+(i+1)%seg; c=(j+1)*seg+(i+1)%seg; d=(j+1)*seg+i
            faces.extend([[a,b,c],[a,c,d]])
    for i in range(1,seg-1):
        faces.append([0,i+1,i])
        top=(len(rings)-1)*seg
        faces.append([top,top+i,top+i+1])
    m=trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True)
    m.metadata['asset_part']=name
    return setmat(m,mat,'cyl')

def capsule(a,b,r1,r2,mat,seg=24,rings=10):
    a=np.array(a,float); b=np.array(b,float); axis=b-a; L=np.linalg.norm(axis); w=axis/L
    ref=np.array([0.,1.,0.]) if abs(w[1])<.92 else np.array([1.,0.,0.])
    u=np.cross(w,ref); u/=np.linalg.norm(u); v=np.cross(w,u)
    verts=[]; faces=[]
    for j in range(rings+1):
        t=j/rings; c=a+axis*t; r=r1*(1-t)+r2*t
        for i in range(seg):
            ang=2*np.pi*i/seg; p=c+r*(np.cos(ang)*u+np.sin(ang)*v); verts.append(p)
    for j in range(rings):
        for i in range(seg):
            x=j*seg+i; y=j*seg+(i+1)%seg; z=(j+1)*seg+(i+1)%seg; q=(j+1)*seg+i
            faces.extend([[x,y,z],[x,z,q]])
    m=trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True)
    return setmat(m,mat,'cyl')

def panel(center,size,mat,bevel=.04):
    x,y,z=center; sx,sy,sz=size; b=min(bevel,sx*.2,sz*.2)
    pts=[(-sx/2+b,-sz/2),(sx/2-b,-sz/2),(sx/2,-sz/2+b),(sx/2,sz/2-b),(sx/2-b,sz/2),(-sx/2+b,sz/2),(-sx/2,sz/2-b),(-sx/2,-sz/2+b)]
    coords=np.array([[px+x,yy+y,pz+z] for yy in [-sy/2,sy/2] for px,pz in pts])
    faces=[]; n=8
    # cap triangulation fan
    for i in range(1,n-1): faces.extend([[0,i,i+1],[n,n+i+1,n+i]])
    for i in range(n): j=(i+1)%n; faces.extend([[i,j,n+j],[i,n+j,n+i]])
    m=trimesh.Trimesh(vertices=coords,faces=np.array(faces),process=True)
    return setmat(m,mat,'xz')

def cylinder_between(a,b,r,mat,sections=16):
    a=np.array(a,float); b=np.array(b,float); d=b-a; L=np.linalg.norm(d)
    m=trimesh.creation.cylinder(radius=r,height=L,sections=sections)
    m.apply_transform(trimesh.geometry.align_vectors([0,0,1],d/L))
    m.apply_translation((a+b)/2)
    return setmat(m,mat,'cyl')

def add(scene,name,mesh): scene.add_geometry(mesh,node_name=name,geom_name=name)

# ---------- Full-body Operator A v0.4 ----------
world=trimesh.Scene()
# pelvis/torso with athletic but natural proportions
add(world,'Pelvis_Cloth',loft('pelvis',[(.91,0,0,.19,.13),(.99,0,0,.22,.145),(1.08,0,0,.205,.135),(1.13,0,0,.19,.12)],MAT['pants'],48))
add(world,'Torso_Undershirt',loft('torso',[(1.08,0,0,.19,.12),(1.18,0,0,.23,.135),(1.31,0,0,.255,.145),(1.43,0,0,.285,.15),(1.54,0,0,.31,.145),(1.61,0,0,.23,.12)],MAT['uniform'],56))
# chest and shoulder anatomy under gear
add(world,'Chest_Anatomy',ellipsoid((0,-.012,1.47),(.285,.148,.205),MAT['uniform'],4))
# neck and head
add(world,'Neck_Skin',loft('neck',[(1.59,0,0,.065,.07),(1.67,0,0,.071,.072),(1.75,0,0,.073,.075)],MAT['skin'],32))
add(world,'Head_Sculpt_v042',sculpted_head())
# jaw and cheek volumes
add(world,'Jawline',ellipsoid((0,-.025,1.755),(.091,.091,.072),MAT['skin'],3))
for sgn,side in [(-1,'L'),(1,'R')]:
    add(world,f'{side}_Cheek',ellipsoid((sgn*.061,-.076,1.805),(.026,.022,.025),MAT['skin'],3))
    add(world,f'{side}_Ear',ellipsoid((sgn*.111,0,1.82),(.022,.026,.045),MAT['skin'],3))
    # Eyes, lids, irises, brows: face forward is -Y
    add(world,f'{side}_EyeSocket',ellipsoid((sgn*.040,-.105,1.842),(.020,.005,.010),MAT['canvas'],2))
    add(world,f'{side}_Eye',ellipsoid((sgn*.040,-.116,1.842),(.013,.005,.0065),MAT['skin'],3))
    add(world,f'{side}_Iris',ellipsoid((sgn*.040,-.124,1.842),(.0045,.0025,.0045),MAT['polymer'],2))
    add(world,f'{side}_Brow',capsule((sgn*.018,-.112,1.866),(sgn*.064,-.108,1.867),.009,.007,MAT['skin'],12,4))
# nose bridge, tip, nostrils and lips
add(world,'Nose_Bridge',capsule((0,-.105,1.86),(0,-.139,1.806),.009,.006,MAT['skin'],16,6))
add(world,'Nose_Tip',ellipsoid((0,-.143,1.807),(.012,.010,.009),MAT['skin'],3))
for sgn in [-1,1]: add(world,f'Nostril_{sgn}',ellipsoid((sgn*.009,-.151,1.798),(.005,.003,.003),MAT['rubber'],2))
add(world,'Upper_Lip',capsule((-.025,-.113,1.778),(.025,-.113,1.778),.005,.005,MAT['skin'],16,4))
add(world,'Lower_Lip',capsule((-.022,-.112,1.768),(.022,-.112,1.768),.005,.005,MAT['skin'],16,4))
# Eyelid rims and tear-duct/canthus details improve the face silhouette.
for sgn,side in [(-1,'L'),(1,'R')]:
    cx=sgn*.040
    add(world,f'{side}_Upper_Eyelid',capsule((cx-.023,-.119,1.848),(cx+.023,-.119,1.848),.0028,.0028,MAT['skin'],16,5))
    add(world,f'{side}_Lower_Eyelid',capsule((cx-.021,-.118,1.835),(cx+.021,-.118,1.835),.0024,.0024,MAT['skin'],16,5))
    add(world,f'{side}_Pupil',ellipsoid((cx,-.132,1.842),(.0028,.0018,.003),MAT['rubber'],2))
    add(world,f'{side}_Eye_Catchlight',ellipsoid((cx-.002,-.134,1.845),(.0012,.0008,.0012),MAT['steel'],1))
    # Nasolabial fold and cheek crease.
    add(world,f'{side}_Nasolabial_Fold',capsule((sgn*.026,-.119,1.792),(sgn*.052,-.116,1.765),.0014,.0008,MAT['skin'],10,4))
# Ear tragus and subtle jaw contour details.
for sgn,side in [(-1,'L'),(1,'R')]:
    add(world,f'{side}_Tragus',ellipsoid((sgn*.126,-.018,1.807),(.009,.012,.014),MAT['skin'],2))

# Beard detail is baked into the face albedo; no raised dot geometry.
# scarf / collar
add(world,'Neck_Gaiter',loft('gaiter',[(1.61,0,-.004,.09,.09),(1.66,0,-.004,.092,.093),(1.70,0,-.004,.08,.082)],MAT['canvas'],36))
# Helmet shell and details
add(world,'Helmet_Crown',ellipsoid((0,.015,1.965),(.145,.142,.103),MAT['polymer'],4))
add(world,'Helmet_Brim',panel((0,-.014,1.932),(.30,.295,.026),MAT['rubber'],.012))
add(world,'Helmet_Rail_L',panel((-.137,-.002,1.955),(.028,.12,.032),MAT['metal'],.008))
add(world,'Helmet_Rail_R',panel((.137,-.002,1.955),(.028,.12,.032),MAT['metal'],.008))
add(world,'Helmet_NVG_Base',panel((0,-.145,1.977),(.07,.035,.052),MAT['metal'],.01))
add(world,'Helmet_NVG_Hinge',cylinder_between((0,-.17,1.97),(0,-.205,1.94),.012,MAT['steel'],12))
add(world,'Helmet_ChinStrap_L',capsule((-.10,-.025,1.90),(-.055,-.055,1.77),.009,.008,MAT['canvas'],12,6))
add(world,'Helmet_ChinStrap_R',capsule((.10,-.025,1.90),(.055,-.055,1.77),.009,.008,MAT['canvas'],12,6))
# Arms: upper arms, elbows, forearms, gloves, finger segments
for side,sgn in [('L',-1),('R',1)]:
    sh=(sgn*.285,0,1.535); el=(sgn*.385,-.025,1.285); wr=(sgn*.405,-.065,1.055)
    add(world,f'{side}_Shoulder_Deltoid',ellipsoid(sh,(.091,.108,.096),MAT['uniform'],4))
    add(world,f'{side}_UpperArm_Sleeve',capsule(sh,el,.072,.060,MAT['uniform'],40,18))
    add(world,f'{side}_Elbow_Pad',ellipsoid((sgn*.385,-.068,1.28),(.058,.045,.055),MAT['rubber'],4))
    add(world,f'{side}_Forearm_Sleeve',capsule(el,wr,.061,.048,MAT['uniform'],40,18))
    add(world,f'{side}_Wrist_Cuff',loft(f'{side} cuff',[(1.045,sgn*.405,-.065,.057,.057),(1.075,sgn*.405,-.065,.06,.06)],MAT['vest'],24))
    palm=(sgn*.407,-.10,1.00)
    add(world,f'{side}_Glove_Palm',ellipsoid(palm,(.063,.045,.071),MAT['rubber'],3))
    add(world,f'{side}_Glove_Backplate',panel((sgn*.407,-.139,1.015),(.09,.018,.055),MAT['polymer'],.012))
    for fi in range(4):
        fx=sgn*.407+(fi-1.5)*.027
        z0=1.0-abs(fi-1.5)*.003
        a=(fx,-.116,z0); b=(fx,-.127,z0-.033); c=(fx,-.119,z0-.063)
        add(world,f'{side}_Finger_{fi}_Proximal',capsule(a,b,.012,.010,MAT['rubber'],12,5))
        add(world,f'{side}_Finger_{fi}_Distal',capsule(b,c,.010,.0075,MAT['rubber'],12,5))
        add(world,f'{side}_Finger_{fi}_Knuckle',ellipsoid((fx,-.145,z0-.012),(.012,.008,.009),MAT['polymer'],2))
    add(world,f'{side}_Thumb_Base',capsule((sgn*.45,-.095,1.025),(sgn*.48,-.13,.985),.018,.014,MAT['rubber'],16,6))
    add(world,f'{side}_Thumb_Tip',ellipsoid((sgn*.482,-.14,.978),(.014,.012,.018),MAT['rubber'],2))
# Trousers, hips, articulated legs, cargo pockets and knee pads
for side,sgn in [('L',-1),('R',1)]:
    hip=(sgn*.125,0,.99); knee=(sgn*.135,-.006,.535); ankle=(sgn*.14,-.015,.17)
    add(world,f'{side}_Thigh_Cloth',capsule(hip,knee,.105,.078,MAT['pants'],32,18))
    add(world,f'{side}_Cargo_Pocket',panel((sgn*.205,-.092,.79),(.105,.035,.15),MAT['uniform'],.016))
    add(world,f'{side}_Cargo_Flap',panel((sgn*.205,-.114,.865),(.105,.012,.043),MAT['canvas'],.009))
    for j in range(3): add(world,f'{side}_Pocket_Stitch_{j}',capsule((sgn*.16,-.122,.75+j*.025),(sgn*.25,-.122,.75+j*.025),.0015,.0015,MAT['canvas'],8,2))
    add(world,f'{side}_Knee_Shell',ellipsoid((sgn*.135,-.08,.535),(.083,.045,.082),MAT['rubber'],3))
    add(world,f'{side}_Knee_Cap',ellipsoid((sgn*.135,-.119,.54),(.055,.012,.052),MAT['polymer'],3))
    add(world,f'{side}_Calf_Cloth',capsule(knee,ankle,.077,.052,MAT['pants'],32,16))
    add(world,f'{side}_Ankle_Gaiter',loft('gaiter',[(.15,sgn*.14,-.015,.057,.064),(.22,sgn*.14,-.015,.062,.067)],MAT['uniform'],24))
    # boots: sole, welt, toe cap, upper and laces
    add(world,f'{side}_Boot_Sole',panel((sgn*.14,-.075,.045),(.17,.34,.065),MAT['rubber'],.024))
    add(world,f'{side}_Boot_Welt',panel((sgn*.14,-.075,.078),(.158,.325,.025),MAT['leather'],.014))
    add(world,f'{side}_Boot_Upper',ellipsoid((sgn*.14,-.035,.125),(.075,.13,.09),MAT['leather'],3))
    add(world,f'{side}_Boot_Toe',ellipsoid((sgn*.14,-.16,.10),(.078,.12,.058),MAT['leather'],3))
    for j in range(5):
        z=.15+j*.024; y=-.11+j*.024
        add(world,f'{side}_Boot_Lace_{j}',capsule((sgn*.10,y,z),(sgn*.18,y-.012,z),.004,.004,MAT['canvas'],8,3))
        for xsgn in [-1,1]: add(world,f'{side}_Boot_Eyelet_{j}_{xsgn}',ellipsoid((sgn*.14+xsgn*.028,y,z),(.005,.004,.005),MAT['steel'],1))
# Belt, buckle and utility pouches
add(world,'Duty_Belt',loft('belt',[(1.035,0,0,.215,.145),(1.075,0,0,.22,.15)],MAT['vest'],48))
add(world,'Belt_Buckle',panel((0,-.153,1.055),(.065,.018,.052),MAT['metal'],.01))
for i,x in enumerate([-.17,-.085,.085,.17]):
    add(world,f'Belt_Pouch_{i}',panel((x,-.157,1.02),(.062,.045,.082),MAT['canvas'],.01))
# Plate carrier body and shoulder straps
add(world,'Plate_Carrier_Main',panel((0,-.145,1.405),(.40,.075,.31),MAT['vest'],.035))
add(world,'Plate_Carrier_Plate',panel((0,-.19,1.42),(.32,.018,.25),MAT['polymer'],.026))
add(world,'Plate_Carrier_Chest_Rig',panel((0,-.207,1.49),(.34,.018,.055),MAT['vest'],.012))
for side,sgn in [('L',-1),('R',1)]:
    add(world,f'{side}_Vest_Shoulder_Str ap'.replace(' ',''),capsule((sgn*.105,-.12,1.56),(sgn*.25,-.03,1.58),.032,.032,MAT['vest'],16,8))
    add(world,f'{side}_Vest_Side_Cummerbund',capsule((sgn*.18,.02,1.40),(sgn*.20,-.10,1.28),.035,.035,MAT['vest'],16,8))
# MOLLE webbing and pouches
for row,z in enumerate([1.30,1.36,1.42,1.48]):
    add(world,f'MOLLE_Horizontal_{row}',panel((0,-.222,z),(.35,.012,.012),MAT['canvas'],.003))
for i,x in enumerate([-.145,-.073,0,.073,.145]):
    add(world,f'Front_Mag_Pouch_{i}',panel((x,-.235,1.335),(.064,.048,.105),MAT['canvas'],.012))
    add(world,f'Front_Pouch_Flap_{i}',panel((x,-.263,1.385),(.063,.012,.026),MAT['vest'],.006))
    add(world,f'Front_Pouch_Buckle_{i}',panel((x,-.272,1.366),(.016,.008,.012),MAT['metal'],.002))
# Radio, shoulder patch, tourniquet and side utility
add(world,'Radio_Housing',panel((-.235,-.08,1.48),(.07,.05,.14),MAT['polymer'],.012))
add(world,'Radio_Antenna',capsule((-.25,-.08,1.54),(-.27,-.08,1.68),.004,.002,MAT['rubber'],8,4))
add(world,'Shoulder_Unit_Patch',panel((.37,-.094,1.52),(.085,.012,.055),MAT['patch'],.012))
add(world,'Tourniquet_Pouch',panel((.22,-.12,1.25),(.075,.05,.09),MAT['canvas'],.01))
# Backpack with main compartment, lid, side pockets, compression straps, buckles
add(world,'Backpack_Main',panel((0,.19,1.39),(.34,.20,.39),MAT['canvas'],.045))
add(world,'Backpack_Front_Pocket',panel((0,.075,1.31),(.27,.075,.18),MAT['vest'],.025))
add(world,'Backpack_Lid',panel((0,.075,1.54),(.31,.08,.07),MAT['canvas'],.016))
for side,sgn in [('L',-1),('R',1)]:
    add(world,f'{side}_Backpack_Side_Pouch',panel((sgn*.19,.18,1.34),(.07,.16,.19),MAT['canvas'],.018))
    add(world,f'{side}_Backpack_Compression_Strap',capsule((sgn*.20,.07,1.24),(sgn*.20,.28,1.50),.012,.012,MAT['vest'],12,5))
    add(world,f'{side}_Backpack_Shoulder_Str ap'.replace(' ',''),capsule((sgn*.12,.11,1.58),(sgn*.21,-.12,1.10),.025,.025,MAT['canvas'],16,8))
# small zipper pulls and stitching lines
for i in range(6):
    x=-.12+i*.048
    add(world,f'Backpack_MOLLE_Loop_{i}',panel((x,.073,1.34),(.018,.012,.09),MAT['vest'],.003))

# Fine cloth folds, seams, glove reinforcements and boot outsole lugs.
for side,sgn in [('L',-1),('R',1)]:
    # Natural compression folds around elbows and knees; shallow raised seam geometry.
    for j in range(5):
        z=1.285+(j-2)*.014; x=sgn*(.385 + .064*math.sin(j*.55))
        add(world,f'{side}_Elbow_Fold_{j}',capsule((x-.018,-.083,z),(x+.018,-.083,z-.004),.0028,.0018,MAT['canvas'],10,4))
    for j in range(6):
        z=.535+(j-2.5)*.018; x=sgn*.135
        add(world,f'{side}_Knee_Cloth_Fold_{j}',capsule((x-.055,-.112,z),(x+.055,-.112,z+.003*math.sin(j)),.0025,.0015,MAT['canvas'],10,4))
    # Sleeve cuff and cargo pocket seam lines.
    for j in range(2):
        add(world,f'{side}_Sleeve_Cuff_Stitch_{j}',capsule((sgn*.35,-.058,1.12+j*.012),(sgn*.455,-.058,1.12+j*.012),.0016,.0016,MAT['canvas'],10,3))
    # Glove knuckle reinforcement bars.
    for fi in range(4):
        fx=sgn*.407+(fi-1.5)*.027; z=1.0-abs(fi-1.5)*.003
        add(world,f'{side}_Glove_Knuckle_Rib_{fi}',capsule((fx-.008,-.151,z-.014),(fx+.008,-.151,z-.014),.004,.003,MAT['polymer'],10,4))
    # Outsole tread lugs, separated into heel, midfoot and forefoot rows.
    for row,y in enumerate([-.205,-.165,-.125,-.085,-.045,.0,.035]):
        for col,xoff in enumerate([-.045,0,.045]):
            x=sgn*.14+xoff
            add(world,f'{side}_Boot_Tread_{row}_{col}',panel((x,y,.008),(.031,.026,.012),MAT['rubber'],.004))
    # Boot welt stitch marks on both sides.
    for j in range(9):
        y=-.20+j*.032
        add(world,f'{side}_Boot_Welt_Stitch_{j}',ellipsoid((sgn*.214,y,.083),(.0025,.004,.0025),MAT['canvas'],1))
# Additional layered chest strap buckles and zipper pulls.
for i,x in enumerate([-.145,-.073,0,.073,.145]):
    add(world,f'Front_Mag_Pouch_Seam_{i}',capsule((x-.023,-.268,1.352),(x+.023,-.268,1.352),.0018,.0018,MAT['canvas'],10,3))
    add(world,f'Front_Mag_Pouch_Pull_{i}',capsule((x,-.274,1.381),(x,-.278,1.366),.002,.0012,MAT['metal'],8,3))

# Export source scene
SRC=MODELS/'CHR_OperatorA_World_v042_Source.glb'
world.export(SRC,file_type='glb')

# ---------- Rig and animation GLB post-processing ----------
def read_glb(path):
    data=path.read_bytes(); off=12; doc=None; binary=None
    if data[:4]!=b'glTF': raise ValueError('GLB magic invalid')
    while off<len(data):
        n,t=struct.unpack_from('<II',data,off); off+=8; chunk=data[off:off+n]; off+=n
        if t==0x4e4f534a: doc=json.loads(chunk.decode('utf-8').rstrip('\x00 '))
        elif t==0x004e4942: binary=bytearray(chunk)
    return doc,binary

def add_bin(doc,buf,raw,target=None):
    while len(buf)%4: buf.append(0)
    off=len(buf); raw=bytes(raw); buf.extend(raw)
    bv={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
    if target is not None: bv['target']=target
    doc.setdefault('bufferViews',[]).append(bv); return len(doc['bufferViews'])-1

def accessor(doc,bv,ctype,typ,count,mn=None,mx=None):
    a={'bufferView':bv,'componentType':ctype,'type':typ,'count':count}
    if mn is not None:a['min']=mn
    if mx is not None:a['max']=mx
    doc.setdefault('accessors',[]).append(a); return len(doc['accessors'])-1

def mobile_compress_glb_textures(path):
    """Repack GLB bufferViews and JPEG-compress baseColor/normal images for phones."""
    doc,buf=read_glb(path)
    tex_sources={i:t.get('source') for i,t in enumerate(doc.get('textures',[]))}
    jpeg_sources=set()
    for mat in doc.get('materials',[]):
        pbr=mat.get('pbrMetallicRoughness',{})
        for key in ['baseColorTexture']:
            if key in pbr:
                src=tex_sources.get(pbr[key]['index'])
                if src is not None: jpeg_sources.add(src)
        if 'normalTexture' in mat:
            src=tex_sources.get(mat['normalTexture']['index'])
            if src is not None: jpeg_sources.add(src)
    replacements={}
    converted=[]
    for ii,img in enumerate(doc.get('images',[])):
        if ii not in jpeg_sources or 'bufferView' not in img: continue
        bi=img['bufferView']; bv=doc['bufferViews'][bi]
        off=bv.get('byteOffset',0); raw=bytes(buf[off:off+bv['byteLength']])
        from io import BytesIO
        im=Image.open(BytesIO(raw)).convert('RGB')
        out=BytesIO(); im.save(out,format='JPEG',quality=89 if img.get('mimeType')=='image/png' else 90,optimize=True,subsampling=0)
        replacements[bi]=out.getvalue(); img['mimeType']='image/jpeg'; converted.append({'image_index':ii,'old_bytes':len(raw),'new_bytes':len(out.getvalue())})
    if not replacements: return {'file':path.name,'converted':0,'bytes_before':len(path.read_bytes()),'bytes_after':len(path.read_bytes())}
    newbuf=bytearray()
    for bi,bv in enumerate(doc['bufferViews']):
        while len(newbuf)%4:newbuf.append(0)
        oldoff=bv.get('byteOffset',0); oldraw=bytes(buf[oldoff:oldoff+bv['byteLength']])
        raw=replacements.get(bi,oldraw)
        bv['byteOffset']=len(newbuf); bv['byteLength']=len(raw); newbuf.extend(raw)
    doc['buffers'][0]['byteLength']=len(newbuf)
    j=json.dumps(doc,separators=(',',':')).encode('utf-8')
    while len(j)%4:j+=b' '
    while len(newbuf)%4:newbuf.append(0)
    total=12+8+len(j)+8+len(newbuf)
    packed=bytearray(struct.pack('<4sII',b'glTF',2,total)); packed.extend(struct.pack('<II',len(j),0x4e4f534a)); packed.extend(j); packed.extend(struct.pack('<II',len(newbuf),0x004e4942)); packed.extend(newbuf)
    before=path.stat().st_size; path.write_bytes(packed)
    return {'file':path.name,'converted':len(converted),'bytes_before':before,'bytes_after':len(packed),'saved_bytes':before-len(packed),'image_details':converted}

def qxyz(e):
    x,y,z=e; cx,sx=np.cos(x/2),np.sin(x/2); cy,sy=np.cos(y/2),np.sin(y/2); cz,sz=np.cos(z/2),np.sin(z/2)
    return [sx*cy*cz-cx*sy*sz,cx*sy*cz+sx*cy*sz,cx*cy*sz-sx*sy*cz,cx*cy*cz+sx*sy*sz]

def invbind(head):
    x,y,z=head
    return [1,0,0,0, 0,1,0,0, 0,0,1,0, -x,-y,-z,1]

# Rig hierarchy with spine, clavicles, elbows, wrists and articulated digits.
BONES=[
 ('root',(0,0,.98),None),('pelvis',(0,0,.98),'root'),('spine_01',(0,0,1.14),'pelvis'),('spine_02',(0,0,1.32),'spine_01'),('chest',(0,0,1.49),'spine_02'),('neck',(0,0,1.68),'chest'),('head',(0,0,1.76),'neck'),
 ('clavicle.L',(-.02,0,1.54),'chest'),('upperarm.L',(-.285,0,1.535),'clavicle.L'),('forearm.L',(-.385,-.025,1.285),'upperarm.L'),('hand.L',(-.405,-.065,1.055),'forearm.L'),
 ('clavicle.R',(.02,0,1.54),'chest'),('upperarm.R',(.285,0,1.535),'clavicle.R'),('forearm.R',(.385,-.025,1.285),'upperarm.R'),('hand.R',(.405,-.065,1.055),'forearm.R'),
 ('thigh.L',(-.125,0,.99),'pelvis'),('calf.L',(-.135,-.006,.535),'thigh.L'),('foot.L',(-.14,-.015,.17),'calf.L'),
 ('thigh.R',(.125,0,.99),'pelvis'),('calf.R',(.135,-.006,.535),'thigh.R'),('foot.R',(.14,-.015,.17),'calf.R'),
 ('finger1.L',(-.445,-.12,.99),'hand.L'),('finger2.L',(-.418,-.12,.99),'hand.L'),('finger3.L',(-.391,-.12,.99),'hand.L'),('finger4.L',(-.364,-.12,.99),'hand.L'),('finger1_distal.L',(-.4475,-.127,.957),'finger1.L'),('finger2_distal.L',(-.4205,-.127,.96),'finger2.L'),('finger3_distal.L',(-.3935,-.127,.96),'finger3.L'),('finger4_distal.L',(-.3665,-.127,.957),'finger4.L'),('thumb.L',(-.48,-.13,.985),'hand.L'),('thumb_distal.L',(-.482,-.14,.978),'thumb.L'),
 ('finger1.R',(.364,-.12,.99),'hand.R'),('finger2.R',(.391,-.12,.99),'hand.R'),('finger3.R',(.418,-.12,.99),'hand.R'),('finger4.R',(.445,-.12,.99),'hand.R'),('finger1_distal.R',(.3665,-.127,.957),'finger1.R'),('finger2_distal.R',(.3935,-.127,.96),'finger2.R'),('finger3_distal.R',(.4205,-.127,.96),'finger3.R'),('finger4_distal.R',(.4475,-.127,.957),'finger4.R'),('thumb.R',(.48,-.13,.985),'hand.R'),('thumb_distal.R',(.482,-.14,.978),'thumb.R'),
 ('toe.L',(-.14,-.16,.10),'foot.L'),('toe.R',(.14,-.16,.10),'foot.R'),('backpack_socket',(0,.20,1.40),'chest'),('weapon_socket.R',(.405,-.22,1.02),'hand.R'),('support_socket.L',(-.405,-.22,1.02),'hand.L')]
BIDX={b[0]:i for i,b in enumerate(BONES)}; HEADS={b[0]:np.array(b[1],float) for b in BONES}

def nearest_bone_weights(v, mesh_name):
    n=mesh_name.lower()
    # Articulated digits use separate proximal/distal bones; soft sleeves/body blend.
    rigid=None
    import re
    if 'finger_' in n:
        m=re.search(r'finger_(\d+)',n); digit=(int(m.group(1))+1) if m else 1; side='L' if n.startswith('l_') else 'R'
        rigid=f'finger{digit}_distal.{side}' if 'distal' in n else f'finger{digit}.{side}'
    elif 'thumb' in n:
        side='L' if n.startswith('l_') else 'R'; rigid=f'thumb_distal.{side}' if 'tip' in n else f'thumb.{side}'
    if rigid is None and any(k in n for k in ['helmet','nvg','radio','pouch','molle','buckle','plate_carrier','front_mag','backpack','tourniquet','patch','boot_','knee_shell','knee_cap','elbow_pad','glove_backplate','belt_']):
        if 'backpack' in n: rigid='backpack_socket'
        elif 'helmet' in n or 'nvg' in n: rigid='head'
        elif 'radio' in n or 'patch' in n or 'tourniquet' in n or 'plate_carrier' in n or 'molle' in n or 'front_mag' in n or 'pouch' in n or 'buckle' in n: rigid='chest'
        elif 'boot' in n: rigid='foot.L' if n.startswith('l_') else 'foot.R'
        elif 'knee' in n: rigid='calf.L' if n.startswith('l_') else 'calf.R'
        elif 'elbow' in n: rigid='forearm.L' if n.startswith('l_') else 'forearm.R'
        elif 'glove' in n: rigid='hand.L' if n.startswith('l_') else 'hand.R'
    if rigid:
        j=BIDX[rigid]; out=np.zeros((len(v),4),dtype=np.uint16); out[:,0]=j
        w=np.zeros((len(v),4),dtype=np.float32); w[:,0]=1
        return out,w
    # Soft meshes: blend the nearest four bones by distance to joint head; adjacent influences dominate.
    candidates=[]
    for name,head,parent in BONES:
        if name in ['root','backpack_socket','weapon_socket.R','support_socket.L'] or any(k in name for k in ['finger','thumb','toe']): continue
        # Bone segment to its first child if any, otherwise point distance.
        children=[b for b in BONES if b[2]==name]
        if children:
            end=np.mean([HEADS[c[0]] for c in children],axis=0)
        else: end=head
        a=np.array(head,float); d=end-a; den=np.dot(d,d)
        t=np.clip(((v-a)@d)/(den if den>1e-8 else 1),0,1)
        closest=a+t[:,None]*d
        dist=np.linalg.norm(v-closest,axis=1)
        candidates.append((dist,BIDX[name]))
    D=np.stack([x[0] for x in candidates],axis=1); ids=np.array([x[1] for x in candidates],dtype=np.uint16)
    # Limit to top 4 per vertex; local distance kernel prevents distant bones affecting a part.
    ix=np.argpartition(D,4,axis=1)[:,:4]
    d4=np.take_along_axis(D,ix,axis=1); j4=ids[ix]
    scale=np.maximum(np.min(d4,axis=1,keepdims=True),.025)
    weights=np.exp(-np.square(d4/(scale*2.5)))
    weights/=np.maximum(weights.sum(axis=1,keepdims=True),1e-9)
    return j4.astype(np.uint16),weights.astype(np.float32)

def rig_and_animate(src,dst):
    doc,buf=read_glb(src); nodes=doc['nodes']; mesh_nodes=[(i,n) for i,n in enumerate(nodes) if 'mesh' in n]
    for ni,node in mesh_nodes:
        mesh=doc['meshes'][node['mesh']]
        # Use original geometry accessor POSITION; all nodes are authored in world coordinates.
        for prim in mesh['primitives']:
            pa=doc['accessors'][prim['attributes']['POSITION']]; bv=doc['bufferViews'][pa['bufferView']]
            start=bv.get('byteOffset',0)+pa.get('byteOffset',0); stride=bv.get('byteStride',12)
            count=pa['count']; arr=np.ndarray((count,3),dtype='<f4',buffer=buf,offset=start,strides=(stride,4))
            joints,weights=nearest_bone_weights(np.array(arr),node.get('name',''))
            jb=add_bin(doc,buf,joints.tobytes(),34962); ja=accessor(doc,jb,5123,'VEC4',count)
            wb=add_bin(doc,buf,weights.tobytes(),34962); wa=accessor(doc,wb,5126,'VEC4',count,[float(weights[:,i].min()) for i in range(4)],[float(weights[:,i].max()) for i in range(4)])
            prim['attributes']['JOINTS_0']=ja; prim['attributes']['WEIGHTS_0']=wa
        node['skin']=0
    bone_nodes=[]; childmap={b[0]:[] for b in BONES}
    for name,head,parent in BONES:
        idx=len(nodes); bone_nodes.append(idx)
        local=np.array(head) if parent is None else np.array(head)-HEADS[parent]
        nodes.append({'name':name,'translation':local.astype(float).tolist()})
        if parent: childmap[parent].append(idx)
    for i,(name,head,parent) in enumerate(BONES):
        if childmap[name]: nodes[bone_nodes[i]]['children']=childmap[name]
    root_idx=len(nodes); nodes.append({'name':'OperatorA_Skeleton_Root','children':[bone_nodes[i] for i,b in enumerate(BONES) if b[2] is None]})
    ib=np.array([invbind(head) for name,head,parent in BONES],dtype='<f4').reshape(-1)
    ibv=add_bin(doc,buf,ib.tobytes()); iba=accessor(doc,ibv,5126,'MAT4',len(BONES))
    doc.setdefault('skins',[]).append({'name':'OperatorA_WeightedSkin_v04','joints':bone_nodes,'skeleton':root_idx,'inverseBindMatrices':iba})
    doc['scenes'][doc.get('scene',0)].setdefault('nodes',[]).append(root_idx)
    # Keyed animation builder: each clip is looped by runtime when appropriate.
    clips=[]
    def pose_clip(name,duration,poses,loop=False):
        # poses: normalized time -> bone Euler map, optional root translation map
        clips.append((name,duration,poses,loop))
    def P(t, **kw): return (t,kw)
    # movement cycles with counter-rotation and natural shoulder/head stabilization
    pose_clip('A_Idle_Combat_v04',2.0,[P(0,**{'spine_02':(0,0,0),'head':(0,0,0)}),P(.5,**{'spine_02':(.008,0,.004),'head':(-.006,0,-.003)}),P(1,**{'spine_02':(0,0,0),'head':(0,0,0)})],True)
    pose_clip('A_Walk_RifleReady_v04',1.05,[P(0,**{'upperarm.L':(.20,0,-.12),'upperarm.R':(.25,0,.12),'thigh.L':(-.30,0,0),'thigh.R':(.30,0,0),'calf.L':(.12,0,0),'calf.R':(-.12,0,0),'foot.L':(.18,0,0),'foot.R':(-.18,0,0),'spine_02':(.025,0,0)}),P(.5,**{'upperarm.L':(.25,0,-.12),'upperarm.R':(.20,0,.12),'thigh.L':(.30,0,0),'thigh.R':(-.30,0,0),'calf.L':(-.12,0,0),'calf.R':(.12,0,0),'foot.L':(-.18,0,0),'foot.R':(.18,0,0),'spine_02':(-.025,0,0)}),P(1,**{'upperarm.L':(.20,0,-.12),'upperarm.R':(.25,0,.12),'thigh.L':(-.30,0,0),'thigh.R':(.30,0,0),'calf.L':(.12,0,0),'calf.R':(-.12,0,0),'foot.L':(.18,0,0),'foot.R':(-.18,0,0),'spine_02':(.025,0,0)})],True)
    pose_clip('A_Jog_RifleReady_v04',.82,[P(0,**{'upperarm.L':(.32,0,-.15),'upperarm.R':(.32,0,.15),'thigh.L':(-.48,0,0),'thigh.R':(.48,0,0),'calf.L':(.18,0,0),'calf.R':(-.18,0,0),'foot.L':(.30,0,0),'foot.R':(-.30,0,0),'spine_02':(-.05,0,0)}),P(.5,**{'upperarm.L':(.32,0,-.15),'upperarm.R':(.32,0,.15),'thigh.L':(.48,0,0),'thigh.R':(-.48,0,0),'calf.L':(-.18,0,0),'calf.R':(.18,0,0),'foot.L':(-.30,0,0),'foot.R':(.30,0,0),'spine_02':(-.05,0,0)}),P(1,**{'upperarm.L':(.32,0,-.15),'upperarm.R':(.32,0,.15),'thigh.L':(-.48,0,0),'thigh.R':(.48,0,0),'calf.L':(.18,0,0),'calf.R':(-.18,0,0),'foot.L':(.30,0,0),'foot.R':(-.30,0,0),'spine_02':(-.05,0,0)})],True)
    pose_clip('A_Sprint_RifleReady_v04',.68,[P(0,**{'upperarm.L':(.52,0,-.2),'upperarm.R':(.52,0,.2),'thigh.L':(-.68,0,0),'thigh.R':(.68,0,0),'calf.L':(.35,0,0),'calf.R':(-.35,0,0),'foot.L':(.33,0,0),'foot.R':(-.33,0,0),'spine_02':(-.16,0,0)}),P(.5,**{'upperarm.L':(.52,0,-.2),'upperarm.R':(.52,0,.2),'thigh.L':(.68,0,0),'thigh.R':(-.68,0,0),'calf.L':(-.35,0,0),'calf.R':(.35,0,0),'foot.L':(-.33,0,0),'foot.R':(.33,0,0),'spine_02':(-.16,0,0)}),P(1,**{'upperarm.L':(.52,0,-.2),'upperarm.R':(.52,0,.2),'thigh.L':(-.68,0,0),'thigh.R':(.68,0,0),'calf.L':(.35,0,0),'calf.R':(-.35,0,0),'foot.L':(.33,0,0),'foot.R':(-.33,0,0),'spine_02':(-.16,0,0)})],True)
    pose_clip('A_Walk_Backpedal_v04',1.05,[P(0,**{'thigh.L':(.24,0,0),'thigh.R':(-.24,0,0),'foot.L':(-.24,0,0),'foot.R':(.24,0,0),'upperarm.L':(-.15,0,-.1),'upperarm.R':(-.15,0,.1),'spine_02':(.05,0,0)}),P(.5,**{'thigh.L':(-.24,0,0),'thigh.R':(.24,0,0),'foot.L':(.24,0,0),'foot.R':(-.24,0,0),'upperarm.L':(.15,0,-.1),'upperarm.R':(.15,0,.1),'spine_02':(.05,0,0)}),P(1,**{'thigh.L':(.24,0,0),'thigh.R':(-.24,0,0),'foot.L':(-.24,0,0),'foot.R':(.24,0,0),'upperarm.L':(-.15,0,-.1),'upperarm.R':(-.15,0,.1),'spine_02':(.05,0,0)})],True)
    pose_clip('A_Walk_StrafeLeft_v04',1.0,[P(0,**{'__root_translation__':(0,0,.02),'pelvis':(0,0,-.12),'thigh.L':(-.10,0,-.20),'thigh.R':(.10,0,-.20),'foot.L':(0,0,.20),'foot.R':(0,0,-.20),'upperarm.L':(.12,0,-.1),'upperarm.R':(.12,0,.1)}),P(.5,**{'__root_translation__':(0,0,.02),'pelvis':(0,0,.12),'thigh.L':(.10,0,.20),'thigh.R':(-.10,0,.20),'foot.L':(0,0,-.20),'foot.R':(0,0,.20),'upperarm.L':(-.12,0,-.1),'upperarm.R':(-.12,0,.1)}),P(1,**{'__root_translation__':(0,0,.02),'pelvis':(0,0,-.12),'thigh.L':(-.10,0,-.20),'thigh.R':(.10,0,-.20),'foot.L':(0,0,.20),'foot.R':(0,0,-.20),'upperarm.L':(.12,0,-.1),'upperarm.R':(.12,0,.1)})],True)
    pose_clip('A_Walk_StrafeRight_v04',1.0,[P(0,**{'__root_translation__':(0,0,.02),'pelvis':(0,0,.12),'thigh.L':(.10,0,.20),'thigh.R':(-.10,0,.20),'foot.L':(0,0,-.20),'foot.R':(0,0,.20),'upperarm.L':(.12,0,-.1),'upperarm.R':(.12,0,.1)}),P(.5,**{'__root_translation__':(0,0,.02),'pelvis':(0,0,-.12),'thigh.L':(-.10,0,-.20),'thigh.R':(.10,0,-.20),'foot.L':(0,0,.20),'foot.R':(0,0,-.20),'upperarm.L':(-.12,0,-.1),'upperarm.R':(-.12,0,.1)}),P(1,**{'__root_translation__':(0,0,.02),'pelvis':(0,0,.12),'thigh.L':(.10,0,.20),'thigh.R':(-.10,0,.20),'foot.L':(0,0,-.20),'foot.R':(0,0,.20),'upperarm.L':(.12,0,-.1),'upperarm.R':(.12,0,.1)})],True)
    pose_clip('A_Crouch_Walk_v04',1.0,[P(0,**{'pelvis':(.16,0,0),'spine_02':(-.18,0,0),'thigh.L':(-.62,0,0),'thigh.R':(-.62,0,0),'calf.L':(.92,0,0),'calf.R':(.92,0,0),'foot.L':(-.30,0,0),'foot.R':(-.30,0,0)}),P(.5,**{'pelvis':(.16,0,0),'spine_02':(-.18,0,0),'thigh.L':(-.48,0,0),'thigh.R':(-.72,0,0),'calf.L':(.78,0,0),'calf.R':(1.0,0,0),'foot.L':(-.30,0,0),'foot.R':(-.28,0,0)}),P(1,**{'pelvis':(.16,0,0),'spine_02':(-.18,0,0),'thigh.L':(-.62,0,0),'thigh.R':(-.62,0,0),'calf.L':(.92,0,0),'calf.R':(.92,0,0),'foot.L':(-.30,0,0),'foot.R':(-.30,0,0)})],True)
    pose_clip('A_Prone_Crawl_v04',1.2,[P(0,**{'root':(1.50,0,0),'__root_translation__':(0,0,-.50),'upperarm.L':(-.55,0,-.12),'upperarm.R':(-.55,0,.12)}),P(.5,**{'root':(1.50,0,0),'__root_translation__':(0,0,-.50),'upperarm.L':(-.30,0,-.25),'upperarm.R':(-.70,0,.10),'forearm.L':(-.20,0,0),'forearm.R':(.12,0,0),'thigh.L':(.15,0,0),'thigh.R':(-.15,0,0)}),P(1,**{'root':(1.50,0,0),'__root_translation__':(0,0,-.50),'upperarm.L':(-.55,0,-.12),'upperarm.R':(-.55,0,.12)})],True)
    pose_clip('A_Jump_Air_v04',.55,[P(0,**{'thigh.L':(-.20,0,0),'thigh.R':(-.20,0,0),'upperarm.L':(.25,0,-.15),'upperarm.R':(.25,0,.15)}),P(.5,**{'thigh.L':(-.58,0,0),'thigh.R':(-.58,0,0),'calf.L':(.35,0,0),'calf.R':(.35,0,0),'upperarm.L':(.38,0,-.18),'upperarm.R':(.38,0,.18),'spine_02':(-.05,0,0)}),P(1,**{'thigh.L':(-.30,0,0),'thigh.R':(-.30,0,0),'upperarm.L':(.18,0,-.1),'upperarm.R':(.18,0,.1)})])
    pose_clip('A_Land_v04',.42,[P(0,**{'thigh.L':(-.18,0,0),'thigh.R':(-.18,0,0)}),P(.35,**{'thigh.L':(-.72,0,0),'thigh.R':(-.72,0,0),'calf.L':(1.12,0,0),'calf.R':(1.12,0,0),'foot.L':(-.40,0,0),'foot.R':(-.40,0,0),'spine_02':(.12,0,0)}),P(1,**{})])
    pose_clip('A_Crouch_Exit_v04',.55,[P(0,**{'pelvis':(.18,0,0),'spine_02':(-.20,0,0),'thigh.L':(-.65,0,0),'thigh.R':(-.65,0,0),'calf.L':(.95,0,0),'calf.R':(.95,0,0)}),P(1,**{})])
    pose_clip('A_Prone_Exit_v04',.95,[P(0,**{'root':(1.50,0,0),'__root_translation__':(0,0,-.50)}),P(.5,**{'root':(.72,0,0),'pelvis':(.2,0,0),'upperarm.L':(-.35,0,-.2),'upperarm.R':(-.35,0,.2),'__root_translation__':(0,0,-.15)}),P(1,**{'root':(0,0,0),'__root_translation__':(0,0,0)})])
    pose_clip('A_Sit_Exit_v04',.8,[P(0,**{'pelvis':(.52,0,0),'thigh.L':(-1.35,0,0),'thigh.R':(-1.35,0,0),'calf.L':(1.42,0,0),'calf.R':(1.42,0,0),'foot.L':(-.07,0,0),'foot.R':(-.07,0,0),'__root_translation__':(0,0,-.118)}),P(1,**{'__root_translation__':(0,0,0)})])
    pose_clip('A_Weapon_Switch_v04',.72,[P(0,**{}),P(.35,**{'upperarm.L':(-.45,0,-.25),'forearm.L':(.3,0,-.15),'upperarm.R':(.15,0,.1)}),P(1,**{})])
    pose_clip('A_Hit_Back_v04',.45,[P(0,**{}),P(.25,**{'spine_02':(-.28,0,0),'head':(.12,0,0),'upperarm.L':(-.25,0,-.2),'upperarm.R':(-.25,0,.2)}),P(1,**{})])
    pose_clip('A_Crouch_Enter_v04',.55,[P(0,**{'pelvis':(0,0,0),'__root_translation__':(0,0,0)}),P(1,**{'pelvis':(.18,0,0),'spine_02':(-.20,0,0),'thigh.L':(-.65,0,0),'thigh.R':(-.65,0,0),'calf.L':(.95,0,0),'calf.R':(.95,0,0),'__root_translation__':(0,0,0)})])
    pose_clip('A_Crouch_Idle_v04',1.5,[P(0,**{'pelvis':(.18,0,0),'spine_02':(-.20,0,0),'thigh.L':(-.62,0,0),'thigh.R':(-.62,0,0),'calf.L':(.92,0,0),'calf.R':(.92,0,0),'foot.L':(-.30,0,0),'foot.R':(-.30,0,0),'__root_translation__':(0,0,.01)}),P(.5,**{'pelvis':(.19,0,0),'spine_02':(-.21,0,0),'thigh.L':(-.62,0,0),'thigh.R':(-.62,0,0),'calf.L':(.92,0,0),'calf.R':(.92,0,0),'foot.L':(-.30,0,0),'foot.R':(-.30,0,0),'__root_translation__':(0,0,.01)}),P(1,**{'pelvis':(.18,0,0),'spine_02':(-.20,0,0),'thigh.L':(-.62,0,0),'thigh.R':(-.62,0,0),'calf.L':(.92,0,0),'calf.R':(.92,0,0),'foot.L':(-.30,0,0),'foot.R':(-.30,0,0),'__root_translation__':(0,0,.01)})],True)
    pose_clip('A_Prone_Enter_v04',.9,[P(0,**{'__root_translation__':(0,0,0)}),P(.5,**{'root':(.65,0,0),'pelvis':(.15,0,0),'upperarm.L':(-.35,0,-.15),'upperarm.R':(-.35,0,.15),'__root_translation__':(0,0,-.12)}),P(1,**{'root':(1.50,0,0),'upperarm.L':(-.55,0,-.12),'upperarm.R':(-.55,0,.12),'forearm.L':(-.15,0,0),'forearm.R':(-.15,0,0),'__root_translation__':(0,0,-.50)})])
    pose_clip('A_Prone_Idle_v04',1.4,[P(0,**{'root':(1.50,0,0),'upperarm.L':(-.55,0,-.12),'upperarm.R':(-.55,0,.12),'__root_translation__':(0,0,-.57)}),P(.5,**{'root':(1.50,0,0),'upperarm.L':(-.56,0,-.12),'upperarm.R':(-.56,0,.12),'head':(.012,0,0),'__root_translation__':(0,0,-.57)}),P(1,**{'root':(1.50,0,0),'upperarm.L':(-.55,0,-.12),'upperarm.R':(-.55,0,.12),'__root_translation__':(0,0,-.57)})],True)
    pose_clip('A_Sit_Enter_v04',.8,[P(0,**{'__root_translation__':(0,0,0)}),P(1,**{'pelvis':(.52,0,0),'thigh.L':(-1.35,0,0),'thigh.R':(-1.35,0,0),'calf.L':(1.42,0,0),'calf.R':(1.42,0,0),'spine_02':(-.10,0,0),'__root_translation__':(0,0,-.118)})])
    pose_clip('A_Sit_Idle_v04',1.5,[P(0,**{'pelvis':(.52,0,0),'thigh.L':(-1.35,0,0),'thigh.R':(-1.35,0,0),'calf.L':(1.42,0,0),'calf.R':(1.42,0,0),'foot.L':(-.07,0,0),'foot.R':(-.07,0,0),'__root_translation__':(0,0,-.12)}),P(1,**{'pelvis':(.52,0,0),'thigh.L':(-1.35,0,0),'thigh.R':(-1.35,0,0),'calf.L':(1.42,0,0),'calf.R':(1.42,0,0),'foot.L':(-.07,0,0),'foot.R':(-.07,0,0),'__root_translation__':(0,0,-.12)})],True)
    pose_clip('A_Fall_Forward_v04',.85,[P(0,**{}),P(.35,**{'root':(.65,0,0),'head':(.2,0,0),'upperarm.L':(-.5,0,-.3),'upperarm.R':(-.5,0,.3)}),P(1,**{'root':(1.48,0,0),'head':(.25,0,0),'upperarm.L':(-.9,0,-.5),'upperarm.R':(-.9,0,.5),'thigh.L':(.35,0,0),'thigh.R':(.25,0,0),'__root_translation__':(0,0,-.50)})])
    pose_clip('A_Fall_Backward_v04',.9,[P(0,**{}),P(.35,**{'root':(-.55,0,0),'head':(-.2,0,0),'upperarm.L':(.8,0,-.3),'upperarm.R':(.8,0,.3)}),P(1,**{'root':(-1.42,0,0),'head':(-.25,0,0),'upperarm.L':(1.0,0,-.6),'upperarm.R':(1.0,0,.6),'thigh.L':(-.25,0,0),'thigh.R':(-.35,0,0),'__root_translation__':(0,0,-.50)})])
    pose_clip('A_Fall_Left_v04',.85,[P(0,**{}),P(.5,**{'root':(0,-.65,0),'upperarm.L':(.45,0,-.5),'upperarm.R':(-.3,0,.3)}),P(1,**{'root':(0,-1.40,0),'upperarm.L':(.7,0,-.7),'upperarm.R':(-.4,0,.4),'__root_translation__':(0,0,-.50)})])
    pose_clip('A_Fall_Right_v04',.85,[P(0,**{}),P(.5,**{'root':(0,.65,0),'upperarm.R':(.45,0,.5),'upperarm.L':(-.3,0,-.3)}),P(1,**{'root':(0,1.40,0),'upperarm.R':(.7,0,.7),'upperarm.L':(-.4,0,-.4),'__root_translation__':(0,0,-.50)})])
    pose_clip('A_GetUp_Front_v04',1.25,[P(0,**{'root':(1.48,0,0),'__root_translation__':(0,0,-.50)}),P(.35,**{'root':(.75,0,0),'pelvis':(.25,0,0),'upperarm.L':(-.8,0,-.3),'upperarm.R':(-.8,0,.3),'__root_translation__':(0,0,-.12)}),P(.7,**{'root':(.18,0,0),'pelvis':(.1,0,0),'thigh.L':(-.8,0,0),'thigh.R':(-.8,0,0),'__root_translation__':(0,0,-.05)}),P(1,**{'root':(0,0,0),'__root_translation__':(0,0,0)})])
    pose_clip('A_GetUp_Back_v04',1.3,[P(0,**{'root':(-1.42,0,0),'__root_translation__':(0,0,-.49)}),P(.4,**{'root':(-.72,0,0),'pelvis':(.15,0,0),'upperarm.L':(.9,0,-.4),'upperarm.R':(.9,0,.4),'__root_translation__':(0,0,-.11)}),P(.75,**{'root':(-.16,0,0),'thigh.L':(-.8,0,0),'thigh.R':(-.8,0,0),'__root_translation__':(0,0,.03)}),P(1,**{'root':(0,0,0),'__root_translation__':(0,0,0)})])
    pose_clip('A_Aim_Rifle_v04',.35,[P(0,**{}),P(1,**{'upperarm.L':(-.52,0,-.25),'forearm.L':(-.2,0,-.1),'upperarm.R':(-.52,0,.25),'forearm.R':(-.2,0,.1),'spine_02':(-.06,0,0)})])
    pose_clip('A_Fire_Recoil_v04',.22,[P(0,**{}),P(.35,**{'spine_02':(.06,0,0),'upperarm.L':(-.08,0,0),'upperarm.R':(-.08,0,0)}),P(1,**{})])
    pose_clip('A_Reload_Tactical_v04',1.8,[P(0,**{}),P(.25,**{'upperarm.L':(-.4,0,-.35),'forearm.L':(.6,0,-.2),'hand.L':(.1,0,-.1)}),P(.58,**{'upperarm.L':(-.55,0,-.25),'forearm.L':(.3,0,-.15),'hand.L':(.05,0,-.1)}),P(.82,**{'upperarm.L':(-.25,0,-.1),'forearm.L':(.1,0,0)}),P(1,**{})])
    pose_clip('A_Reload_Empty_v04',2.15,[P(0,**{}),P(.2,**{'upperarm.L':(-.45,0,-.3),'forearm.L':(.55,0,-.2)}),P(.48,**{'upperarm.L':(-.6,0,-.2),'forearm.L':(.35,0,-.1)}),P(.78,**{'upperarm.L':(-.3,0,-.1),'forearm.L':(.2,0,0),'upperarm.R':(-.15,0,.1)}),P(1,**{})])
    pose_clip('A_Grenade_Throw_v04',1.15,[P(0,**{}),P(.28,**{'upperarm.R':(-1.05,0,.5),'forearm.R':(-.75,0,.3),'spine_02':(.12,0,.1)}),P(.58,**{'upperarm.R':(.45,0,.45),'forearm.R':(-.35,0,.2),'spine_02':(-.16,0,-.08)}),P(1,**{})])
    pose_clip('A_Jump_Land_v04',.65,[P(0,**{'thigh.L':(-.25,0,0),'thigh.R':(-.25,0,0),'foot.L':(.25,0,0),'foot.R':(.25,0,0)}),P(.45,**{'thigh.L':(-.5,0,0),'thigh.R':(-.5,0,0),'foot.L':(.5,0,0),'foot.R':(.5,0,0),'upperarm.L':(.2,0,-.1),'upperarm.R':(.2,0,.1)}),P(1,**{'calf.L':(.35,0,0),'calf.R':(.35,0,0),'foot.L':(-.35,0,0),'foot.R':(-.35,0,0)})])
    pose_clip('A_Hit_Front_v04',.45,[P(0,**{}),P(.25,**{'spine_02':(.28,0,0),'head':(-.12,0,0),'upperarm.L':(.25,0,-.2),'upperarm.R':(.25,0,.2)}),P(1,**{})])
    pose_clip('A_Hit_Left_v04',.45,[P(0,**{}),P(.25,**{'spine_02':(0,0,.3),'head':(0,0,-.12),'upperarm.R':(.25,0,.2)}),P(1,**{})])
    pose_clip('A_Heal_v04',1.5,[P(0,**{}),P(.35,**{'upperarm.L':(-.4,0,-.3),'forearm.L':(.45,0,-.1),'head':(.15,0,0)}),P(.75,**{'upperarm.L':(-.35,0,-.2),'forearm.L':(.25,0,-.1)}),P(1,**{})])
    pose_clip('A_Interact_v04',.9,[P(0,**{}),P(.4,**{'upperarm.R':(-.25,0,.2),'forearm.R':(-.45,0,.1)}),P(1,**{})])
    # Export animation channels with per-clip input accessors.
    animations=[]
    for name,dur,poses,loop in clips:
        times=np.array([p[0]*dur for p in poses],dtype='<f4'); tv=add_bin(doc,buf,times.tobytes()); ta=accessor(doc,tv,5126,'SCALAR',len(times),[0],[float(dur)])
        samplers=[]; channels=[]
        bone_tracks={}; root_trans=[]
        for t,pose in poses:
            for b,e in pose.items():
                if b=='__root_translation__': root_trans.append((t,e))
                else: bone_tracks.setdefault(b,[]).append((t,e))
        for b,keys in bone_tracks.items():
            if b not in BIDX: continue
            # Missing keys intentionally return to neutral, so transitions do not stick.
            vals=[]
            for t,_ in poses:
                e=next((e for tt,e in keys if abs(tt-t)<1e-6),(0,0,0))
                vals.append(qxyz(e))
            ov=add_bin(doc,buf,np.array(vals,dtype='<f4').tobytes()); oa=accessor(doc,ov,5126,'VEC4',len(vals))
            si=len(samplers); samplers.append({'input':ta,'output':oa,'interpolation':'LINEAR'})
            channels.append({'sampler':si,'target':{'node':bone_nodes[BIDX[b]],'path':'rotation'}})
        if root_trans:
            vals=[]
            for t,_ in poses:
                off=next((e for tt,e in root_trans if abs(tt-t)<1e-6),(0,0,0)); tr=(np.array(HEADS['root'])+np.array(off)).tolist(); vals.append(tr)
            ov=add_bin(doc,buf,np.array(vals,dtype='<f4').tobytes()); oa=accessor(doc,ov,5126,'VEC3',len(vals))
            si=len(samplers); samplers.append({'input':ta,'output':oa,'interpolation':'LINEAR'})
            channels.append({'sampler':si,'target':{'node':bone_nodes[BIDX['root']],'path':'translation'}})
        if channels:
            event_map={'A_Reload_Tactical_v04':[(.22,'mag_release'),(.56,'mag_insert'),(.82,'bolt_release')], 'A_Reload_Empty_v04':[(.20,'mag_release'),(.52,'mag_insert'),(.78,'charging_handle')], 'A_Grenade_Throw_v04':[(.28,'pin_pull'),(.58,'projectile_release')], 'A_Fire_Recoil_v04':[(.35,'muzzle_flash')], 'A_Weapon_Switch_v04':[(.35,'weapon_holster'),(.72,'weapon_equip')], 'A_Interact_v04':[(.42,'interaction_contact')], 'A_Heal_v04':[(.42,'medical_apply')]}
            animations.append({'name':name,'samplers':samplers,'channels':channels,'extras':{'duration':dur,'loop':loop,'events':[{'time':t*dur,'name':ev} for t,ev in event_map.get(name,[])],'quality':'CANDIDATE_FOR_REVIEW'}})
    doc['animations']=animations
    doc['buffers'][0]['byteLength']=len(buf)
    doc['asset']['generator']='GREYWATER OUTPOST v0.4 weighted character rig builder (Python/trimesh)'
    doc['asset'].setdefault('extras',{})['quality']='HIGH_DETAIL_PROCEDURAL_CANDIDATE — weighted glTF skin; not photoreal final art; requires Blender/Three.js validation'
    j=json.dumps(doc,separators=(',',':')).encode('utf-8')
    while len(j)%4:j+=b' '
    while len(buf)%4:buf.append(0)
    total=12+8+len(j)+8+len(buf)
    out=bytearray(struct.pack('<4sII',b'glTF',2,total)); out.extend(struct.pack('<II',len(j),0x4e4f534a)); out.extend(j); out.extend(struct.pack('<II',len(buf),0x004e4942)); out.extend(buf)
    dst.write_bytes(out)
    return {'file':dst.name,'mesh_nodes':len(mesh_nodes),'bones':len(BONES),'clips':len(animations),'bytes':dst.stat().st_size}

world_mobile_compression=mobile_compress_glb_textures(SRC)
rig_report=rig_and_animate(SRC,MODELS/'CHR_OperatorA_World_v042_Rigged_Candidate.glb')
world_rig_mobile_compression=mobile_compress_glb_textures(MODELS/'CHR_OperatorA_World_v042_Rigged_Candidate.glb')

# ---------- First-person arms with finger bones ----------
fp=trimesh.Scene()
for side,sgn in [('L',-1),('R',1)]:
    if side=='L':
        shoulder=(-.18,-.28,-.28); elbow=(-.05,-.58,-.15); wrist=(.074,-.97,-.033)
        palm=(.074,-.97,-.033); cuff=(.074,-.94,-.03); finger_y=(-.995,-1.04,-1.075); finger_z=(-.035,-.06,-.08)
        thumb_a=(.12,-.985,-.03); thumb_b=(.145,-1.025,-.065)
    else:
        shoulder=(.45,.05,-.40); elbow=(.30,-.35,-.20); wrist=(.17,-.66,-.06)
        palm=(.17,-.72,-.07); cuff=(.17,-.67,-.06); finger_y=(-.75,-.80,-.83); finger_z=(-.075,-.10,-.12)
        thumb_a=(.22,-.73,-.06); thumb_b=(.25,-.79,-.10)
    add(fp,f'{side}_FP_UpperArm_Sleeve',capsule(shoulder,elbow,.102,.078,MAT['uniform'],32,14))
    add(fp,f'{side}_FP_Forearm_Sleeve',capsule(elbow,wrist,.079,.055,MAT['uniform'],32,14))
    add(fp,f'{side}_FP_Wrist_Cuff',panel(cuff,(.13,.045,.05),MAT['vest'],.012))
    add(fp,f'{side}_FP_Glove_Palm',ellipsoid(palm,(.07,.055,.065),MAT['rubber'],3))
    for fi in range(4):
        center_x=(.074 if side=='L' else .17)+(fi-1.5)*.028
        add(fp,f'{side}_FP_Finger_{fi}_Proximal',capsule((center_x,finger_y[0],finger_z[0]),(center_x,finger_y[1],finger_z[1]),.012,.010,MAT['rubber'],12,5))
        add(fp,f'{side}_FP_Finger_{fi}_Distal',capsule((center_x,finger_y[1],finger_z[1]),(center_x,finger_y[2],finger_z[2]),.010,.007,MAT['rubber'],12,5))
    add(fp,f'{side}_FP_Thumb',capsule(thumb_a,thumb_b,.016,.010,MAT['rubber'],12,6))
fp_src=MODELS/'CHR_OperatorA_FP_Arms_v042_Source.glb'; fp.export(fp_src,file_type='glb')
# FP arm rig uses same glTF writer with separate coordinate skeleton and 12 bones.
def rig_fp(src,dst):
    doc,buf=read_glb(src); nodes=doc['nodes']; mesh_nodes=[(i,n) for i,n in enumerate(nodes) if 'mesh' in n]
    bones=[('root',(0,0,0),None),('upperarm.L',(-.18,-.28,-.28),'root'),('forearm.L',(-.05,-.58,-.15),'upperarm.L'),('hand.L',(.074,-.97,-.033),'forearm.L'),('upperarm.R',(.45,.05,-.40),'root'),('forearm.R',(.30,-.35,-.20),'upperarm.R'),('hand.R',(.17,-.66,-.06),'forearm.R')]
    for side in ['L','R']:
        parent='hand.'+side; cx=.074 if side=='L' else .17; cy=-.995 if side=='L' else -.75; cz=-.035 if side=='L' else -.075
        for i in range(4):
            fx=cx+(i-1.5)*.028; bones.append((f'finger{i+1}.{side}',(fx,cy,cz),parent))
            distal=(fx,cy-.045,cz-.025); bones.append((f'finger{i+1}_distal.{side}',distal,f'finger{i+1}.{side}'))
        thumb=(.12,-.985,-.03) if side=='L' else (.22,-.73,-.06)
        bones.append((f'thumb.{side}',thumb,parent)); bones.append((f'thumb_distal.{side}',(thumb[0]+(.025 if side=='L' else .03),thumb[1]-.04,thumb[2]-.035),f'thumb.{side}'))
    bones.extend([('weapon_socket.R',(.17,-.72,-.07),'hand.R'),('support_socket.L',(.074,-.97,-.033),'hand.L')])
    bi={b[0]:i for i,b in enumerate(bones)}; heads={b[0]:np.array(b[1]) for b in bones}; bone_nodes=[]; childmap={b[0]:[] for b in bones}
    for ni,node in mesh_nodes:
        n=node.get('name','').lower(); side='L' if n.startswith('l_') else 'R'
        if 'upperarm' in n: target='upperarm.'+side
        elif 'forearm' in n or 'wrist' in n: target='forearm.'+side
        elif 'finger' in n:
            import re
            m=re.search(r'finger_(\d+)',n); digit=(int(m.group(1))+1) if m else 1; target=f'finger{digit}_distal.{side}' if 'distal' in n else f'finger{digit}.{side}'
        elif 'thumb' in n: target='thumb.'+side
        else: target='hand.'+side
        for prim in doc['meshes'][node['mesh']]['primitives']:
            pa=doc['accessors'][prim['attributes']['POSITION']]; bv=doc['bufferViews'][pa['bufferView']]; start=bv.get('byteOffset',0)+pa.get('byteOffset',0); stride=bv.get('byteStride',12); count=pa['count']
            v=np.ndarray((count,3),dtype='<f4',buffer=buf,offset=start,strides=(stride,4))
            j=np.zeros((count,4),dtype='<u2'); w=np.zeros((count,4),dtype='<f4')
            if 'upperarm' in n:
                main=target; adjacent='forearm.'+side; start=heads[main]; end=heads[adjacent]; axis=end-start; den=max(float(np.dot(axis,axis)),1e-9)
                t=np.clip(((np.asarray(v)-start)@axis)/den,0,1); blend=np.clip((t-.68)/.30,0,1); blend=blend*blend*(3-2*blend)
                j[:,0]=bi[main]; j[:,1]=bi[adjacent]; w[:,0]=1-blend; w[:,1]=blend
            elif ('forearm' in n and 'wrist' not in n):
                main=target; adjacent='hand.'+side; start=heads[main]; end=heads[adjacent]; axis=end-start; den=max(float(np.dot(axis,axis)),1e-9)
                t=np.clip(((np.asarray(v)-start)@axis)/den,0,1); blend=np.clip((t-.68)/.30,0,1); blend=blend*blend*(3-2*blend)
                j[:,0]=bi[main]; j[:,1]=bi[adjacent]; w[:,0]=1-blend; w[:,1]=blend
            else:
                j[:,0]=bi[target]; w[:,0]=1
            jb=add_bin(doc,buf,j.tobytes(),34962); ja=accessor(doc,jb,5123,'VEC4',count)
            wb=add_bin(doc,buf,w.tobytes(),34962); wa=accessor(doc,wb,5126,'VEC4',count,[0,0,0,0],[1,0,0,0])
            prim['attributes']['JOINTS_0']=ja; prim['attributes']['WEIGHTS_0']=wa
        node['skin']=0
    for name,head,parent in bones:
        idx=len(nodes); bone_nodes.append(idx); local=np.array(head) if parent is None else np.array(head)-heads[parent]
        nodes.append({'name':name,'translation':local.tolist()})
        if parent: childmap[parent].append(idx)
    for i,(name,head,parent) in enumerate(bones):
        if childmap[name]: nodes[bone_nodes[i]]['children']=childmap[name]
    root_idx=len(nodes); nodes.append({'name':'FP_Arms_Skeleton_Root','children':[bone_nodes[i] for i,b in enumerate(bones) if b[2] is None]})
    ib=np.array([invbind(h) for n,h,p in bones],dtype='<f4').reshape(-1); ibv=add_bin(doc,buf,ib.tobytes()); iba=accessor(doc,ibv,5126,'MAT4',len(bones))
    doc.setdefault('skins',[]).append({'name':'FP_Arms_Skin_v04','joints':bone_nodes,'skeleton':root_idx,'inverseBindMatrices':iba})
    doc['scenes'][doc.get('scene',0)].setdefault('nodes',[]).append(root_idx)
    # FP animation clips, synchronized left/right arms and fingers
    anims=[]
    fpclips={
      'FP_Idle_WeaponReady_v04':(1.2,{'upperarm.L':[(0,0,0),(.015,0,0),(0,0,0)],'upperarm.R':[(0,0,0),(-.015,0,0),(0,0,0)]}),
      'FP_ADS_Enter_v04':(.32,{'upperarm.L':[(0,0,0),(.05,-.02,0),(.08,-.02,0)],'upperarm.R':[(0,0,0),(-.05,.02,0),(-.08,.02,0)]}),
      'FP_Fire_Recoil_v04':(.20,{'upperarm.L':[(0,0,0),(-.07,0,0),(0,0,0)],'upperarm.R':[(0,0,0),(-.07,0,0),(0,0,0)]}),
      'FP_Reload_Tactical_v04':(1.6,{'upperarm.L':[(0,0,0),(.35,0,-.15),(.2,0,-.08),(0,0,0)],'forearm.L':[(0,0,0),(.5,0,-.1),(.2,0,-.08),(0,0,0)],'hand.L':[(0,0,0),(.1,0,-.08),(.05,0,-.04),(0,0,0)]}),
      'FP_Reload_Empty_v04':(1.9,{'upperarm.L':[(0,0,0),(.4,0,-.12),(.28,0,-.08),(0,0,0)],'forearm.L':[(0,0,0),(.55,0,-.1),(.25,0,-.05),(0,0,0)]}),
      'FP_Grenade_Throw_v04':(1.05,{'upperarm.R':[(0,0,0),(-.4,0,.25),(.35,0,.2),(0,0,0)],'forearm.R':[(0,0,0),(-.55,0,.2),(.2,0,.1),(0,0,0)]}),
      'FP_Weapon_Switch_v04':(.65,{'upperarm.L':[(0,0,0),(.22,0,-.12),(0,0,0)],'upperarm.R':[(0,0,0),(-.22,0,.12),(0,0,0)]}),
      'FP_Walk_Sway_v04':(1.05,{'upperarm.L':[(0,0,0),(.025,0,-.015),(0,0,0)],'upperarm.R':[(0,0,0),(-.025,0,.015),(0,0,0)]}),
      'FP_Backpedal_Sway_v04':(1.05,{'upperarm.L':[(0,0,0),(-.02,0,.02),(0,0,0)],'upperarm.R':[(0,0,0),(.02,0,-.02),(0,0,0)]}),
      'FP_StrafeLeft_Sway_v04':(1.0,{'upperarm.L':[(0,0,0),(.02,0,-.03),(0,0,0)],'upperarm.R':[(0,0,0),(.02,0,-.03),(0,0,0)]}),
      'FP_StrafeRight_Sway_v04':(1.0,{'upperarm.L':[(0,0,0),(-.02,0,.03),(0,0,0)],'upperarm.R':[(0,0,0),(-.02,0,.03),(0,0,0)]}),
      'FP_Jog_Sway_v04':(.82,{'upperarm.L':[(0,0,0),(.04,0,-.02),(0,0,0)],'upperarm.R':[(0,0,0),(-.04,0,.02),(0,0,0)]}),
      'FP_Sprint_Sway_v04':(.68,{'upperarm.L':[(0,0,0),(.065,0,-.03),(0,0,0)],'upperarm.R':[(0,0,0),(-.065,0,.03),(0,0,0)]}),
      'FP_Crouch_Walk_v04':(1.0,{'upperarm.L':[(0,0,0),(.02,0,-.025),(0,0,0)],'upperarm.R':[(0,0,0),(-.02,0,.025),(0,0,0)]}),
      'FP_Prone_Crawl_v04':(1.2,{'upperarm.L':[(0,0,0),(.12,0,-.05),(0,0,0)],'upperarm.R':[(0,0,0),(-.12,0,.05),(0,0,0)]}),
      'FP_Jump_v04':(.55,{'upperarm.L':[(0,0,0),(.10,0,-.04),(0,0,0)],'upperarm.R':[(0,0,0),(-.10,0,.04),(0,0,0)]}),
      'FP_Fall_v04':(.85,{'upperarm.L':[(0,0,0),(.25,0,-.12),(.35,0,-.16)],'upperarm.R':[(0,0,0),(-.25,0,.12),(-.35,0,.16)]}),
      'FP_Land_v04':(.42,{'upperarm.L':[(0,0,0),(-.08,0,-.04),(0,0,0)],'upperarm.R':[(0,0,0),(.08,0,.04),(0,0,0)]}),
      'FP_Crouch_Enter_v04':(.55,{'upperarm.L':[(0,0,0),(.04,0,-.02),(0,0,0)],'upperarm.R':[(0,0,0),(-.04,0,.02),(0,0,0)]}),
      'FP_Crouch_Exit_v04':(.55,{'upperarm.L':[(0,0,0),(-.04,0,.02),(0,0,0)],'upperarm.R':[(0,0,0),(.04,0,-.02),(0,0,0)]}),
      'FP_Prone_Enter_v04':(.9,{'upperarm.L':[(0,0,0),(.18,0,-.08),(.12,0,-.05)],'upperarm.R':[(0,0,0),(-.18,0,.08),(-.12,0,.05)]}),
      'FP_Prone_Exit_v04':(.95,{'upperarm.L':[(.12,0,-.05),(.08,0,-.03),(0,0,0)],'upperarm.R':[(-.12,0,.05),(-.08,0,.03),(0,0,0)]}),
      'FP_Sit_Enter_v04':(.8,{'upperarm.L':[(0,0,0),(.10,0,-.03),(0,0,0)],'upperarm.R':[(0,0,0),(-.10,0,.03),(0,0,0)]}),
      'FP_Sit_Exit_v04':(.8,{'upperarm.L':[(0,0,0),(-.10,0,.03),(0,0,0)],'upperarm.R':[(0,0,0),(.10,0,-.03),(0,0,0)]}),
      'FP_HitReact_v04':(.45,{'upperarm.L':[(0,0,0),(-.15,0,-.08),(0,0,0)],'upperarm.R':[(0,0,0),(-.15,0,.08),(0,0,0)]}),
      'FP_GetUp_v04':(1.25,{'upperarm.L':[(0,0,0),(.25,0,-.1),(.10,0,-.04),(0,0,0)],'upperarm.R':[(0,0,0),(.25,0,.1),(.10,0,.04),(0,0,0)]}),
      'FP_Heal_v04':(1.5,{'upperarm.L':[(0,0,0),(.28,0,-.15),(.12,0,-.05),(0,0,0)],'forearm.L':[(0,0,0),(.40,0,-.12),(.18,0,-.06),(0,0,0)]}),
      'FP_Interact_v04':(.9,{'upperarm.R':[(0,0,0),(-.18,0,.12),(-.05,0,.03),(0,0,0)],'forearm.R':[(0,0,0),(-.32,0,.08),(-.10,0,.03),(0,0,0)]}),
      'FP_Rifle_Grip_v04':(.35,{'finger1.R':[(0,0,0),(.25,0,0),(.25,0,0)],'finger2.R':[(0,0,0),(.30,0,0),(.30,0,0)],'finger3.R':[(0,0,0),(.32,0,0),(.32,0,0)],'finger4.R':[(0,0,0),(.30,0,0),(.30,0,0)],'finger1_distal.R':[(0,0,0),(.32,0,0),(.32,0,0)],'finger2_distal.R':[(0,0,0),(.35,0,0),(.35,0,0)],'finger3_distal.R':[(0,0,0),(.36,0,0),(.36,0,0)],'finger4_distal.R':[(0,0,0),(.34,0,0),(.34,0,0)],'thumb.R':[(0,0,0),(-.25,0,0),(-.25,0,0)],'thumb_distal.R':[(0,0,0),(-.18,0,0),(-.18,0,0)]}),
      'FP_Magazine_Manipulation_v04':(1.15,{'finger1.L':[(0,0,0),(.18,0,0),(.32,0,0),(0,0,0)],'finger2.L':[(0,0,0),(.16,0,0),(.28,0,0),(0,0,0)],'finger1_distal.L':[(0,0,0),(.28,0,0),(.38,0,0),(0,0,0)],'finger2_distal.L':[(0,0,0),(.26,0,0),(.36,0,0),(0,0,0)],'finger3_distal.L':[(0,0,0),(.25,0,0),(.34,0,0),(0,0,0)],'finger4_distal.L':[(0,0,0),(.24,0,0),(.33,0,0),(0,0,0)],'thumb.L':[(0,0,0),(-.20,0,0),(-.30,0,0),(0,0,0)],'thumb_distal.L':[(0,0,0),(-.18,0,0),(-.26,0,0),(0,0,0)],'forearm.L':[(0,0,0),(.28,0,-.12),(.35,0,-.10),(0,0,0)]}),
      'FP_Charging_Handle_v04':(.55,{'finger1.R':[(0,0,0),(.2,0,0),(.0,0,0)],'finger1_distal.R':[(0,0,0),(.24,0,0),(0,0,0)],'thumb.R':[(0,0,0),(-.18,0,0),(0,0,0)],'thumb_distal.R':[(0,0,0),(-.16,0,0),(0,0,0)],'forearm.R':[(0,0,0),(.12,0,-.12),(0,0,0)]}),
    }
    for name,(dur,tracks) in fpclips.items():
        times=np.linspace(0,dur,max(len(v) for v in tracks.values()),dtype='<f4'); tv=add_bin(doc,buf,times.tobytes()); ta=accessor(doc,tv,5126,'SCALAR',len(times),[0],[float(dur)])
        sam=[]; ch=[]
        for b,es in tracks.items():
            if len(es)!=len(times):
                ix=np.linspace(0,len(es)-1,len(times)); es=[es[round(i)] for i in ix]
            ov=add_bin(doc,buf,np.array([qxyz(e) for e in es],dtype='<f4').tobytes()); oa=accessor(doc,ov,5126,'VEC4',len(es)); si=len(sam); sam.append({'input':ta,'output':oa,'interpolation':'LINEAR'}); ch.append({'sampler':si,'target':{'node':bone_nodes[bi[b]],'path':'rotation'}})
        fp_events={'FP_Reload_Tactical_v04':[(.2475,'mag_release'),(.63,'mag_insert'),(.9225,'bolt_release')],'FP_Reload_Empty_v04':[(.2263158,'mag_release'),(.5884211,'mag_insert'),(.8826316,'charging_handle')],'FP_Grenade_Throw_v04':[(.3066667,'pin_pull'),(.6352381,'projectile_release')],'FP_Weapon_Switch_v04':[(.3876923,'weapon_holster'),(.7969231,'weapon_equip')],'FP_Fire_Recoil_v04':[(.385,'muzzle_flash')],'FP_Heal_v04':[(.42,'heal_apply')],'FP_Interact_v04':[(.42,'interaction_contact')]}
        anims.append({'name':name,'samplers':sam,'channels':ch,'extras':{'duration':dur,'events':[{'time':t*dur,'name':ev} for t,ev in fp_events.get(name,[])],'quality':'CANDIDATE_FOR_REVIEW'}})
    doc['animations']=anims; doc['buffers'][0]['byteLength']=len(buf); doc['asset']['generator']='GREYWATER OUTPOST v0.4 FP arm rig builder'
    doc['asset'].setdefault('extras',{})['quality']='CANDIDATE — separate FP arms rig; requires weapon grip IK and actual runtime validation'
    j=json.dumps(doc,separators=(',',':')).encode();
    while len(j)%4:j+=b' '
    while len(buf)%4:buf.append(0)
    outb=bytearray(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))); outb.extend(struct.pack('<II',len(j),0x4e4f534a)); outb.extend(j); outb.extend(struct.pack('<II',len(buf),0x004e4942)); outb.extend(buf); dst.write_bytes(outb)
    return {'file':dst.name,'mesh_nodes':len(mesh_nodes),'bones':len(bones),'clips':len(anims),'bytes':dst.stat().st_size}

fp_mobile_compression=mobile_compress_glb_textures(fp_src)
fp_report=rig_fp(fp_src,MODELS/'CHR_OperatorA_FP_Arms_v042_Rigged_Candidate.glb')
fp_rig_mobile_compression=mobile_compress_glb_textures(MODELS/'CHR_OperatorA_FP_Arms_v042_Rigged_Candidate.glb')

# ---------- Write detailed asset report ----------
report={
 'project':'GREYWATER OUTPOST','build':'Mobile v0.4.2','date':'2026-12-31',
 'scope':['high-detail world operator mesh','facial landmarks','tactical equipment and cloth detail','weighted glTF skin','world animation clips','dedicated first-person arms and animation clips'],
 'world':rig_report,'world_texture_compression':world_rig_mobile_compression,'first_person_arms':fp_report,'first_person_texture_compression':fp_rig_mobile_compression,
 'materials':{k:{'basecolor':f'{name}_basecolor.jpg','normal':f'{name}_normal.jpg','metalrough':f'{name}_metalrough.png'} for k,name in {'uniform':'v04_uniform_olive','pants':'v04_trouser_olive','vest':'v04_plate_carrier','canvas':'v04_canvas_coyote','skin':'v04_skin_warm','rubber':'v04_rubber_black','polymer':'v04_polymer_graphite','metal':'v04_coated_steel','steel':'v04_brushed_steel','leather':'v04_boot_leather','patch':'v04_patch_muted','glass':'v04_optic_glass'}.items()},
 'quality_gate':{'source_mesh':'ENHANCED PROCEDURAL ART CANDIDATE — NOT PHOTOREAL','skin_weights':'4-influence glTF vertex weights generated; not artist-painted','animation':'glTF clips generated; not played in target Three.js runtime','photorealism':'NOT PASSED — procedural anatomy and surface detail still below reference','blender_source':'NOT GENERATED — Blender unavailable','mobile_runtime':'NOT TESTED'},
 'limitations':['No Blender executable or bpy module in environment','No actual Three.js/WebGL2 gameplay runtime validation','Procedural geometry and texture detail cannot substitute for hand-sculpted photoreal asset production']}
(REPORT/'CHARACTER_PRODUCTION_v0.4.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
