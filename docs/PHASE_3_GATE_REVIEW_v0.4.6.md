# Phase 3 Gate Review — Mobile v0.4.6

**Decision: OPEN / FAIL. Phase 4 remains blocked.**

## New v0.4.6 work

- Rebuilt Operator A head as a 97,538-vertex / 195,072-triangle procedural head candidate.
- Added a four-view UV atlas from generated front, left-profile, back and right-profile face references.
- Added 1024×2048 face albedo, micro-normal and ORM maps.
- Rigged the world candidate to 46 bones and retained 38 world animation clips.
- Captured actual offline VTK GLB inspection renders: front, back, left, right, three-quarter and top; separate head-only five-angle inspection.
- Added CPU skin/UV validation for the v0.4.6 candidate.

## Verified v0.4.6 face checks

| Check | Result |
|---|---:|
| Head mesh vertices | 97,538 |
| Head mesh triangles | 195,072 |
| World bones | 46 |
| World animation clips | 38 |
| Bind-pose CPU skin max error | 1.14e-7 m |
| Skin weight-sum max error | 4.47e-8 |
| UV range | 0–1 |
| Embedded albedo resolution | 1024×2048 |
| Selected clip structural samples | 5 |

## Why Phase 3 is still not passed

1. The new face is still a procedural head mesh with generated multi-view photographic projection, not a high-poly artist sculpt or scan-grade reconstruction.
2. Side/profile texture transitions and head silhouette still show visible projection artifacts in the inspection renders.
3. Body, hands, gloves, clothing, straps, gear, weapons and environment remain partly procedural/prototype quality and do not meet the requested photoreal production gate.
4. Blender and `bpy` are unavailable in this environment; no editable `.blend`, sculpt, retopology or artist-authored bake exists.
5. Live Three.js PBR and AnimationMixer playback are not tested.
6. The browser touch playtest remains a separate Canvas2D raycaster greybox harness, not the full 3D game.
7. No physical Android/iOS device test or production FPS measurement exists.

## Gate requirements still open

- Editable DCC source, high-poly sculpt, retopology and production UV/bakes.
- Artist-reviewed face/body anatomy and deformation at all joints.
- Production-quality hands/fingers, clothing, straps and equipment simulation.
- Photoreal final weapons and environment assets.
- Live Three.js playback of all world and first-person animation families.
- In-engine mobile landscape inspection and physical phone QA.

No Phase 4 progression is authorized until the production asset and runtime gates are met.
