import test from 'node:test';
import assert from 'node:assert/strict';
import { CharacterAnimationController } from '../../src/animation/CharacterAnimationController.mjs';

function makeController() {
  const events = [];
  const calls = { world: [], firstPerson: [] };
  const adapter = key => ({
    setBase: (clip, opts) => calls[key].push(['base', clip, opts]),
    setTransition: (clip, opts) => calls[key].push(['transition', clip, opts]),
    setOverlay: (clip, opts) => calls[key].push(['overlay', clip, opts]),
    setParameters: params => calls[key].push(['params', params]),
  });
  const c = new CharacterAnimationController({
    worldAdapter: adapter('world'), firstPersonAdapter: adapter('firstPerson'),
    onEvent: e => events.push(e),
  });
  return { c, events, calls };
}

test('defaults to first-person armed idle and uses mobile-safe camera output', () => {
  const { c } = makeController();
  const s = c.update(1 / 60, { grounded: true });
  assert.equal(s.world.baseClip, 'World_ArmedIdle_Candidate');
  assert.equal(s.firstPerson.baseClip, 'FP_Idle_Candidate');
  assert.equal(s.firstPerson.weaponSocket, 'FP_Weapon_Grip');
  assert.ok(Number.isFinite(s.firstPerson.cameraBob));
});

test('selects natural movement variants for walk, jog, sprint, backpedal and strafe', () => {
  const { c } = makeController();
  assert.equal(c.update(1 / 60, { grounded: true, move: { x: 0, y: 0.2 }, speed: 1 }).world.gait, 'walk');
  assert.equal(c.update(1 / 60, { grounded: true, move: { x: 0, y: 0.8 }, speed: 3.2 }).world.baseClip, 'World_Jog_Candidate');
  assert.equal(c.update(1 / 60, { grounded: true, move: { x: 0, y: 1 }, speed: 6, sprint: true }).world.baseClip, 'World_Sprint_Candidate');
  let s = c.update(1 / 60, { grounded: true, move: { x: 0, y: -0.8 }, speed: 2 });
  assert.equal(s.world.baseClip, 'World_Walk_Candidate');
  assert.ok(s.world.blendClips.some(x => x.clip === 'World_Backpedal_Candidate'));
  s = c.update(1 / 60, { grounded: true, move: { x: -0.8, y: 0 }, speed: 2 });
  assert.ok(s.world.blendClips.some(x => x.clip === 'World_StrafeLeft_Candidate'));
  s = c.update(1 / 60, { grounded: true, move: { x: 0.8, y: 0 }, speed: 2 });
  assert.ok(s.world.blendClips.some(x => x.clip === 'World_StrafeRight_Candidate'));
});

test('stance transitions are interruptible by a new requested stance and settle correctly', () => {
  const { c, events } = makeController();
  let s = c.update(0.1, { grounded: true, stance: 'crouch' });
  assert.equal(s.transition, 'crouch');
  assert.equal(s.world.transitionClip, 'World_CrouchEnter_Candidate');
  assert.equal(s.world.baseClip, 'World_ArmedIdle_Candidate');
  assert.ok(s.world.transitionProgress > 0 && s.world.transitionProgress < 1);
  c.update(0.1, { grounded: true, stance: 'prone' });
  for (let i = 0; i < 30; i++) s = c.update(0.05, { grounded: true, stance: 'prone' });
  assert.equal(s.world.stance, 'prone');
  assert.ok(events.some(e => e.type === 'stance-transition-completed' && e.to === 'prone'));
});

test('prone crawl and sit idle use distinct world states', () => {
  const { c } = makeController();
  for (let i = 0; i < 20; i++) c.update(0.05, { grounded: true, stance: 'prone' });
  let s = c.update(1 / 60, { grounded: true, stance: 'prone', move: { x: 0, y: 0.6 }, speed: 0.5 });
  assert.equal(s.world.baseClip, 'World_ProneCrawl_Candidate');
  for (let i = 0; i < 20; i++) s = c.update(0.05, { grounded: true, stance: 'sit' });
  assert.equal(s.world.baseClip, 'World_SitIdle_Candidate');
});

test('reload markers fire once and in deterministic order', () => {
  const { c, events } = makeController();
  assert.equal(c.triggerAction('reload', { ammo: 30 }), true);
  for (let i = 0; i < 40; i++) c.update(0.05, { grounded: true });
  const markers = events.filter(e => e.type === 'animation-event').map(e => e.marker);
  assert.deepEqual(markers, ['magazine-release', 'magazine-insert', 'chamber', 'reload-finished']);
  assert.ok(events.some(e => e.type === 'action-completed' && e.action === 'reload'));
});

test('grenade release event is emitted after pin and before recovery', () => {
  const { c, events } = makeController();
  assert.equal(c.triggerAction('throw'), true);
  for (let i = 0; i < 22; i++) c.update(0.05, { grounded: true });
  const markers = events.filter(e => e.type === 'animation-event').map(e => e.marker);
  assert.deepEqual(markers, ['grenade-pin', 'grenade-release', 'grenade-recover']);
});

test('action priority prevents reload from overriding grenade throw, while hit interrupts', () => {
  const { c, events } = makeController();
  assert.equal(c.triggerAction('throw'), true);
  assert.equal(c.triggerAction('reload'), false);
  assert.equal(c.triggerAction('hit', { direction: 'left' }), true);
  assert.ok(events.some(e => e.type === 'action-interrupted' && e.action === 'throw' && e.by === 'hit'));
});

test('fall and landing are detected from grounded transitions', () => {
  const { c, events } = makeController();
  c.update(1 / 60, { grounded: true });
  let s = c.update(1 / 60, { grounded: false, verticalVelocity: -3, fallDirection: 'right' });
  assert.equal(s.action, 'fall');
  for (let i = 0; i < 20; i++) s = c.update(0.05, { grounded: false });
  s = c.update(1 / 60, { grounded: true });
  assert.equal(s.action, 'land');
  assert.ok(events.some(e => e.type === 'action-started' && e.action === 'fall'));
  assert.ok(events.some(e => e.type === 'action-started' && e.action === 'land'));
});

test('aiming, recoil, IK weights and animation adapters are driven from one snapshot', () => {
  const { c, calls } = makeController();
  const s = c.update(1 / 60, { grounded: true, aiming: true, firePressed: true, move: { x: 0, y: 0.5 }, speed: 2 });
  assert.ok(s.firstPerson.aimWeight > 0 && s.firstPerson.aimWeight < 1);
  for (let i = 0; i < 18; i++) c.update(1 / 60, { grounded: true, aiming: true });
  assert.ok(c.getSnapshot().firstPerson.aimWeight > 0.9);
  assert.equal(s.world.footIkWeight, 0.95);
  assert.equal(s.world.actionMask, 'upper-body');
  assert.ok(calls.world.some(x => x[0] === 'base' && x[1] === 'World_Walk_Candidate'));
  assert.ok(calls.firstPerson.some(x => x[0] === 'overlay' && x[1] === 'FP_Fire_Candidate'));
});

test('elimination locks out further actions', () => {
  const { c } = makeController();
  c.setEliminated(true);
  assert.equal(c.triggerAction('reload'), false);
  const s = c.update(1 / 60, { grounded: true });
  assert.equal(s.world.gait, 'eliminated');
});


test('directional fall and recovery select matching world and first-person clips', () => {
  const { c } = makeController();
  assert.equal(c.triggerAction('fall', { direction: 'left' }), true);
  let s = c.update(1 / 60, { grounded: false, verticalVelocity: -2 });
  assert.equal(s.world.actionClip, 'World_FallLeft_Candidate');
  assert.equal(s.firstPerson.actionClip, 'FP_FallLeft_Candidate');
  c.triggerAction('hit');
  for (let i = 0; i < 12; i++) c.update(0.05, { grounded: true });
  c.triggerAction('getUp', { direction: 'back' });
  s = c.update(1 / 60, { grounded: true });
  assert.equal(s.world.actionClip, 'World_GetUpBack_Candidate');
  assert.equal(s.firstPerson.actionClip, 'FP_GetUpBack_Candidate');
});

test('landing immediately interrupts an active fall animation', () => {
  const { c, events } = makeController();
  c.update(1 / 60, { grounded: true });
  c.update(1 / 60, { grounded: false, verticalVelocity: -4, fallDirection: 'forward' });
  const s = c.update(1 / 60, { grounded: true });
  assert.equal(s.action, 'land');
  assert.ok(events.some(e => e.type === 'action-interrupted' && e.action === 'fall' && e.by === 'land'));
});

test('empty reload uses its own synchronized clip and chamber event', () => {
  const { c, events } = makeController();
  assert.equal(c.triggerAction('reloadEmpty'), true);
  for (let i = 0; i < 48; i++) c.update(0.05, { grounded: true });
  const markers = events.filter(e => e.type === 'animation-event').map(e => e.marker);
  assert.deepEqual(markers, ['magazine-release', 'magazine-insert', 'bolt-release', 'reload-finished']);
});


test('a damaging hit can interrupt a non-interruptible get-up action', () => {
  const { c, events } = makeController();
  assert.equal(c.triggerAction('getUp', { direction: 'front' }), true);
  assert.equal(c.triggerAction('hit', { direction: 'right' }), true);
  assert.ok(events.some(e => e.type === 'action-interrupted' && e.action === 'getUp' && e.by === 'hit'));
});


test('walk locomotion emits a normalized four-way blend tree for diagonal mobile movement', () => {
  const { c } = makeController();
  const s = c.update(1 / 60, { grounded: true, move: { x: -0.6, y: 0.6 }, speed: 1.2 });
  assert.equal(s.world.baseClip, 'World_Walk_Candidate');
  assert.equal(s.world.blendClips.length, 2);
  assert.ok(Math.abs(s.world.blendClips.reduce((sum, x) => sum + x.weight, 0) - 1) < 1e-9);
  assert.ok(s.world.blendClips.some(x => x.clip === 'World_StrafeLeft_Candidate'));
  assert.ok(s.world.blendClips.some(x => x.clip === 'World_Walk_Candidate'));
});


test('rapid-fire retrigger produces a new synchronized animation instance id', () => {
  const { c } = makeController();
  c.triggerAction('fire');
  const first = c.update(1 / 60, { grounded: true }).firstPerson.actionInstanceId;
  c.triggerAction('fire');
  const second = c.update(1 / 60, { grounded: true }).firstPerson.actionInstanceId;
  assert.ok(second > first);
});
