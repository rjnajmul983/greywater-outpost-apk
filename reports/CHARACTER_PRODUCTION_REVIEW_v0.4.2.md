# GREYWATER OUTPOST — Character Art & Rig Review v0.4.2

**Platform:** Mobile phones only, landscape, touch-first browser/PWA  
**Gameplay camera:** First-person only  
**Gate:** Phase 3 remains OPEN / FAIL

## Deliverables

- Refined source model: `assets/models/CHR_OperatorA_World_v042_Refined_Source.glb`
- Refined rigged candidate: `assets/models/CHR_OperatorA_World_v042_Refined_Rigged_Candidate.glb`
- World character: 275 mesh nodes, 97,618 vertices, 190,564 faces, 46 bones, 38 animation clips.
- Refined candidate rigged GLB size: 13,195,964 bytes.
- Dedicated 2048×2048 face albedo, normal and metal/roughness maps; the albedo uses a generated concept-reference crop mapped to the front UV region. This is a reference-derived texture, not a facial scan or photogrammetry.
- Refined curved/tapered sleeves, trouser volumes, glove/palm proportions and boot upper/toe forms; cheek/stubble artifacts and separate placeholder face parts were removed in favour of the UV face map.
- Six-angle texture-aware offline render plus face close-up: `screenshots/developer/character_v042/operator_v042_refined_texture_contact_sheet.jpg`.

## Automated validation

- Node animation/controller/IK tests: **31/31 PASS**.
- Refined world GLB: 275 meshes round-trip; 46 bones; 38 clips.
- World bind-pose maximum error: `1.06e-7 m`.
- World maximum skin-weight sum error: `4.94e-8`.
- Sampled world animation ground-contact check: PASS; lowest sampled point `0.0009 m` in `A_Sit_Enter_v04`, `0.0044 m` in corrected strafe clips.
- FP arms retained from v0.4.1: 26 mesh nodes, 4,556 vertices, 29 bones, 31 clips; CPU bind-pose and weight-sum checks pass.
- Texture-aware offline renderer: 275/275 mesh nodes UV-mapped; 12 unique base-colour materials; six directions and one close-up exported.

## Visual review — remaining defects

- The body, hands, head silhouette, clothing and equipment are still visibly procedural/stylized and do **not** meet the requested photorealistic standard.
- The face texture is reference-derived and does not equal a production facial scan; alignment and shape fidelity still need artist review.
- Cloth folds, straps, equipment and fingers are not yet production sculpt/retopology quality. Some rigid equipment parts remain rigidly weighted.
- The VTK offline render shows base-colour maps; it does not validate the full glTF PBR shader stack or Three.js material response.
- No Blender `.blend` source exists; Blender and `bpy` are unavailable here.
- The refined rig has only structural and CPU-skin validation. No live Three.js AnimationMixer playback, physical-phone rendering, or actual game playtest was completed.
- No FPS, GPU, memory, battery or thermal measurement is available.

## Gate decision

**PHASE 3: OPEN / FAIL.** This update improves the character art candidate, face UV/material, silhouette and keeps the world rig/clip set valid under CPU checks. It is not photorealistic and has not passed live mobile runtime review. Phase 4 and later gameplay phases remain blocked.

## Evidence policy

The six-angle and close-up images are offline developer asset-inspection renders, not gameplay screenshots. The generated concept reference is not evidence of a finished model. Structural/CPU tests are not live animation or gameplay passes.
