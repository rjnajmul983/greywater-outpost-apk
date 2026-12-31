import test from 'node:test';
import assert from 'node:assert/strict';
import { ThreeMixerAdapter } from '../../src/animation/ThreeMixerAdapter.mjs';

class FakeAction {
  constructor(clip) { this.clip = clip; this.calls = []; this.weight = null; }
  reset() { this.calls.push('reset'); return this; }
  setLoop(mode, reps) { this.calls.push(['loop', mode, reps]); return this; }
  setEffectiveWeight(v) { this.weight = v; this.calls.push(['weight', v]); return this; }
  fadeIn(v) { this.calls.push(['fadeIn', v]); return this; }
  fadeOut(v) { this.calls.push(['fadeOut', v]); return this; }
  play() { this.calls.push('play'); return this; }
  stop() { this.calls.push('stop'); return this; }
}

function fixture() {
  const actions = [];
  const mixer = { clipAction: clip => { const a = new FakeAction(clip); actions.push(a); return a; }, update() {} };
  const clips = [
    { name: 'World_ArmedIdle_Candidate', tracks: [{ name: 'root.position' }, { name: 'spine_01.quaternion' }, { name: 'thigh.L.quaternion' }], clone() { return { ...this, tracks: [...this.tracks] }; } },
    { name: 'World_CrouchEnter_Candidate', tracks: [{ name: 'root.position' }, { name: 'spine_01.quaternion' }, { name: 'thigh.L.quaternion' }], clone() { return { ...this, tracks: [...this.tracks] }; } },
    { name: 'World_Reload_Candidate', tracks: [{ name: 'spine_01.quaternion' }, { name: 'forearm.L.quaternion' }, { name: 'thigh.L.quaternion' }], clone() { return { ...this, tracks: [...this.tracks] }; } },
    { name: 'FP_Reload_Candidate', tracks: [{ name: 'fp_root.position' }, { name: 'forearm.L.quaternion' }, { name: 'finger1.L.quaternion' }], clone() { return { ...this, tracks: [...this.tracks] }; } },
    { name: 'World_Fall_Candidate', tracks: [{ name: 'root.quaternion' }, { name: 'spine_01.quaternion' }, { name: 'thigh.L.quaternion' }], clone() { return { ...this, tracks: [...this.tracks] }; } },
    { name: 'World_Backpedal_Candidate', tracks: [{ name: 'thigh.L.quaternion' }], clone() { return { ...this, tracks: [...this.tracks] }; } },
    { name: 'World_StrafeLeft_Candidate', tracks: [{ name: 'thigh.L.quaternion' }], clone() { return { ...this, tracks: [...this.tracks] }; } },
    { name: 'World_StrafeRight_Candidate', tracks: [{ name: 'thigh.L.quaternion' }], clone() { return { ...this, tracks: [...this.tracks] }; } },
  ];
  const THREE = {
    LoopRepeat: 2201, LoopOnce: 2200, AdditiveAnimationBlendMode: 2501,
    AnimationUtils: { makeClipAdditive: clip => { clip.additiveMade = true; } },
  };
  return { adapter: new ThreeMixerAdapter({ THREE, mixer, root: {}, clips }), actions };
}

test('base clips fade and use repeat mode', () => {
  const { adapter, actions } = fixture();
  adapter.setBase('World_ArmedIdle_Candidate', { fade: 0.2, loop: true });
  assert.equal(actions.length, 1);
  assert.ok(actions[0].calls.some(x => Array.isArray(x) && x[0] === 'loop' && x[1] === 2201));
  assert.ok(actions[0].calls.includes('play'));
});

test('stance transition crossfades base and one-shot transition', () => {
  const { adapter, actions } = fixture();
  adapter.setBase('World_ArmedIdle_Candidate');
  adapter.setTransition('World_CrouchEnter_Candidate', { weight: 0.35 });
  assert.equal(actions[0].weight, 0.65);
  assert.equal(actions[1].weight, 0.35);
  adapter.setTransition(null);
  assert.equal(actions[0].weight, 1);
});

test('upper-body reload mask filters leg tracks and makes additive clip', () => {
  const { adapter, actions } = fixture();
  adapter.setOverlay('World_Reload_Candidate', { weight: 0.7, mask: 'upper-body' });
  const action = actions[0];
  assert.deepEqual(action.clip.tracks.map(t => t.name), ['spine_01.quaternion', 'forearm.L.quaternion']);
  assert.equal(action.clip.additiveMade, true);
  assert.equal(action.clip.blendMode, 2501);
  assert.equal(action.weight, 0.7);
});

test('first-person mask excludes unrelated tracks', () => {
  const { adapter, actions } = fixture();
  adapter.setOverlay('FP_Reload_Candidate', { weight: 1, mask: 'arms-and-weapon' });
  assert.deepEqual(actions[0].clip.tracks.map(t => t.name), ['fp_root.position', 'forearm.L.quaternion', 'finger1.L.quaternion']);
});

test('parameters are forwarded to the gameplay IK/camera layer', () => {
  let seen = null;
  const { adapter } = fixture();
  adapter.onParameters = p => { seen = p; };
  adapter.setParameters({ footIkWeight: 0.9, aimWeight: 0.5, recoil: 0.2 });
  assert.deepEqual(seen, { footIkWeight: 0.9, aimWeight: 0.5, recoil: 0.2 });
});


test('full-body fall overlay takes over the base pose without double blending', () => {
  const { adapter, actions } = fixture();
  adapter.setBase('World_ArmedIdle_Candidate');
  adapter.setOverlay('World_Fall_Candidate', { weight: 1, mask: 'full-body' });
  assert.equal(actions[0].weight, 0);
  assert.equal(actions[1].weight, 1);
});


test('walk blend tree weights forward/back/strafe clips and clears them on idle', () => {
  const { adapter, actions } = fixture();
  adapter.setBase('World_ArmedIdle_Candidate');
  adapter.setBase('World_ArmedIdle_Candidate');
  adapter.baseName = 'World_Walk_Candidate';
  adapter.baseAction = new FakeAction({ name: 'World_Walk_Candidate' });
  adapter.actions.set('base:World_Walk_Candidate', adapter.baseAction);
  adapter.setParameters({ blendClips: [
    { clip: 'World_Walk_Candidate', weight: 0.5 },
    { clip: 'World_StrafeLeft_Candidate', weight: 0.5 },
  ] });
  const left = adapter.blendActions.get('World_StrafeLeft_Candidate');
  assert.equal(adapter.baseAction.weight, 0.5);
  assert.equal(left.weight, 0.5);
  adapter.setParameters({ blendClips: [] });
  assert.equal(adapter.baseAction.weight, 1);
  assert.equal(adapter.blendActions.size, 0);
});


test('retriggering the same action clip resets the mixer action using its instance id', () => {
  const { adapter, actions } = fixture();
  adapter.setOverlay('World_Reload_Candidate', { weight: 1, mask: 'upper-body', instanceId: 1 });
  const action = actions[0];
  const firstResetCount = action.calls.filter(x => x === 'reset').length;
  adapter.setOverlay('World_Reload_Candidate', { weight: 1, mask: 'upper-body', instanceId: 2 });
  const secondResetCount = action.calls.filter(x => x === 'reset').length;
  assert.equal(secondResetCount, firstResetCount + 1);
});

test('restarting the same stance transition resets its one-shot action', () => {
  const { adapter, actions } = fixture();
  adapter.setTransition('World_CrouchEnter_Candidate', { weight: 0.2, instanceId: 1 });
  const action = actions[0];
  const firstResetCount = action.calls.filter(x => x === 'reset').length;
  adapter.setTransition('World_CrouchEnter_Candidate', { weight: 0.2, instanceId: 2 });
  const secondResetCount = action.calls.filter(x => x === 'reset').length;
  assert.equal(secondResetCount, firstResetCount + 1);
});

test('v0.4 logical controller clip IDs resolve to real v0.4 GLB clip names', () => {
  const actions = [];
  const mixer = { clipAction: clip => { const a = new FakeAction(clip); actions.push(a); return a; }, update() {} };
  const clips = [
    { name: 'A_Jog_RifleReady_v04', tracks: [] },
    { name: 'FP_Walk_Sway_v04', tracks: [] },
    { name: 'A_Reload_Tactical_v04', tracks: [{ name: 'forearm.L.quaternion' }] , clone() { return { ...this, tracks: [...this.tracks] }; } },
  ];
  const THREE = { LoopRepeat: 2201, LoopOnce: 2200 };
  const adapter = new ThreeMixerAdapter({ THREE, mixer, root: {}, clips });
  adapter.setBase('World_Jog_Candidate');
  adapter.setBase('FP_Walk_Candidate');
  adapter.setOverlay('World_Reload_Candidate', { weight: 1, mask: 'upper-body' });
  assert.equal(actions[0].clip.name, 'A_Jog_RifleReady_v04');
  assert.equal(actions[1].clip.name, 'FP_Walk_Sway_v04');
  assert.equal(actions[2].clip.name, 'A_Reload_Tactical_v04');
});
