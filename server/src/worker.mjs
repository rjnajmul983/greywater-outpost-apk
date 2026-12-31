import { MatchRoom } from './match-room.mjs';

const json = (data, status = 200, extra = {}) => new Response(JSON.stringify(data), {
  status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...extra },
});

export { MatchRoom };

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const cors = { 'access-control-allow-origin': env.ALLOWED_ORIGIN || '*', 'access-control-allow-methods': 'GET,POST,OPTIONS', 'access-control-allow-headers': 'content-type,authorization', 'vary': 'Origin' };
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors });
    if (url.pathname === '/health') return json({ ok: true, service: 'greywater-outpost-match', protocol: 1, mode: 'server-ready-scaffold' }, 200, cors);

    if (url.pathname === '/api/rooms' && request.method === 'POST') {
      if (!env.MATCH_ROOMS) return json({ error: 'durable_object_binding_missing' }, 503, cors);
      let body = {};
      try { body = await request.json(); } catch { return json({ error: 'invalid_json' }, 400, cors); }
      const maxPlayers = Number.isInteger(body.maxPlayers) ? Math.max(2, Math.min(8, body.maxPlayers)) : 8;
      const roomId = crypto.randomUUID().replaceAll('-', '');
      const id = env.MATCH_ROOMS.idFromName(roomId);
      const stub = env.MATCH_ROOMS.get(id);
      const init = await stub.fetch('https://match.internal/create', {
        method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ roomId, maxPlayers }),
      });
      if (!init.ok) return json({ error: 'room_create_failed' }, 503, cors);
      const wsProto = url.protocol === 'https:' ? 'wss:' : 'ws:';
      return json({ roomId, maxPlayers, protocol: 1, websocketUrl: `${wsProto}//${url.host}/api/rooms/${roomId}/ws`, status: 'waiting' }, 201, cors);
    }

    const roomMatch = url.pathname.match(/^\/api\/rooms\/([a-zA-Z0-9_-]{12,64})\/ws$/);
    if (roomMatch && request.method === 'GET') {
      if (!env.MATCH_ROOMS) return json({ error: 'durable_object_binding_missing' }, 503, cors);
      if (request.headers.get('Upgrade')?.toLowerCase() !== 'websocket') return json({ error: 'websocket_upgrade_required' }, 426, cors);
      const id = env.MATCH_ROOMS.idFromName(roomMatch[1]);
      const forwarded = new Request(new URL('/ws' + url.search, request.url), request);
      return env.MATCH_ROOMS.get(id).fetch(forwarded);
    }

    if (url.pathname.startsWith('/assets/') && request.method === 'GET') {
      if (!env.GWO_ASSETS) return json({ error: 'asset_bucket_not_configured' }, 503, cors);
      const key = decodeURIComponent(url.pathname.slice('/assets/'.length));
      if (!key || key.includes('..')) return json({ error: 'invalid_asset_key' }, 400, cors);
      const object = await env.GWO_ASSETS.get(key);
      if (!object) return json({ error: 'asset_not_found' }, 404, cors);
      const headers = new Headers(); object.writeHttpMetadata(headers);
      headers.set('etag', object.httpEtag); headers.set('cache-control', 'public, max-age=31536000, immutable');
      headers.set('access-control-allow-origin', env.ALLOWED_ORIGIN || '*'); headers.set('vary', 'Origin');
      return new Response(object.body, { headers });
    }
    return json({ error: 'not_found' }, 404, cors);
  },
};
