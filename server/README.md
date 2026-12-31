# Cloudflare match server scaffold

This folder contains the first server-ready multiplayer scaffold for GREYWATER OUTPOST.

## Local logic tests

From the project root:

```bash
node --test server/test/*.test.mjs
```

## Cloudflare resources required later

- Workers project
- SQLite-backed Durable Objects enabled
- R2 bucket named `greywater-outpost-assets`
- Pages frontend origin (update `ALLOWED_ORIGIN` in `wrangler.toml`)
- Authentication and invite-token secrets (not included in this scaffold)

## Deployment is intentionally not performed

No Cloudflare credentials or account resources are available in this development environment. `wrangler` is not installed. Do not treat this as a live server or expose it publicly: authentication, signed invites, rate limiting and reconnect protection must be added first.

The first target is a small 2–8 player private room. The server owns movement, ammo, health, hit resolution and elimination. Clients send input intent only.
