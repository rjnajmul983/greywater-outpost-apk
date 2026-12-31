# GREYWATER OUTPOST — Character Surface Detail Review v0.4.3

**Platform:** mobile phones only, landscape, touch-first browser/PWA  
**Gameplay camera:** first-person only  
**Phase 3 gate:** **OPEN / FAIL**

## Update objective

Improve the Operator A material response while preserving the existing v0.4.2 world rig and animation data. This is a procedural PBR material-detail candidate, not a final photoreal character.

## Deliverables

- `assets/models/CHR_OperatorA_World_v043_Surface_Rigged_Candidate.glb` (16,813,180 bytes)
- Ten material families received new 1024px base-colour JPEG and tangent-space normal PNG maps, plus 512px packed AO/roughness/metallic PNG maps:
  - olive uniform twill
  - olive trouser ripstop
  - coyote canvas
  - plate-carrier nylon
  - muted woven patch
  - polymer graphite
  - black rubber
  - coated steel
  - brushed steel
  - boot leather
- 30 new texture images total.
- Offline six-angle texture-aware VTK inspection: `screenshots/developer/character_v043/operator_v043_surface_texture_contact_sheet.jpg`.
- Material-map contact sheet: `screenshots/developer/character_v043/operator_v043_material_map_contact_sheet.jpg`.

## Preservation and validation

- 275 mesh nodes round-trip through trimesh.
- 46-bone world skin retained.
- 38 animation clips retained.
- Original GLB node, mesh, skin, animation JSON and original binary prefix are unchanged; only PBR material texture references and appended texture payloads changed.
- 10/10 target material families have base-colour, normal, packed AO/roughness/metallic and AO references.
- 30/30 new texture files decode and have the expected dimensions.
- CPU skin validation: bind pose max error ~`1.06e-7 m`; max weight-sum error ~`4.94e-8`; sampled ground contact passes.
- Existing Node animation/IK suite: **31/31 PASS**.
- All project GLBs: **40/40 integrity PASS**.
- All project texture images: **150/150 valid**.

## Visual review / limitations

- The material-map preview shows distinct woven, ripstop, nylon, rubber, leather and metal microstructure. These are procedural maps, not scanned or hand-authored production materials.
- VTK inspection renders base-colour textures only; it does not render glTF normal, AO, roughness or metallic response as a game PBR shader would.
- The character geometry and face remain visibly procedural/stylized and do **not** meet the photorealistic target.
- No Blender `.blend` source exists; Blender/`bpy` remain unavailable in this environment.
- No live Three.js AnimationMixer/PBR runtime playback or physical-phone inspection was performed.
- No playable game, FPS, GPU, memory, battery or thermal measurements are available.

## Gate decision

**PHASE 3: OPEN / FAIL.** This update adds material-detail candidates and verifies that the rig, animation data, geometry and original binary payload remain intact. It does not establish photorealism or live mobile rendering. Phase 4 and later gameplay phases remain blocked.

## Evidence policy

All contact sheets are offline developer asset-inspection renders. They are not gameplay screenshots and are not evidence of a completed playable game.
