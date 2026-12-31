import test from 'node:test';
import assert from 'node:assert/strict';
import { CFG, newState, blocked, move, rayBox, fire, step } from '../src/sim.mjs';

const wall = { min: [-5, 0, 30], max: [5, 3, 31] };
const idle = { forward: 0, strafe: 0 };

test('walls block movement and allow sliding', () => {
  const o = { x: 0, z: 32 };
  move(o, 1, -1, [wall]);
  assert.deepEqual(o, { x: 1, z: 32 });
  assert.equal(blocked(CFG.half + 1, 0, []), true);
});
test('ray hits box in front only', () => {
  assert.equal(rayBox([0,1,36], [0,0,-1], wall), 5);
  assert.equal(rayBox([0,1,36], [0,0,1], wall), Infinity);
});
test('shots damage enemies but not through walls', () => {
  const s = newState(); Object.assign(s.enemies[0], { x: 0, z: 20 });
  assert.equal(fire(s, [wall]).hit, false);
  s.player.cooldown = 0;
  assert.equal(fire(s, []).hit, true);
  assert.equal(s.enemies[0].hp, 75);
});
test('reload refills the magazine', () => {
  const s = newState(); s.player.ammo = 0;
  fire(s, []);
  for (let i = 0; i < 20; i++) step(s, idle, 0.1, [], () => 1);
  assert.equal(s.player.ammo, CFG.mag);
});
test('killing everyone wins, running out of health loses', () => {
  let s = newState(); s.enemies.forEach(e => e.hp = 0);
  Object.assign(s.enemies[0], { x: 0, z: 20, hp: 25 });
  fire(s, []); assert.equal(s.over, 'win');
  s = newState(); Object.assign(s.enemies[0], { x: 0, z: 30 }); s.player.hp = 1;
  for (let i = 0; i < 30; i++) step(s, idle, 0.1, [], () => 0);
  assert.equal(s.over, 'lose');
});
