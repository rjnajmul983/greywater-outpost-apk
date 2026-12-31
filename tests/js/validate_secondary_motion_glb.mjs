import fs from 'node:fs';
import assert from 'node:assert/strict';
import { CharacterSecondaryMotion } from '../../src/animation/CharacterSecondaryMotion.mjs';
const file = new URL('../../assets/models/CHR_OperatorA_World_v043_Surface_Rigged_Candidate.glb', import.meta.url);
const bytes = fs.readFileSync(file);
assert.equal(bytes.toString('ascii', 0, 4), 'glTF');
assert.equal(bytes.readUInt32LE(4), 2);
let offset = 12, doc;
while (offset < bytes.length) {
  const length = bytes.readUInt32LE(offset), type = bytes.readUInt32LE(offset + 4); offset += 8;
  const chunk = bytes.subarray(offset, offset + length); offset += length;
  if (type === 0x4e4f534a) doc = JSON.parse(chunk.toString('utf8').trim());
}
assert.ok(doc?.nodes?.length);
const indexByName = new Map(doc.nodes.map((node, index) => [node.name, index]));
const missing = CharacterSecondaryMotion.nodeNames.filter(name => !indexByName.has(name));
assert.deepEqual(missing, [], `Missing authored secondary-motion nodes: ${missing.join(', ')}`);
const animated = new Set();
for (const animation of doc.animations ?? []) for (const channel of animation.channels ?? []) {
  const node = doc.nodes[channel.target?.node];
  if (node?.name) animated.add(node.name);
}
const conflicts = CharacterSecondaryMotion.nodeNames.filter(name => animated.has(name));
assert.deepEqual(conflicts, [], `Secondary motion would overwrite authored animation tracks: ${conflicts.join(', ')}`);
const report = {
  asset: 'CHR_OperatorA_World_v043_Surface_Rigged_Candidate.glb',
  nodes: doc.nodes.length,
  animationClips: doc.animations?.length ?? 0,
  secondaryMotionTargets: CharacterSecondaryMotion.nodeNames.length,
  targetNodesFound: CharacterSecondaryMotion.nodeNames.length,
  animationTrackConflicts: conflicts.length,
  groups: Object.fromEntries(Object.entries(CharacterSecondaryMotion.groups).map(([k,v]) => [k,v.length])),
  result: 'PASS',
};
console.log(JSON.stringify(report, null, 2));
