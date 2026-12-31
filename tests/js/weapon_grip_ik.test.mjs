import test from 'node:test';
import assert from 'node:assert/strict';
import { solveTwoBoneIK, transformGripPoint, solveWeaponSupportHand } from '../../src/animation/WeaponGripIK.mjs';
const near=(a,b,tol=1e-5)=>Math.abs(a-b)<=tol;
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);

test('two-bone IK returns an elbow and wrist with segment lengths preserved',()=>{
 const r=solveTwoBoneIK({shoulder:[0,0,0],target:[0,-.55,0],upperLength:.42,lowerLength:.40,poleVector:[-1,0,0]});
 assert.ok(near(dist(r.shoulder,r.elbow),.42,1e-4));
 assert.ok(near(dist(r.elbow,r.wrist),.40,1e-4));
 assert.ok(r.reachable);
});

test('unreachable support grip clamps to arm reach and reports stretch ratio',()=>{
 const r=solveTwoBoneIK({shoulder:[0,0,0],target:[0,-2,0],upperLength:.42,lowerLength:.40});
 assert.equal(r.reachable,false);
 assert.ok(r.stretchRatio>1);
 assert.ok(near(r.solvedDistance,.42+.40-1e-4,1e-5));
});

test('grip point transform respects translation and 90-degree yaw',()=>{
 const q=[0,0,Math.sin(Math.PI/4),Math.cos(Math.PI/4)];
 const p=transformGripPoint({point:[1,0,0],position:[.2,.3,.4],quaternion:q,scale:.5});
 assert.ok(near(p[0],.2)); assert.ok(near(p[1],.8)); assert.ok(near(p[2],.4));
});

test('weapon support hand solver targets the transformed support socket',()=>{
 const r=solveWeaponSupportHand({shoulder:[-.2,0,-.2],weaponPosition:[.1,-.3,-.1],supportGripLocal:[-.1,-.25,.05],upperLength:.5,lowerLength:.5});
 assert.deepEqual(r.target,[0,-.55,-.05]);
 assert.ok(Number.isFinite(r.elbow[0]) && Number.isFinite(r.elbow[1]) && Number.isFinite(r.elbow[2]));
});

test('GREYWATER OUTPOST Kestrel FP support grip is reachable from the left arm bind pose',()=>{
  const shoulder=[-.18,-.28,-.28];
  const elbow=[-.05,-.58,-.15];
  const leftHand=[.074,-.97,-.033];
  const rightHandSocket=[.17,-.72,-.07];
  const upperLength=dist(shoulder,elbow);
  const lowerLength=dist(elbow,leftHand);
  const profileSupportGrip=[-.096,-.2496,.0368];
  const target=transformGripPoint({point:profileSupportGrip,position:rightHandSocket,scale:1});
  const result=solveTwoBoneIK({shoulder,target,upperLength,lowerLength,poleVector:[-.2,.1,.15]});
  assert.ok(dist(target,leftHand)<.001);
  assert.ok(result.reachable);
  assert.ok(result.stretchRatio<=1.001);
});
