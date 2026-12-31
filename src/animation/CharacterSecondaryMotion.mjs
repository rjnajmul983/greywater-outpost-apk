/**
 * GREYWATER OUTPOST — lightweight secondary motion for loose tactical gear.
 * Engine-agnostic spring simulation; visual tuning must still be reviewed in a
 * live Three.js renderer and on a physical phone before production approval.
 */
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, Number.isFinite(v) ? v : 0));
const dampAxis = (state, axis, target, stiffness, damping, dt, limit) => {
  const velocity = state.velocity[axis];
  const acceleration = (target - state.angle[axis]) * stiffness - velocity * damping;
  state.velocity[axis] = clamp(velocity + acceleration * dt, -2.5, 2.5);
  state.angle[axis] = clamp(state.angle[axis] + state.velocity[axis] * dt, -limit, limit);
};

const GROUPS = Object.freeze({
  backpack: ['Backpack_Main', 'Backpack_Lid', 'Backpack_Front_Pocket'],
  straps: ['R_Backpack_Shoulder_Strap', 'L_Backpack_Shoulder_Strap', 'R_Backpack_Compression_Strap', 'L_Backpack_Compression_Strap', 'R_Vest_Shoulder_Strap', 'L_Vest_Shoulder_Strap', 'R_Vest_Side_Cummerbund', 'L_Vest_Side_Cummerbund'],
  pouches: ['R_Backpack_Side_Pouch', 'L_Backpack_Side_Pouch', 'Tourniquet_Pouch', 'Belt_Pouch_0', 'Belt_Pouch_1', 'Belt_Pouch_2', 'Belt_Pouch_3'],
  flaps: ['L_Cargo_Flap', 'R_Cargo_Flap', 'L_Knee_Cloth_Fold_0', 'L_Knee_Cloth_Fold_1', 'L_Knee_Cloth_Fold_2', 'L_Knee_Cloth_Fold_3', 'L_Knee_Cloth_Fold_4', 'L_Knee_Cloth_Fold_5', 'R_Knee_Cloth_Fold_0', 'R_Knee_Cloth_Fold_1', 'R_Knee_Cloth_Fold_2', 'R_Knee_Cloth_Fold_3', 'R_Knee_Cloth_Fold_4', 'R_Knee_Cloth_Fold_5'],
  magazineFlaps: ['Front_Pouch_Flap_0', 'Front_Pouch_Flap_1', 'Front_Pouch_Flap_2', 'Front_Pouch_Flap_3', 'Front_Pouch_Flap_4'],
});

const PROFILES = Object.freeze({
  backpack: { stiffness: 42, damping: 11, gain: 0.010, limits: [0.10, 0.08, 0.12], phase: 0.0 },
  straps: { stiffness: 58, damping: 14, gain: 0.006, limits: [0.055, 0.045, 0.05], phase: 0.7 },
  pouches: { stiffness: 48, damping: 10, gain: 0.013, limits: [0.11, 0.09, 0.12], phase: 1.3 },
  flaps: { stiffness: 36, damping: 8, gain: 0.020, limits: [0.16, 0.10, 0.10], phase: 2.0 },
  magazineFlaps: { stiffness: 62, damping: 13, gain: 0.005, limits: [0.035, 0.025, 0.03], phase: 2.7 },
});

function makeState() {
  return { angle: [0, 0, 0], velocity: [0, 0, 0] };
}

export class CharacterSecondaryMotion {
  constructor({ fixedStep = 1 / 120, maxSubsteps = 8 } = {}) {
    this.fixedStep = clamp(fixedStep, 1 / 240, 1 / 30);
    this.maxSubsteps = Math.max(1, Math.min(16, Math.trunc(maxSubsteps) || 8));
    this.accumulator = 0;
    this.time = 0;
    this.states = {};
    this.targets = {};
    for (const [group, names] of Object.entries(GROUPS)) {
      this.targets[group] = names;
      for (const name of names) this.states[name] = makeState();
    }
    this.snapshot = this.buildSnapshot();
  }

  update(dt, input = {}) {
    dt = clamp(dt, 0, 0.05);
    this.time += dt;
    this.accumulator = Math.min(this.accumulator + dt, this.fixedStep * this.maxSubsteps);
    const velocity = input.velocity ?? {};
    const acceleration = input.acceleration ?? {};
    const vx = clamp(velocity.x ?? 0, -8, 8);
    const vy = clamp(velocity.y ?? 0, -8, 8);
    const ax = clamp(acceleration.x ?? 0, -24, 24);
    const ay = clamp(acceleration.y ?? 0, -24, 24);
    const az = clamp(acceleration.z ?? 0, -24, 24);
    const gait = input.gait ?? 'idle';
    const movement = clamp(Math.hypot(vx, vy) / 6, 0, 1);
    const gaitBoost = gait === 'sprint' ? 1.65 : gait === 'jog' ? 1.25 : gait === 'walk' ? 0.85 : gait === 'crouch-walk' || gait === 'crawl' ? 0.55 : 0.18;
    const stance = input.stance ?? 'stand';
    const stanceScale = stance === 'prone' ? 0.38 : stance === 'sit' ? 0.25 : stance === 'crouch' ? 0.72 : 1;
    const recoil = clamp(input.recoil ?? 0, 0, 1);
    const impact = clamp(input.impact ?? 0, 0, 1);
    const aim = clamp(input.aimWeight ?? (input.aiming ? 1 : 0), 0, 1);
    const aimScale = 1 - aim * 0.42;
    const grounded = input.grounded !== false;

    // Inertial targets oppose player acceleration; impacts and recoil add brief impulses.
    const base = [
      clamp((-ay * 0.0022 + az * 0.0010 + recoil * 0.018 + impact * 0.025) * gaitBoost * stanceScale * aimScale, -0.08, 0.08),
      clamp((ax * 0.0028 + vx * 0.0015) * gaitBoost * stanceScale * aimScale, -0.07, 0.07),
      clamp((-ax * 0.0018 + vy * 0.0010) * gaitBoost * stanceScale * aimScale, -0.06, 0.06),
    ];
    const airborneScale = grounded ? 1 : 1.55;
    const stepCount = Math.min(this.maxSubsteps, Math.floor(this.accumulator / this.fixedStep));
    for (let step = 0; step < stepCount; step++) {
      const t = this.time - this.accumulator + (step + 1) * this.fixedStep;
      for (const [group, names] of Object.entries(this.targets)) {
        const p = PROFILES[group];
        for (let i = 0; i < names.length; i++) {
          const name = names[i];
          const state = this.states[name];
          const phase = p.phase + i * 0.41;
          const gaitWave = Math.sin(t * (gait === 'sprint' ? 15 : gait === 'jog' ? 11 : 7) + phase) * movement * gaitBoost * p.gain * stanceScale;
          const targetX = base[0] * (group === 'backpack' ? 1.0 : 0.55) * airborneScale + gaitWave;
          const targetY = base[1] * (group === 'straps' ? 0.75 : 1.0) + Math.cos(t * 5.3 + phase) * movement * p.gain * 0.45;
          const targetZ = base[2] * (group === 'pouches' || group === 'flaps' ? 1.3 : 0.65) + Math.sin(t * 4.1 + phase) * movement * p.gain * 0.35;
          dampAxis(state, 0, targetX, p.stiffness, p.damping, this.fixedStep, p.limits[0]);
          dampAxis(state, 1, targetY, p.stiffness, p.damping, this.fixedStep, p.limits[1]);
          dampAxis(state, 2, targetZ, p.stiffness, p.damping, this.fixedStep, p.limits[2]);
        }
      }
    }
    this.accumulator -= stepCount * this.fixedStep;
    if (stepCount === 0 && dt > 0) {
      // Keep low frame rates stable: no unbounded catch-up burst.
      this.accumulator = Math.min(this.accumulator, this.fixedStep * this.maxSubsteps);
    }
    this.snapshot = this.buildSnapshot();
    return this.snapshot;
  }

  buildSnapshot() {
    const nodes = {};
    for (const [name, state] of Object.entries(this.states)) {
      nodes[name] = { rotation: [...state.angle] };
    }
    return { time: this.time, nodeCount: Object.keys(nodes).length, nodes };
  }

  reset() {
    for (const state of Object.values(this.states)) {
      state.angle.fill(0);
      state.velocity.fill(0);
    }
    this.accumulator = 0;
    this.snapshot = this.buildSnapshot();
    return this.snapshot;
  }

  static get nodeNames() { return Object.values(GROUPS).flat(); }
  static get groups() { return Object.fromEntries(Object.entries(GROUPS).map(([k, v]) => [k, [...v]])); }
}

/** Apply spring rotations to named Three.js Object3D nodes without requiring Three.js import. */
export class ThreeGearSecondaryMotionAdapter {
  constructor(root) {
    if (!root?.traverse) throw new TypeError('root must be a Three.js Object3D-like tree');
    this.nodes = new Map();
    this.base = new Map();
    root.traverse((node) => {
      if (node?.name && CharacterSecondaryMotion.nodeNames.includes(node.name) && node.quaternion) {
        this.nodes.set(node.name, node);
        this.base.set(node.name, { x: node.quaternion.x, y: node.quaternion.y, z: node.quaternion.z, w: node.quaternion.w });
      }
    });
  }

  apply(snapshot) {
    const applied = [];
    for (const [name, node] of this.nodes) {
      const e = snapshot?.nodes?.[name]?.rotation;
      if (!e) continue;
      const [x, y, z] = e;
      // Euler XYZ to quaternion, then multiply base * delta.
      const c1 = Math.cos(x / 2), c2 = Math.cos(y / 2), c3 = Math.cos(z / 2);
      const s1 = Math.sin(x / 2), s2 = Math.sin(y / 2), s3 = Math.sin(z / 2);
      const dx = s1 * c2 * c3 + c1 * s2 * s3;
      const dy = c1 * s2 * c3 - s1 * c2 * s3;
      const dz = c1 * c2 * s3 + s1 * s2 * c3;
      const dw = c1 * c2 * c3 - s1 * s2 * s3;
      const b = this.base.get(name);
      const qx = b.w * dx + b.x * dw + b.y * dz - b.z * dy;
      const qy = b.w * dy - b.x * dz + b.y * dw + b.z * dx;
      const qz = b.w * dz + b.x * dy - b.y * dx + b.z * dw;
      const qw = b.w * dw - b.x * dx - b.y * dy - b.z * dz;
      node.quaternion.set(qx, qy, qz, qw);
      applied.push(name);
    }
    return applied;
  }

  restore() {
    for (const [name, node] of this.nodes) {
      const q = this.base.get(name);
      node.quaternion.set(q.x, q.y, q.z, q.w);
    }
  }
}


/** Compose the logical animation controller with gear spring motion and a Three.js node adapter. */
export class CharacterAnimationRuntime {
  constructor({ controller, secondaryMotion = new CharacterSecondaryMotion(), gearAdapter = null } = {}) {
    if (!controller?.update) throw new TypeError('controller.update is required');
    this.controller = controller;
    this.secondaryMotion = secondaryMotion;
    this.gearAdapter = gearAdapter;
    this.snapshot = null;
  }

  update(dt, input = {}) {
    const animation = this.controller.update(dt, input);
    const speed = Number.isFinite(input.speed) ? input.speed : (animation?.world?.speed ?? 0);
    const move = animation?.world?.move ?? input.move ?? { x: 0, y: 0 };
    const velocity = input.velocity ?? { x: (move.x ?? 0) * speed, y: (move.y ?? 0) * speed };
    const secondaryMotion = this.secondaryMotion.update(dt, {
      velocity, acceleration: input.acceleration, gait: animation?.world?.gait ?? 'idle',
      stance: animation?.world?.stance ?? 'stand', grounded: input.grounded,
      recoil: animation?.firstPerson?.recoil ?? 0, impact: input.impact ?? 0,
      aimWeight: animation?.firstPerson?.aimWeight ?? 0,
    });
    const appliedGearNodes = this.gearAdapter?.apply?.(secondaryMotion) ?? [];
    this.snapshot = { animation, secondaryMotion, appliedGearNodes };
    return this.snapshot;
  }

  reset() {
    this.secondaryMotion.reset();
    this.gearAdapter?.restore?.();
    this.snapshot = null;
  }
}
