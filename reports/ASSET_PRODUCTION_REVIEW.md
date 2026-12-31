# BR-01 Asset Production Review — 31 December 2026

## Scope
Generated an original procedural asset batch using Python + trimesh because Blender is not installed in the active environment and the npm registry is unreachable. The batch includes unrigged geometry prototypes and separate glTF skin/animation candidates. These are project-authored assets, not downloaded marketplace assets and not AI-generated pictures.

## Generated GLB files
- `WPN_Kestrel_C1_Prototype.glb` — 31 meshes; 1,023,516 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `WPN_Longview_DMR_Prototype.glb` — 31 meshes; 1,023,516 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `G01_Pulse_Grenade_Prototype.glb` — 19 meshes; 825,664 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `CHR_OperatorA_World_Prototype.glb` — 45 meshes; 1,275,016 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `CHR_OperatorA_FP_Arms_Prototype.glb` — 16 meshes; 415,120 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_001_Rural_House_Prototype.glb` — 37 meshes; 1,410,120 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_002_Warehouse_Prototype.glb` — 31 meshes; 827,348 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_005_Watchtower_Prototype.glb` — 36 meshes; 620,724 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_013_Loot_Crate_Prototype.glb` — 7 meshes; 396,552 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_013_Weathered_Barrel_Prototype.glb` — 8 meshes; 616,492 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_009_Woodland_Tree_Prototype.glb` — 10 meshes; 600,236 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_Greywater_Terrain_Prototype.glb` — 1 meshes; 378,240 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_003_Barracks_Prototype.glb` — 46 meshes; 1,609,356 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_004_Supply_Shed_Prototype.glb` — 14 meshes; 798,436 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_006_Roadside_Hut_Prototype.glb` — 8 meshes; 597,116 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_012_Fence_Straight_Prototype.glb` — 22 meshes; 203,884 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_012_Fence_Gate_Prototype.glb` — 6 meshes; 597,008 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_011_Rock_Cluster_Prototype.glb` — 3 meshes; 250,344 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_010_Bush_Grass_Prototype.glb` — 29 meshes; 432,744 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_014_Stream_Bank_Prototype.glb` — 29 meshes; 611,416 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_007_Dirt_Road_Straight_Prototype.glb` — 16 meshes; 401,344 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_008_Asphalt_Patch_Prototype.glb` — 19 meshes; 412,704 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `ENV_015_Ridge_Terrain_Prototype.glb` — 1 meshes; 298,744 bytes; PROCEDURAL PROTOTYPE — NOT FINAL PHOTOREAL ART
- `CHR_OperatorA_World_Rigged_CANDIDATE.glb` — 45 meshes; 1,388,756 bytes; CANDIDATE — rigid weights, not production rig
- `CHR_OperatorA_FP_Arms_Rigged_CANDIDATE.glb` — 16 meshes; 442,084 bytes; CANDIDATE — rigid weights, not production rig
- `WPN_Kestrel_C1_Viewmodel_Rigged_CANDIDATE.glb` — 31 meshes; 1,052,916 bytes; CANDIDATE — rigid weights, not production rig
- `WPN_Longview_DMR_Viewmodel_Rigged_CANDIDATE.glb` — 31 meshes; 1,052,916 bytes; CANDIDATE — rigid weights, not production rig

Total: 27 GLB files, 19,562,312 bytes, 27,780 vertices and 52,704 triangles. 54/54 generated PBR texture PNG files validated.

## Rigged / animated candidates
- Operator A world model: 32 bones, 7 blockout actions, 45 mesh nodes with skin attributes.
- Operator A first-person arms: 17 bones, 5 blockout actions, 16 mesh nodes with skin attributes.
- Kestrel C1 and Longview DMR: 3 bones each, 4 blockout actions each, 31 mesh nodes per weapon.
- The glTF skin candidates use rigid one-bone-per-mesh weights. This is an engineering prototype, not continuous production skinning.

## Integrity test results
- GLB export + reload: 27/27 passed.
- Non-empty mesh geometry, finite vertices/bounds and UV count integrity: passed for all GLBs.
- Texture PNG decoding: 54/54 passed.
- Skin/animation structure: 4/4 candidate GLBs passed `tests/validate_rigged_glb.py` (joint attributes, weights, inverse-bind matrices, animation channels and node references). This is structural validation only; animation playback/deformation remains untested.
- Python syntax checks: asset generator, GLB validator, rig post-processor, turntable renderer and Blender scripts passed compilation.
- JavaScript syntax check: asset viewer passed `node --check`.

## Visual inspection evidence
The `screenshots/developer/` folder contains five-angle offline inspection renders (front, side, back, top and three-quarter) from the actual GLB geometry, plus an asset contact sheet. These are developer asset-inspection renders, not screenshots of a running game.

## Critical defects / blockers
1. Geometry is procedural prototype quality and visibly low-poly; it is not photorealistic. **Asset quality gate FAIL.**
2. Rig candidates use rigid mesh-part weights; continuous skin deformation, detailed finger rigging, retargeting and final pose cleanup are not validated. **Rig quality gate PARTIAL.**
3. Animation clips are blockouts; transitions, timing, ADS alignment, hand-to-grip alignment and camera clipping are not visually validated. **Animation gate PARTIAL.**
4. Blender is unavailable; no `.blend` source files exist. Blender production scripts are prepared but not executed.
5. Browser navigation to local HTTP and `file://` pages is blocked by administrator policy; headless WebGL2 is unavailable. The browser asset viewer is not validated.
6. No playable game runtime exists yet. No gameplay test or FPS measurement is claimed.

## Decision
**Phase 3 remains OPEN / NOT PASSED. Do not advance to map/gameplay production as a completed phase.** Continue asset production until photoreal source models, continuous skinning, validated animations and in-engine visual review pass.