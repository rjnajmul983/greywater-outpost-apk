"""Build an isolated character review scene. Renders are inspection evidence only."""
import bpy, json, math
from mathutils import Vector
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/'assets'/'models'
OUT=ROOT/'art_source'/'blender'
RENDERS=OUT/'renders'
OUT.mkdir(parents=True,exist_ok=True); RENDERS.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.render.engine='CYCLES'
scene.cycles.samples=48
scene.render.resolution_x=1280; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'
scene.frame_start=1; scene.frame_end=240; scene.render.fps=30

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for coll in list(bpy.data.collections):
    if coll.name != 'Collection': bpy.data.collections.remove(coll)

def import_collection(label, filename, offset=(0,0,0)):
    path=MODELS/filename
    if not path.exists(): raise FileNotFoundError(path)
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    created=set(bpy.data.objects)-before
    coll=bpy.data.collections.new(label); scene.collection.children.link(coll)
    for obj in created:
        for c in list(obj.users_collection): c.objects.unlink(obj)
        coll.objects.link(obj)
        obj.location.x += offset[0]; obj.location.y += offset[1]; obj.location.z += offset[2]
    return coll

world=import_collection('01_OPERATOR_A_WORLD_v046','CHR_OperatorA_World_v046_Multiview_Face_Rigged_Candidate.glb')
fp=import_collection('02_FIRST_PERSON_ARMS','CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb',(3.5,0,0))
kestrel=import_collection('03_KESTREL_C1_VIEWMODEL','WPN_Kestrel_C1_FP_Viewmodel_v04.glb',(6,0,0))
longview=import_collection('04_LONGVIEW_DMR_VIEWMODEL','WPN_Longview_DMR_FP_Viewmodel_v04.glb',(8.5,0,0))
grenade=import_collection('05_G01_GRENADE','G01_Pulse_Grenade_Prototype.glb',(10.5,0,0))
environment=[]
for i,(label,filename) in enumerate([
 ('Rural_House_Prototype','ENV_001_Rural_House_Prototype.glb'),
 ('Warehouse_Prototype','ENV_002_Warehouse_Prototype.glb'),
 ('Watchtower_Prototype','ENV_005_Watchtower_Prototype.glb'),
 ('Woodland_Tree_Prototype','ENV_009_Woodland_Tree_Prototype.glb')]):
    environment.append(import_collection('06_ENV_'+label,filename,(i*3.0,5,0)))

# Isolate Operator A for all six character cameras. The prior review script
# accidentally rendered the rural house behind the character, obscuring it.
for coll in bpy.data.collections:
    coll.hide_render = coll not in (world,)
world.hide_render=False

rig=bpy.data.collections.new('90_REVIEW_CAMERA_LIGHTS_FLOOR')
scene.collection.children.link(rig)
def link_rig(obj):
    for c in list(obj.users_collection): c.objects.unlink(obj)
    rig.objects.link(obj)

# Studio floor.
bpy.ops.mesh.primitive_plane_add(size=12, location=(0,0,0))
floor=bpy.context.object; floor.name='ReviewFloor'; link_rig(floor)
mat=bpy.data.materials.new('Neutral charcoal studio'); mat.diffuse_color=(0.075,0.09,0.085,1); mat.use_nodes=True
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(0.075,0.09,0.085,1)
mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.82
floor.data.materials.append(mat); floor.hide_render=False

def point(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def camera(name,loc,target,lens=55,ortho=None):
    data=bpy.data.cameras.new(name); cam=bpy.data.objects.new(name,data); link_rig(cam)
    cam.location=loc; data.lens=lens
    if ortho:
        data.type='ORTHO'; data.ortho_scale=ortho
    point(cam,target); return cam

# Compute the imported character bounds in world space for robust framing.
points=[]
for obj in world.objects:
    if obj.type=='MESH':
        points.extend([obj.matrix_world @ Vector(corner) for corner in obj.bound_box])
if not points: raise RuntimeError('No mesh geometry found in Operator A world collection.')
mins=Vector((min(p.x for p in points),min(p.y for p in points),min(p.z for p in points)))
maxs=Vector((max(p.x for p in points),max(p.y for p in points),max(p.z for p in points)))
center=(mins+maxs)*.5
height=maxs.z-mins.z
if height < 1.0 or height > 3.0:
    raise RuntimeError(f'Operator A bounds look invalid: height={height:.3f}m, bounds={mins}, {maxs}')
target=(center.x,center.y,center.z)
distance=max(3.8,height*2.15)
views=[
 ('Operator_Front',(center.x,center.y-distance,center.z),target,55,2.55),
 ('Operator_Back',(center.x,center.y+distance,center.z),target,55,2.55),
 ('Operator_Left',(center.x-distance,center.y,center.z),target,55,2.55),
 ('Operator_Right',(center.x+distance,center.y,center.z),target,55,2.55),
 ('Operator_ThreeQuarter',(center.x+distance*.72,center.y-distance*.72,center.z+height*.18),target,55,2.65),
 ('Operator_Face_Closeup',(center.x,center.y-distance*.34,mins.z+height*.88),(center.x,center.y,mins.z+height*.88),85,None),
]
# Softbox rig is linked to the visible review collection.
for name,loc,power,size in [('Key',(-3,-4,5),1800,5),('Fill',(4,-1,3),900,4),('Rim',(0,4,4),1400,3)]:
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.shape='DISK'; data.size=size
    obj=bpy.data.objects.new(name,data); link_rig(obj); obj.location=loc; point(obj,target)

for i,label in enumerate(['BindPose','Walk','Jog','Sprint','Crouch','Prone','Fall','GetUp','Aim','Reload','GrenadeThrow']):
    scene.timeline_markers.new(label,frame=1+i*18)

for name,loc,tgt,lens,ortho in views:
    cam=camera(name,loc,tgt,lens,ortho)
    scene.camera=cam
    scene.render.filepath=str(RENDERS/(name+'.png'))
    bpy.ops.render.render(write_still=True)

scene.camera=bpy.data.objects.get('Operator_ThreeQuarter')
blend=OUT/'GREYWATER_OUTPOST_v0.4.6_ArtistReview.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
report={
 'build':'v0.4.6-camera-isolated',
 'blend':str(blend.relative_to(ROOT)),
 'render_dir':str(RENDERS.relative_to(ROOT)),
 'cameras':[v[0] for v in views],
 'character_bounds_m':{'min':list(mins),'max':list(maxs),'height':height},
 'hidden_render_collections':[c.name for c in bpy.data.collections if c.hide_render],
 'status':'ISOLATED_CHARACTER_RENDERS_CREATED; NOT PHOTOREAL_ACCEPTANCE'
}
(ROOT/'reports'/'BLENDER_ARTIST_REVIEW_BUILD_v0.4.6.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
