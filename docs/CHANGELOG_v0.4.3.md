# Changelog — Mobile v0.4.3

## Character surface detail pass

- Added 10 deterministic procedural PBR surface material families for Operator A.
- Added 30 maps: 10 base-colour JPEGs (1024px), 10 tangent-normal PNGs (1024px), and 10 packed AO/roughness/metallic PNGs (512px).
- Patched material references into a new rigged world GLB candidate without reserializing the existing node, mesh, skin, animation or original binary payload data.
- Retained 46-bone skin and 38 world animation clips.
- Added six-angle texture-aware offline inspection and material-map contact sheet.
- Added surface material specification and validation reports.

## Validation

- Node animation/IK: 31/31 PASS.
- GLB integrity: 40/40 PASS.
- Texture integrity: 150/150 PASS.
- Surface material contract: 10/10 PASS.
- New texture files: 30/30 valid.
- CPU skin bind and sampled ground-contact checks: PASS.

## Known blockers

- Character remains visibly procedural/stylized and below photoreal target.
- Procedural texture maps are candidates, not scanned or hand-authored production materials.
- VTK inspection only validates base-colour appearance, not glTF normal/AO/roughness/metallic shader response.
- No Blender `.blend`, live Three.js PBR playback, physical phone test, playable match, or FPS measurement.
- Phase 3 remains OPEN / FAIL. Do not begin Phase 4 until the production asset gate is passed.
