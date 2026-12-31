# First-Person Weapon Grip & IK Profile v0.4.1

The Kestrel viewmodel origin is centered on the right-hand pistol grip. Its barrel points along local -Y and local +Z is up. The support-hand socket is authored into the weapon model and matched to the left-hand bind pose.

- Right-hand grip local: `[0, 0, 0]`
- Support-hand grip local: `[-0.09599999999999999, -0.24960000014305117, 0.036799997329711925]`
- Muzzle socket local: `[3.291850596984021e-17, -0.5376000001430511, 0.13119999732971194]`
- Optic socket local: `[5.290474181075923e-18, -0.08640000014305116, 0.25119999732971193]`
- Magazine socket local: `[5.094530693212346e-18, -0.08320000014305115, -0.027200002670288076]`
- Weapon root / right-hand socket world: `[0.17, -0.72, -0.07]`
- Calculated support-hand target world: `[0.07400000000000002, -0.9696000001430511, -0.03320000267028808]`
- Left-hand bind world: `[0.074, -0.97, -0.033]`
- Alignment error: **0.000447 m**
- Upper-arm length: 0.352 m; forearm length: 0.426 m
- Reachability: **PASS**

The engine-independent `src/animation/WeaponGripIK.mjs` solves a two-bone arm chain from shoulder to the weapon support socket and clamps unreachable targets rather than producing NaNs. Four direct IK unit tests and one exact Kestrel profile reachability test pass. The result has not yet been applied to a live Three.js Skeleton or visually inspected in gameplay.
