// Minimal loader for this repo's static, Z-up GLB props (no skins, no normals needed).
import { mul, identity, fromTRS } from './math.mjs';
const TYPES = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
const SIZE = { SCALAR: 1, VEC2: 2, VEC3: 3 };
// Z-up to Y-up: (x,y,z) -> (x,z,-y)
const UP = [1,0,0,0, 0,0,-1,0, 0,1,0,0, 0,0,0,1];

export async function loadGLB(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  const buf = await res.arrayBuffer(), view = new DataView(buf);
  const jsonLen = view.getUint32(12, true);
  const json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, jsonLen)));
  const bin = 28 + jsonLen;
  const read = i => {
    const a = json.accessors[i], v = json.bufferViews[a.bufferView], T = TYPES[a.componentType];
    const n = SIZE[a.type], stride = v.byteStride || n*T.BYTES_PER_ELEMENT;
    const start = bin + (v.byteOffset||0) + (a.byteOffset||0), out = new T(a.count*n);
    for (let e = 0; e < a.count; e++) out.set(new T(buf.slice(start+e*stride, start+e*stride+n*T.BYTES_PER_ELEMENT)), e*n);
    return out;
  };
  const groups = new Map(), parts = [];
  const visit = (index, parent) => {
    const node = json.nodes[index];
    const m = mul(parent, node.matrix || fromTRS(node.translation, node.rotation, node.scale));
    if (node.mesh !== undefined) for (const prim of json.meshes[node.mesh].primitives) {
      const pos = read(prim.attributes.POSITION);
      const uv = prim.attributes.TEXCOORD_0 !== undefined ? read(prim.attributes.TEXCOORD_0) : null;
      const idx = prim.indices !== undefined ? read(prim.indices) : pos.map((_, i) => i).slice(0, pos.length/3);
      const key = prim.material ?? -1;
      if (!groups.has(key)) groups.set(key, []);
      const out = groups.get(key), min = [1e9,1e9,1e9], max = [-1e9,-1e9,-1e9];
      for (const i of idx) {
        const [x,y,z] = [pos[i*3], pos[i*3+1], pos[i*3+2]];
        const p = [0,1,2].map(r => m[r]*x + m[4+r]*y + m[8+r]*z + m[12+r]);
        p.forEach((c, k) => { min[k] = Math.min(min[k], c); max[k] = Math.max(max[k], c); });
        out.push(...p, uv ? uv[i*2] : 0, uv ? uv[i*2+1] : 0);
      }
      parts.push({ min, max });
    }
    for (const c of node.children || []) visit(c, m);
  };
  for (const n of json.scenes[json.scene||0].nodes) visit(n, mul(identity(), UP));

  const primitives = [];
  for (const [key, data] of groups) {
    const mat = json.materials?.[key]?.pbrMetallicRoughness || {};
    let image = null;
    if (mat.baseColorTexture) {
      const img = json.images[json.textures[mat.baseColorTexture.index].source];
      const v = json.bufferViews[img.bufferView];
      image = await createImageBitmap(new Blob([new Uint8Array(buf, bin+(v.byteOffset||0), v.byteLength)], { type: img.mimeType }));
    }
    primitives.push({ data: new Float32Array(data), image, color: mat.baseColorFactor || [1,1,1,1] });
  }
  return { primitives, parts };
}
