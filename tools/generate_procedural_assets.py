"""BR-01 fallback asset generator.

Creates original, detailed prototype meshes as GLB using trimesh because Blender
is not installed in the active environment. These are NOT final photoreal assets,
not rigged/animated production characters, and do not replace Blender source files.
All output is explicitly marked procedural-prototype in the asset manifest.
"""
from pathlib import Path
import json, math, random
import numpy as np
import trimesh
from PIL import Image, ImageFilter
from shapely.geometry import Polygon
from shapely.ops import triangulate
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets'/'models'; TEX=ROOT/'assets'/'textures'
OUT.mkdir(parents=True,exist_ok=True); TEX.mkdir(parents=True,exist_ok=True)
random.seed(42); np.random.seed(42)

MATS={}
def material(name, base, rough=.7, metal=0.0, pattern='noise'):
    if name in MATS: return MATS[name]
    w=h=256
    base=np.array(base,dtype=float)
    noise=np.random.normal(0,7,(h,w,1))
    yy,xx=np.mgrid[0:h,0:w]
    if pattern=='fabric':
        weave=((xx%5==0)*5+(yy%5==0)*4).astype(float)[...,None]
        grain=np.sin(xx/2.5)[...,None]*1.5 + np.cos(yy/3)[...,None]*1.2
        arr=np.clip(base+noise+weave+grain,0,255)
    elif pattern=='metal':
        scratches=(np.sin((xx+yy*0.15)/2.8)*3 + np.random.normal(0,4,(h,w)))[...,None]
        arr=np.clip(base+noise+scratches,0,255)
    elif pattern=='wood':
        grain=(np.sin(yy/4.0)*10+np.sin(yy/13.0)*6+np.random.normal(0,5,(h,w)))[...,None]
        arr=np.clip(base+grain+noise*.45,0,255)
    elif pattern=='foliage':
        mottled=(np.sin(xx/11)*5+np.cos(yy/9)*6)[...,None]
        arr=np.clip(base+noise+mottled,0,255)
    else:
        arr=np.clip(base+noise,0,255)
    rgb=Image.fromarray(arr.astype('uint8'),'RGB')
    # subtle height-derived tangent-space normal tile
    height=Image.fromarray(np.clip(np.asarray(rgb.convert('L'),dtype=float),0,255).astype('uint8')).filter(ImageFilter.GaussianBlur(.7))
    a=np.asarray(height,dtype=float)/255
    gy,gx=np.gradient(a)
    normal=np.stack([-gx*5+0.5,-gy*5+0.5,np.ones_like(a)],axis=-1)
    normal=normal/np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1e-6)
    nimg=Image.fromarray(np.uint8(np.clip(normal*255,0,255)),'RGB')
    mr=np.zeros((h,w,3),dtype=np.uint8); mr[:,:,1]=int(rough*255); mr[:,:,2]=int(metal*255)
    mrimg=Image.fromarray(mr,'RGB')
    rgb.save(TEX/f'{name}_basecolor.png'); nimg.save(TEX/f'{name}_normal.png'); mrimg.save(TEX/f'{name}_metalrough.png')
    mat=PBRMaterial(name=name,baseColorTexture=rgb,normalTexture=nimg,metallicRoughnessTexture=mrimg,metallicFactor=metal,roughnessFactor=rough)
    MATS[name]=mat
    return mat

MAT={
 'olive':material('olive_fabric',(69,78,55),.92,0,'fabric'),
 'darkfabric':material('dark_fabric',(39,45,42),.95,0,'fabric'),
 'skin':material('warm_skin',(147,103,76),.82,0,'noise'),
 'rubber':material('rubber',(24,28,27),.96,0,'noise'),
 'polymer':material('matte_polymer',(43,49,46),.78,0,'noise'),
 'metal':material('coated_metal',(76,83,79),.42,.72,'metal'),
 'steel':material('brushed_steel',(115,122,119),.28,.88,'metal'),
 'glass':material('optic_glass',(52,80,78),.16,.35,'noise'),
 'wood':material('weathered_wood',(108,83,58),.88,0,'wood'),
 'plaster':material('aged_plaster',(158,145,119),.9,0,'noise'),
 'roof':material('weathered_roof',(77,75,67),.84,.12,'metal'),
 'concrete':material('aged_concrete',(112,111,101),.94,0,'noise'),
 'earth':material('packed_earth',(104,91,68),.98,0,'noise'),
 'leaf':material('forest_leaf',(53,81,46),.92,0,'foliage'),
 'leaf2':material('sunlit_leaf',(91,112,57),.9,0,'foliage'),
 'water':material('stream_water',(46,101,128),.2,.12,'noise'),
 'canvas':material('canvas',(116,112,91),.95,0,'fabric'),
 'paint':material('olive_paint',(72,82,65),.7,.18,'metal'),
}

def uv_apply(mesh, mode='xz'):
    v=mesh.vertices
    if mode=='xy': a,b=v[:,0],v[:,1]
    elif mode=='yz': a,b=v[:,1],v[:,2]
    else: a,b=v[:,0],v[:,2]
    def norm(x):
        lo,hi=float(x.min()),float(x.max()); return (x-lo)/(hi-lo if hi-lo>1e-8 else 1)
    uv=np.column_stack([norm(a),norm(b)])
    mesh.visual=TextureVisuals(uv=uv,material=MAT['olive'])
    return mesh

def assign(mesh, mat, mode='xz'):
    v=mesh.vertices
    if mode=='xy': a,b=v[:,0],v[:,1]
    elif mode=='yz': a,b=v[:,1],v[:,2]
    elif mode=='cyl':
        a=np.arctan2(v[:,1],v[:,0])/(2*math.pi)+.5; b=v[:,2]
    else: a,b=v[:,0],v[:,2]
    def norm(x):
        lo,hi=float(np.min(x)),float(np.max(x)); return (x-lo)/(hi-lo if hi-lo>1e-8 else 1)
    uv=np.column_stack([norm(a),norm(b)])
    mesh.visual=TextureVisuals(uv=uv,material=mat)
    return mesh

def ellipsoid(center, radii, mat, name='ellipsoid', subdivisions=2):
    m=trimesh.creation.icosphere(subdivisions=subdivisions,radius=1)
    m.vertices*=np.array(radii); m.vertices+=np.array(center)
    assign(m,mat,'xz'); return m

def tube(a,b,r1,r2,mat,segments=12, name='tube'):
    a=np.array(a,dtype=float); b=np.array(b,dtype=float); axis=b-a
    length=np.linalg.norm(axis)
    if length<1e-6: return ellipsoid(a,(r1,r1,r1),mat)
    w=axis/length
    ref=np.array([0,0,1.]) if abs(w[2])<.92 else np.array([0,1.,0])
    u=np.cross(w,ref); u/=np.linalg.norm(u); v=np.cross(w,u)
    verts=[]
    for center,r in [(a,r1),(b,r2)]:
        for i in range(segments):
            t=2*math.pi*i/segments
            p=center+r*(math.cos(t)*u+math.sin(t)*v)
            verts.append(p)
    faces=[]
    for i in range(segments):
        j=(i+1)%segments
        faces.extend([[i,j,segments+j],[i,segments+j,segments+i]])
    for i in range(1,segments-1):
        faces.append([0,i+1,i]); faces.append([segments,segments+i,segments+i+1])
    m=trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True)
    assign(m,mat,'cyl'); return m

def prism_xz(poly, depth, mat):
    # Extrude a 2D X/Z polygon along Y, with triangulated caps.
    P=Polygon(poly)
    if not P.is_valid: P=P.buffer(0)
    coords=list(P.exterior.coords)[:-1]; n=len(coords)
    verts=[]
    for y in [-depth/2,depth/2]:
        verts.extend([[x,y,z] for x,z in coords])
    faces=[]
    for tri in triangulate(P):
        if not P.covers(tri.representative_point()): continue
        tri_pts=list(tri.exterior.coords)[:-1]
        inds=[]
        for x,z in tri_pts:
            idx=min(range(n),key=lambda k:(coords[k][0]-x)**2+(coords[k][1]-z)**2)
            inds.append(idx)
        if len(set(inds))==3:
            faces.append(inds[::-1]); faces.append([i+n for i in inds])
    for i in range(n):
        j=(i+1)%n
        faces.extend([[i,j,j+n],[i,j+n,i+n]])
    m=trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True)
    assign(m,mat,'xz'); return m

def bevel_panel(center, size, bevel, mat):
    x,y,z=center; sx,sy,sz=size; b=min(bevel,sx*.2,sz*.2)
    poly=[(-sx/2+b,-sz/2),(sx/2-b,-sz/2),(sx/2,-sz/2+b),(sx/2,sz/2-b),(sx/2-b,sz/2),(-sx/2+b,sz/2),(-sx/2,sz/2-b),(-sx/2,-sz/2+b)]
    m=prism_xz([(px+x,pz+z) for px,pz in poly],sy,mat); m.vertices[:,1]+=y
    return m

def cyl(center, radius, height, mat, sections=20, axis='z'):
    m=trimesh.creation.cylinder(radius=radius,height=height,sections=sections)
    if axis=='x': m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[0,1,0]))
    elif axis=='y': m.apply_transform(trimesh.transformations.rotation_matrix(math.pi/2,[1,0,0]))
    m.apply_translation(center); assign(m,mat,'cyl'); return m

def add(scene, name, mesh):
    scene.add_geometry(mesh,node_name=name,geom_name=name)

def export_scene(name, scene, description, tags):
    path=OUT/f'{name}.glb'; scene.export(path,file_type='glb')
    # Round-trip integrity check
    loaded=trimesh.load(path,force='scene')
    if len(loaded.geometry)==0: raise RuntimeError(f'No meshes in {path}')
    return {'file':str(path.relative_to(ROOT)),'bytes':path.stat().st_size,'mesh_count':len(loaded.geometry),'description':description,'tags':tags,'status':'PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART'}

manifest=[]

# Kestrel C1 fictional carbine, long axis X, barrel points +X.
def make_weapon(name,long=False):
    s=trimesh.Scene(); scale=1.22 if long else 1.0
    body=[(-.48,-.20),(-.40,-.26),(-.18,-.27),(-.12,-.32),(.28,-.30),(.38,-.24),(.43,-.10),(.37,.16),(.22,.22),(-.30,.20),(-.46,.12)]
    if long: body=[(x*1.12,z*1.0) for x,z in body]
    add(s,'Receiver_Custom_Profile',prism_xz(body,.16,MAT['metal']))
    # stock with shoulder pad and cheek support
    stock=[(-.95,-.20),(-.82,-.27),(-.48,-.20),(-.45,.10),(-.73,.16),(-.92,.08)]
    add(s,'Stock',prism_xz(stock,.19,MAT['polymer']))
    add(s,'Buttpad',bevel_panel((-.96,0,-.06),(.08,.205,.30),.035,MAT['rubber']))
    # handguard, rail and barrel
    hg=[(.25,-.20),(.34,-.23),(.78,-.19),(.82,-.10),(.80,.08),(.72,.16),(.32,.16),(.25,.10)]
    if long: hg=[(.25+(x-.25)*1.38,z) for x,z in hg]
    add(s,'Handguard',prism_xz(hg,.20,MAT['polymer']))
    barrel_end=1.45 if not long else 1.92
    add(s,'Barrel',cyl(((.72+barrel_end)/2,0,-.005),.028,barrel_end-.72,MAT['steel'],16,'x'))
    add(s,'Muzzle_Device',cyl((barrel_end,0,-.005),.052,.13,MAT['metal'],16,'x'))
    add(s,'Top_Rail',bevel_panel((.40,0,.205),(.82,.075,.055),.014,MAT['steel']))
    # optic assembly
    add(s,'Optic_Base',bevel_panel((.03,0,.27),(.26,.11,.07),.015,MAT['metal']))
    add(s,'Optic_Tube',cyl((.04,0,.37),.066,.24,MAT['polymer'],20,'x'))
    add(s,'Optic_Glass_Front',cyl((.165,0,.37),.050,.008,MAT['glass'],20,'x'))
    add(s,'Optic_Glass_Rear',cyl((-.085,0,.37),.050,.008,MAT['glass'],20,'x'))
    add(s,'Optic_Adjustment',cyl((.04,0,.45),.022,.10,MAT['metal'],12,'z'))
    # magazine with angled front and ribs
    mag=[(-.08,-.28),(.12,-.28),(.16,-.43),(.10,-.70),(-.02,-.72),(-.10,-.45)]
    add(s,'Magazine',prism_xz(mag,.12,MAT['polymer']))
    for i in range(4): add(s,f'Mag_Rib_{i}',bevel_panel((-.055+i*.045,-.066,-.47),(.018,.008,.17),.004,MAT['rubber']))
    # pistol grip and foregrip
    grip=[(-.30,-.25),(-.15,-.28),(-.12,-.48),(-.22,-.58),(-.34,-.50)]
    add(s,'Pistol_Grip',prism_xz(grip,.12,MAT['rubber']))
    add(s,'Foregrip',bevel_panel((.55,0,-.30),(.12,.13,.24),.025,MAT['rubber']))
    # pins, screws, controls and vents
    for i,x in enumerate([-.28,-.12,.20,.34]):
        add(s,f'Receiver_Pin_{i}',cyl((x,-.085,-.03),.018,.012,MAT['steel'],10,'y'))
    for i in range(6): add(s,f'Handguard_Vent_{i}',bevel_panel((.38+i*.065,-.104,.02),(.026,.008,.065),.006,MAT['rubber']))
    add(s,'Selector',cyl((-.20,-.105,.12),.025,.02,MAT['steel'],10,'y'))
    add(s,'Trigger_Guard',tube((-.02,-.105,-.25),(.14,-.105,-.25),.012,.012,MAT['steel'],8))
    return s

manifest.append(export_scene('WPN_Kestrel_C1_Prototype',make_weapon('Kestrel C1'), 'Original fictional compact carbine with custom receiver profile, handguard, optic, barrel, muzzle device, ribbed magazine, grip, controls and material separation.',['weapon','fictional','viewmodel-source-prototype']))
manifest.append(export_scene('WPN_Longview_DMR_Prototype',make_weapon('Longview DMR',True), 'Original fictional precision rifle with extended handguard/barrel, custom stock, optic, magazine and metal/polymer details.',['weapon','fictional','viewmodel-source-prototype']))

# Pulse grenade
s=trimesh.Scene()
# lathed-ish custom ring body
verts=[]; faces=[]; rings=18; seg=24
profile=[(0.00,.085),(.06,.11),(.14,.12),(.34,.12),(.42,.10),(.47,.075)]
for z,r in profile:
    for i in range(seg):
        a=2*math.pi*i/seg; verts.append([r*math.cos(a),r*math.sin(a),z])
for j in range(len(profile)-1):
    for i in range(seg):
        a=j*seg+i; b=j*seg+(i+1)%seg; c=(j+1)*seg+(i+1)%seg; d=(j+1)*seg+i
        faces.extend([[a,b,c],[a,c,d]])
body=trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True); assign(body,MAT['paint'],'cyl'); add(s,'Pulse_Textured_Body',body)
add(s,'Top_Cap',cyl((0,0,.48),.078,.07,MAT['metal'],24,'z'))
add(s,'Bottom_Rim',cyl((0,0,.035),.086,.04,MAT['steel'],24,'z'))
# grip ribs around body
for i in range(12):
    a=2*math.pi*i/12
    add(s,f'Grip_Rib_{i}',tube((.115*math.cos(a),.115*math.sin(a),.13),(.115*math.cos(a),.115*math.sin(a),.35),.009,.009,MAT['rubber'],8))
# lever, hinge and pin
add(s,'Safety_Lever',prism_xz([(-.08,.48),(.10,.48),(.17,.60),(.13,.65),(-.05,.63)],.028,MAT['steel']))
add(s,'Lever_Hinge',cyl((-.02,-.02,.49),.025,.06,MAT['metal'],12,'y'))
add(s,'Pull_Pin_Ring',cyl((.10,-.015,.56),.036,.012,MAT['steel'],16,'y'))
add(s,'Pin_Shaft',tube((.10,-.015,.56),(.18,-.015,.56),.008,.008,MAT['steel'],8))
manifest.append(export_scene('G01_Pulse_Grenade_Prototype',s,'Original fictional grenade with profiled casing, textured grip ribs, top/bottom rims, lever, hinge and pin/ring detail.',['grenade','fictional','throwable']))

# Operator A full body and dedicated first-person arms
s=trimesh.Scene()
# legs
for side,dx in [('L',-.13),('R',.13)]:
    add(s,f'{side}_Thigh',tube((dx,0,.95),(dx*1.02,0,.55),.105,.085,MAT['olive'],16))
    add(s,f'{side}_KneePad',ellipsoid((dx*1.02,-.012,.54),(.10,.09,.075),MAT['rubber']))
    add(s,f'{side}_Calf',tube((dx*1.02,0,.52),(dx*1.04,0,.16),.078,.058,MAT['olive'],16))
    add(s,f'{side}_Boot',prism_xz([(dx-.09,.04),(dx+.08,.04),(dx+.11,.16),(dx-.07,.20)],.28,MAT['rubber']))
    add(s,f'{side}_Boot_Toe',ellipsoid((dx,-.11,.09),(.09,.13,.055),MAT['rubber']))
# torso custom layered body
add(s,'Pelvis',ellipsoid((0,0,1.00),(.22,.14,.17),MAT['darkfabric']))
add(s,'Torso',ellipsoid((0,0,1.34),(.30,.18,.39),MAT['olive']))
add(s,'Chest_Plate',bevel_panel((0,-.16,1.42),(.40,.08,.31),.045,MAT['paint']))
for i in range(5):
    x=-.16+i*.08
    add(s,f'Vest_Pouch_{i}',bevel_panel((x,-.215,1.31),(.065,.07,.095),.012,MAT['canvas']))
add(s,'Collar',tube((0,0,1.63),(0,0,1.72),.11,.10,MAT['darkfabric'],16))
# head and face
add(s,'Neck',tube((0,0,1.62),(0,0,1.78),.075,.07,MAT['skin'],16))
add(s,'Head',ellipsoid((0,-.005,1.88),(.12,.115,.17),MAT['skin'],subdivisions=3))
add(s,'Helmet_Shell',ellipsoid((0,.015,2.00),(.145,.14,.10),MAT['paint'],subdivisions=3))
add(s,'Helmet_Brim',bevel_panel((0,-.02,1.96),(.30,.30,.025),.01,MAT['rubber']))
add(s,'Face_Cover',bevel_panel((0,-.11,1.82),(.20,.03,.10),.02,MAT['canvas']))
# arms, shoulder guards, gloves, fingers
for side,dx in [('L',-.34),('R',.34)]:
    add(s,f'{side}_Shoulder',ellipsoid((dx,0,1.55),(.12,.13,.13),MAT['olive']))
    add(s,f'{side}_UpperArm',tube((dx,0,1.54),(dx*1.13,-.015,1.28),.085,.07,MAT['olive'],14))
    add(s,f'{side}_Forearm',tube((dx*1.13,-.015,1.28),(dx*1.20,-.04,1.02),.07,.055,MAT['olive'],14))
    add(s,f'{side}_GlovePalm',ellipsoid((dx*1.20,-.05,.98),(.065,.045,.075),MAT['rubber']))
    for fi in range(4):
        fx=dx*1.20+(fi-1.5)*.027
        add(s,f'{side}_Finger_{fi}',tube((fx,-.07,.96),(fx,-.08,.90),.012,.009,MAT['rubber'],8))
    add(s,f'{side}_Thumb',tube((dx*1.20+(.055 if dx>0 else -.055),-.05,.99),(dx*1.20+(.08 if dx>0 else -.08),-.08,.95),.016,.012,MAT['rubber'],8))
# backpack and straps
add(s,'Backpack_Main',bevel_panel((0,.20,1.35),(.36,.20,.42),.05,MAT['canvas']))
for side,dx in [('L',-.13),('R',.13)]:
    add(s,f'Backpack_Strap_{side}',tube((dx,-.13,1.58),(dx,.06,1.12),.025,.025,MAT['darkfabric'],8))
manifest.append(export_scene('CHR_OperatorA_World_Prototype',s,'Original full-body operator prototype with layered tactical clothing, helmet, vest pouches, gloves/fingers, boots, knee pads and backpack. Separate named mesh parts allow procedural animation, but no skeleton/skin weights are present yet.',['character','world-model','unrigged-prototype']))

fp=trimesh.Scene()
for side,dx in [('L',-.30),('R',.30)]:
    # foreground arms angled from screen lower corners toward center
    shoulder=(dx*1.45,.02,-.42); elbow=(dx*1.05,-.18,-.12); wrist=(dx*.72,-.42,.02)
    add(fp,f'{side}_FP_UpperArm',tube(shoulder,elbow,.105,.082,MAT['olive'],16))
    add(fp,f'{side}_FP_Forearm',tube(elbow,wrist,.085,.06,MAT['olive'],16))
    add(fp,f'{side}_FP_Glove',ellipsoid((wrist[0],wrist[1]-.035,wrist[2]),(.075,.055,.065),MAT['rubber'],3))
    for i in range(4):
        x=wrist[0]+(i-1.5)*.025
        add(fp,f'{side}_FP_Finger_{i}',tube((x,wrist[1]-.07,wrist[2]-.01),(x,wrist[1]-.13,wrist[2]-.025),.012,.009,MAT['rubber'],8))
    add(fp,f'{side}_FP_Thumb',tube((wrist[0]+(.06 if side=='R' else -.06),wrist[1]-.04,wrist[2]),(wrist[0]+(.09 if side=='R' else -.09),wrist[1]-.10,wrist[2]-.02),.015,.011,MAT['rubber'],8))
manifest.append(export_scene('CHR_OperatorA_FP_Arms_Prototype',fp,'Dedicated first-person upper arms, forearms, glove palms, articulated finger segments and thumbs. Separate named meshes for runtime procedural posing; not a final rigged animation asset.',['character','first-person-viewmodel','unrigged-prototype']))

# Building models
# House 10x8m, 4m wall height, pitched roof custom profile.
def make_house():
    s=trimesh.Scene()
    # walls panels with door/window openings represented by separate wall segments
    wall=MAT['plaster']; wood=MAT['wood']
    # side and rear walls
    add(s,'Rear_Wall',bevel_panel((0,3.8,2),(10,.25,4),.035,wall))
    add(s,'Left_Wall',bevel_panel((-4.9,0,2),(.25,7.6,4),.035,wall))
    add(s,'Right_Wall',bevel_panel((4.9,0,2),(.25,7.6,4),.035,wall))
    # front split around door and two windows
    add(s,'Front_Left_Pier',bevel_panel((-3.7,-3.8,2),(2.4,.25,4),.025,wall))
    add(s,'Front_Right_Pier',bevel_panel((3.7,-3.8,2),(2.4,.25,4),.025,wall))
    add(s,'Front_Lintel',bevel_panel((0,-3.8,3.55),(5,.25,.9),.02,wall))
    # door frame and door
    add(s,'Door_Frame_L',bevel_panel((-.62,-3.98,1.1),(.12,.12,2.2),.02,wood)); add(s,'Door_Frame_R',bevel_panel((.62,-3.98,1.1),(.12,.12,2.2),.02,wood))
    add(s,'Door',bevel_panel((0,-3.93,1.05),(1.1,.08,2.05),.025,wood))
    add(s,'Door_Handle',cyl((.40,-4.0,1.1),.035,.035,MAT['steel'],12,'y'))
    # windows on front side walls
    for i,x in enumerate([-3.7,3.7]):
        add(s,f'Window_Frame_{i}',bevel_panel((x,-3.97,2.45),(1.25,.10,.95),.025,wood))
        add(s,f'Window_Glass_{i}',bevel_panel((x,-4.03,2.45),(1.0,.025,.70),.015,MAT['glass']))
        add(s,f'Window_Crossbar_{i}',bevel_panel((x,-4.05,2.45),(.035,.025,.70),.005,MAT['wood']))
    # pitched roof custom triangular end profile and two roof planes
    roofprof=[(-5.6,4.0),(0,6.0),(5.6,4.0),(5.2,3.85),(-5.2,3.85)]
    add(s,'Roof_Profile',prism_xz(roofprof,8.5,MAT['roof']))
    # roof ridge cap and rafters
    add(s,'Roof_Ridge',cyl((0,0,5.98),.10,8.8,MAT['metal'],16,'y'))
    for y in np.linspace(-3.8,3.8,7):
        add(s,f'Rafter_{y:.1f}',tube((-5.3,y,4.0),(0,y,5.9),.055,.055,wood,8))
        add(s,f'RafterB_{y:.1f}',tube((0,y,5.9),(5.3,y,4.0),.055,.055,wood,8))
    # foundation and corner trims
    add(s,'Foundation',bevel_panel((0,0,.12),(10.4,8.0,.24),.04,MAT['concrete']))
    for x in [-4.8,4.8]:
        for y in [-3.7,3.7]: add(s,f'Corner_Post_{x}_{y}',bevel_panel((x,y,2),(.16,.16,4),.02,wood))
    return s
manifest.append(export_scene('ENV_001_Rural_House_Prototype',make_house(),'Original rural house kit with wall segments, entry, windows/glazing, trim, roof profile, rafters and foundation. Door/window openings are authored into the wall layout.',['environment','building','prototype']))

# Warehouse
s=trimesh.Scene()
add(s,'Warehouse_Floor',bevel_panel((0,0,.15),(22,16,.3),.05,MAT['concrete']))
for x in [-10.7,10.7]: add(s,f'Side_Wall_{x}',bevel_panel((x,0,3.5),(.6,16,7),.05,MAT['concrete']))
add(s,'Rear_Wall',bevel_panel((0,7.7,3.5),(22,.6,7),.05,MAT['concrete']))
# front piers and lintel leave loading bay open
for x in [-9.5,-6.5,6.5,9.5]: add(s,f'Front_Pier_{x}',bevel_panel((x,-7.7,3.5),(1,.6,7),.04,MAT['concrete']))
add(s,'Front_Lintel',bevel_panel((0,-7.7,6.5),(12,.6,1),.04,MAT['concrete']))
# roof trusses, metal ribs
for y in np.linspace(-7,7,8):
    add(s,f'Roof_Beam_{y:.1f}',tube((-10.5,y,7),(0,y,9.5),.13,.13,MAT['metal'],10))
    add(s,f'Roof_BeamB_{y:.1f}',tube((0,y,9.5),(10.5,y,7),.13,.13,MAT['metal'],10))
add(s,'Roof_Sheet',prism_xz([(-11,7),(0,9.8),(11,7),(10.5,6.8),(-10.5,6.8)],16,MAT['roof']))
for x in [-8,-4,0,4,8]: add(s,f'Roof_Rib_{x}',bevel_panel((x,0,7.5),(.06,16,.06),.01,MAT['steel']))
manifest.append(export_scene('ENV_002_Warehouse_Prototype',s,'Original warehouse shell with loading opening, concrete wall panels, truss beams, roof sheet and ribs.',['environment','building','prototype']))

# Watchtower
s=trimesh.Scene()
for x in [-2.2,2.2]:
    for y in [-2.2,2.2]:
        add(s,f'Leg_{x}_{y}',tube((x*1.25,y*1.25,0),(x,y,7),.16,.11,MAT['wood'],12))
        add(s,f'Brace_{x}_{y}',tube((x*1.25,y*1.25,1.5),(x,y,4.5),.07,.07,MAT['wood'],8))
add(s,'Platform',bevel_panel((0,0,6.4),(5.2,5.2,.28),.05,MAT['wood']))
for x in [-2.45,2.45]:
    for y in [-2.45,2.45]: add(s,f'Rail_Post_{x}_{y}',bevel_panel((x,y,7.25),(.15,.15,1.6),.02,MAT['wood']))
for z in [7.0,7.65]:
    for y in [-2.45,2.45]: add(s,f'Rail_Y_{y}_{z}',bevel_panel((0,y,z),(5,.12,.12),.02,MAT['wood']))
    for x in [-2.45,2.45]: add(s,f'Rail_X_{x}_{z}',bevel_panel((x,0,z),(.12,5,.12),.02,MAT['wood']))
# ladder
for x in [-.55,.55]: add(s,f'Ladder_Rail_{x}',tube((x,-2.7,0),(x,-2.7,6.3),.055,.055,MAT['metal'],10))
for z in np.arange(.4,6.2,.45): add(s,f'Ladder_Rung_{z:.1f}',tube((-.55,-2.7,z),(.55,-2.7,z),.035,.035,MAT['steel'],8))
manifest.append(export_scene('ENV_005_Watchtower_Prototype',s,'Original elevated watchtower with splayed legs, cross-braces, platform, rails and ladder.',['environment','structure','prototype']))

# Crate and barrel
s=trimesh.Scene()
add(s,'Crate_Core',bevel_panel((0,0,.55),(1.2,1.0,1.1),.10,MAT['wood']))
for z in [.12,1.0]: add(s,f'Crate_Horizontal_Band_{z}',bevel_panel((0,-.53,z),(1.25,.07,.10),.018,MAT['metal']))
for x in [-.52,.52]: add(s,f'Crate_Vertical_Brace_{x}',bevel_panel((x,-.54,.55),(.10,.06,1.0),.02,MAT['wood']))
for y in [-.42,.42]: add(s,f'Crate_Side_Slat_{y}',bevel_panel((0,y,.55),(1.0,.05,.07),.012,MAT['wood']))
manifest.append(export_scene('ENV_013_Loot_Crate_Prototype',s,'Original loot crate with bevelled custom panels, reinforcing metal bands and wood braces.',['environment','prop','loot']))
s=trimesh.Scene(); add(s,'Barrel_Body',cyl((0,0,.55),.42,1.1,MAT['paint'],32,'z'))
for z in [.12,.30,.78,1.0]: add(s,f'Barrel_Ring_{z}',cyl((0,0,z),.445,.045,MAT['steel'],32,'z'))
add(s,'Barrel_Lid',cyl((0,0,1.12),.41,.04,MAT['metal'],32,'z'))
for x in [-.16,.16]: add(s,f'Barrel_Cap_{x}',cyl((x,-.08,1.15),.055,.025,MAT['steel'],12,'z'))
manifest.append(export_scene('ENV_013_Weathered_Barrel_Prototype',s,'Original weathered barrel with rolled steel bands, lid and cap details.',['environment','prop','cover']))

# Tree set: custom trunk + branches + clustered leaf meshes
s=trimesh.Scene()
add(s,'Tree_Trunk',tube((0,0,0),(0,0,6.5),.48,.22,MAT['wood'],20))
for i,(a,b,r) in enumerate([((0,0,3.2),(-1.7,.2,5.4),.16),((0,0,4.1),(1.6,.3,6.2),.15),((0,0,4.7),(-.5,-1.4,6.8),.12),((0,0,5.1),(.7,1.3,7.2),.12)]):
    add(s,f'Branch_{i}',tube(a,b,r,.07,MAT['wood'],12))
for i,(c,rad) in enumerate([((0,0,6.4),(2.0,1.8,1.7)),((-1.2,.1,5.7),(1.4,1.4,1.25)),((1.2,.2,6.2),(1.5,1.4,1.3)),((0,-1.0,6.8),(1.25,1.2,1.2)),((0,1.0,7.0),(1.3,1.2,1.3))]):
    add(s,f'Leaf_Canopy_{i}',ellipsoid(c,rad,MAT['leaf'] if i%2==0 else MAT['leaf2'],subdivisions=2))
manifest.append(export_scene('ENV_009_Woodland_Tree_Prototype',s,'Original tree prototype with tapered trunk, branching limbs and layered leaf canopy clusters.',['environment','vegetation','prototype']))

# Terrain tile mesh with rolling micro-relief; actual map-scale tile 300x300
N=65; verts=[]; faces=[]
for j in range(N):
    y=300*j/(N-1)
    for i in range(N):
        x=300*i/(N-1)
        z=1.4*math.sin(x/39)*math.cos(y/47)+.6*math.sin((x+y)/17)
        # keep central yard relatively flat
        if 112<x<188 and 110<y<180: z*=.25
        verts.append([x,y,z])
for j in range(N-1):
    for i in range(N-1):
        a=j*N+i; b=a+1; c=a+N+1; d=a+N
        faces.extend([[a,b,c],[a,c,d]])
terrain=trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True); assign(terrain,MAT['earth'],'xy')
s=trimesh.Scene(); add(s,'Greywater_Terrain_300m',terrain)
manifest.append(export_scene('ENV_Greywater_Terrain_Prototype',s,'300m x 300m custom heightfield terrain tile with low rolling relief and flatter central yard. No final map props/foliage included.',['environment','terrain','greybox-support']))


# Additional modular environment assets for the first map kit.
# Barracks: broad shell with door/window modules, roof frame and interior bunks/lockers.
s=trimesh.Scene()
add(s,'Barracks_Floor',bevel_panel((0,0,.12),(16,9,.24),.04,MAT['concrete']))
add(s,'Barracks_Back',bevel_panel((0,4.35,2.0),(16,.30,4),.03,MAT['plaster']))
for x in [-7.85,7.85]: add(s,f'Barracks_Side_{x}',bevel_panel((x,0,2),(.30,8.7,4),.03,MAT['plaster']))
# front wall split into piers and lintels for openings
for x in [-7,-4.7,-1.7,1.7,4.7,7]: add(s,f'Barracks_Front_Pier_{x}',bevel_panel((x,-4.35,2),(1.1,.30,4),.025,MAT['plaster']))
for x in [-3.2,0,3.2]:
    add(s,f'Barracks_Window_Frame_{x}',bevel_panel((x,-4.48,2.45),(1.55,.10,1.05),.025,MAT['wood']))
    add(s,f'Barracks_Window_Glass_{x}',bevel_panel((x,-4.54,2.45),(1.30,.025,.80),.012,MAT['glass']))
add(s,'Barracks_Door',bevel_panel((0,-4.48,1.05),(1.35,.10,2.1),.025,MAT['wood']))
add(s,'Barracks_Roof',prism_xz([(-8.5,4.0),(0,5.4),(8.5,4.0),(8.0,3.8),(-8.0,3.8)],9.5,MAT['roof']))
for y in [-3.7,-1.8,0,1.8,3.7]:
    add(s,f'Barracks_Roof_RafterA_{y}',tube((-8,y,4),(0,y,5.35),.06,.06,MAT['wood'],8))
    add(s,f'Barracks_Roof_RafterB_{y}',tube((0,y,5.35),(8,y,4),.06,.06,MAT['wood'],8))
# interior bunks and lockers
for x in [-5.5,5.5]:
    for y in [-2.5,1.5]:
        add(s,f'Bunk_Frame_{x}_{y}',bevel_panel((x,y,.75),(2.2,.85,.12),.025,MAT['metal']))
        add(s,f'Bunk_Mattress_{x}_{y}',bevel_panel((x,y,.88),(2.0,.72,.16),.04,MAT['canvas']))
        for z in [.35,1.25]: add(s,f'Bunk_Leg_{x}_{y}_{z}',tube((x-.9,y-.3,z),(x-.9,y-.3,.95),.035,.035,MAT['metal'],8))
for x in [-2.5,2.5]: add(s,f'Locker_{x}',bevel_panel((x,3.45,1.0),(1.1,.45,2.0),.035,MAT['paint']))
manifest.append(export_scene('ENV_003_Barracks_Prototype',s,'Original barracks shell with openings, roof framing, bunks, mattresses and lockers.',['environment','building','interior','prototype']))

# Supply shed
s=trimesh.Scene()
add(s,'Shed_Floor',bevel_panel((0,0,.10),(6.5,5.5,.2),.035,MAT['concrete']))
add(s,'Shed_Back',bevel_panel((0,2.55,1.5),(6.2,.2,3),.025,MAT['wood']))
for x in [-3.05,3.05]: add(s,f'Shed_Side_{x}',bevel_panel((x,0,1.5),(.2,5.2,3),.025,MAT['wood']))
for x in [-2.5,2.5]: add(s,f'Shed_Front_Pier_{x}',bevel_panel((x,-2.55,1.5),(1.1,.2,3),.02,MAT['wood']))
add(s,'Shed_Door',bevel_panel((0,-2.68,1.25),(1.8,.08,2.5),.02,MAT['paint']))
add(s,'Shed_Roof',prism_xz([(-3.6,3),(0,4.2),(3.6,3),(3.2,2.85),(-3.2,2.85)],5.8,MAT['roof']))
for y in [-2,0,2]: add(s,f'Shed_Rafter_{y}',tube((-3.3,y,3),(0,y,4.1),.045,.045,MAT['wood'],8)); add(s,f'Shed_RafterB_{y}',tube((0,y,4.1),(3.3,y,3),.045,.045,MAT['wood'],8))
manifest.append(export_scene('ENV_004_Supply_Shed_Prototype',s,'Original small supply shed with timber wall panels, broad entry, pitched roof and exposed rafters.',['environment','building','prototype']))

# Roadside hut
s=trimesh.Scene()
add(s,'Hut_Floor',bevel_panel((0,0,.08),(5.2,4.2,.16),.03,MAT['wood']))
for x in [-2.45,2.45]: add(s,f'Hut_Side_{x}',bevel_panel((x,0,1.25),(.16,4.0,2.5),.02,MAT['wood']))
add(s,'Hut_Back',bevel_panel((0,2.0,1.25),(5,.16,2.5),.02,MAT['wood']))
for x in [-2.1,2.1]: add(s,f'Hut_Front_{x}',bevel_panel((x,-2.0,1.25),(.8,.16,2.5),.02,MAT['wood']))
add(s,'Hut_Door',bevel_panel((0,-2.12,1.0),(1.1,.07,2.0),.02,MAT['paint']))
add(s,'Hut_Roof',prism_xz([(-2.9,2.5),(0,3.5),(2.9,2.5),(2.6,2.35),(-2.6,2.35)],4.5,MAT['roof']))
manifest.append(export_scene('ENV_006_Roadside_Hut_Prototype',s,'Original small roadside hut with timber walls, entry and pitched roof.',['environment','building','prototype']))

# Fence kit: straight segment and gate details.
s=trimesh.Scene()
for x in np.arange(-4,4.1,2):
    add(s,f'Fence_Post_{x}',bevel_panel((x,0,1.0),(.16,.18,2.0),.02,MAT['wood']))
for z in [.55,1.45]: add(s,f'Fence_Rail_{z}',bevel_panel((0,0,z),(8.1,.13,.14),.02,MAT['wood']))
for x in np.arange(-3.5,3.6,.5): add(s,f'Fence_Picket_{x:.1f}',prism_xz([(x-.07,.15),(x+.07,.15),(x+.07,1.65),(x,1.82),(x-.07,1.65)],.09,MAT['wood']))
manifest.append(export_scene('ENV_012_Fence_Straight_Prototype',s,'Original rural fence module with posts, rails and individually shaped pickets.',['environment','prop','fence','prototype']))
s=trimesh.Scene()
for x in [-1.4,1.4]: add(s,f'Gate_Post_{x}',bevel_panel((x,0,1.1),(.20,.22,2.2),.025,MAT['wood']))
add(s,'Gate_Leaf',bevel_panel((0,0,1.0),(2.6,.12,1.7),.025,MAT['wood']))
for z in [.45,1.35]: add(s,f'Gate_Brace_{z}',bevel_panel((0,-.08,z),(2.45,.06,.10),.01,MAT['metal']))
add(s,'Gate_Hinge',cyl((-1.3,-.12,1.3),.05,.20,MAT['steel'],12,'z'))
manifest.append(export_scene('ENV_012_Fence_Gate_Prototype',s,'Original hinged fence gate with timber leaf, metal braces and hinge hardware.',['environment','prop','fence','prototype']))

# Irregular rock cluster: displaced ico meshes, not stock spheres.
s=trimesh.Scene()
for idx,(center,scale) in enumerate([((-1.2,0,.6),(1.4,1.0,.9)),((.4,.25,.85),(1.2,1.3,1.25)),((1.55,.1,.42),(.85,.8,.65))]):
    rock=trimesh.creation.icosphere(subdivisions=3,radius=1)
    rng=np.random.default_rng(100+idx)
    noise=rng.normal(0,.11,len(rock.vertices))
    rock.vertices=rock.vertices*(1+noise[:,None])
    rock.vertices*=np.array(scale); rock.vertices+=np.array(center)
    assign(rock,MAT['concrete'],'xz'); add(s,f'Rock_Cluster_{idx}',rock)
manifest.append(export_scene('ENV_011_Rock_Cluster_Prototype',s,'Original irregular multi-rock cluster with displaced faceted silhouettes and stone PBR material.',['environment','rock','cover','prototype']))

# Bush and grass clump
s=trimesh.Scene()
for i in range(9):
    a=2*math.pi*i/9; rad=1.0+random.random()*.35; x=math.cos(a)*rad; y=math.sin(a)*rad
    add(s,f'Bush_Leaf_{i}',ellipsoid((x,y,.65+random.random()*.45),(.65,.55,.75),MAT['leaf'] if i%2 else MAT['leaf2'],subdivisions=2))
for i in range(20):
    a=random.random()*2*math.pi; r=random.random()*.9; x=math.cos(a)*r; y=math.sin(a)*r; h=.35+random.random()*.55
    add(s,f'Grass_Blade_{i}',tube((x,y,.08),(x+math.cos(a)*.12,y+math.sin(a)*.12,h),.035,.004,MAT['leaf2'],6))
manifest.append(export_scene('ENV_010_Bush_Grass_Prototype',s,'Original bush foliage cluster and individual tapered grass blades.',['environment','vegetation','prototype']))

# Stream ribbon and bank stones/reeds
s=trimesh.Scene()
water_verts=[[-8,0,.03],[-5,-1.1,.02],[-2,-.8,.03],[1,-1.4,.02],[4,-.7,.02],[8,0,.03],[-8,2.2,.03],[-5,1.3,.02],[-2,1.6,.03],[1,.9,.02],[4,1.5,.02],[8,2.2,.03]]
water_faces=[[0,1,7],[0,7,6],[1,2,8],[1,8,7],[2,3,9],[2,9,8],[3,4,10],[3,10,9],[4,5,11],[4,11,10]]
water=trimesh.Trimesh(vertices=np.array(water_verts),faces=np.array(water_faces),process=True); assign(water,MAT['water'],'xy'); add(s,'Shallow_Stream_Surface',water)
for i in range(18):
    x=-7.5+i*.85; y=random.choice([-1.0,2.4])+random.uniform(-.25,.25); z=.10
    add(s,f'Bank_Stone_{i}',ellipsoid((x,y,z),(.25+random.random()*.2,.18+random.random()*.16,.13+random.random()*.08),MAT['concrete'],subdivisions=1))
for i in range(10):
    x=-6+i*1.3; y=random.choice([-.8,2.2]); add(s,f'Reed_{i}',tube((x,y,.05),(x+.08,y,.8+random.random()*.4),.025,.006,MAT['leaf2'],6))
manifest.append(export_scene('ENV_014_Stream_Bank_Prototype',s,'Original shallow stream surface with irregular bank stones and reeds.',['environment','water','prototype']))

# Road strip with custom shoulder profile and center worn strip
s=trimesh.Scene()
roadverts=[[-30,-3,.02],[30,-3,.02],[30,3,.02],[-30,3,.02],[-30,-4.2,-.02],[30,-4.2,-.02],[30,4.2,-.02],[-30,4.2,-.02]]
roadfaces=[[0,1,2],[0,2,3],[4,0,3],[4,3,7],[1,5,6],[1,6,2]]
road=trimesh.Trimesh(vertices=np.array(roadverts),faces=np.array(roadfaces),process=True); assign(road,MAT['earth'],'xy'); add(s,'Dirt_Road_Surface',road)
for x in np.arange(-28,29,4): add(s,f'Road_Worn_Track_{x}',bevel_panel((x,0,.045),(.85,1.0,.025),.01,MAT['concrete']))
manifest.append(export_scene('ENV_007_Dirt_Road_Straight_Prototype',s,'Original straight dirt road segment with raised shoulder profile and repeated worn wheel-track patches.',['environment','road','prototype']))
s=trimesh.Scene()
road=bevel_panel((0,0,.02),(30,8,.05),.015,MAT['roof']); add(s,'Asphalt_Patch',road)
for i in range(18):
    x=random.uniform(-13,13); y=random.uniform(-3,3)
    add(s,f'Asphalt_Crack_{i}',tube((x,y,.06),(x+random.uniform(-.8,.8),y+random.uniform(-.5,.5),.06),.018,.008,MAT['concrete'],6))
manifest.append(export_scene('ENV_008_Asphalt_Patch_Prototype',s,'Original asphalt road patch with edge wear and branching crack details.',['environment','road','prototype']))

# Ridge terrain mesh tile (local 100x100m) with readable slope and rock face.
N=49; verts=[]; faces=[]
for j in range(N):
    y=100*j/(N-1)
    for i in range(N):
        x=100*i/(N-1)
        ridge=max(0,1-abs(x-55)/34)*max(0,1-abs(y-50)/48)
        z=12*ridge + .6*math.sin(x/8)*math.cos(y/13)
        verts.append([x,y,z])
for j in range(N-1):
    for i in range(N-1):
        a=j*N+i; b=a+1; c=a+N+1; d=a+N
        faces.extend([[a,b,c],[a,c,d]])
ridge=trimesh.Trimesh(vertices=np.array(verts),faces=np.array(faces),process=True); assign(ridge,MAT['earth'],'xy')
s=trimesh.Scene(); add(s,'Ridge_Terrain_100m',ridge)
manifest.append(export_scene('ENV_015_Ridge_Terrain_Prototype',s,'Original 100m x 100m ridge heightfield with a central raised spine and small terrain undulations.',['environment','terrain','prototype']))

# Save manifest
(ROOT/'assets'/'asset_manifest.json').write_text(json.dumps({'project':'BR-01 GREYWATER OUTPOST','generated_utc':'2026-12-31','pipeline':'Python + trimesh fallback (Blender unavailable)','warning':'All generated models are original procedural prototypes. They are not final photorealistic art; character models are not rigged or skinned.','assets':manifest},indent=2),encoding='utf-8')
print(json.dumps(manifest,indent=2))
