# GREYWATER OUTPOST — Cloudflare Online Architecture v0.4.6

## Product direction

GREYWATER OUTPOST is **not offline-only**. The game must retain an Offline AI mode and gain an Online Friends/Private Room mode. Both modes use the same gameplay input contract; the online mode sends player intent to a server-authoritative simulation.

## Proposed Cloudflare stack

- **Cloudflare Pages**: mobile-first PWA shell and static client build.
- **Cloudflare Workers**: room creation, WebSocket routing, health endpoint, asset delivery.
- **Durable Objects (SQLite-backed)**: one authoritative room actor per match; owns player transforms, health, ammunition, damage, elimination and match phase.
- **R2**: versioned GLB, texture, audio and map asset delivery; not used as a live database.
- **D1 (later)**: player profiles, progression, friends and persistent match records after identity/auth is designed.
- **Turnstile / rate limits (later)**: abuse protection on room creation and authentication routes.

## Match topology

1. Host creates a private room through `POST /api/rooms`.
2. Worker creates a Durable Object instance by deterministic room ID.
3. Host and friends join the room WebSocket route.
4. Clients send input intent only: movement axes, view direction, stance, fire/reload/grenade buttons and monotonic sequence number.
5. Durable Object advances a fixed 20 Hz simulation and broadcasts authoritative snapshots.
6. Clients interpolate snapshots for rendering; local prediction/reconciliation is a later client integration task.

## Server-owned state

The client must never authoritatively set player position, velocity, health, ammunition, hit results, damage, kills, zone state or match result. The current simulation scaffold enforces that boundary for transforms, health, ammo and hit resolution.

## Current v0.4.6 implementation

- `server/src/worker.mjs`: Worker HTTP routes and room dispatch.
- `server/src/match-room.mjs`: Durable Object WebSocket room actor.
- `server/wrangler.toml`: Durable Object and R2 binding configuration template.
- `src/network/protocol.mjs`: bounded protocol parser and input normalization.
- `src/network/authoritative-simulation.mjs`: deterministic 20 Hz server simulation, movement, ammo, reload, grenade events and server-side hit resolution.
- `src/network/CloudflareRoomTransport.mjs`: browser WebSocket transport abstraction.
- `server/test/network.test.mjs`: Node tests for protocol and authoritative simulation.

## Not yet deployed / not production-ready

- No Cloudflare account, Pages project, Worker, Durable Object namespace or R2 bucket has been provisioned from this environment.
- `wrangler` is not installed and no Cloudflare credentials are available; no deployment or live Internet multiplayer test was performed.
- Authentication, signed invite tokens, room ownership, friend invites, persistent player identity, anti-cheat heuristics, rate limiting, telemetry, rollback/reconciliation and reconnect grace windows are not complete.
- The current room endpoint is a development scaffold and must not be exposed publicly until authentication and abuse controls are implemented.
- First test target is 2–8 players, not 100 players. No load test or latency claim is made.

## Required before a friends beta

1. Configure the final Pages origin and Worker secrets.
2. Add authenticated identity and signed, expiring room invites.
3. Add room owner controls, ready state, match start, disconnect grace and reconnect.
4. Add map collision and authoritative safe-zone simulation.
5. Add server-side weapon spread, recoil parameters, fire cadence, projectile/explosion simulation and anti-cheat checks.
6. Add client prediction/interpolation and packet-loss handling.
7. Run 2-client and 8-client end-to-end tests across real networks and mobile devices.
8. Load-test before increasing room size.

## Offline compatibility

Offline AI remains available without a network connection. The game mode selector should expose `Offline AI` and, when a server endpoint is configured, `Online Friends`. Both feed the same client-side presentation layer; only the authority source differs. No account or server is required for offline play.

## Cloudflare implementation notes

- Durable Objects' WebSocket Hibernation API is used for accepted room sockets. Waiting rooms do not start the 20 Hz tick loop; an active match runs a live fixed-step loop and therefore keeps the room active while gameplay is occurring. See Cloudflare's [Durable Objects WebSocket guidance](https://developers.cloudflare.com/durable-objects/best-practices/websockets/) and [Durable Object state API](https://developers.cloudflare.com/durable-objects/api/state/).
- SQLite-backed Durable Objects are configured with a `new_sqlite_classes` migration; see [Durable Objects rules and storage guidance](https://developers.cloudflare.com/durable-objects/best-practices/rules-of-durable-objects/).
- R2 is bound through Wrangler for large immutable game assets; see [R2 Worker bindings](https://developers.cloudflare.com/workers/runtime-apis/bindings/r2/).
