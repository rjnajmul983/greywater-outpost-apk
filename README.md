# GREYWATER OUTPOST — Mobile First-Person Battle Royale

**Platform:** Mobile phones only · Landscape · Browser/PWA + Android APK  
**Perspective:** First-person only  
**Modes:** Offline AI now; Cloudflare Online Friends after server deployment and security work.

## v0.5.0 Mobile Alpha source
This update adds the first Three.js game runtime and a GitHub Actions APK/PWA build pipeline. The alpha includes a 300m terrain, existing GLB environment and character candidates, five offline AI opponents, first-person touch controls, two weapons, reload, grenade, loot, health, shrinking safe zone, minimap, victory/defeat and restart.

**Important:** The runtime and APK pipeline are source-complete but have not yet been built or played in a browser in this environment. Do not call this a passed APK or a stable release until the GitHub workflow produces the APK artifact and it is installed and tested on a phone.

## Build an Android APK from GitHub
1. Upload/merge this project source into the repository's `main` branch.
2. Open **Actions → GREYWATER OUTPOST - Mobile APK and PWA Build**.
3. Press **Run workflow**.
4. When it succeeds, open the run's **Artifacts** section and download `GREYWATER-OUTPOST-Mobile-v0.5.0-debug-apk`.
5. Install the debug APK on an Android phone. Android may ask you to allow installation from the browser/files app.
6. Open the game online once and choose **Download Offline Pack** before trying to play without internet.

The workflow also uploads the built PWA `dist/` directory as a separate artifact.

## Offline installation
- The service worker caches the app shell and bundled JS/CSS.
- Game GLB files are cached on first use.
- Use **Download Offline Pack** in the main menu to cache all required GLB assets.
- The downloader checks available browser storage first; it does not assume unlimited cache space.
- A first launch and successful offline-pack download are required before offline use.

## Development commands
```bash
npm install
npm run dev
npm run test:all
npm run build
```

## Current verified checks
- 61/61 Node tests pass (animation, IK, secondary motion, network and new battle-royale rules tests).
- GLB integrity: 45/45; texture images: 189/189.
- v0.4.6 face structural CPU validator passes; this is not a photorealism claim.
- Blender character-review script now hides environment prototypes during character turntable renders.

## Known alpha limitations
- WebGL runtime and APK still require GitHub Actions build and phone testing.
- Collision is simple AABB bounds, not Rapier 3D.
- AI is basic patrol/pursuit/combat; cover tactics, navmesh and AI-vs-AI combat remain.
- Player arms and weapon transforms need in-game visual alignment QA.
- Spatial audio, full particle systems, physical-device FPS profiling and Cloudflare deployment remain.
- Online Friends is intentionally unavailable until Cloudflare authentication, private-room security and live multi-device tests are complete.

See `docs/PHASE_TRACKER.md` for the honest phase state and `docs/MOBILE_ALPHA_v0.5.0.md` for the alpha scope.
