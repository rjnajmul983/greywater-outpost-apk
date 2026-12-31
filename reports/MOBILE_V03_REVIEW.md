# Mobile v0.3 review — 31 Dec 2026

## Delivered
- Two generated photorealistic concept boards (reference only).
- Two new GLB engineering candidates, preserving all v0.2 assets: 33 world clips and 31 FP clips; continuous ring topology for four world garment limbs and two FP sleeves. 800 world and 450 FP vertices use multiple nonzero bone weights. Other mesh parts still use rigid weights.
- CPU glTF skin evaluation: 576 sampled poses, finite coordinates, normalized weights/quaternions, bind-pose error under 0.000001m. Not a game engine test.
- Standalone HTML mobile HUD lab with pointer capture, touch joystick, look, fire, stance and action events. Playwright emulated touch verified simultaneous joystick/fire, release, ten action taps, look delta, settings logic, four landscape viewport layouts (44px minimum action targets, no overlapping bounds), portrait prompt, and no JS errors. Settings range value was set by DOM input event; physical slider gesture not tested. No gameplay connected.

## Defects and fixes
- Initial CPU evaluation found 12 world clips with geometry below the flat ground plane by more than 0.06m. Added sampled root-height correction; first regression run failed because float32 timestamps duplicated after conversion. Deduplicated after conversion and rebuilt. Final 9 samples per clip show zero flags at that threshold. This is a clearance workaround, not foot locking, terrain IK or physical collision validation. May produce floating/sliding and still needs dense/real-time inspection.
- HUD initial screenshot revealed overlapping fire/aim bounds and small heal target. Expanded right action column and minimum touch target. Settings touch initially failed; changed activation to pointer-up. Re-ran HUD checks successfully.
- Actual CPU renders reveal severe remaining visual gap versus concept: simplified face, helmet, gloves, vest, equipment and silhouette; repeated artificial wrinkles; no accurate grip, finger joints, synchronized props or realistic weight transfer. The model is NOT photorealistic. The pre-correction contact sheet is historical; individual images in `animation_v03` may be mixed from the interrupted rerender; corrected selected renders are separately labeled in `animation_v03_corrected`.

## Blockers
Blender/bpy unavailable; no production sculpt/retopology or motion capture; WebGL2 unavailable even with SwiftShader flags in current Chromium. No game runtime, physical mobile test, actual gameplay screenshot or FPS measurement. No final model or game import claimed. Need capable Blender/3D authoring and GPU-enabled browser/physical-phone testing environment. Phase 3 remains open; later gameplay phases remain blocked.

## Reproduce
From project root: `python tools/build_mobile_animation_candidate.py`, `python tools/correct_mobile_ground.py`, `python tests/inspect_mobile_animation.py --no-render`, `python tests/test_mobile_hud.py`. Full CPU render script optional (slow). See JSON reports for exact test scope.
