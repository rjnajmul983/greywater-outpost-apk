import test from 'node:test';
import assert from 'node:assert/strict';
import { CharacterSecondaryMotion, ThreeGearSecondaryMotionAdapter, CharacterAnimationRuntime } from '../../src/animation/CharacterSecondaryMotion.mjs';

const finiteSnapshot = (s) => Object.values(s.nodes).every(n => n.rotation.length === 3 && n.rotation.every(Number.isFinite));

test('secondary motion exposes all authored gear nodes', () => {
  const sim = new CharacterSecondaryMotion();
  assert.equal(sim.snapshot.nodeCount, CharacterSecondaryMotion.nodeNames.length);
  assert.ok(sim.snapshot.nodeCount >= 35);
});

test('idle state settles close to neutral', () => {
  const sim = new CharacterSecondaryMotion();
  let s;
  for (let i = 0; i < 600; i++) s = sim.update(1 / 60, { stance: 'stand', gait: 'idle', grounded: true });
  const max = Math.max(...Object.values(s.nodes).flatMap(n => n.rotation.map(Math.abs)));
  assert.ok(max < 0.003, `idle drift ${max}`);
});

test('sprint and acceleration produce bounded gear movement', () => {
  const sim = new CharacterSecondaryMotion();
  let s;
  for (let i = 0; i < 180; i++) s = sim.update(1 / 60, { velocity: { x: 2, y: 5.5 }, acceleration: { x: 8, y: -12, z: 0 }, gait: 'sprint', stance: 'stand', recoil: i % 20 === 0 ? 0.8 : 0, grounded: true });
  assert.ok(finiteSnapshot(s));
  for (const [name, node] of Object.entries(s.nodes)) {
    assert.ok(node.rotation.every(v => Math.abs(v) <= 0.161), `${name} exceeded rotation envelope`);
  }
});

test('prone stance damps secondary motion versus standing sprint', () => {
  const stand = new CharacterSecondaryMotion();
  const prone = new CharacterSecondaryMotion();
  let a, b;
  for (let i = 0; i < 120; i++) {
    const input = { velocity: { x: 1.5, y: 4 }, acceleration: { x: 7, y: -8, z: 0 }, gait: 'sprint', grounded: true };
    a = stand.update(1 / 60, { ...input, stance: 'stand' });
    b = prone.update(1 / 60, { ...input, stance: 'prone' });
  }
  const energy = s => Object.values(s.nodes).reduce((sum, n) => sum + n.rotation.reduce((v, x) => v + x * x, 0), 0);
  assert.ok(energy(b) < energy(a));
});

test('large frame deltas are clamped and never destabilize springs', () => {
  const sim = new CharacterSecondaryMotion();
  const s = sim.update(3, { velocity: { x: 8, y: 8 }, acceleration: { x: 24, y: 24, z: 24 }, gait: 'sprint', recoil: 1, impact: 1 });
  assert.ok(finiteSnapshot(s));
  assert.ok(s.time <= 0.051);
});

test('reset restores all springs to neutral', () => {
  const sim = new CharacterSecondaryMotion();
  for (let i = 0; i < 60; i++) sim.update(1 / 60, { velocity: { x: 3, y: 4 }, gait: 'jog', stance: 'stand' });
  const s = sim.reset();
  assert.ok(Object.values(s.nodes).every(n => n.rotation.every(v => v === 0)));
});

test('Three adapter applies only matching nodes and can restore bind rotations', () => {
  const names = ['Backpack_Main', 'L_Backpack_Shoulder_Strap', 'Not_A_Gear_Node'];
  const root = { traverse(fn) { names.forEach(name => fn({ name, quaternion: { x: 0, y: 0, z: 0, w: 1, set(x,y,z,w) { this.x=x; this.y=y; this.z=z; this.w=w; } } })); } };
  const adapter = new ThreeGearSecondaryMotionAdapter(root);
  const sim = new CharacterSecondaryMotion();
  let s;
  for (let i = 0; i < 90; i++) s = sim.update(1 / 60, { velocity: { x: 1, y: 5 }, acceleration: { x: 6, y: -9 }, gait: 'sprint' });
  const applied = adapter.apply(s);
  assert.equal(applied.length, 2);
  assert.ok(applied.includes('Backpack_Main'));
  adapter.restore();
  assert.ok([...adapter.nodes.values()].every(n => Math.abs(n.quaternion.w - 1) < 1e-8));
});


test('aiming damps gear sway compared with hip-fire movement', () => {
  const hip = new CharacterSecondaryMotion();
  const ads = new CharacterSecondaryMotion();
  let a, b;
  for (let i = 0; i < 150; i++) {
    const input = { velocity: { x: 1, y: 4.5 }, acceleration: { x: 6, y: -10 }, gait: 'jog', stance: 'stand' };
    a = hip.update(1 / 60, { ...input, aimWeight: 0 });
    b = ads.update(1 / 60, { ...input, aimWeight: 1 });
  }
  const energy = s => Object.values(s.nodes).reduce((sum, n) => sum + n.rotation.reduce((v, x) => v + x*x, 0), 0);
  assert.ok(energy(b) < energy(a));
});

test('runtime composes locomotion snapshot with secondary motion and gear adapter', () => {
  const controller = { update(dt, input) { return { world: { gait: input.gait ?? 'walk', stance: input.stance ?? 'stand', speed: input.speed ?? 3, move: input.move ?? { x: 0, y: 1 } }, firstPerson: { recoil: input.recoil ?? 0, aimWeight: input.aimWeight ?? 0 } }; } };
  let applied = 0;
  const runtime = new CharacterAnimationRuntime({ controller, gearAdapter: { apply(s) { applied = s.nodeCount; return ['Backpack_Main']; }, restore() {} } });
  const result = runtime.update(1 / 60, { gait: 'jog', speed: 4, move: { x: 0, y: 1 }, acceleration: { x: 2, y: -3 } });
  assert.equal(result.animation.world.gait, 'jog');
  assert.equal(applied, CharacterSecondaryMotion.nodeNames.length);
  assert.deepEqual(result.appliedGearNodes, ['Backpack_Main']);
  runtime.reset();
});
