/**
 * GREYWATER OUTPOST — mobile-first character animation orchestration.
 * Engine-agnostic controller for Three.js AnimationMixer integration.
 * This module selects candidate GLB clips and produces layered animation
 * parameters; it does not itself render, skin, solve IK, or prove visual quality.
 */

const WORLD = 'World_';
const FP = 'FP_';
const SUFFIX = '_Candidate';

const ACTIONS = Object.freeze({
  hit:       { priority: 100, duration: 0.45, world: 'HitReact', fp: 'HitReact', interruptible: true },
  fall:      { priority: 95, duration: 0.85, world: 'Fall', fp: 'Fall', interruptible: true },
  land:      { priority: 97, duration: 0.42, world: 'Land', fp: 'Land', interruptible: true },
  getUp:     { priority: 92, duration: 1.25, world: 'GetUp', fp: 'GetUp', interruptible: false },
  throw:     { priority: 75, duration: 1.15, world: 'Throw', fp: 'Throw', interruptible: true,
    markers: [['grenade-pin', 0.322], ['grenade-release', 0.667], ['grenade-recover', 1.05]] },
  reload:    { priority: 70, duration: 1.80, world: 'Reload', fp: 'Reload', interruptible: true,
    markers: [['magazine-release', 0.396], ['magazine-insert', 1.008], ['chamber', 1.476], ['reload-finished', 1.80]] },
  reloadEmpty: { priority: 70, duration: 2.15, world: 'ReloadEmpty', fp: 'ReloadEmpty', interruptible: true,
    markers: [['magazine-release', 0.43], ['magazine-insert', 1.118], ['bolt-release', 1.677], ['reload-finished', 2.15]] },
  switch:    { priority: 60, duration: 0.72, world: 'Switch', fp: 'Switch', interruptible: true,
    markers: [['weapon-holster', 0.252], ['weapon-equip', 0.518], ['weapon-ready', 0.72]] },
  heal:      { priority: 50, duration: 1.50, world: 'Heal', fp: 'Heal', interruptible: true,
    markers: [['heal-apply', 0.63], ['heal-finished', 1.50]] },
  interact:  { priority: 40, duration: 0.90, world: 'Interact', fp: 'Interact', interruptible: true,
    markers: [['interaction-contact', 0.378], ['interaction-finished', 0.90]] },
  fire:      { priority: 20, duration: 0.22, world: 'Fire', fp: 'Fire', interruptible: true,
    markers: [['muzzle-flash', 0.077], ['shot-recoil-end', 0.22]] },
});

const STANCE_TRANSITIONS = Object.freeze({
  'stand>crouch': ['CrouchEnter', 'CrouchEnter', 0.55],
  'crouch>stand': ['CrouchExit', 'CrouchExit', 0.55],
  'crouch>prone': ['ProneEnter', 'ProneEnter', 0.90],
  'stand>prone': ['ProneEnter', 'ProneEnter', 0.90],
  'prone>crouch': ['ProneExit', 'ProneExit', 0.95],
  'prone>stand': ['ProneExit', 'ProneExit', 0.95],
  'stand>sit': ['SitEnter', 'SitEnter', 0.80],
  'crouch>sit': ['SitEnter', 'SitEnter', 0.80],
  'sit>stand': ['SitExit', 'SitExit', 0.80],
  'sit>crouch': ['SitExit', 'SitExit', 0.80],
  'sit>prone': ['ProneEnter', 'ProneEnter', 0.90],
  'prone>sit': ['SitEnter', 'SitEnter', 0.90],
});

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, Number.isFinite(v) ? v : 0));
const smoothstep = (a, b, x) => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};
const clipName = (prefix, name) => `${prefix}${name}${SUFFIX}`;

function normalizeMove(move = {}) {
  let x = clamp(move.x ?? 0, -1, 1);
  let y = clamp(move.y ?? 0, -1, 1);
  const mag = Math.hypot(x, y);
  if (mag > 1) { x /= mag; y /= mag; }
  return { x, y, magnitude: Math.min(1, mag) };
}

function chooseLocomotion(input, stance) {
  const move = normalizeMove(input.move);
  const speed = clamp(input.speed ?? move.magnitude, 0, 8);
  if (!input.grounded) {
    const descending = (input.verticalVelocity ?? 0) < -1.5;
    return { world: descending ? 'Fall' : 'Jump', fp: descending ? 'Fall' : 'Jump', gait: descending ? 'falling' : 'air', move, speed };
  }
  if (stance === 'sit') return { world: 'SitIdle', fp: 'Idle', gait: 'sit', move, speed: 0 };
  if (stance === 'prone') return {
    world: move.magnitude > 0.08 ? 'ProneCrawl' : 'ProneIdle',
    fp: move.magnitude > 0.08 ? 'ProneCrawl' : 'Idle', gait: move.magnitude > 0.08 ? 'crawl' : 'prone-idle', move, speed,
  };
  if (stance === 'crouch') return {
    world: move.magnitude > 0.08 ? 'CrouchWalk' : 'CrouchIdle',
    fp: move.magnitude > 0.08 ? 'CrouchWalk' : 'Idle', gait: move.magnitude > 0.08 ? 'crouch-walk' : 'crouch-idle', move, speed,
  };
  if (move.magnitude < 0.06 || speed < 0.12) return { world: 'ArmedIdle', fp: 'Idle', gait: 'idle', move, speed: 0 };
  if (input.sprint && move.y >= -0.15) return { world: 'Sprint', fp: 'Sprint', gait: 'sprint', move, speed };
  if (input.sprint || speed >= 5.2) return { world: 'Sprint', fp: 'Sprint', gait: 'sprint', move, speed };
  if (speed >= 2.5) return { world: 'Jog', fp: 'Jog', gait: 'jog', move, speed };
  return { world: 'Walk', fp: 'Walk', gait: 'walk', move, speed };
}

export class CharacterAnimationController {
  constructor({ worldAdapter = null, firstPersonAdapter = null, onEvent = null } = {}) {
    this.adapters = { world: worldAdapter, firstPerson: firstPersonAdapter };
    this.onEvent = typeof onEvent === 'function' ? onEvent : () => {};
    this.time = 0;
    this.actionSerial = 0;
    this.transitionSerial = 0;
    this.stance = 'stand';
    this.pendingStance = null;
    this.transition = null;
    this.action = null;
    this.previousGrounded = true;
    this.previousAim = false;
    this.previousFirePressed = false;
    this.previousHitSignal = false;
    this.aimWeight = 0;
    this.base = { world: null, firstPerson: null };
    this.snapshot = null;
    this.lastInput = {};
    this.recoil = 0;
    this.cameraBobPhase = 0;
    this.weaponSway = { x: 0, y: 0 };
    this.eliminated = false;
  }

  emit(type, detail = {}) {
    const event = { type, time: this.time, ...detail };
    this.onEvent(event);
  }

  triggerAction(type, payload = {}) {
    const spec = ACTIONS[type];
    if (!spec || this.eliminated) return false;
    if (this.action) {
      if (this.action.type === type && type === 'fire') {
        this.action.elapsed = 0;
        this.action.serial = ++this.actionSerial;
        this.action.firedMarkers = new Set();
        this.recoil = 1;
        this.emit('action-retriggered', { action: type });
        return true;
      }
      const activeSpec = ACTIONS[this.action.type];
      const forcedInterrupt = ['hit', 'fall', 'land'].includes(type) && spec.priority > activeSpec.priority;
      if ((!activeSpec.interruptible && !forcedInterrupt) || spec.priority <= activeSpec.priority) return false;
      this.emit('action-interrupted', { action: this.action.type, by: type });
    }
    this.action = { type, elapsed: 0, payload, serial: ++this.actionSerial, firedMarkers: new Set() };
    if (type === 'fire') this.recoil = 1;
    this.emit('action-started', { action: type, payload });
    return true;
  }

  setEliminated(value = true) {
    this.eliminated = Boolean(value);
    if (this.eliminated) {
      if (this.action) this.emit('action-cancelled', { action: this.action.type, reason: 'eliminated' });
      this.action = null;
      this.transition = null;
    }
  }

  startStanceTransition(next) {
    if (!['stand', 'crouch', 'prone', 'sit'].includes(next) || next === this.stance) return;
    const spec = STANCE_TRANSITIONS[`${this.stance}>${next}`];
    if (!spec) { this.stance = next; return; }
    const [world, fp, duration] = spec;
    this.pendingStance = next;
    this.transition = { world, fp, duration, elapsed: 0, targetStance: next, serial: ++this.transitionSerial };
    this.emit('stance-transition-started', { from: this.stance, to: next, duration });
  }

  update(dt, input = {}) {
    dt = clamp(dt, 0, 0.05);
    this.time += dt;
    this.lastInput = input;

    if (input.eliminated && !this.eliminated) this.setEliminated(true);
    if (this.eliminated) return this.buildSnapshot(input, { world: 'Fall', fp: 'Fall', gait: 'eliminated', move: { x: 0, y: 0, magnitude: 0 }, speed: 0 });

    const requestedStance = input.stance ?? this.stance;
    if (requestedStance !== this.stance && (!this.transition || requestedStance !== this.transition.targetStance)) {
      this.startStanceTransition(requestedStance);
    }

    if (this.transition) {
      this.transition.elapsed += dt;
      if (this.transition.elapsed >= this.transition.duration) {
        const from = this.stance;
        this.stance = this.transition.targetStance;
        this.emit('stance-transition-completed', { from, to: this.stance });
        this.transition = null;
        this.pendingStance = null;
      }
    }

    if (input.grounded === false && this.previousGrounded && !this.action && (input.verticalVelocity ?? 0) < -1.5) {
      this.triggerAction('fall', { direction: input.fallDirection ?? 'forward' });
    } else if (input.grounded !== false && !this.previousGrounded) {
      this.triggerAction('land');
    }
    this.previousGrounded = input.grounded !== false;

    const hitSignal = Boolean(input.hit);
    if (hitSignal && !this.previousHitSignal) this.triggerAction('hit', input.hit === true ? {} : input.hit);
    this.previousHitSignal = hitSignal;
    const firePressed = Boolean(input.firePressed);
    if (firePressed && !this.previousFirePressed) this.triggerAction('fire', input.weapon ? { weapon: input.weapon } : {});
    this.previousFirePressed = firePressed;
    if (input.aiming !== undefined && Boolean(input.aiming) !== this.previousAim) {
      this.emit('aim-changed', { aiming: Boolean(input.aiming) });
      this.previousAim = Boolean(input.aiming);
    }

    this.advanceAction(dt);
    this.recoil = Math.max(0, this.recoil - dt * 5.8);
    const aimTarget = input.aiming ? 1 : 0;
    this.aimWeight += (aimTarget - this.aimWeight) * Math.min(1, dt * 12);

    const locomotion = chooseLocomotion(input, this.stance);
    if (this.transition) locomotion.gait = 'stance-transition';
    if (this.action && ['fall', 'getUp', 'hit', 'land'].includes(this.action.type)) locomotion.gait = this.action.type;
    this.updateMotionSignals(dt, locomotion, input);
    return this.buildSnapshot(input, locomotion);
  }

  advanceAction(dt) {
    if (!this.action) return;
    const action = this.action;
    const spec = ACTIONS[action.type];
    const before = action.elapsed;
    action.elapsed = Math.min(spec.duration, action.elapsed + dt);
    for (const [name, at] of spec.markers ?? []) {
      if (before < at && action.elapsed >= at && !action.firedMarkers.has(name)) {
        action.firedMarkers.add(name);
        this.emit('animation-event', { action: action.type, marker: name, payload: action.payload });
      }
    }
    if (action.elapsed >= spec.duration) {
      this.emit('action-completed', { action: action.type, payload: action.payload });
      this.action = null;
    }
  }

  updateMotionSignals(dt, locomotion, input) {
    const stanceBob = this.stance === 'prone' ? 0.12 : this.stance === 'crouch' ? 0.55 : this.stance === 'sit' ? 0 : 1;
    const gaitRate = locomotion.gait === 'sprint' ? 11.5 : locomotion.gait === 'jog' ? 8.4 : locomotion.gait === 'walk' ? 6.2 : 3.4;
    const movement = locomotion.move.magnitude;
    this.cameraBobPhase += dt * gaitRate * (0.25 + movement * 0.75);
    this.weaponSway.x += (clamp(input.lookDeltaX ?? 0, -1, 1) * -0.035 - this.weaponSway.x) * Math.min(1, dt * 12);
    this.weaponSway.y += (clamp(input.lookDeltaY ?? 0, -1, 1) * 0.025 - this.weaponSway.y) * Math.min(1, dt * 12);
    this.motion = {
      cameraBob: Math.sin(this.cameraBobPhase) * 0.012 * movement * stanceBob,
      cameraRoll: Math.sin(this.cameraBobPhase * 0.5) * 0.003 * movement * stanceBob,
      weaponSway: { ...this.weaponSway },
      recoil: this.recoil,
    };
  }

  buildSnapshot(input, locomotion) {
    const actionSpec = this.action ? ACTIONS[this.action.type] : null;
    let actionName = actionSpec ? actionSpec.world : null;
    let fpActionName = actionSpec ? actionSpec.fp : null;
    if (this.action?.type === 'fall') {
      const dir = String(this.action.payload.direction ?? 'forward').toLowerCase();
      const key = ['forward', 'backward', 'left', 'right'].includes(dir) ? dir[0].toUpperCase() + dir.slice(1) : 'Forward';
      actionName = `Fall${key}`; fpActionName = `Fall${key}`;
    }
    if (this.action?.type === 'getUp') {
      const dir = String(this.action.payload.direction ?? 'front').toLowerCase();
      const key = dir === 'back' || dir === 'backward' ? 'Back' : 'Front';
      actionName = `GetUp${key}`; fpActionName = `GetUp${key}`;
    }
    const aimWeight = this.aimWeight;
    const footIkWeight = this.stance === 'stand' ? 0.95 : this.stance === 'crouch' ? 0.82 : this.stance === 'prone' ? 0.25 : 0;
    const rawDirection = { forward: Math.max(0, locomotion.move.y), backward: Math.max(0, -locomotion.move.y), left: Math.max(0, -locomotion.move.x), right: Math.max(0, locomotion.move.x) };
    const directionTotal = Object.values(rawDirection).reduce((sum, v) => sum + v, 0);
    const directionBlend = directionTotal > 0 ? Object.fromEntries(Object.entries(rawDirection).map(([k,v]) => [k, v / directionTotal])) : { forward: 0, backward: 0, left: 0, right: 0 };
    const worldBlendClips = locomotion.gait === 'walk' ? [
      { clip: clipName(WORLD, 'Walk'), weight: directionBlend.forward },
      { clip: clipName(WORLD, 'Backpedal'), weight: directionBlend.backward },
      { clip: clipName(WORLD, 'StrafeLeft'), weight: directionBlend.left },
      { clip: clipName(WORLD, 'StrafeRight'), weight: directionBlend.right },
    ].filter(x => x.weight > 0.001) : [];
    const fpBlendClips = locomotion.gait === 'walk' ? [
      { clip: clipName(FP, 'Walk'), weight: directionBlend.forward },
      { clip: clipName(FP, 'Backpedal'), weight: directionBlend.backward },
      { clip: clipName(FP, 'StrafeLeft'), weight: directionBlend.left },
      { clip: clipName(FP, 'StrafeRight'), weight: directionBlend.right },
    ].filter(x => x.weight > 0.001) : [];
    const world = {
      baseClip: clipName(WORLD, locomotion.world),
      transitionClip: this.transition ? clipName(WORLD, this.transition.world) : null,
      transitionProgress: this.transition ? clamp(this.transition.elapsed / this.transition.duration, 0, 1) : 1,
      transitionInstanceId: this.transition?.serial ?? null,
      actionClip: actionName ? clipName(WORLD, actionName) : null,
      actionMask: actionSpec && ['fall', 'getUp', 'hit', 'land'].includes(this.action.type) ? 'full-body' : 'upper-body',
      actionWeight: actionSpec ? smoothstep(0, 0.10, this.action.elapsed) * (1 - smoothstep(actionSpec.duration - 0.12, actionSpec.duration, this.action.elapsed)) : 0,
      actionInstanceId: this.action?.serial ?? null,
      stance: this.stance,
      gait: locomotion.gait,
      move: locomotion.move,
      speed: locomotion.speed,
      footIkWeight,
      pelvisCompensation: this.stance === 'crouch' ? 0.38 : this.stance === 'prone' ? 0.78 : 0,
      handIkWeight: actionName === 'Reload' || actionName === 'Throw' || actionName === 'Interact' || actionName === 'Heal' ? 1 : 0.75,
      aimWeight,
      directionBlend,
      blendClips: worldBlendClips,
    };
    const firstPerson = {
      baseClip: clipName(FP, locomotion.fp),
      transitionClip: this.transition ? clipName(FP, this.transition.fp) : null,
      transitionProgress: this.transition ? clamp(this.transition.elapsed / this.transition.duration, 0, 1) : 1,
      transitionInstanceId: this.transition?.serial ?? null,
      actionClip: fpActionName ? clipName(FP, fpActionName) : null,
      actionMask: actionSpec && ['fall', 'getUp', 'hit', 'land'].includes(this.action.type) ? 'full-body-camera' : 'arms-and-weapon',
      actionWeight: actionSpec ? smoothstep(0, 0.10, this.action.elapsed) * (1 - smoothstep(actionSpec.duration - 0.12, actionSpec.duration, this.action.elapsed)) : 0,
      actionInstanceId: this.action?.serial ?? null,
      stance: this.stance,
      aimWeight,
      cameraBob: this.motion?.cameraBob ?? 0,
      cameraRoll: this.motion?.cameraRoll ?? 0,
      weaponSway: this.motion?.weaponSway ?? { x: 0, y: 0 },
      recoil: this.motion?.recoil ?? 0,
      weaponSocket: 'FP_Weapon_Grip',
      directionBlend,
      blendClips: fpBlendClips,
    };
    this.snapshot = { time: this.time, world, firstPerson, action: this.action?.type ?? null, transition: this.transition?.targetStance ?? null };
    this.applyAdapters();
    return this.snapshot;
  }

  applyAdapters() {
    if (!this.snapshot) return;
    for (const [key, adapter] of Object.entries(this.adapters)) {
      if (!adapter) continue;
      const view = key === 'world' ? this.snapshot.world : this.snapshot.firstPerson;
      const base = view.baseClip;
      if (this.base[key] !== base) {
        adapter.setBase?.(base, { fade: 0.18, loop: true, rootMotion: false });
        this.base[key] = base;
      }
      const transitionProgress = this.transition ? this.transition.elapsed / this.transition.duration : 1;
      adapter.setTransition?.(view.transitionClip, { fade: 0.12, weight: view.transitionClip ? smoothstep(0, 0.22, transitionProgress) : 0, instanceId: view.transitionInstanceId });
      adapter.setOverlay?.(view.actionClip, { fade: 0.08, weight: view.actionWeight, mask: view.actionMask, instanceId: view.actionInstanceId });
      adapter.setParameters?.(view);
    }
  }

  getSnapshot() { return this.snapshot; }
}

export const ANIMATION_ACTIONS = ACTIONS;
