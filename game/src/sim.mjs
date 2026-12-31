// Pure game rules (no DOM/WebGL) so they can be tested in Node.
export const CFG = { half: 45, radius: 0.35, eye: 1.6, speed: 4.6, enemySpeed: 2.2, mag: 30,
  fireDelay: 0.12, reloadTime: 1.6, damage: 25, enemyDamage: 7, enemyRange: 32 };

export const spawns = [[-24,-20],[22,-24],[28,6],[-30,8],[-8,-34],[10,-12],[-18,26],[24,28]];

export function newState() {
  return { time: 0, over: null,
    player: { x: 0, z: 36, yaw: 0, pitch: 0, hp: 100, ammo: CFG.mag, cooldown: 0, reload: 0, hurt: 0 },
    enemies: spawns.map(([x,z]) => ({ x, z, yaw: 0, hp: 100, wait: 1.5, alert: false, flash: 0 })) };
}

// boxes: {min:[x,y,z], max:[x,y,z]}
export function blocked(x, z, boxes, r = CFG.radius) {
  if (Math.abs(x) > CFG.half || Math.abs(z) > CFG.half) return true;
  return boxes.some(b => x > b.min[0]-r && x < b.max[0]+r && z > b.min[2]-r && z < b.max[2]+r
    && b.max[1] > 0.35 && b.min[1] < 1.7);
}

// Axis-separated so the body slides along walls.
export function move(o, dx, dz, boxes) {
  if (!blocked(o.x+dx, o.z, boxes)) o.x += dx;
  if (!blocked(o.x, o.z+dz, boxes)) o.z += dz;
}

// Distance along a unit ray to a box, or Infinity.
export function rayBox(o, d, b) {
  let near = 0, far = Infinity;
  for (let i = 0; i < 3; i++) {
    if (Math.abs(d[i]) < 1e-9) { if (o[i] < b.min[i] || o[i] > b.max[i]) return Infinity; continue; }
    let a = (b.min[i]-o[i])/d[i], c = (b.max[i]-o[i])/d[i];
    if (a > c) [a, c] = [c, a];
    near = Math.max(near, a); far = Math.min(far, c);
    if (near > far) return Infinity;
  }
  return near;
}

export const wallDistance = (o, d, boxes) => boxes.reduce((m,b) => Math.min(m, rayBox(o,d,b)), Infinity);
export const lookDir = p => [-Math.sin(p.yaw)*Math.cos(p.pitch), Math.sin(p.pitch), -Math.cos(p.yaw)*Math.cos(p.pitch)];

export function fire(s, boxes) {
  const p = s.player;
  if (s.over || p.cooldown > 0 || p.reload > 0) return null;
  if (p.ammo <= 0) { reload(s); return null; }
  p.ammo--; p.cooldown = CFG.fireDelay;
  const o = [p.x, CFG.eye, p.z], d = lookDir(p);
  let best = wallDistance(o, d, boxes), hit = null;
  for (const e of s.enemies) {
    if (e.hp <= 0) continue;
    const t = rayBox(o, d, { min: [e.x-0.45, 0, e.z-0.45], max: [e.x+0.45, 2.1, e.z+0.45] });
    if (t < best) { best = t; hit = e; }
  }
  if (hit) { hit.hp -= CFG.damage; hit.alert = true; hit.flash = 0.12; }
  if (s.enemies.every(e => e.hp <= 0)) s.over = 'win';
  return { hit: !!hit, killed: !!hit && hit.hp <= 0 };
}

export function reload(s) {
  const p = s.player;
  if (p.reload <= 0 && p.ammo < CFG.mag) p.reload = CFG.reloadTime;
}

// input: {forward, strafe} in -1..1
export function step(s, input, dt, boxes, random = Math.random) {
  if (s.over) return [];
  const p = s.player, shots = [];
  s.time += dt;
  p.cooldown = Math.max(0, p.cooldown-dt);
  p.hurt = Math.max(0, p.hurt-dt);
  if (p.reload > 0 && (p.reload -= dt) <= 0) p.ammo = CFG.mag;
  const len = Math.max(1, Math.hypot(input.forward, input.strafe));
  const f = input.forward/len*CFG.speed*dt, r = input.strafe/len*CFG.speed*dt;
  move(p, -Math.sin(p.yaw)*f + Math.cos(p.yaw)*r, -Math.cos(p.yaw)*f - Math.sin(p.yaw)*r, boxes);

  for (const e of s.enemies) {
    if (e.hp <= 0) continue;
    e.flash = Math.max(0, e.flash-dt);
    const dx = p.x-e.x, dz = p.z-e.z, dist = Math.hypot(dx, dz) || 1e-6;
    const sees = dist < CFG.enemyRange &&
      wallDistance([e.x, 1.5, e.z], [dx/dist, 0, dz/dist], boxes) > dist;
    if (sees) e.alert = true;
    if (!e.alert) continue;
    e.yaw = Math.atan2(dx, dz);
    if (!sees || dist > 14) move(e, dx/dist*CFG.enemySpeed*dt, dz/dist*CFG.enemySpeed*dt, boxes);
    if (!sees) { e.wait = Math.max(e.wait, 0.7); continue; }  // reaction delay after cover
    if ((e.wait -= dt) <= 0) {
      e.wait = 1.1 + random();
      const hit = random() < Math.max(0.15, 0.7 - dist/50);
      shots.push({ hit });
      if (hit) { p.hp = Math.max(0, p.hp-CFG.enemyDamage); p.hurt = 0.35; }
      if (p.hp === 0) { s.over = 'lose'; break; }
    }
  }
  return shots;
}
