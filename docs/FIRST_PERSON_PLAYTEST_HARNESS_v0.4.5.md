# First-Person Mobile Playtest Harness — v0.4.5

This is an internal smoke-test tool, not the production 3D game.

## Run

From the project root:

```bash
python -m http.server 8765
```

Open `tools/first_person_playtest/` in a browser. For automated test, run:

```bash
python tools/first_person_playtest/run_playtest.py
```

The automated run uses Chromium mobile emulation and Playwright CDP touch events. In the current environment, direct local URL navigation is blocked by administrator policy, so the test runner loads the same HTML/CSS/JS inline into `about:blank`.

## Touch controls

- Left virtual joystick: move.
- Right look area: rotate first-person view.
- Fire: shoot / reduce ammunition.
- Aim: narrow field of view.
- Reload: restore magazine from reserve.
- Grenade: throw G-01 test grenade.
- Jump, crouch, prone, sprint: state/input smoke tests.

## Verified run

See `reports/MOBILE_FIRST_PERSON_PLAYTEST_v0.4.5.json` and screenshots:

- `screenshots/gameplay/GWO_v045_first_person_mobile_combat.png`
- `screenshots/gameplay/GWO_v045_first_person_mobile_playtest.png`

The harness uses temporary greybox geometry and a Canvas2D raycaster. It does not contain the production 3D GLB character, final PBR environment, complete battle royale systems, or final animation runtime. The screenshots are real browser captures after Playwright touch interaction, but must not be represented as final-game screenshots.
