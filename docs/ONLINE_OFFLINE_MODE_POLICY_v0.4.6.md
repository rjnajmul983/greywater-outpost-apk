# Online / Offline Mode Policy — v0.4.6

- Product requirement: Offline AI and future Online Friends are both first-class modes.
- Mobile landscape only; touch-first controls; first-person camera only.
- Offline mode must boot and play without an account or network.
- Online mode uses Cloudflare Workers + Durable Objects for authoritative match state and R2 for versioned assets.
- The server architecture is being prepared now, but live multiplayer is not enabled until authentication, security, client integration and network testing are complete.
- Offline AI must not be removed when online support arrives.
