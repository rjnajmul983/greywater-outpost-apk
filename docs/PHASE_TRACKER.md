# GREYWATER OUTPOST — Master Phase Tracker

**Product target:** Mobile phones only · Landscape · First-person only · Browser/PWA + Android APK · Offline AI first, Cloudflare Online Friends later.

## Delivery policy
The photorealistic art pass continues in parallel. It is no longer allowed to block implementation of the playable mobile alpha. Candidate assets may be used in the first installable alpha, with known defects recorded for post-install updates. Never describe candidate art as photorealistic or an untested build as passed.

| Phase | Current status | Evidence / next gate |
|---|---|---|
| 1 — GDD | Baseline recorded | First-person, mobile-only and offline/online direction recorded |
| 2 — Mobile visual/UI | Alpha HUD implemented | Landscape touch controls, minimap, health/ammo/utility HUD; physical-device comfort test pending |
| 3 — Original 3D assets and animation | **IN PROGRESS — parallel polish** | GLB assets and animation clips integrated as candidates; visual defects and corrupted Blender artifact remain; no longer blocks gameplay |
| 4 — First map | **ALPHA IMPLEMENTED** | 300m terrain, compound buildings, woodland props, loot points and basic collision bounds; runtime visual/collision test pending |
| 5 — First-person movement/camera | **ALPHA IMPLEMENTED** | Touch joystick/look, walk, sprint, crouch, prone, sit, jump, ADS camera zoom and first-person arms; runtime test pending |
| 6 — Weapons/grenade | **ALPHA IMPLEMENTED** | Kestrel/Longview, ammo, reload, recoil clip, weapon switch, grenade projectile/explosion; runtime test pending |
| 7 — AI opponents | **ALPHA IMPLEMENTED** | Five bots with patrol, pursuit, combat, reload and safe-zone movement; navigation and AI-vs-AI combat are future improvements |
| 8 — Battle Royale match | **ALPHA IMPLEMENTED** | Start/restart, health, ammo, loot, safe-zone shrink/damage, eliminations, victory/defeat; balance and end-to-end playtest pending |
| 9 — Graphics/audio/VFX | **PARTIAL** | Lighting, fog, terrain, minimap, muzzle flash and explosion visuals; spatial audio, particles and performance tuning remain |
| 10 — QA/optimization | **CODE TESTS PASS; RUNTIME QA PENDING** | 61/61 Node tests and asset validators pass; WebGL browser and physical-phone tests not yet run |
| 11 — Website/PWA/Android | **BUILD PIPELINE ADDED; APK PENDING** | Vite build, service worker, offline asset pack, Capacitor wrapper and GitHub Actions APK workflow added; workflow must run in GitHub |
| 12 — Online multiplayer | **SERVER SCAFFOLD ONLY** | Existing Worker + Durable Object + R2 template and server tests; no deployment, auth/invites or live friend match |

## v0.5.0 alpha implementation
- Added a Three.js first-person runtime entry point.
- Added the 300m Greywater terrain and GLB environment placements.
- Added five offline AI actors and a deterministic battle-royale rules module.
- Added mobile joystick, look zone, fire, ADS, reload, sprint, jump, crouch, prone, sit, stand, grenade, weapon switch, loot and heal controls.
- Added two weapons, first-person arms, ammunition, grenade projectile and explosion.
- Added safe-zone shrink/damage, minimap, elimination count, victory/defeat and restart.
- Added PWA manifest/service worker and a storage-quota-aware offline asset-pack downloader.
- Added Capacitor configuration and a GitHub Actions debug-APK + PWA build workflow.
- Added isolated Blender review scene cameras so environment prototypes no longer occlude the character renders.

## Known limitations before calling this a stable release
- The new Three.js runtime has not been built or launched in a browser in this environment because npm package installation is unavailable here.
- The APK workflow has not yet been run; no APK is claimed.
- Current player collision uses simple building bounds, not Rapier 3D.
- AI uses simple pursuit/patrol steering, not navmesh/behaviour-tree cover tactics or AI-vs-AI combat.
- Weapon/arms positioning and GLB axis alignment need visual tuning in the actual WebGL runtime.
- Player full-body animation is not rendered (gameplay remains first-person); AI world character clips are selected by state, but runtime blending needs visual QA.
- No spatial audio, server deployment, authentication, signed room invitations or live multiplayer test.
- The latest uploaded Blender artifact ZIP had corrupt `.blend`, Back and Face Close-up entries; four PNG renders were recovered. The new isolated review workflow must be run to produce a clean artifact.

## Acceptance policy
A build may be called an **installable alpha** only after the GitHub mobile APK workflow produces a non-empty APK artifact. A build may be called **playtested** only after actual gameplay interactions and screenshots from that build are recorded. A stable release requires physical-phone testing and the remaining critical defects to be fixed.
