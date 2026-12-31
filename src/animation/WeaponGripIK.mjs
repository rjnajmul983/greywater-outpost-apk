/**
 * Engine-independent two-bone IK for first-person weapon support-hand placement.
 * Coordinates are metres in the character/viewmodel local space.
 * The caller applies the returned elbow/wrist targets to its actual rig controls.
 */
const vec = v => [Number(v?.[0] ?? 0), Number(v?.[1] ?? 0), Number(v?.[2] ?? 0)];
const add = (a,b) => [a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const sub = (a,b) => [a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul = (a,s) => [a[0]*s,a[1]*s,a[2]*s];
const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const len = a => Math.hypot(a[0],a[1],a[2]);
const norm = (a,fallback=[0,0,1]) => { const l=len(a); return l>1e-8?mul(a,1/l):fallback; };

export function solveTwoBoneIK({ shoulder, target, upperLength, lowerLength, poleVector=[-1,0,0], epsilon=1e-4 }) {
  const a=vec(shoulder), requested=vec(target), l1=Math.max(epsilon,Number(upperLength)), l2=Math.max(epsilon,Number(lowerLength));
  const delta=sub(requested,a), requestedDistance=len(delta), direction=norm(delta,[0,-1,0]);
  const minReach=Math.abs(l1-l2)+epsilon, maxReach=l1+l2-epsilon;
  const clampedDistance=Math.max(minReach,Math.min(maxReach,requestedDistance));
  const wrist=add(a,mul(direction,clampedDistance));
  let pole=sub(vec(poleVector),mul(direction,dot(vec(poleVector),direction)));
  if(len(pole)<1e-6){ const fallback=Math.abs(direction[2])<.9?[0,0,1]:[1,0,0]; pole=sub(fallback,mul(direction,dot(fallback,direction))); }
  pole=norm(pole);
  const along=(l1*l1-l2*l2+clampedDistance*clampedDistance)/(2*clampedDistance);
  const height=Math.sqrt(Math.max(0,l1*l1-along*along));
  const elbow=add(add(a,mul(direction,along)),mul(pole,height));
  return {
    shoulder:a, elbow, wrist, requestedTarget:requested, clampedTarget:wrist,
    requestedDistance, solvedDistance:clampedDistance,
    upperLength:l1, lowerLength:l2,
    reachable:requestedDistance>=minReach && requestedDistance<=maxReach,
    stretchRatio:requestedDistance>maxReach?requestedDistance/maxReach:1,
  };
}

export function transformGripPoint({ point, position=[0,0,0], quaternion=[0,0,0,1], scale=1 }) {
  const p=mul(vec(point),Number(scale));
  const [x,y,z,w]=quaternion; const qv=[x,y,z];
  const t=mul(cross(qv,p),2); const rotated=add(p,add(mul(t,w),cross(qv,t)));
  return add(rotated,vec(position));
}

export function solveWeaponSupportHand({ shoulder, weaponPosition, weaponQuaternion=[0,0,0,1], weaponScale=1, supportGripLocal, upperLength=.42, lowerLength=.40, poleVector=[-1,.15,.1] }) {
  const target=transformGripPoint({point:supportGripLocal,position:weaponPosition,quaternion:weaponQuaternion,scale:weaponScale});
  return {...solveTwoBoneIK({shoulder,target,upperLength,lowerLength,poleVector}), target, source:'weapon-support-grip'};
}
