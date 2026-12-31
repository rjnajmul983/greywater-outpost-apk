# Blender asset production scripts

Blender is not installed in the current environment, so these scripts are prepared but **not executed**.

`rig_operator_a.py` imports the procedural Operator A GLB prototype, creates a basic armature, assigns rigid starting weights to named mesh parts, creates idle/walk/run blockout actions and exports a candidate animated GLB.

This is only a starting automation script. It does not replace high-poly sculpting, retopology, proper UV authoring, clean deformation weights, finger-specific animation, production-quality motion capture/keyframe polish or visual approval. Do not mark the character asset complete from this candidate alone.

Run from the project root with Blender 4.x:

```bash
blender --background --python tools/blender/rig_operator_a.py
```

Additional prepared scripts:
- `rig_fp_arms.py` creates a separate first-person arms/hand rig and blockout idle, ADS, recoil, reload and grenade-throw actions.
- `animate_weapon_viewmodels.py` creates a weapon-root recoil action and a magazine movement reload blockout for both fictional weapon models.

These scripts are templates, not executed or validated. Their outputs must pass hand/weapon grip, optic alignment, animation event, camera clipping and export tests before acceptance.
