# GREYWATER OUTPOST — Mobile v0.4.2

**Target:** Mobile phones only, landscape, touch-first browser/PWA.  
**Perspective:** First-person gameplay only.  
**Current gate:** Phase 3 OPEN / FAIL.

## Key files

- `assets/models/CHR_OperatorA_World_v042_Refined_Source.glb`
- `assets/models/CHR_OperatorA_World_v042_Refined_Rigged_Candidate.glb`
- `screenshots/developer/character_v042/operator_v042_refined_texture_contact_sheet.jpg`
- `reports/CHARACTER_PRODUCTION_REVIEW_v0.4.2.md`
- `reports/BUILD_MANIFEST_v0.4.2.json`
- `docs/PHASE_TRACKER.md`

## Re-run automated checks

```bash
npm run test:animation
python tests/test_mobile_hud.py
python tests/validate_glb_assets.py
python tools/validate_character_v042_refined.py
```

## Rebuild the v0.4.2 refined world candidate

```bash
python tools/refine_character_v042_scene.py
python tools/rig_refined_character_v042.py
python tools/render_character_v042_vtk.py
```

## Important limitations

The character is an improved procedural candidate, not a photoreal production asset. The face texture is derived from a generated reference crop, not a scan. Blender is unavailable and no `.blend` file exists. No live Three.js/WebGL2 playback, physical-phone gameplay, FPS or performance measurement has been completed. Offline VTK images are developer inspection renders, not gameplay screenshots.

Do not advance to Phase 4 until the Phase 3 photoreal asset and live mobile animation gates pass.
