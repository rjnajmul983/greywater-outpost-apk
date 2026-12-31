"""Blender 4.x artist-review scene setup for GREYWATER OUTPOST v0.4.1.
Run with: blender --background --python prepare_v04_artist_review.py
This script has NOT been executed in the current environment because Blender is unavailable.
"""
import bpy, json, math
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/'assets'/'models'
OUT=ROOT/'art_source'/'blender'
OUT.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.render.engine='CYCLES'
scene.cycles.samples=32
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.render.film_transparent=False
scene.frame_start=1
scene.frame_end=240
scene.render.fps=30

# Clean default objects only; preserve any user collections if rerun in a non-empty scene.
for obj in list(bpy.data.objects):
    if obj.name in {'Cube','Camera','Light'}:
        bpy.data.objects.remove(obj,do_unlink=True)

imports=[
 ('World_OperatorA','CHR_OperatorA_World_v04_Rigged_Candidate.glb',(0,0,0)),
 ('FP_Arms_OperatorA','CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb',(3,0,0)),
 ('Weapon_Kestrel_FP','WPN_Kestrel_C1_FP_Viewmodel_v04.glb',(5,0,0)),
 ('Weapon_Longview_FP','WPN_Longview_DMR_FP_Viewmodel_v04.glb',(7,0,0)),
]
for label,filename,offset in imports:
    before=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(MODELS/filename))
    created=set(bpy.data.objects)-before
    coll=bpy.data.collections.new(label)
    scene.collection.children.link(coll)
    for obj in created:
        for c in list(obj.users_collection): c.objects.unlink(obj)
        coll.objects.link(obj)
        obj.location.x += offset[0]; obj.location.y += offset[1]; obj.location.z += offset[2]
        if obj.type=='ARMATURE':
            obj.show_in_front=True
            obj.data.display_type='OCTAHEDRAL'

# Studio turntable cameras for a human artist's visual review.
def point_camera(obj,target):
    direction=(Vector(target)-obj.location)
    obj.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()

def make_camera(name,loc,target,lens=55):
    data=bpy.data.cameras.new(name); cam=bpy.data.objects.new(name,data); scene.collection.objects.link(cam)
    cam.location=loc; data.lens=lens; point_camera(cam,target); return cam

cameras=[
 ('Review_Front',(0,-5,1.1),(0,0,1.0)),('Review_Back',(0,5,1.1),(0,0,1.0)),
 ('Review_Left',(-5,0,1.1),(0,0,1.0)),('Review_Right',(5,0,1.1),(0,0,1.0)),
 ('Review_ThreeQuarter',(4,-5,2.2),(0,0,1.0)),('Review_Top',(0,0,7),(0,0,0)),
]
for name,loc,target in cameras: make_camera(name,loc,target)

# Softbox lighting rig.
for name,loc,power,size in [('Key',(-3,-4,5),1800,5),('Fill',(4,-1,3),900,4),('Rim',(0,4,4),1400,3)]:
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.shape='DISK'; data.size=size
    obj=bpy.data.objects.new(name,data); scene.collection.objects.link(obj); obj.location=loc; point_camera(obj,(0,0,1))

# Timeline markers from the v0.4 animation matrix, for inspection after import.
manifest=ROOT/'reports'/'CHARACTER_PRODUCTION_v0.4.json'
if manifest.exists():
    info=json.loads(manifest.read_text())
    # Markers are generic review beats; exact imported NLA strips remain artist-controlled.
    for i,label in enumerate(['BindPose','Walk','Jog','Sprint','Crouch','Prone','Fall','GetUp','Aim','Reload','GrenadeThrow']):
        scene.timeline_markers.new(label,frame=1+i*18)

scene.camera=bpy.data.objects.get('Review_ThreeQuarter')
scene.render.filepath=str(OUT/'OperatorA_ArtistReview.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'GREYWATER_OUTPOST_v0.4.1_ArtistReview.blend'))
print('Saved artist review scene. Verify every imported rig/action manually before production use.')
