# GREYWATER OUTPOST Mobile Alpha v0.5.0

## Player perspective
The actual gameplay camera is first-person. The game never switches to third-person. AI operators use the complete world-character GLB.

## Mobile controls
- Left virtual joystick: move.
- Right look area: rotate camera.
- FIRE: hold to fire.
- ADS: hold to zoom.
- RELOAD, JUMP, RUN, CROUCH, PRONE, STAND, SIT, THROW, SWAP, LOOT and HEAL: touch actions.
- Landscape orientation is required.

## Alpha gameplay
- Offline match with five AI opponents.
- Kestrel C1 and Longview DMR candidate viewmodels.
- Magazine/reserve ammunition, reload and weapon switch.
- Grenade projectile with gravity and radial explosion damage.
- Loot crates with ammunition/medkit pickups.
- Player health and enemy elimination.
- Safe zone shrinks over time and damages players outside it.
- Victory/defeat and restart.

## Visual/runtime scope
Existing v0.4.6 Operator A, first-person arms, weapon and environment GLBs are used. The Blender review script isolates the world character for turntable renders. The art remains a candidate/procedural asset set and is not certified photorealistic.

## Current implementation limitations
- No Rapier physics yet; basic building AABB collision and simple grenade trajectory are used.
- AI uses simple steering and line-of-sight raycast combat, not navmesh/cover behaviour.
- Bots primarily target the player; AI-vs-AI combat is not implemented.
- Spatial audio and production particle effects are not implemented.
- The Three.js runtime, GLB orientation, weapon grip and touch comfort must be visually tested after GitHub build.
- Online Friends is a future mode; the Cloudflare Worker/DO scaffold is not deployed and does not provide public matchmaking yet.

## Build and test
Run `npm install`, `npm run test:all`, `npm run build`. The `mobile-apk.yml` GitHub Action builds the web bundle, creates a Capacitor Android project, assembles a debug APK and uploads both APK and PWA artifacts.

The first installable alpha is accepted only after the GitHub Action succeeds and the APK is installed on a phone. Do not interpret code tests as proof of live gameplay or FPS.
