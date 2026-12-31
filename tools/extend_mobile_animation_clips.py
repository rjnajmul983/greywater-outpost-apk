"""Append directional fall/recovery engineering clips to Mobile v0.3 GLBs.
These are deterministic pose candidates, not mocap or production animation.
"""
from pathlib import Path
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_mobile_animation_candidate import read,write,clip

MODELS=ROOT/'assets/models'

def frame(t, pose, z=0.0):
    return (t, pose, {'root': (0,0,z)})

def world_variants():
    path=MODELS/'CHR_OperatorA_World_MobileV03_CANDIDATE.glb'
    d,b=read(path)
    ready={
      'spine_01':(10,0,0),'head':(-7,0,0),
      'upperarm.L':(-48,0,-12),'upperarm.R':(-37,0,12),
      'forearm.L':(-55,0,0),'forearm.R':(-66,0,0),
      'thigh.L':(-12,0,0),'thigh.R':(-12,0,0),
      'calf.L':(24,0,0),'calf.R':(24,0,0),
    }
    prone={'root':(88,0,0),'spine_01':(-10,0,0),'head':(-24,0,0),
      'upperarm.L':(-68,0,-18),'upperarm.R':(-68,0,18),
      'forearm.L':(-62,0,0),'forearm.R':(-62,0,0),
      'calf.L':(-8,0,0),'calf.R':(-8,0,0)}
    crouch={'spine_01':(22,0,0),'head':(-15,0,0),'thigh.L':(-58,0,0),'thigh.R':(-58,0,0),
      'calf.L':(105,0,0),'calf.R':(105,0,0),'upperarm.L':(-48,0,-12),'upperarm.R':(-37,0,12),
      'forearm.L':(-55,0,0),'forearm.R':(-66,0,0)}
    variants={
      'FallForward': [frame(0,ready,-.03),frame(.18,{**ready,'spine_01':(28,0,0),'head':(-18,0,0),'upperarm.L':(-95,0,-25),'upperarm.R':(-95,0,25),'thigh.L':(-28,0,0),'thigh.R':(-28,0,0)},-.12),frame(.52,{**prone,'root':(78,0,0)},.16),frame(.82,prone,.20)],
      'FallBackward':[frame(0,ready,-.03),frame(.18,{**ready,'spine_01':(-28,0,0),'head':(18,0,0),'upperarm.L':(15,0,-22),'upperarm.R':(15,0,22),'thigh.L':(20,0,0),'thigh.R':(20,0,0)},-.12),frame(.52,{'root':(-82,0,0),'spine_01':(-16,0,0),'head':(25,0,0),'upperarm.L':(18,0,-20),'upperarm.R':(18,0,20),'calf.L':(28,0,0),'calf.R':(28,0,0)},.12),frame(.82,{'root':(-88,0,0),'spine_01':(-12,0,0),'head':(18,0,0),'upperarm.L':(12,0,-20),'upperarm.R':(12,0,20)},.18)],
      'FallLeft':[frame(0,ready,-.03),frame(.18,{**ready,'root':(0,22,0),'spine_01':(12,18,0),'head':(-8,-8,0),'upperarm.L':(-88,0,-30),'upperarm.R':(-12,0,24)},-.12),frame(.52,{'root':(0,75,0),'spine_01':(0,18,0),'head':(0,-8,0),'upperarm.L':(-70,0,-40),'upperarm.R':(-30,0,35),'thigh.L':(-18,0,0),'thigh.R':(-8,0,0)},.16),frame(.82,{'root':(0,82,0),'spine_01':(0,14,0),'head':(0,-8,0),'upperarm.L':(-68,0,-35),'upperarm.R':(-28,0,30)},.19)],
      'FallRight':[frame(0,ready,-.03),frame(.18,{**ready,'root':(0,-22,0),'spine_01':(12,-18,0),'head':(-8,8,0),'upperarm.L':(-12,0,-24),'upperarm.R':(-88,0,30)},-.12),frame(.52,{'root':(0,-75,0),'spine_01':(0,-18,0),'head':(0,8,0),'upperarm.L':(-30,0,-35),'upperarm.R':(-70,0,40),'thigh.L':(-8,0,0),'thigh.R':(-18,0,0)},.16),frame(.82,{'root':(0,-82,0),'spine_01':(0,-14,0),'head':(0,8,0),'upperarm.L':(-28,0,-30),'upperarm.R':(-68,0,35)},.19)],
      'GetUpFront':[frame(0,prone,.20),frame(.32,{**prone,'root':(55,0,0),'upperarm.L':(-30,0,-30),'upperarm.R':(-30,0,30),'thigh.L':(-38,0,0),'thigh.R':(-38,0,0)},-.08),frame(.72,crouch,-.34),frame(1.18,ready,-.03)],
      'GetUpBack':[frame(0,{'root':(-88,0,0),'spine_01':(-12,0,0),'head':(18,0,0),'upperarm.L':(12,0,-20),'upperarm.R':(12,0,20)},.18),frame(.32,{'root':(-45,0,0),'spine_01':(12,0,0),'head':(-8,0,0),'upperarm.L':(-20,0,-35),'upperarm.R':(-20,0,35),'thigh.L':(-35,0,0),'thigh.R':(-35,0,0)},-.08),frame(.72,crouch,-.34),frame(1.22,ready,-.03)],
      'StumbleBackward':[frame(0,ready,-.03),frame(.16,{**ready,'spine_01':(-18,0,0),'head':(12,0,0),'upperarm.L':(-28,0,-20),'upperarm.R':(-20,0,20),'thigh.L':(12,0,0),'thigh.R':(12,0,0)},-.08),frame(.42,ready,-.03)],
      'StumbleLeft':[frame(0,ready,-.03),frame(.16,{**ready,'spine_01':(8,18,0),'head':(-5,-12,0),'upperarm.L':(-18,0,-25),'upperarm.R':(-48,0,22)},-.08),frame(.42,ready,-.03)],
      'StumbleRight':[frame(0,ready,-.03),frame(.16,{**ready,'spine_01':(8,-18,0),'head':(-5,12,0),'upperarm.L':(-48,0,-22),'upperarm.R':(-18,0,25)},-.08),frame(.42,ready,-.03)],
    }
    variants['ReloadEmpty']=[(0,{}),(.52,{'upperarm.L':(24,0,22),'forearm.L':(18,0,28),'hand.L':(8,0,20)}),(1.36,{'upperarm.L':(18,0,16),'forearm.L':(8,0,12),'hand.L':(0,0,8)}),(1.82,{'upperarm.R':(-12,0,8),'forearm.R':(-28,0,0)}),(2.15,{})]
    existing={a['name'] for a in d['animations']}
    added=[]
    for name,frames in variants.items():
        full='World_'+name+'_Candidate'
        if full not in existing: clip(d,b,full,frames,False); added.append(full)
    d['asset'].setdefault('extras',{})['mobile_v03_5_animation_extension']='directional fall, get-up and stumble pose candidates; not production motion'
    write(path,d,b)
    return added

def fp_variants():
    path=MODELS/'CHR_OperatorA_FP_Arms_MobileV03_CANDIDATE.glb'
    d,b=read(path)
    variants={
      'FallForward':[(0,{'fp_root':(0,0,0)},{'fp_root':(0,0,0)}),(.18,{'fp_root':(25,0,0)},{'fp_root':(0,0,-.08)}),(.52,{'fp_root':(68,0,0)},{'fp_root':(0,0,-.18)}),(.82,{'fp_root':(72,0,0)},{'fp_root':(0,0,-.18)})],
      'FallBackward':[(0,{'fp_root':(0,0,0)},{'fp_root':(0,0,0)}),(.18,{'fp_root':(-24,0,0)},{'fp_root':(0,0,-.08)}),(.52,{'fp_root':(-66,0,0)},{'fp_root':(0,0,-.17)}),(.82,{'fp_root':(-70,0,0)},{'fp_root':(0,0,-.17)})],
      'FallLeft':[(0,{'fp_root':(0,0,0)},{'fp_root':(0,0,0)}),(.18,{'fp_root':(0,22,0)},{'fp_root':(-.06,0,-.04)}),(.52,{'fp_root':(0,60,0)},{'fp_root':(-.12,0,-.12)}),(.82,{'fp_root':(0,66,0)},{'fp_root':(-.12,0,-.12)})],
      'FallRight':[(0,{'fp_root':(0,0,0)},{'fp_root':(0,0,0)}),(.18,{'fp_root':(0,-22,0)},{'fp_root':(.06,0,-.04)}),(.52,{'fp_root':(0,-60,0)},{'fp_root':(.12,0,-.12)}),(.82,{'fp_root':(0,-66,0)},{'fp_root':(.12,0,-.12)})],
      'GetUpFront':[(0,{'fp_root':(70,0,0)},{'fp_root':(0,0,-.16)}),(.45,{'fp_root':(28,0,0)},{'fp_root':(0,0,-.08)}),(1.22,{'fp_root':(0,0,0)},{'fp_root':(0,0,0)})],
      'GetUpBack':[(0,{'fp_root':(-70,0,0)},{'fp_root':(0,0,-.16)}),(.45,{'fp_root':(-28,0,0)},{'fp_root':(0,0,-.08)}),(1.22,{'fp_root':(0,0,0)},{'fp_root':(0,0,0)})],
    }
    variants['ReloadEmpty']=[(0,{}),(.52,{'upperarm.L':(24,0,22),'forearm.L':(18,0,28),'hand.L':(8,0,20)}),(1.36,{'upperarm.L':(18,0,16),'forearm.L':(8,0,12),'hand.L':(0,0,8)}),(1.82,{'upperarm.R':(-12,0,8),'forearm.R':(-28,0,0)}),(2.15,{})]
    existing={a['name'] for a in d['animations']}
    added=[]
    for name,frames in variants.items():
        full='FP_'+name+'_Candidate'
        if full not in existing: clip(d,b,full,frames,False); added.append(full)
    d['asset'].setdefault('extras',{})['mobile_v03_5_animation_extension']='directional camera/arms fall and recovery pose candidates; not production motion'
    write(path,d,b)
    return added

if __name__=='__main__':
    world=world_variants(); fp=fp_variants()
    from build_mobile_animation_candidate import read as read_glb
    wd,_=read_glb(MODELS/'CHR_OperatorA_World_MobileV03_CANDIDATE.glb')
    fd,_=read_glb(MODELS/'CHR_OperatorA_FP_Arms_MobileV03_CANDIDATE.glb')
    report={'world_clip_count':len(wd['animations']),'first_person_clip_count':len(fd['animations']),'world_added':world, 'first_person_added':fp, 'quality':'engineering pose candidates only; visual/mocap/runtime validation required'}
    (ROOT/'reports/mobile_v03_5_clip_extension.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
