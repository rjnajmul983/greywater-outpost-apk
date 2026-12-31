/** GREYWATER OUTPOST network protocol v0.4.6.
 * Clients send intent only. Position, health, ammo, hits and match results are server-owned.
 */
export const PROTOCOL_VERSION = 1;
export const MAX_MESSAGE_BYTES = 4096;
export const MAX_PLAYERS_PER_ROOM = 8; // first small multiplayer test target

const finite = (v, fallback = 0) => Number.isFinite(Number(v)) ? Number(v) : fallback;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, finite(v)));

export function parseClientMessage(raw) {
  const text = typeof raw === 'string' ? raw : new TextDecoder().decode(raw);
  if (new TextEncoder().encode(text).byteLength > MAX_MESSAGE_BYTES) return { ok: false, reason: 'message_too_large' };
  let value;
  try { value = JSON.parse(text); } catch { return { ok: false, reason: 'invalid_json' }; }
  if (!value || typeof value !== 'object' || Array.isArray(value)) return { ok: false, reason: 'invalid_message' };
  if (value.v !== PROTOCOL_VERSION) return { ok: false, reason: 'protocol_version_mismatch' };
  if (value.type === 'ping') return { ok: true, message: { type: 'ping', nonce: String(value.nonce ?? '').slice(0, 48) } };
  if (value.type !== 'input') return { ok: false, reason: 'unsupported_message_type' };
  if (!Number.isSafeInteger(value.seq) || value.seq < 0) return { ok: false, reason: 'invalid_sequence' };
  const input = {
    seq: value.seq,
    moveX: clamp(value.moveX, -1, 1),
    moveY: clamp(value.moveY, -1, 1),
    yaw: clamp(value.yaw, -Math.PI * 1000, Math.PI * 1000),
    pitch: clamp(value.pitch, -1.45, 1.45),
    sprint: value.sprint === true,
    crouch: value.crouch === true,
    prone: value.prone === true,
    fire: value.fire === true,
    reload: value.reload === true,
    grenade: value.grenade === true,
  };
  const mag = Math.hypot(input.moveX, input.moveY);
  if (mag > 1) { input.moveX /= mag; input.moveY /= mag; }
  return { ok: true, message: { type: 'input', input } };
}

export function validateJoinRequest(url, roomId) {
  const parsed = new URL(url);
  const playerId = parsed.searchParams.get('playerId') || '';
  if (!/^[a-zA-Z0-9_-]{8,64}$/.test(playerId)) return { ok: false, reason: 'invalid_player_id' };
  if (!/^[a-zA-Z0-9_-]{12,64}$/.test(roomId)) return { ok: false, reason: 'invalid_room_id' };
  return { ok: true, playerId };
}
