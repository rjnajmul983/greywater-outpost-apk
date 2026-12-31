"""BR-01 Blender-side rigging/export template for Operator A.

Run with Blender 4.x after importing/creating the source character in the same
scene or by running this script from the project root. It is intentionally not
marked executed: Blender is unavailable in the active build environment.

Command example:
  blender --background --python tools/blender/rig_operator_a.py

The script imports the procedural GLB prototype, creates a bone hierarchy,
rigid-weights named mesh parts, creates baseline animation actions and exports
an animated GLB. Artist retopology, deformation cleanup and polished animation
remain mandatory before this can pass the production asset gate.
"""
import bpy, math
from mathutils import Vector, Quaternion
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/models/CHR_OperatorA_World_Prototype.glb'
OUTPUT = ROOT / 'assets/models/CHR_OperatorA_World_Rigged_CANDIDATE.glb'

# Clean scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
if not SOURCE.exists():
    raise FileNotFoundError(SOURCE)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    raise RuntimeError('No mesh objects imported from Operator A GLB')

# Bone endpoints are in the prototype's Z-up metre scale.
bones = {
 'root': ((0,0,0),(0,0,.25),None),
 'pelvis': ((0,0,.88),(0,0,1.12),'root'),
 'spine_01': ((0,0,1.08),(0,0,1.30),'pelvis'),
 'spine_02': ((0,0,1.30),(0,0,1.50),'spine_01'),
 'chest': ((0,0,1.48),(0,0,1.64),'spine_02'),
 'neck': ((0,0,1.62),(0,0,1.78),'chest'),
 'head': ((0,0,1.76),(0,0,2.02),'neck'),
 'clavicle.L': ((0,0,1.56),(-.34,0,1.55),'chest'),
 'upperarm.L': ((-.34,0,1.55),(-.38,-.01,1.28),'clavicle.L'),
 'forearm.L': ((-.38,-.01,1.28),(-.41,-.04,1.02),'upperarm.L'),
 'hand.L': ((-.41,-.04,1.02),(-.41,-.09,.94),'forearm.L'),
 'clavicle.R': ((0,0,1.56),(.34,0,1.55),'chest'),
 'upperarm.R': ((.34,0,1.55),(.38,-.01,1.28),'clavicle.R'),
 'forearm.R': ((.38,-.01,1.28),(.41,-.04,1.02),'upperarm.R'),
 'hand.R': ((.41,-.04,1.02),(.41,-.09,.94),'forearm.R'),
 'thigh.L': ((-.13,0,1.00),(-.13,0,.55),'pelvis'),
 'calf.L': ((-.13,0,.55),(-.135,0,.16),'thigh.L'),
 'foot.L': ((-.135,0,.16),(-.135,-.18,.08),'calf.L'),
 'thigh.R': ((.13,0,1.00),(.13,0,.55),'pelvis'),
 'calf.R': ((.13,0,.55),(.135,0,.16),'thigh.R'),
 'foot.R': ((.135,0,.16),(.135,-.18,.08),'calf.R'),
 'backpack_socket': ((0,.12,1.5),(0,.30,1.5),'chest'),
}
arm_data = bpy.data.armatures.new('OperatorA_Armature')
arm = bpy.data.objects.new('OperatorA_Rig', arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
for name,(head,tail,parent) in bones.items():
    b=arm_data.edit_bones.new(name); b.head=Vector(head); b.tail=Vector(tail)
    if parent: b.parent=arm_data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')

# Rigid weights by mesh-part naming. This is a starting point only; skin weights
# must be artist-reviewed for actual deformation and finger articulation.
def bone_for(obj):
    n=obj.name.lower()
    if 'thigh' in n: return 'thigh.L' if n.startswith('l_') else 'thigh.R'
    if 'calf' in n or 'knee' in n: return 'calf.L' if n.startswith('l_') else 'calf.R'
    if 'boot' in n: return 'foot.L' if n.startswith('l_') else 'foot.R'
    if 'upperarm' in n or 'shoulder' in n: return 'upperarm.L' if n.startswith('l_') else 'upperarm.R'
    if 'forearm' in n: return 'forearm.L' if n.startswith('l_') else 'forearm.R'
    if 'glove' in n or 'finger' in n or 'thumb' in n: return 'hand.L' if n.startswith('l_') else 'hand.R'
    if 'head' in n or 'helmet' in n or 'face' in n: return 'head'
    if 'neck' in n or 'collar' in n: return 'neck'
    if 'backpack' in n or 'strap' in n: return 'backpack_socket'
    if 'pelvis' in n: return 'pelvis'
    if 'torso' in n or 'chest' in n or 'vest' in n or 'pouch' in n: return 'chest'
    return 'spine_02'

for obj in meshes:
    # Keep the imported mesh as an independent object; bind it to its named bone.
    target=bone_for(obj)
    vg=obj.vertex_groups.new(name=target)
    vg.add(list(range(len(obj.data.vertices))),1.0,'REPLACE')
    mod=obj.modifiers.new('OperatorA_Skin','ARMATURE'); mod.object=arm
    obj.parent=arm

# Basic animation actions: short cycles with simple root/limb pose keys.
scene=bpy.context.scene
scene.render.fps=30
pose_names=['root','pelvis','spine_01','spine_02','chest','head','upperarm.L','forearm.L','upperarm.R','forearm.R','thigh.L','calf.L','thigh.R','calf.R']

def action(name, frames):
    bpy.context.view_layer.objects.active=arm
    bpy.ops.object.mode_set(mode='POSE')
    for f, poses in frames:
        scene.frame_set(f)
        for bone_name, euler in poses.items():
            pb=arm.pose.bones.get(bone_name)
            if not pb: continue
            pb.rotation_mode='XYZ'; pb.rotation_euler=euler
            pb.keyframe_insert(data_path='rotation_euler',frame=f,group=bone_name)
    bpy.ops.object.mode_set(mode='OBJECT')
    act=arm.animation_data.action if arm.animation_data else None
    if act: act.name=name
    return act

idle=[(1,{}),(30,{})]
walk=[(1,{'upperarm.L':(.25,0,0),'upperarm.R':(-.25,0,0),'thigh.L':(-.30,0,0),'thigh.R':(.30,0,0)}),(16,{'upperarm.L':(-.25,0,0),'upperarm.R':(.25,0,0),'thigh.L':(.30,0,0),'thigh.R':(-.30,0,0)}),(31,{'upperarm.L':(.25,0,0),'upperarm.R':(-.25,0,0),'thigh.L':(-.30,0,0),'thigh.R':(.30,0,0)})]
run=[(1,{'upperarm.L':(.48,0,0),'upperarm.R':(-.48,0,0),'thigh.L':(-.58,0,0),'thigh.R':(.58,0,0)}),(10,{'upperarm.L':(-.48,0,0),'upperarm.R':(.48,0,0),'thigh.L':(.58,0,0),'thigh.R':(-.58,0,0)}),(19,{'upperarm.L':(.48,0,0),'upperarm.R':(-.48,0,0),'thigh.L':(-.58,0,0),'thigh.R':(.58,0,0)})]
action('A_Idle_Blockout',idle)
action('A_Walk_Blockout',walk)
action('A_Run_Blockout',run)

# Return to object mode and export selected rig + meshes.
bpy.ops.object.mode_set(mode='OBJECT') if arm.mode!='OBJECT' else None
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for obj in meshes: obj.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.ops.export_scene.gltf(filepath=str(OUTPUT),export_format='GLB',use_selection=True,export_animations=True,export_skins=True,export_apply=True)
print('Wrote candidate:',OUTPUT)
print('IMPORTANT: inspect topology, weights, animation transitions, sockets and all clipping before approving this candidate.')
