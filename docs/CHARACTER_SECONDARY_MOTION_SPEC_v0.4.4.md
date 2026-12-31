# GREYWATER OUTPOST — Character Gear Secondary Motion v0.4.4

**Target:** mobile phones only, landscape, touch-first browser/PWA.  
**Gameplay camera:** first-person only.  
**Phase 3 gate:** OPEN / FAIL.

## Purpose

Add restrained inertial follow-through to rigid tactical gear nodes that are separate from the character's animated skeleton tracks. This is intended to reduce the static, toy-like appearance of straps, pouches, pack flaps and loose cloth panels during acceleration, sprinting, aiming, impacts and stance changes.

## Implemented groups

| Group | Nodes | Motion intent |
|---|---:|---|
| Backpack | 3 | Low-amplitude lag and recovery |
| Shoulder/compression/cummerbund straps | 8 | Small elastic follow-through |
| Side/belt/tourniquet pouches | 7 | Damped inertial sway |
| Cargo/knee cloth folds | 14 | Slightly softer follow-through |
| Magazine pouch flaps | 5 | Stiffer, very small motion |
| **Total** | **37** | |

## Runtime contract

`CharacterSecondaryMotion.update(dt, input)` accepts:

- `velocity: {x, y}` in metres per second;
- `acceleration: {x, y, z}` in metres per second squared;
- `gait`: `idle`, `walk`, `jog`, `sprint`, `crouch-walk`, `crawl`, etc.;
- `stance`: `stand`, `crouch`, `prone`, or `sit`;
- `grounded`, `recoil`, `impact`, `aimWeight`.

The returned snapshot contains bounded XYZ local rotation offsets by node name. `ThreeGearSecondaryMotionAdapter` traverses the loaded Object3D tree, caches each matching node's bind quaternion, composes the spring delta, and can restore the cached bind quaternion.

`CharacterAnimationRuntime` combines the existing logical `CharacterAnimationController` snapshot with the spring layer. It remains an adapter boundary; the project has not yet validated the complete path in a live Three.js/WebGL2 browser runtime.

## Mobile budget safeguards

- Fixed spring integration step: 1/120 s.
- Maximum substeps: 8 per update.
- Input frame delta clamped to 50 ms.
- Per-axis rotations and angular velocities are clamped.
- No per-frame allocations in the inner spring update loop except the output snapshot.
- No GPU cloth, soft-body, or particle simulation is used here.

## Validation

- 37/37 target node names exist in the v0.4.3 Operator GLB.
- 0 target nodes overlap any of the 38 authored GLB animation channel targets.
- Automated tests cover idle settling, bounded sprint response, prone damping, ADS damping, frame hitch clamping, reset, Three adapter apply/restore and runtime composition.
- Node test suite: 40/40 PASS.

## Limitations

This layer rotates separate rigid gear objects; it does not deform straps as continuous cloth, simulate buckles, or solve collisions against the torso. Visual correctness of pivot placement and parent-space rotations must be checked in live Three.js and on physical mobile hardware. The simulation plot is not gameplay evidence. This does not make the character photorealistic and does not pass Phase 3.
