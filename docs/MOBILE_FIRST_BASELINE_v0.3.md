# GREYWATER OUTPOST — Mobile-first design amendment v0.3

This amendment supersedes desktop/mouse/keyboard, 1080p desktop and third-person gameplay references in earlier design documents. Target: phone-only landscape touch browser/PWA, offline five-AI battle royale first. First-person camera remains mandatory; external camera is development-only. Existing 300m map scope is unchanged until profiling proves a change necessary.

## Art gate
- Primary concept: `assets/references/Operator_A_primary_concept.png`; secondary: `Operator_A_secondary_concept.png`. Both are generated visual targets, not 3D meshes or gameplay evidence. Use primary for silhouette, equipment, colors and clothing; secondary only for material/pose study. Do not mix differing faces/equipment without an art decision.
- Reconstruct human anatomy, face, gloves, cloth folds, equipment and boots from reference; sculpt high-poly, retopologize, UV, bake maps, rig, skin, export LODs. No primitive final art. Reference similarity, realistic silhouette and deformation must be checked on front/back/left/right/three-quarter and close-up.
- Separate first-person arms and fictional weapon viewmodel. Require two-hand contact, articulated fingers, prop sockets, matching animation events, no intersection or clipping. Concept images are not proof of model fidelity.

## Animation contract
World: idle breathing, armed ready/low ready, walk forward/back/strafe/diagonal, jog, sprint, start/stop/turn/pivot, crouch enter/idle/walk/exit, prone enter/idle/crawl/turn/exit, sit enter/idle/exit, lean, jump anticipation/air/land, stumble, fall forward/back/side, recover/get up, hit reactions, elimination, aim, fire, reload variants, switch, grenade equip/throw/recover, interact, loot, heal, vault, climb, doors, equipment motion. Each posture needs compatible directional movement and action overlays. First-person: synchronized camera height, arms, hands, prop movement, sway, ADS, reload, transitions, and all visible interaction motions. Sitting is an interaction/rest posture, not a replacement for crouch.

Animation runtime requirements: state machine with interruptible transitions, locomotion blend tree, additive recoil/breathing, upper/lower-body masks, foot IK and terrain alignment, hand IK, foot locking, pelvis compensation, aim offsets, collision-aware camera, stance collider changes, animation events and deterministic action timing. Ragdoll is optional until verified. Test 30/60 Hz, repeated transitions, interrupted actions, weapon changes, wall/ground contact and mobile frame pacing. Candidate GLBs have 33 world and 31 FP pose clips; this is only partial coverage, not final animation. No motion capture or runtime animation mixer has been validated.

## Mobile controls
- Left thumb floating/fixed joystick, sprint, right thumb drag look, fire, ADS, reload, jump, crouch, prone, grenade, interact, heal and weapon slots. Simultaneous movement/look/fire must work. Pointer IDs, cancel and capture-loss handling required.
- Minimal transparent HUD, compass, map, ammo, health, zone and match status; reserve center for visibility. At least 44 CSS px touch targets in supported landscape sizes, safe-area awareness. Prototype has sensitivity/opacity; production needs configurable positions/sizes, left-hand preset, optional gyro, separate ADS sensitivity, hold/toggle modes, persistent settings, haptics where supported and accessibility controls. Physical-phone comfort test mandatory.
- No desktop keyboard/mouse required. Landscape orientation prompt where orientation lock unsupported. Test Android Chrome and iOS Safari on physical phones, thermal behavior, touch latency, interruptions, memory and offline storage.

## Mobile performance targets (not measured)
30 FPS sustained baseline on a representative mid-range phone; 60 FPS optional high tier on capable phones. Device selection not yet confirmed. Adaptive resolution, compressed textures, instancing, LOD, bounded particles, memory budgets, scalable shadows and staged asset downloads. Actual device measurements required before release. Browser GPU and PWA limits must be respected.

## Current gate
Phase 2 amendment drafted and standalone HUD tested; Phase 3 remains OPEN / FAIL. Do not start map/gameplay implementation as if production assets passed. No playable build or in-game screenshot exists. No background work is scheduled.

## v0.4.1 character/weapon engineering update

- New world character candidate: 46-bone weighted glTF rig with 38 clips; separate FP arms candidate: 29-bone rig with 31 clips.
- Finger proximal/distal joints added. FP upperarm/forearm sleeve vertices blend across adjacent bones; rigid gear remains a known limitation.
- Kestrel C1 and Longview DMR FP viewmodels use grip-centered local origins and named support-hand/muzzle/optic/magazine sockets.
- Engine-independent two-bone support-hand IK and exact weapon grip profile validation added. Socket-to-left-hand bind alignment error is approximately 0.45 mm.
- Mobile texture payloads use compressed basecolor/normal maps in GLB. Candidate model sizes: world character ~7.18 MB, FP arms ~1.58 MB, each FP weapon ~0.98 MB.
- This remains a procedural engineering candidate, not photoreal final art. No Blender source, live Three.js/WebGL2 playback, physical-phone playtest or FPS result exists. Phase 3 remains OPEN / FAIL.
