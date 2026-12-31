import fs from 'node:fs';
import path from 'node:path';
import { CharacterSecondaryMotion } from '../src/animation/CharacterSecondaryMotion.mjs';
const root = path.resolve(new URL('..', import.meta.url).pathname);
const out = path.join(root, 'reports', 'secondary_motion_profile_v0.4.4.csv');
const sim = new CharacterSecondaryMotion();
const lines = ['time,phase,backpack_pitch,backpack_roll,left_strap_pitch,right_pouch_pitch,cargo_flap_pitch'];
for (let frame = 0; frame <= 600; frame++) {
  const t = frame / 60;
  let input;
  if (t < 1) input = { gait: 'idle', stance: 'stand', grounded: true };
  else if (t < 3.5) input = { gait: 'sprint', stance: 'stand', velocity: { x: 0.8, y: 5.6 }, acceleration: { x: 2.5 * Math.sin(t * 3), y: -8.5 * Math.cos(t * 2), z: 0 }, grounded: true };
  else if (t < 4.5) input = { gait: 'walk', stance: 'stand', velocity: { x: 0.2, y: 1.6 }, acceleration: { x: -1.5, y: 2, z: 0 }, grounded: true, aimWeight: 1 };
  else if (t < 5.3) input = { gait: 'prone-idle', stance: 'prone', velocity: { x: 0, y: 0 }, grounded: true };
  else input = { gait: 'jog', stance: 'stand', velocity: { x: 0, y: 3.2 }, acceleration: { x: 0, y: -5, z: 0 }, impact: t < 5.35 ? 0.8 : 0, grounded: true };
  const s = sim.update(1 / 60, input);
  const n = s.nodes;
  lines.push([t.toFixed(4), t<1?'idle':t<3.5?'sprint':t<4.5?'aim-walk':t<5.3?'prone':'jog-recover', n.Backpack_Main.rotation[0], n.Backpack_Main.rotation[1], n.L_Backpack_Shoulder_Strap.rotation[0], n.R_Backpack_Side_Pouch.rotation[0], n.L_Cargo_Flap.rotation[0]].join(','));
}
fs.writeFileSync(out, lines.join('\n'));
console.log(JSON.stringify({file:out, samples:601, durationSeconds:10, phases:['idle','sprint','aim-walk','prone','jog-recover']}));
