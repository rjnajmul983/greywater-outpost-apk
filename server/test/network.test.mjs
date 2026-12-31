import test from 'node:test';
import assert from 'node:assert/strict';
import { parseClientMessage, validateJoinRequest } from '../../src/network/protocol.mjs';
import { AuthoritativeMatchSimulation, SERVER_DT } from '../../src/network/authoritative-simulation.mjs';

const msg = (obj) => JSON.stringify({ v: 1, type: 'input', seq: 1, ...obj });

test('protocol clamps and normalizes movement intent', () => {
  const p = parseClientMessage(msg({ moveX: 9, moveY: 9, pitch: 9, yaw: 0 }));
  assert.equal(p.ok, true); assert.ok(p.message.input.moveX <= 1); assert.ok(p.message.input.pitch <= 1.45);
  assert.ok(Math.hypot(p.message.input.moveX, p.message.input.moveY) <= 1.000001);
});
test('protocol rejects malformed, stale-shape and oversized messages', () => {
  assert.equal(parseClientMessage('{bad').ok, false);
  assert.equal(parseClientMessage(JSON.stringify({ v: 9, type: 'input', seq: 1 })).reason, 'protocol_version_mismatch');
  assert.equal(parseClientMessage('x'.repeat(5000)).reason, 'message_too_large');
});
test('join request requires safe player and room identifiers', () => {
  assert.equal(validateJoinRequest('https://x/ws?playerId=player_0001', 'roomidentifier123').ok, true);
  assert.equal(validateJoinRequest('https://x/ws?playerId=bad', 'roomidentifier123').ok, false);
});
test('server owns player transform; client position fields are ignored', () => {
  const sim = new AuthoritativeMatchSimulation(); sim.addPlayer('player_0001', { x: 0, z: 0 });
  const p = sim.players.get('player_0001');
  sim.submitInput(p.id, { seq: 1, moveX: 0, moveY: 1, yaw: 0, pitch: 0, x: 9999, z: 9999, health: 1 });
  sim.step(SERVER_DT); assert.ok(p.z < 0); assert.ok(Math.abs(p.x) < 1); assert.equal(p.health, 100);
});
test('stale input sequence is rejected', () => {
  const sim = new AuthoritativeMatchSimulation(); sim.addPlayer('player_0001');
  const input = { seq: 2, moveX: 0, moveY: 0, yaw: 0, pitch: 0 };
  assert.equal(sim.submitInput('player_0001', input), true);
  assert.equal(sim.submitInput('player_0001', input), false);
});
test('movement simulation is deterministic for identical input streams', () => {
  const a = new AuthoritativeMatchSimulation(), b = new AuthoritativeMatchSimulation();
  for (const s of [a,b]) { s.addPlayer('player_0001', {x:0,z:0}); s.submitInput('player_0001',{seq:1,moveX:.2,moveY:1,yaw:0,pitch:0,sprint:true}); }
  for (let i=0;i<60;i++) { a.step(SERVER_DT); b.step(SERVER_DT); }
  assert.equal(a.players.get('player_0001').x, b.players.get('player_0001').x);
  assert.equal(a.players.get('player_0001').z, b.players.get('player_0001').z);
});
test('reload is edge-triggered and server transfers ammunition', () => {
  const sim = new AuthoritativeMatchSimulation(); sim.addPlayer('player_0001'); const p=sim.players.get('player_0001');
  p.ammo=5; sim.submitInput(p.id,{seq:1,moveX:0,moveY:0,yaw:0,pitch:0,reload:true});
  for(let i=0;i<50;i++) sim.step(SERVER_DT);
  assert.equal(p.ammo,30); assert.equal(p.reserve,95);
  for(let i=0;i<5;i++) sim.step(SERVER_DT);
  assert.equal(p.ammo,30); assert.equal(p.reserve,95);
});
test('server resolves damage, ammo and elimination rather than trusting a client hit claim', () => {
  const sim = new AuthoritativeMatchSimulation(); sim.addPlayer('player_0001',{x:0,z:0}); sim.addPlayer('player_0002',{x:0,z:-8});
  const a=sim.players.get('player_0001'), b=sim.players.get('player_0002');
  sim.submitInput(a.id,{seq:1,moveX:0,moveY:0,yaw:0,pitch:-.056,fire:true,hit:'player_0002'});
  for(let i=0;i<7;i++) sim.step(SERVER_DT);
  assert.equal(a.ammo,27); assert.equal(b.health,0); assert.equal(b.alive,false); assert.equal(a.kills,1);
});
test('room capacity is enforced', () => {
  const sim = new AuthoritativeMatchSimulation({maxPlayers:2});
  assert.equal(sim.addPlayer('player_0001').ok,true); assert.equal(sim.addPlayer('player_0002').ok,true);
  assert.equal(sim.addPlayer('player_0003').reason,'room_full');
});
test('simulation state can be persisted and restored', () => {
  const sim = new AuthoritativeMatchSimulation(); sim.addPlayer('player_0001',{x:4,z:5}); sim.step();
  const restored=AuthoritativeMatchSimulation.fromJSON(JSON.parse(JSON.stringify(sim.toJSON())));
  assert.deepEqual(restored.snapshot().players,sim.snapshot().players); assert.equal(restored.tick,sim.tick);
});
