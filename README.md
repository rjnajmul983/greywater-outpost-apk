# GREYWATER OUTPOST — Mobile First-Person Battle Royale

**Platform:** Mobile phones only · Landscape · Browser/PWA  
**Perspective:** First-person only  
**Modes:** Offline AI plus future Online Friends (Cloudflare)

## Current build

See `docs/PHASE_TRACKER.md` for the honest phase status. Phase 3 is still open and has not passed the photorealistic production gate. This repository contains asset candidates, animation logic, QA tools, a mobile touch greybox harness, and the first Cloudflare multiplayer server scaffold. It is not yet a complete playable 3D battle royale.

## Tests

```bash
npm run test:all
python tests/validate_glb_assets.py
python tests/validate_character_v046_multiview_face.py
```

## Screenshots

- `screenshots/developer/character_v046/face_only_v046_five_angle_contact.jpg` — actual offline VTK render of the v0.4.6 head mesh.
- `screenshots/developer/character_v046/operator_v046_multiview_face_contact_sheet.jpg` — actual offline VTK full-character views.
- `screenshots/developer/character_v046/CLOUDFLARE_ONLINE_ARCHITECTURE_v046.png` — online/offline architecture diagram.
- `screenshots/gameplay/GWO_v046_touch_harness_combat.png` — actual Chromium mobile-emulation touch smoke-test screenshot from the Canvas2D greybox harness, not the production 3D game.

## Cloudflare scaffold

The first server scaffold is under `server/`. It uses a Worker router, a Durable Object per room, a 20 Hz authoritative simulation, and an R2 binding template. It has not been deployed. Authentication, invite tokens, abuse controls, reconnect support, production client reconciliation and live multi-device testing remain required before a friends beta. See `docs/CLOUDFLARE_MULTIPLAYER_ARCHITECTURE_v0.4.6.md`.

## Do not skip quality gates

Never report photoreal quality, a passed phase, production gameplay, deployed multiplayer, physical-device FPS, or live online play unless actual evidence is recorded in the reports and screenshots.

## GitHub Actions

`.github/workflows/quality-gate.yml` runs the Node animation/IK/network suite and Python GLB/texture/face validators on pushes, pull requests and manual runs. This workflow does not deploy Cloudflare or publish an online room.

## Blender review from GitHub (phone-friendly)

The `Blender artist review scene` GitHub Actions workflow installs Blender on a hosted runner, imports the current GLB candidates, creates an editable `.blend` review scene and captures real Blender renders. From GitHub mobile, open **Actions → Blender artist review scene → Run workflow**, then download the workflow artifact. This only creates an editable inspection scene and renders; it does not automatically turn procedural models into photoreal artist sculpts or pass Phase 3.
