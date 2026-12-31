import { AuthoritativeMatchSimulation, SERVER_DT, SERVER_TICK_HZ } from '../../src/network/authoritative-simulation.mjs';
import { parseClientMessage, validateJoinRequest, MAX_PLAYERS_PER_ROOM } from '../../src/network/protocol.mjs';

const MAX_VIOLATIONS = 8;

export class MatchRoom {
  constructor(state, env) {
    this.state = state; this.env = env; this.sim = new AuthoritativeMatchSimulation({ maxPlayers: MAX_PLAYERS_PER_ROOM });
    this.roomId = null; this.timer = null; this.dirtyTicks = 0; this.persisting = false;
    this.ready = this.restore();
  }
  async restore() {
    const saved = await this.state.storage.get('match-state');
    if (saved) { this.roomId = saved.roomId; this.sim = AuthoritativeMatchSimulation.fromJSON(saved.sim); }
    // If the Durable Object is re-created while hibernatable sockets remain open,
    // resume the authoritative tick loop from persisted room state.
    if (this.state.getWebSockets().length > 0 && this.sim.phase === 'running') this.startLoop();
  }
  async persist() {
    if (this.persisting) return;
    this.persisting = true;
    try { await this.state.storage.put('match-state', { roomId: this.roomId, sim: this.sim.toJSON() }); }
    finally { this.persisting = false; }
  }
  async fetch(request) {
    await this.ready;
    const url = new URL(request.url);
    if (url.pathname === '/create' && request.method === 'POST') {
      const data = await request.json(); this.roomId = data.roomId;
      this.sim = new AuthoritativeMatchSimulation({ maxPlayers: Math.min(MAX_PLAYERS_PER_ROOM, Math.max(2, data.maxPlayers || 8)) });
      await this.persist(); return new Response('created', { status: 201 });
    }
    if (url.pathname === '/ws') return this.upgrade(request, url);
    return new Response('not found', { status: 404 });
  }
  upgrade(request, url) {
    const join = validateJoinRequest(url.toString(), this.roomId || '');
    if (!join.ok) return new Response(join.reason, { status: 400 });
    const origin = request.headers.get('Origin');
    if (this.env.ALLOWED_ORIGIN && origin !== this.env.ALLOWED_ORIGIN) return new Response('origin_not_allowed', { status: 403 });
    if (this.sim.players.size >= this.sim.maxPlayers && !this.sim.players.has(join.playerId)) return new Response('room_full', { status: 409 });
    const pair = new WebSocketPair(); const client = pair[0]; const server = pair[1];
    const added = this.sim.addPlayer(join.playerId);
    if (!added.ok) return new Response(added.reason, { status: 409 });
    this.state.acceptWebSocket(server);
    server.serializeAttachment({ playerId: join.playerId, violations: 0 });
    server.send(JSON.stringify({ type: 'welcome', protocol: 1, playerId: join.playerId, tickHz: SERVER_TICK_HZ, snapshot: this.sim.snapshot() }));
    this.broadcast({ type: 'player_joined', playerId: join.playerId });
    if (this.sim.phase === 'running') this.startLoop(); void this.persist();
    return new Response(null, { status: 101, webSocket: client });
  }
  startLoop() {
    if (this.timer !== null) return;
    this.timer = setInterval(() => {
      this.sim.step(SERVER_DT); this.broadcast({ type: 'snapshot', ...this.sim.snapshot() });
      if (++this.dirtyTicks >= 100) { this.dirtyTicks = 0; void this.persist(); }
      if (this.state.getWebSockets().length === 0 || this.sim.phase !== 'running') { clearInterval(this.timer); this.timer = null; void this.persist(); }
    }, 1000 / SERVER_TICK_HZ);
  }
  broadcast(message) {
    const payload = JSON.stringify(message);
    for (const ws of this.state.getWebSockets()) {
      try { ws.send(payload); } catch { /* close handler removes stale socket */ }
    }
  }
  violation(ws, reason) {
    const a = ws.deserializeAttachment?.() || {};
    a.violations = (a.violations || 0) + 1; ws.serializeAttachment?.(a);
    try { ws.send(JSON.stringify({ type: 'protocol_error', reason })); } catch {}
    if (a.violations >= MAX_VIOLATIONS) ws.close(1008, 'protocol_violation');
  }
  webSocketMessage(ws, raw) {
    const parsed = parseClientMessage(raw);
    if (!parsed.ok) return this.violation(ws, parsed.reason);
    if (parsed.message.type === 'ping') { ws.send(JSON.stringify({ type: 'pong', nonce: parsed.message.nonce, tick: this.sim.tick })); return; }
    const attachment = ws.deserializeAttachment?.() || {};
    if (!this.sim.submitInput(attachment.playerId, parsed.message.input)) return this.violation(ws, 'invalid_or_stale_input');
  }
  webSocketClose(ws) { this.removeSocket(ws); }
  webSocketError(ws) { this.removeSocket(ws); }
  removeSocket(ws) {
    const attachment = ws.deserializeAttachment?.() || {};
    if (attachment.playerId) { this.sim.removePlayer(attachment.playerId); this.broadcast({ type: 'player_left', playerId: attachment.playerId }); if (this.sim.phase !== 'running' && this.timer !== null) { clearInterval(this.timer); this.timer = null; } void this.persist(); }
  }
}
