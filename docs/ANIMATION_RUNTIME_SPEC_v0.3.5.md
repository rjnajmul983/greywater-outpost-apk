# GREYWATER OUTPOST — Character Animation Runtime v0.3.5

**Target:** phone-only landscape touch browser/PWA. **Gameplay perspective:** first-person only. The complete AI operators remain visible as full-body world characters; the player view uses a separate first-person arms/weapon rig.

## Runtime modules

- `src/animation/CharacterAnimationController.mjs` — engine-independent state selection, stance transitions, locomotion selection, action priority, deterministic action markers, camera bob/sway/recoil signals and animation parameter snapshots.
- `src/animation/ThreeMixerAdapter.mjs` — adapter contract for a supplied Three.js `AnimationMixer`, skinned root and GLTF animation clips. Handles base crossfades, stance-transition crossfades, track-filtered upper-body / first-person overlays, additive clip conversion where supported, and parameter forwarding to IK/camera systems.

The adapter is unit-tested against a mock mixer only. Three.js is not installed in the current environment, so actual AnimationMixer playback and browser rendering have not been validated.

## Locomotion and stance coverage

World candidate clip coverage: armed idle, walk, jog, sprint, backpedal, left/right strafe, crouch idle/walk/enter/exit, prone enter/idle/crawl/exit, sit enter/idle/exit, jump, land, directional falls, directional recovery, stumble, lean, aim, fire, reload, empty reload, weapon switch, grenade throw, interact, heal and hit reaction.

First-person candidate clip coverage: idle, walk, jog, sprint, backpedal, left/right strafe, crouch movement/transitions, prone movement/transitions, sit transitions, jump/land, directional fall/recovery, stumble, lean, ADS enter/exit, fire, reload, empty reload, switch, throw, interact, heal and hit reaction.

## Runtime rules

- Locomotion is in-place; physics owns movement/root displacement. Root motion remains disabled in the adapter. Walk gait exposes a normalized four-way forward/back/left/right blend tree for diagonal touch-joystick input.
- Stance changes use transition clips; the old base locomotion remains active until the transition finishes, then the new stance locomotion becomes the base.
- Action priority prevents reload/switch from replacing a higher-priority throw, fall, landing or hit response. Damage can interrupt get-up. Action/transition instance IDs force the same clip to reset when a shot is retriggered or a stance transition restarts.
- Reload markers: magazine release, magazine insert, chamber, reload finished. Empty reload adds bolt release.
- Grenade markers: pin, projectile release, recovery. The gameplay projectile system must consume the release event; this controller does not spawn projectiles.
- Weapon switch markers: holster, equip, ready. The weapon inventory system must consume these events.
- Upper-body actions use a track mask; first-person actions use arms/weapon tracks. Full-body events (fall, get-up, hit, landing) use a full-body mask.
- Foot IK, hand IK, pelvis compensation, aim weight, recoil, camera bob and weapon sway are emitted as parameters. Actual IK solvers and collision-aware camera integration are not implemented here.

## Candidate asset state

- World Operator A: 43 candidate clips, 558 animation channels, 4,655 keyframes.
- First-person arms: 38 candidate clips, 65 animation channels, 393 keyframes.
- 800 world vertices and 450 first-person sleeve vertices have multiple nonzero bone weights in the current candidate meshes; many other mesh parts remain rigidly weighted.
- Directional fall and get-up pose clips are engineering candidates, not motion capture or production animation.

## Validation completed

- 20 JavaScript unit tests pass: state selection, movement variants, stance transition behavior, action priority, hit/fall/landing interruption, reload/empty-reload markers, grenade markers, aim smoothing, adapter masks and mock mixer blending.
- GLB animation contract: 43/43 world and 38/38 first-person required clips present; 623 channels total; valid key ordering, finite values and normalized rotation quaternions.
- Rig/weight structural validation: 6/6 candidate GLBs pass; Mobile v0.3 world/FP candidates have blended weights on 800/450 vertices respectively.
- CPU skin evaluation: 387 world + 342 first-person sampled poses; finite deformed vertices, bind-pose max error below 0.0000001m, no sampled ground-penetration flags after root-height correction.
- Developer pose renders: 14 selected clip states rendered into 21 views. These are CPU renders of GLB candidates, not gameplay screenshots.
- Mobile HUD regression: simultaneous joystick + fire, look delta, action taps, settings, landscape sizing and 44px touch targets pass in the standalone HUD lab.

## Not passed / not tested

- The character still visibly fails the photorealistic concept reference. Current geometry is simplified/procedural, facial anatomy and equipment detail are insufficient, and the first-person arms remain separated low-detail sleeves/gloves.
- No Blender source `.blend` files or Blender execution are available.
- No motion-capture or hand-polished production animation is available.
- No real Three.js AnimationMixer playback, in-engine deformation, foot locking, terrain IK, hand-to-weapon contact, weapon prop synchronization, ragdoll, collision response or gameplay integration has been tested.
- No playable game exists yet; no real match or physical phone gameplay has been tested; FPS is not measured.

**Gate:** Animation controller logic and GLB structure are partial passes. The Phase 3 art/animation production gate remains FAIL / OPEN. Do not advance to map/gameplay implementation as if this gate passed.
