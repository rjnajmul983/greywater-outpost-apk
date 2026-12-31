import test from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/worker.mjs';

test('Worker health endpoint reports scaffold, not live deployment', async () => {
  const r = await worker.fetch(new Request('https://example.test/health'), { ALLOWED_ORIGIN: 'https://game.test' });
  assert.equal(r.status, 200); assert.equal(r.headers.get('access-control-allow-origin'), 'https://game.test');
  const j = await r.json(); assert.equal(j.ok, true); assert.equal(j.mode, 'server-ready-scaffold');
});
test('Worker handles CORS preflight', async () => {
  const r = await worker.fetch(new Request('https://example.test/api/rooms', { method: 'OPTIONS' }), { ALLOWED_ORIGIN: 'https://game.test' });
  assert.equal(r.status, 204); assert.equal(r.headers.get('access-control-allow-methods'), 'GET,POST,OPTIONS');
});
test('Worker refuses room creation without a Durable Object binding', async () => {
  const r = await worker.fetch(new Request('https://example.test/api/rooms', { method: 'POST', headers: {'content-type':'application/json'}, body: '{}' }), {});
  assert.equal(r.status, 503); // missing binding is an environment setup failure, not a false room success
});
test('Worker creates a room through the Durable Object binding and returns a WebSocket URL', async () => {
  let created = null;
  const env = { MATCH_ROOMS: {
    idFromName: name => ({ name }),
    get: id => ({ fetch: async (url, init) => { created = { id: id.name, body: JSON.parse(init.body) }; return new Response('created', { status: 201 }); } }),
  } };
  const r = await worker.fetch(new Request('https://game.example/api/rooms', { method: 'POST', headers: {'content-type':'application/json'}, body: JSON.stringify({ maxPlayers: 6 }) }), env);
  assert.equal(r.status, 201); const body = await r.json();
  assert.equal(body.maxPlayers, 6); assert.match(body.websocketUrl, /^wss:\/\/game\.example\/api\/rooms\//);
  assert.equal(created.body.maxPlayers, 6); assert.equal(created.id, body.roomId);
});
