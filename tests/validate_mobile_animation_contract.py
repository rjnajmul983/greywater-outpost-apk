"""Structural QA for the mobile-first candidate character animation contract.
Does not validate artistic quality, live playback, IK, collisions or gameplay.
"""
from pathlib import Path
import json, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_mobile_animation_candidate import read,get

REQUIRED_WORLD = [
 'ArmedIdle','Walk','Jog','Sprint','Backpedal','StrafeLeft','StrafeRight',
 'CrouchWalk','CrouchEnter','CrouchExit','CrouchIdle',
 'ProneEnter','ProneExit','ProneIdle','ProneCrawl',
 'SitEnter','SitExit','SitIdle','Jump','Land','Fall',
 'FallForward','FallBackward','FallLeft','FallRight',
 'GetUp','GetUpFront','GetUpBack','Stumble','StumbleBackward','StumbleLeft','StumbleRight',
 'LeanLeft','LeanRight','Aim','Fire','Reload','ReloadEmpty','Switch','Throw','Interact','Heal','HitReact'
]
REQUIRED_FP = [
 'Idle','Walk','Jog','Sprint','Backpedal','StrafeLeft','StrafeRight','CrouchWalk',
 'CrouchEnter','CrouchExit','ProneEnter','ProneExit','ProneCrawl','SitEnter','SitExit',
 'Jump','Land','Fall','FallForward','FallBackward','FallLeft','FallRight','GetUp','GetUpFront','GetUpBack',
 'Stumble','LeanLeft','LeanRight','ADS_Enter','ADS_Exit','Fire','Reload','ReloadEmpty','Switch','Throw','Interact','Heal','HitReact'
]

def audit(kind, required):
    filename=f'CHR_OperatorA_{kind}_MobileV03_CANDIDATE.glb'
    d,b=read(ROOT/'assets/models'/filename)
    names={a['name'] for a in d.get('animations',[])}
    missing=[n for n in required if f'{"World" if kind=="World" else "FP"}_{n}_Candidate' not in names]
    errors=[]; channels=0; keys=0
    for anim in d.get('animations',[]):
        if not anim.get('channels') or not anim.get('samplers'):
            errors.append(f"{anim.get('name')}: no animation channels/samplers")
            continue
        for channel in anim['channels']:
            channels += 1
            ni=channel.get('target',{}).get('node',-1)
            if ni<0 or ni>=len(d['nodes']): errors.append(f"{anim['name']}: invalid target node {ni}")
            sm=anim['samplers'][channel['sampler']]
            times=get(d,b,sm['input']).reshape(-1)
            values=get(d,b,sm['output'])
            keys += len(times)
            if len(times)<2 or not np.all(np.diff(times)>0): errors.append(f"{anim['name']}: non-monotonic/short time keys")
            if not np.isfinite(values).all(): errors.append(f"{anim['name']}: non-finite values")
            if channel['target']['path']=='rotation' and not np.allclose(np.linalg.norm(values,axis=1),1,atol=1e-4):
                errors.append(f"{anim['name']}: invalid quaternion norm")
    return {'file':filename,'clip_count':len(names),'required_clip_count':len(required),'missing_required_clips':missing,'channel_count':channels,'key_count':keys,'structural_errors':errors,'result':'PASS' if not missing and not errors else 'FAIL'}

if __name__=='__main__':
    results=[audit('World',REQUIRED_WORLD),audit('FP_Arms',REQUIRED_FP)]
    result={'results':results,'overall':'PASS' if all(r['result']=='PASS' for r in results) else 'FAIL',
      'scope':'GLB structure, clip coverage, key monotonicity, finite data and normalized rotation quaternions; no visual/runtime quality claim'}
    (ROOT/'reports/mobile_v03_5_animation_contract.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    if result['overall']!='PASS': raise SystemExit(1)
