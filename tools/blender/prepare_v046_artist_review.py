"""Create an editable Blender review scene and real renders for v0.4.6.
This is an import/inspection scene, NOT a claim of artist sculpt or photoreal completion.
Run: blender --background --python tools/blender/prepare_v046_artist_review.py
"""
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
scene.cycles.samples=32
scene.render.resolution_x=1280; scene.render.resolution_y=1280; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.film_transparent=False
scene.frame_start=1; scene.frame_end=240; scene.render.fps=30
# Clean scene for deterministic reruns.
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
        if obj.type=='ARMATURE': obj.show_in_front=True; obj.data.display_type='OCTAHEDRAL'
    return coll

world=import_collection('01_OPERATOR_A_WORLD_v046','CHR_OperatorA_World_v046_Multiview_Face_Rigged_Candidate.glb')
fp=import_collection('02_FIRST_PERSON_ARMS','CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb',(3.5,0,0))
kestrel=import_collection('03_KESTREL_C1_VIEWMODEL','WPN_Kestrel_C1_FP_Viewmodel_v04.glb',(6,0,0))
longview=import_collection('04_LONGVIEW_DMR_VIEWMODEL','WPN_Longview_DMR_FP_Viewmodel_v04.glb',(8.5,0,0))
grenade=import_collection('05_G01_GRENADE','G01_Pulse_Grenade_Prototype.glb',(10.5,0,0))
# Environment prototype samples for inspection only.
for i,(label,filename) in enumerate([
 ('Rural_House_Prototype','ENV_001_Rural_House_Prototype.glb'),
 ('Warehouse_Prototype','ENV_002_Warehouse_Prototype.glb'),
 ('Watchtower_Prototype','ENV_005_Watchtower_Prototype.glb'),
 ('Woodland_Tree_Prototype','ENV_009_Woodland_Tree_Prototype.glb')]):
    import_collection('06_ENV_'+label,filename,(i*3.0,5,0))

def point(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def camera(name,loc,target,lens=55):
    data=bpy.data.cameras.new(name); cam=bpy.data.objects.new(name,data); scene.collection.objects.link(cam)
    cam.location=loc; data.lens=lens; point(cam,target); return cam
# Cameras around Operator A. Keep gameplay camera first-person in the actual game; these are developer-only.
views=[
 ('Operator_Front',(0,-5.5,1.05),(0,0,1.02),52),
 ('Operator_Back',(0,5.5,1.05),(0,0,1.02),52),
 ('Operator_Left',(-5.5,0,1.05),(0,0,1.02),52),
 ('Operator_Right',(5.5,0,1.05),(0,0,1.02),52),
 ('Operator_ThreeQuarter',(4,-5,2.1),(0,0,1.05),52),
 ('Operator_Face_Closeup',(0,-1.35,1.82),(0,0,1.82),78),
]
cameras=[camera(*v) for v in views]
# Softbox rig.
for name,loc,power,size in [('Key',(-3,-4,5),1800,5),('Fill',(4,-1,3),900,4),('Rim',(0,4,4),1400,3)]:
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.shape='DISK'; data.size=size
    obj=bpy.data.objects.new(name,data); scene.collection.objects.link(obj); obj.location=loc; point(obj,(0,0,1))
# Timeline markers are review beats, not proof that all clips are visually correct.
for i,label in enumerate(['BindPose','Walk','Jog','Sprint','Crouch','Prone','Fall','GetUp','Aim','Reload','GrenadeThrow']):
    scene.timeline_markers.new(label,frame=1+i*18)
for cam,(name,*_) in zip(cameras,views):
    scene.camera=cam
    scene.render.filepath=str(RENDERS/(name+'.png'))
    bpy.ops.render.render(write_still=True)
scene.camera=cameras[-1]
scene.render.filepath=str(RENDERS/'OperatorA_Face_Closeup.png')
blend=OUT/'GREYWATER_OUTPOST_v0.4.6_ArtistReview.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
report={'build':'v0.4.6','blend':str(blend.relative_to(ROOT)),'render_dir':str(RENDERS.relative_to(ROOT)),'cameras':[v[0] for v in views],'imported_collections':[c.name for c in bpy.data.collections],'status':'BLENDER_IMPORT_AND_REVIEW_SCENE_CREATED; NOT PHOTOREAL_ACCEPTANCE'}
(ROOT/'reports'/'BLENDER_ARTIST_REVIEW_BUILD_v0.4.6.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
