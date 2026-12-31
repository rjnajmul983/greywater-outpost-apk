# GREYWATER OUTPOST — Mobile v0.4.4

**Target:** mobile phones only, landscape, touch-first browser/PWA.  
**Gameplay:** first-person only.  
**Phase 3:** OPEN / FAIL.

## v0.4.4 update

- Added spring-driven secondary motion for 37 backpack, strap, pouch, cargo/knee fold and magazine-flap nodes.
- Added a Three.js Object3D adapter that preserves and restores bind quaternions.
- Added a runtime composition wrapper for the existing animation controller.
- Aiming reduces gear sway; crouch/prone/sit reduce motion; frame deltas and angular limits are clamped.
- The spring layer is not full cloth simulation and is not live-renderer validated yet.

## Re-run checks

```bash
npm run test:animation
npm run validate:secondary-motion
node tools/sample_secondary_motion_v044.mjs
python tests/validate_glb_assets.py
python tests/validate_mobile_animation_contract.py
python tests/validate_v04_animation_aliases.py
python tests/test_mobile_hud.py
```

## Key files

- `src/animation/CharacterSecondaryMotion.mjs`
- `tests/js/character_secondary_motion.test.mjs`
- `tests/js/validate_secondary_motion_glb.mjs`
- `docs/CHARACTER_SECONDARY_MOTION_SPEC_v0.4.4.md`
- `reports/CHARACTER_SECONDARY_MOTION_REVIEW_v0.4.4.md`
- `reports/secondary_motion_profile_v0.4.4.csv`
- `screenshots/developer/secondary_motion_v044/gear_spring_response_simulation.png`

## Limitations

No photorealistic production sign-off, Blender `.blend`, live Three.js/WebGL2 animation playback, physical-phone playtest, playable match, or FPS measurement. Do not advance to Phase 4 until the Phase 3 production asset gate passes.
