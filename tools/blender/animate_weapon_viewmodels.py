"""Starter viewmodel animation template for fictional BR-01 weapon GLBs.
NOT EXECUTED: Blender is unavailable in this environment.
"""
import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def process(src_name,out_name):
    src=ROOT/'assets/models'/src_name; out=ROOT/'assets/models'/out_name
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(src))
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    root=bpy.data.objects.new('Viewmodel_Root',None); bpy.context.collection.objects.link(root)
    for o in objs:o.parent=root
    scene=bpy.context.scene; scene.render.fps=30
    def key(obj,frame,loc=None,rot=None):
        scene.frame_set(frame)
        if loc is not None:obj.location=loc;obj.keyframe_insert('location',frame=frame)
        if rot is not None:obj.rotation_euler=rot;obj.keyframe_insert('rotation_euler',frame=frame)
    # Firing recoil: brief backward impulse + small muzzle rise, then settle.
    key(root,1,(0,0,0),(0,0,0)); key(root,2,(0,.035,0),(.035,0,0)); key(root,6,(0,0,0),(0,0,0)); key(root,10,(0,0,0),(0,0,0))
    if root.animation_data and root.animation_data.action:root.animation_data.action.name='Weapon_Fire_Recoil_Blockout'
    # Reload animation for the magazine mesh, if its node is present.
    mag=next((o for o in objs if 'magazine' in o.name.lower()),None)
    if mag:
        scene.frame_set(1); mag.location=(0,0,0); mag.keyframe_insert('location',frame=1)
        scene.frame_set(8); mag.location=(0,0,-.20); mag.keyframe_insert('location',frame=8)
        scene.frame_set(14); mag.location=(0,0,-.28); mag.keyframe_insert('location',frame=14)
        scene.frame_set(22); mag.location=(0,0,0); mag.keyframe_insert('location',frame=22)
        scene.frame_set(30); mag.location=(0,0,0); mag.keyframe_insert('location',frame=30)
    bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=root
    bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',use_selection=True,export_animations=True,export_apply=True)
    print('Candidate exported:',out)

process('WPN_Kestrel_C1_Prototype.glb','WPN_Kestrel_C1_Viewmodel_Animated_CANDIDATE.glb')
process('WPN_Longview_DMR_Prototype.glb','WPN_Longview_DMR_Viewmodel_Animated_CANDIDATE.glb')
