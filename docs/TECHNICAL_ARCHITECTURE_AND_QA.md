# BR-01 Technical Architecture & QA Baseline

## Preferred architecture
- TypeScript + Vite application shell.
- Three.js renderer adapter (WebGL2 baseline; WebGPU optional).
- Rapier 3D physics adapter after controller/collision validation.
- Blender-authored GLB assets, manifest + content hashes.
- First-person player camera and dedicated arms/weapon viewmodels.
- Full-body AI world characters.
- Separate modules: core, rendering, assets, player, animation, combat, ai, world, match, ui, audio, storage, tests.

## Environment constraint and fallback policy
The active build environment currently has no Blender binary, no cached Three.js/Vite/Rapier packages, and npm registry DNS fails. Playwright and Chromium do work. The fallback must be isolated behind renderer/physics/asset adapters. A native WebGL2 renderer or Python/trimesh GLB generation may be used to make testable progress, but must be labelled as a fallback and must not be falsely described as Three.js/Blender output.

## First-person invariants
1. Gameplay camera remains first-person in all gameplay states.
2. Player foreground uses dedicated arms/hands and weapon viewmodels.
3. AI characters are complete 3D world models.
4. Developer orbit/inspection camera is separate and cannot control gameplay.
5. ADS optic axis and reticle/camera center must align.

## QA evidence
- Playwright browser launch/screenshot smoke test: PASS (640×360 test page).
- Actual game launch/gameplay: NOT RUN (no game exists yet).
- Gameplay screenshots: NONE.
- 60 FPS: NOT MEASURED.
- Blender export: NOT AVAILABLE.
- Production GLB validation: NOT RUN.

## Environment and automation smoke tests (31 Dec 2026)
- `node --check tools/asset_viewer/viewer.js`: PASS.
- Python syntax compilation for asset-generation, turntable-rendering, GLB validation and Blender automation scripts: PASS.
- Playwright 1.57 + Chromium launch and a simple in-memory HTML screenshot: PASS.
- Playwright navigation to the local HTTP project server and `file://` project page: BLOCKED by administrator (`ERR_BLOCKED_BY_ADMINISTRATOR`).
- Headless WebGL2 context: UNAVAILABLE in the tested Chromium configuration.
- Browser asset viewer: source prepared, NOT browser-validated.
- Actual gameplay: NOT RUN; no playable runtime exists yet.

- Rigged GLB structural validation: 4/4 candidate files passed joint/weight/accessor/inverse-bind/animation-channel checks. This does not prove runtime deformation or animation quality.
