import { CFG, newState, step, fire, reload } from './sim.mjs';
import { loadGLB } from './glb.mjs';
import { mul, translate, rotY, rotX, perspective, identity, scale } from './math.mjs';

const $ = id => document.getElementById(id);
const canvas = $('c'), gl = canvas.getContext('webgl2', { antialias: true });
const VS = `#version 300 es
in vec3 p; in vec2 uv; uniform mat4 mvp, model; out vec3 w; out vec2 t;
void main(){ w=(model*vec4(p,1)).xyz; t=uv; gl_Position=mvp*vec4(p,1); }`;
const FS = `#version 300 es
precision highp float; in vec3 w; in vec2 t; uniform sampler2D tex; uniform vec4 color; uniform vec3 eye; uniform float glow; out vec4 o;
void main(){ vec3 n=normalize(cross(dFdx(w),dFdy(w)));
  float light=0.55+0.6*max(dot(n,normalize(vec3(0.4,0.8,0.3))),0.0);
  vec3 c=pow(texture(tex,t).rgb*color.rgb,vec3(0.85))*light;
  c=mix(c,vec3(1.0,0.25,0.15),glow);
  float fog=clamp((distance(w,eye)-25.0)/75.0,0.0,1.0);
  o=vec4(mix(c,vec3(0.56,0.65,0.72),fog),1); }`;
const shader = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
const prog = gl.createProgram();
gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS));
gl.linkProgram(prog); gl.useProgram(prog);
const U = Object.fromEntries(['mvp','model','color','eye','glow'].map(n => [n, gl.getUniformLocation(prog, n)]));

function texture(image) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  if (image) { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image); gl.generateMipmap(gl.TEXTURE_2D); }
  else { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([255,255,255,255])); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); }
  return t;
}
function upload({ data, image, color }) {
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  for (const [name, size, off] of [['p',3,0],['uv',2,12]]) {
    const a = gl.getAttribLocation(prog, name); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, size, gl.FLOAT, false, 20, off); }
  return { vao, count: data.length/5, tex: texture(image), color };
}
function draw(mesh, vp, model, glow = 0) {
  gl.uniformMatrix4fv(U.mvp, false, mul(vp, model)); gl.uniformMatrix4fv(U.model, false, model); gl.uniform1f(U.glow, glow);
  for (const m of mesh) { gl.bindVertexArray(m.vao); gl.bindTexture(gl.TEXTURE_2D, m.tex); gl.uniform4fv(U.color, m.color); gl.drawArrays(gl.TRIANGLES, 0, m.count); }
}

const FILES = { house: 'ENV_001_Rural_House_Prototype', warehouse: 'ENV_002_Warehouse_Prototype', tower: 'ENV_005_Watchtower_Prototype',
  tree: 'ENV_009_Woodland_Tree_Prototype', rock: 'ENV_011_Rock_Cluster_Prototype', crate: 'ENV_013_Loot_Crate_Prototype',
  enemy: 'CHR_OperatorA_World_Prototype', gun: 'WPN_Kestrel_C1_FP_Viewmodel_v04' };
// [model, x, z, quarter turns]
const MAP = [['warehouse',0,-24,0],['house',-20,4,1],['house',20,-4,3],['tower',26,20,0],['tower',-28,-26,0],
  ['crate',3,18,0],['crate',-6,8,0],['crate',9,0,0],['crate',-3,-8,0],['rock',-12,22,0],['rock',14,12,1],['rock',-32,-6,0],['rock',34,-16,1],
  ...[[-38,36],[-24,34],[-10,30],[14,34],[30,36],[40,8],[38,-34],[18,-38],[-18,-40],[-40,-14],[-38,18],[12,24],[-16,-12],[32,-30]].map(([x,z]) => ['tree',x,z,0])];

const meshes = {}, boxes = [], props = [];
let state = newState(), ready = false;
const input = { forward: 0, strafe: 0, firing: false };

function colliders(name, parts, x, z, turns) {
  if (name === 'tree') return boxes.push({ min: [x-0.35,0,z-0.35], max: [x+0.35,3,z+0.35] });
  const rot = rotY(turns*Math.PI/2);
  for (const b of parts) {
    const pts = [b.min, b.max].map(([a,,c]) => [rot[0]*a+rot[8]*c+x, rot[2]*a+rot[10]*c+z]);
    boxes.push({ min: [Math.min(pts[0][0],pts[1][0]), b.min[1], Math.min(pts[0][1],pts[1][1])],
                 max: [Math.max(pts[0][0],pts[1][0]), b.max[1], Math.max(pts[0][1],pts[1][1])] });
  }
}

async function load() {
  const parts = {};
  let done = 0;
  for (const [key, file] of Object.entries(FILES)) {
    const g = await loadGLB(`models/${file}.glb`);
    meshes[key] = g.primitives.map(upload); parts[key] = g.parts;
    $('msg').textContent = `Loading ${++done}/${Object.keys(FILES).length}`;
  }
  const s = 46, ground = [-s,0,-s,0,0, -s,0,s,0,0, s,0,s,0,0, -s,0,-s,0,0, s,0,s,0,0, s,0,-s,0,0];
  meshes.ground = [upload({ data: new Float32Array(ground), image: null, color: [0.23,0.3,0.16,1] })];
  for (const [name,x,z,turns] of MAP) {
    colliders(name, parts[name], x, z, turns);
    props.push({ mesh: meshes[name], model: mul(translate(x,0,z), rotY(turns*Math.PI/2)) });
  }
  ready = true;
  $('msg').textContent = 'Eliminate all 8 opponents';
  $('start').disabled = false;
}

let audio;
function beep(freq, len, vol) {
  if (!audio) return;
  const o = audio.createOscillator(), g = audio.createGain();
  o.type = 'sawtooth'; o.frequency.setValueAtTime(freq, audio.currentTime); o.frequency.exponentialRampToValueAtTime(40, audio.currentTime+len);
  g.gain.setValueAtTime(vol, audio.currentTime); g.gain.exponentialRampToValueAtTime(0.001, audio.currentTime+len);
  o.connect(g).connect(audio.destination); o.start(); o.stop(audio.currentTime+len);
}

let playing = false, last = performance.now(), kick = 0, marker = 0, bob = 0;
function frame(now) {
  const dt = Math.min((now-last)/1000, 0.05); last = now;
  if (playing && ready) {
    if (input.firing) {
      const r = fire(state, boxes);
      if (r) { kick = 1; beep(220, 0.09, 0.15); if (r.hit) marker = r.killed ? 0.4 : 0.15; }
    }
    for (const shot of step(state, input, dt, boxes)) beep(shot.hit ? 130 : 160, 0.12, 0.06);
    if (input.forward || input.strafe) bob += dt*9;
    if (state.over) end();
  }
  render();
  kick = Math.max(0, kick-dt*9); marker = Math.max(0, marker-dt);
  requestAnimationFrame(frame);
}

function render() {
  const w = Math.round(innerWidth*Math.min(devicePixelRatio, 1.5)), h = Math.round(innerHeight*Math.min(devicePixelRatio, 1.5));
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  gl.viewport(0,0,w,h); gl.enable(gl.DEPTH_TEST); gl.clearColor(0.56,0.65,0.72,1); gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  if (!ready) return;
  const p = state.player, proj = perspective(1.15, w/h, 0.05, 200);
  const view = mul(rotX(-p.pitch), mul(rotY(-p.yaw), translate(-p.x, -CFG.eye, -p.z))), vp = mul(proj, view);
  gl.uniform3f(U.eye, p.x, CFG.eye, p.z);
  draw(meshes.ground, vp, identity());
  for (const o of props) draw(o.mesh, vp, o.model);
  for (const e of state.enemies) {
    let model = mul(translate(e.x, 0, e.z), rotY(e.yaw));
    if (e.hp <= 0) model = mul(translate(e.x, 0.25, e.z), mul(rotY(e.yaw), rotX(-Math.PI/2)));
    draw(meshes.enemy, vp, model, e.flash > 0 ? 0.7 : 0);
  }
  // Weapon is drawn in camera space on top of the world.
  gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.uniform3f(U.eye, 0, 0, 0);
  const reloading = p.reload > 0 ? 0.25 : 0;
  draw(meshes.gun, proj, mul(translate(0.19, -0.23 - reloading + Math.sin(bob)*0.008, -0.62 + kick*0.04), mul(rotX(kick*0.05 - reloading), mul(rotY(Math.PI), scale(0.75)))));

  $('hp').textContent = p.hp;
  $('ammo').textContent = p.reload > 0 ? 'RELOAD…' : `${p.ammo}/${CFG.mag}`;
  $('left').textContent = state.enemies.filter(e => e.hp > 0).length;
  $('hurt').style.opacity = p.hurt*2;
  $('cross').classList.toggle('hit', marker > 0);
}

function end() {
  playing = false; input.firing = false;
  $('title').textContent = state.over === 'win' ? 'VICTORY' : 'YOU WERE DOWNED';
  $('msg').textContent = `Time: ${Math.round(state.time)}s`;
  $('start').textContent = 'PLAY AGAIN';
  $('menu').hidden = false;
}

$('start').onclick = () => {
  audio ||= new AudioContext(); audio.resume();
  state = newState(); playing = true; $('menu').hidden = true;
  Object.assign(input, { forward: 0, strafe: 0, firing: false });
};

function look(dx, dy) {
  const p = state.player;
  p.yaw -= dx*0.005; p.pitch = Math.max(-1.2, Math.min(1.2, p.pitch - dy*0.005));
}

// Touch: left half = joystick, anywhere else = look. Each finger is tracked separately.
const fingers = new Map();
addEventListener('pointerdown', e => {
  if (!playing) return;
  const id = e.target.id;
  if (id === 'reload') return reload(state);
  const role = id === 'fire' ? 'fire' : e.clientX < innerWidth*0.45 ? 'move' : 'look';
  if (role === 'fire') input.firing = true;
  if (role === 'move') { $('stick').style.left = `${e.clientX}px`; $('stick').style.top = `${e.clientY}px`; $('stick').hidden = false; }
  fingers.set(e.pointerId, { role, x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY });
});
addEventListener('pointermove', e => {
  const f = fingers.get(e.pointerId); if (!f) return;
  if (f.role === 'move') {
    const clamp = v => Math.max(-1, Math.min(1, v/55));
    input.strafe = clamp(e.clientX-f.sx); input.forward = -clamp(e.clientY-f.sy);
    $('knob').style.transform = `translate(${input.strafe*35}px,${-input.forward*35}px)`;
  } else look(e.clientX-f.x, e.clientY-f.y);  // fire finger can also aim
  f.x = e.clientX; f.y = e.clientY;
});
const release = e => {
  const f = fingers.get(e.pointerId); if (!f) return;
  fingers.delete(e.pointerId);
  if (f.role === 'fire') input.firing = false;
  if (f.role === 'move') { input.forward = input.strafe = 0; $('stick').hidden = true; $('knob').style.transform = ''; }
};
addEventListener('pointerup', release); addEventListener('pointercancel', release);

// Keyboard, for desktop testing.
const keys = new Set();
const fromKeys = () => { input.forward = keys.has('w') - keys.has('s'); input.strafe = keys.has('d') - keys.has('a'); input.firing = keys.has(' '); };
addEventListener('keydown', e => { const k = e.key.toLowerCase(); if (k === 'r') reload(state); keys.add(k); fromKeys(); });
addEventListener('keyup', e => { keys.delete(e.key.toLowerCase()); fromKeys(); });

window.gwo = { get state() { return state; }, get ready() { return ready; }, boxes };
load().catch(e => { $('msg').textContent = `Load failed: ${e.message}`; });
requestAnimationFrame(frame);
