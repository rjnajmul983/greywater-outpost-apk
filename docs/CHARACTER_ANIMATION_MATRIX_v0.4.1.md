# GREYWATER OUTPOST — Animation Matrix v0.4.1

**Scope:** glTF animation clip inventory for the current world-character and first-person arms candidates. These are engineering animation candidates, not polished motion-capture animation or live runtime proof.

## World Operator A — 46-bone rig / 38 clips

| Clip | Duration | Events | Channels |
|---|---:|---|---:|
| `A_Idle_Combat_v04` | 2.0 s | — | 2 |
| `A_Walk_RifleReady_v04` | 1.05 s | — | 9 |
| `A_Jog_RifleReady_v04` | 0.82 s | — | 9 |
| `A_Sprint_RifleReady_v04` | 0.68 s | — | 9 |
| `A_Walk_Backpedal_v04` | 1.05 s | — | 7 |
| `A_Walk_StrafeLeft_v04` | 1.0 s | — | 8 |
| `A_Walk_StrafeRight_v04` | 1.0 s | — | 8 |
| `A_Crouch_Walk_v04` | 1.0 s | — | 8 |
| `A_Prone_Crawl_v04` | 1.2 s | — | 8 |
| `A_Jump_Air_v04` | 0.55 s | — | 7 |
| `A_Land_v04` | 0.42 s | — | 7 |
| `A_Crouch_Exit_v04` | 0.55 s | — | 6 |
| `A_Prone_Exit_v04` | 0.95 s | — | 5 |
| `A_Sit_Exit_v04` | 0.8 s | — | 8 |
| `A_Weapon_Switch_v04` | 0.72 s | weapon_holster, weapon_equip | 3 |
| `A_Hit_Back_v04` | 0.45 s | — | 4 |
| `A_Crouch_Enter_v04` | 0.55 s | — | 7 |
| `A_Crouch_Idle_v04` | 1.5 s | — | 9 |
| `A_Prone_Enter_v04` | 0.9 s | — | 7 |
| `A_Prone_Idle_v04` | 1.4 s | — | 5 |
| `A_Sit_Enter_v04` | 0.8 s | — | 7 |
| `A_Sit_Idle_v04` | 1.5 s | — | 8 |
| `A_Fall_Forward_v04` | 0.85 s | — | 7 |
| `A_Fall_Backward_v04` | 0.9 s | — | 7 |
| `A_Fall_Left_v04` | 0.85 s | — | 4 |
| `A_Fall_Right_v04` | 0.85 s | — | 4 |
| `A_GetUp_Front_v04` | 1.25 s | — | 7 |
| `A_GetUp_Back_v04` | 1.3 s | — | 7 |
| `A_Aim_Rifle_v04` | 0.35 s | — | 5 |
| `A_Fire_Recoil_v04` | 0.22 s | muzzle_flash | 3 |
| `A_Reload_Tactical_v04` | 1.8 s | mag_release, mag_insert, bolt_release | 3 |
| `A_Reload_Empty_v04` | 2.15 s | mag_release, mag_insert, charging_handle | 3 |
| `A_Grenade_Throw_v04` | 1.15 s | pin_pull, projectile_release | 3 |
| `A_Jump_Land_v04` | 0.65 s | — | 8 |
| `A_Hit_Front_v04` | 0.45 s | — | 4 |
| `A_Hit_Left_v04` | 0.45 s | — | 3 |
| `A_Heal_v04` | 1.5 s | medical_apply | 3 |
| `A_Interact_v04` | 0.9 s | interaction_contact | 2 |

## First-person arms — 29-bone rig / 31 clips

| Clip | Duration | Events | Channels |
|---|---:|---|---:|
| `FP_Idle_WeaponReady_v04` | 1.2 s | — | 2 |
| `FP_ADS_Enter_v04` | 0.32 s | — | 2 |
| `FP_Fire_Recoil_v04` | 0.2 s | muzzle_flash | 2 |
| `FP_Reload_Tactical_v04` | 1.6 s | mag_release, mag_insert, bolt_release | 3 |
| `FP_Reload_Empty_v04` | 1.9 s | mag_release, mag_insert, charging_handle | 2 |
| `FP_Grenade_Throw_v04` | 1.05 s | pin_pull, projectile_release | 2 |
| `FP_Weapon_Switch_v04` | 0.65 s | weapon_holster, weapon_equip | 2 |
| `FP_Walk_Sway_v04` | 1.05 s | — | 2 |
| `FP_Backpedal_Sway_v04` | 1.05 s | — | 2 |
| `FP_StrafeLeft_Sway_v04` | 1.0 s | — | 2 |
| `FP_StrafeRight_Sway_v04` | 1.0 s | — | 2 |
| `FP_Jog_Sway_v04` | 0.82 s | — | 2 |
| `FP_Sprint_Sway_v04` | 0.68 s | — | 2 |
| `FP_Crouch_Walk_v04` | 1.0 s | — | 2 |
| `FP_Prone_Crawl_v04` | 1.2 s | — | 2 |
| `FP_Jump_v04` | 0.55 s | — | 2 |
| `FP_Fall_v04` | 0.85 s | — | 2 |
| `FP_Land_v04` | 0.42 s | — | 2 |
| `FP_Crouch_Enter_v04` | 0.55 s | — | 2 |
| `FP_Crouch_Exit_v04` | 0.55 s | — | 2 |
| `FP_Prone_Enter_v04` | 0.9 s | — | 2 |
| `FP_Prone_Exit_v04` | 0.95 s | — | 2 |
| `FP_Sit_Enter_v04` | 0.8 s | — | 2 |
| `FP_Sit_Exit_v04` | 0.8 s | — | 2 |
| `FP_HitReact_v04` | 0.45 s | — | 2 |
| `FP_GetUp_v04` | 1.25 s | — | 2 |
| `FP_Heal_v04` | 1.5 s | heal_apply | 2 |
| `FP_Interact_v04` | 0.9 s | interaction_contact | 2 |
| `FP_Rifle_Grip_v04` | 0.35 s | — | 10 |
| `FP_Magazine_Manipulation_v04` | 1.15 s | — | 9 |
| `FP_Charging_Handle_v04` | 0.55 s | — | 5 |

## Validation boundaries

- All clips have valid glTF samplers/channels and finite key data.
- CPU skin evaluator samples each clip at three representative times and verifies finite deformed vertices, normalized weights, and bind-pose stability.
- World animation ground-contact sample minimum is checked; current set passes with no negative sampled Z values.
- Actual Three.js AnimationMixer playback, visual deformation, foot locking, hand IK inside the engine, hitbox synchronization and phone performance remain untested.
