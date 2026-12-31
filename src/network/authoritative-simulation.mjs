/** Deterministic 20 Hz authoritative match simulation. No client-supplied transforms are accepted. */
export const SERVER_TICK_HZ = 20;
export const SERVER_DT = 1 / SERVER_TICK_HZ;
export const WORLD_LIMIT = 150;

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const norm2 = (x, z) => { const m = Math.hypot(x, z); return m > 1 ? [x / m, z / m] : [x, z]; };

export function createPlayer(id, spawn = { x: 0, z: 0 }) {
  return {
    id, x: Number(spawn.x) || 0, y: 0, z: Number(spawn.z) || 0,
    vx: 0, vz: 0, yaw: 0, pitch: 0, health: 100, alive: true,
    ammo: 30, reserve: 120, grenades: 2, crouched: false, prone: false,
    lastSeq: -1, fireCooldown: 0, reloadRemaining: 0, grenadeCooldown: 0,
    kills: 0, lastInput: null,
  };
}

export class AuthoritativeMatchSimulation {
  constructor({ maxPlayers = 8, seed = 20261231 } = {}) {
    this.maxPlayers = maxPlayers; this.seed = seed >>> 0; this.tick = 0;
    this.players = new Map(); this.events = []; this.phase = 'waiting';
  }
  addPlayer(id, spawn) {
    if (this.players.has(id)) return { ok: true, player: this.players.get(id), resumed: true };
    if (this.players.size >= this.maxPlayers) return { ok: false, reason: 'room_full' };
    const i = this.players.size;
    const angle = (i / Math.max(1, this.maxPlayers)) * Math.PI * 2;
    const p = createPlayer(id, spawn ?? { x: Math.cos(angle) * 5, z: Math.sin(angle) * 5 });
    this.players.set(id, p); this.events.push({ type: 'player_joined', playerId: id });
    if (this.players.size >= 2) this.phase = 'running';
    return { ok: true, player: p, resumed: false };
  }
  removePlayer(id) {
    if (!this.players.delete(id)) return false;
    this.events.push({ type: 'player_left', playerId: id });
    if (this.players.size < 2 && this.phase === 'running') this.phase = 'waiting';
    return true;
  }
  submitInput(id, input) {
    const p = this.players.get(id);
    if (!p || !p.alive || !input || !Number.isSafeInteger(input.seq) || input.seq <= p.lastSeq) return false;
    p.lastSeq = input.seq;
    const reloadPressed = input.reload === true && p.lastInput?.reload !== true;
    const grenadePressed = input.grenade === true && p.lastInput?.grenade !== true;
    // Yaw is angle-limited per tick to prevent teleport-like camera snaps.
    const yawDelta = Math.atan2(Math.sin(input.yaw - p.yaw), Math.cos(input.yaw - p.yaw));
    p.yaw += clamp(yawDelta, -0.22, 0.22);
    p.pitch = clamp(input.pitch, -1.35, 1.35);
    p.lastInput = { ...input, reloadPressed, grenadePressed, yaw: p.yaw, pitch: p.pitch };
    return true;
  }
  step(dt = SERVER_DT) {
    dt = clamp(dt, 0, 0.05); this.tick++; this.events = [];
    for (const p of this.players.values()) {
      if (!p.alive || !p.lastInput) continue;
      const i = p.lastInput;
      p.crouched = !!i.crouch; p.prone = !!i.prone;
      let [mx, my] = norm2(i.moveX || 0, i.moveY || 0);
      const speed = p.prone ? 0.65 : p.crouched ? 1.55 : i.sprint ? 5.4 : 3.25;
      const forwardX = Math.sin(p.yaw), forwardZ = -Math.cos(p.yaw);
      const rightX = Math.cos(p.yaw), rightZ = Math.sin(p.yaw);
      const targetVX = (rightX * mx + forwardX * my) * speed;
      const targetVZ = (rightZ * mx + forwardZ * my) * speed;
      const accel = (Math.abs(mx) + Math.abs(my)) > 0.01 ? 17 : 12;
      p.vx += clamp(targetVX - p.vx, -accel * dt, accel * dt);
      p.vz += clamp(targetVZ - p.vz, -accel * dt, accel * dt);
      p.x = clamp(p.x + p.vx * dt, -WORLD_LIMIT, WORLD_LIMIT);
      p.z = clamp(p.z + p.vz * dt, -WORLD_LIMIT, WORLD_LIMIT);
      p.fireCooldown = Math.max(0, p.fireCooldown - dt);
      p.grenadeCooldown = Math.max(0, p.grenadeCooldown - dt);
      if (p.reloadRemaining > 0) {
        p.reloadRemaining = Math.max(0, p.reloadRemaining - dt);
        if (p.reloadRemaining === 0) {
          const take = Math.min(30 - p.ammo, p.reserve); p.ammo += take; p.reserve -= take;
          this.events.push({ type: 'reload_complete', playerId: p.id });
        }
      } else if (i.reloadPressed && p.ammo < 30 && p.reserve > 0) {
        p.reloadRemaining = 1.75; this.events.push({ type: 'reload_started', playerId: p.id });
      }
      if (i.grenadePressed && p.grenades > 0 && p.grenadeCooldown <= 0) {
        p.grenades--; p.grenadeCooldown = 1.0;
        this.events.push({ type: 'grenade_thrown', playerId: p.id, x: p.x, z: p.z, yaw: p.yaw });
      }
      if (i.fire && p.reloadRemaining <= 0 && p.fireCooldown <= 0 && p.ammo > 0) {
        p.ammo--; p.fireCooldown = 0.105;
        const hit = this.resolveShot(p);
        this.events.push({ type: 'shot', playerId: p.id, hitPlayerId: hit?.id ?? null });
        if (hit) {
          hit.health = Math.max(0, hit.health - 34);
          this.events.push({ type: 'damage', playerId: hit.id, by: p.id, amount: 34, health: hit.health });
          if (hit.health === 0) { hit.alive = false; p.kills++; this.events.push({ type: 'elimination', playerId: hit.id, by: p.id }); }
        }
      }
    }
  }
  resolveShot(shooter) {
    const cp = Math.cos(shooter.pitch), dir = [Math.sin(shooter.yaw) * cp, Math.sin(shooter.pitch), -Math.cos(shooter.yaw) * cp];
    let best = null, bestT = 90;
    const ox = shooter.x, oy = 1.45, oz = shooter.z;
    for (const target of this.players.values()) {
      if (target.id === shooter.id || !target.alive) continue;
      const tx = target.x - ox, ty = 1.0 - oy, tz = target.z - oz;
      const t = tx * dir[0] + ty * dir[1] + tz * dir[2];
      if (t <= 0 || t >= bestT) continue;
      const dx = tx - dir[0] * t, dy = ty - dir[1] * t, dz = tz - dir[2] * t;
      if (Math.hypot(dx, dy, dz) <= 0.48) { best = target; bestT = t; }
    }
    return best;
  }
  snapshot() {
    return { v: 1, tick: this.tick, phase: this.phase, players: [...this.players.values()].map(p => ({
      id: p.id, x: p.x, y: p.y, z: p.z, vx: p.vx, vz: p.vz, yaw: p.yaw, pitch: p.pitch,
      health: p.health, alive: p.alive, ammo: p.ammo, reserve: p.reserve, grenades: p.grenades,
      crouched: p.crouched, prone: p.prone, kills: p.kills,
    })), events: this.events.slice() };
  }
  toJSON() { return { maxPlayers: this.maxPlayers, seed: this.seed, tick: this.tick, phase: this.phase, players: [...this.players.values()] }; }
  static fromJSON(data) {
    const sim = new AuthoritativeMatchSimulation({ maxPlayers: data?.maxPlayers ?? 8, seed: data?.seed ?? 20261231 });
    sim.tick = data?.tick ?? 0; sim.phase = data?.phase ?? 'waiting';
    for (const p of data?.players ?? []) sim.players.set(p.id, { ...p });
    return sim;
  }
}
