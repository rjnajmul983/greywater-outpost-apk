"""Create a starter first-person arms rig and animation actions from the FP arms GLB.
NOT EXECUTED: Blender is unavailable in this environment.
"""
import bpy, math
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'assets/models/CHR_OperatorA_FP_Arms_Prototype.glb'
OUT=ROOT/'assets/models/CHR_OperatorA_FP_Arms_Rigged_CANDIDATE.glb'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SRC))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
armdata=bpy.data.armatures.new('FP_Arms_Armature'); arm=bpy.data.objects.new('FP_Arms_Rig',armdata); bpy.context.collection.objects.link(arm); bpy.context.view_layer.objects.active=arm; arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bones={
 'root':((0,0,-.4),(0,0,-.2),None),
 'upperarm.L':((-.42,.02,-.42),(-.315,-.18,-.12),'root'),
 'forearm.L':((-.315,-.18,-.12),(-.216,-.42,.02),'upperarm.L'),
 'hand.L':((-.216,-.42,.02),(-.216,-.54,0),'forearm.L'),
 'upperarm.R':((.42,.02,-.42),(.315,-.18,-.12),'root'),
 'forearm.R':((.315,-.18,-.12),(.216,-.42,.02),'upperarm.R'),
 'hand.R':((.216,-.42,.02),(.216,-.54,0),'forearm.R'),
}
for side,x in [('L',-.216),('R',.216)]:
    for i in range(4):
        fx=x+(i-1.5)*.025
        bones[f'finger{ i+1 }.{side}']=((fx,-.48,.0),(fx,-.56,-.02),f'hand.{side}')
    bones[f'thumb.{side}']=((x+(.06 if side=='R' else -.06),-.46,.0),(x+(.09 if side=='R' else -.09),-.55,-.02),f'hand.{side}')
for name,(h,t,parent) in bones.items():
    b=armdata.edit_bones.new(name); b.head=Vector(h); b.tail=Vector(t)
    if parent:b.parent=armdata.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
for obj in meshes:
    n=obj.name.lower(); side='L' if n.startswith('l_') else 'R'
    if 'upperarm' in n: bone=f'upperarm.{side}'
    elif 'forearm' in n: bone=f'forearm.{side}'
    elif 'finger_0' in n: bone=f'finger1.{side}'
    elif 'finger_1' in n: bone=f'finger2.{side}'
    elif 'finger_2' in n: bone=f'finger3.{side}'
    elif 'finger_3' in n: bone=f'finger4.{side}'
    elif 'thumb' in n: bone=f'thumb.{side}'
    else: bone=f'hand.{side}'
    vg=obj.vertex_groups.new(name=bone); vg.add(list(range(len(obj.data.vertices))),1.0,'REPLACE')
    mod=obj.modifiers.new('FP_Armature','ARMATURE'); mod.object=arm; obj.parent=arm
scene=bpy.context.scene; scene.render.fps=30

def create_action(name, poses):
    bpy.context.view_layer.objects.active=arm; bpy.ops.object.mode_set(mode='POSE')
    for frame,rotations,locations in poses:
        scene.frame_set(frame)
        for bn,e in rotations.items():
            pb=arm.pose.bones.get(bn)
            if pb: pb.rotation_mode='XYZ'; pb.rotation_euler=e; pb.keyframe_insert('rotation_euler',frame=frame,group=bn)
        for bn,loc in locations.items():
            pb=arm.pose.bones.get(bn)
            if pb: pb.location=loc; pb.keyframe_insert('location',frame=frame,group=bn)
    bpy.ops.object.mode_set(mode='OBJECT')
    if arm.animation_data and arm.animation_data.action: arm.animation_data.action.name=name

create_action('FP_Idle_Blockout',[(1,{},{}),(30,{},{})])
create_action('FP_ADS_Enter_Blockout',[(1,{},{}),(8,{'upperarm.L':(.02,0,-.04),'upperarm.R':(-.02,0,.04)},{'root':(0,0,.015)}),(14,{'upperarm.L':(0,0,-.02),'upperarm.R':(0,0,.02)},{'root':(0,0,.03)})])
create_action('FP_Fire_Recoil_Blockout',[(1,{},{}),(2,{'upperarm.L':(-.08,0,0),'upperarm.R':(-.08,0,0)},{'root':(0,.025,0)}),(6,{}, {'root':(0,0,0)})])
create_action('FP_Reload_Blockout',[(1,{},{}),(10,{'forearm.L':(.25,0,.12)},{'hand.L':(0,-.06,-.04)}),(20,{'forearm.L':(-.10,0,-.08)},{'hand.L':(0,.02,.02)}),(30,{}, {})])
create_action('FP_Grenade_Throw_Blockout',[(1,{},{}),(10,{'upperarm.R':(-.35,0,.35),'forearm.R':(-.55,0,.25)},{}),(18,{'upperarm.R':(.35,0,-.15),'forearm.R':(.25,0,-.25)},{}),(26,{}, {})])
bpy.ops.object.mode_set(mode='OBJECT') if arm.mode!='OBJECT' else None
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True)
for obj in meshes:obj.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=str(OUT),export_format='GLB',use_selection=True,export_animations=True,export_skins=True,export_apply=True)
print('Candidate exported:',OUT,'— requires grip, finger, camera-clipping and transition QA.')
