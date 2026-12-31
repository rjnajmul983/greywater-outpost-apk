"""Conservative flat-plane clearance correction for the pose candidate.
Not foot IK, physics, terrain adaptation or a production animation fix.
"""
import sys,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'tests'))
from inspect_mobile_animation import load,evaluate,get
from build_mobile_animation_candidate import acc,write
p=ROOT/'assets/models/CHR_OperatorA_World_MobileV03_CANDIDATE.glb'; data=load('World'); d,b,*_=data; root=next(i for i,n in enumerate(d['nodes']) if n['name']=='root'); changes=[]
for a in d['animations']:
 ch=next((c for c in a['channels'] if c['target']=={'node':root,'path':'translation'}),None)
 if ch is None:continue
 sm=a['samplers'][ch['sampler']]; oldt=get(d,b,sm['input']).ravel(); oldv=get(d,b,sm['output']); dur=float(oldt[-1]); ts=np.unique(np.r_[np.linspace(0,dur,9),oldt].astype('<f4')); vs=np.column_stack([np.interp(ts,oldt,oldv[:,k]) for k in range(3)]).astype('<f4'); correction=[]
 for i,t in enumerate(ts):
  pose=evaluate(data,a,float(t)); low=min(float(v[:,2].min()) for v,*_ in pose); delta=max(0,.012-low); vs[i,2]+=delta; correction.append(delta)
 if max(correction)>0:
  sm['input']=acc(d,b,ts,'SCALAR',bounds=True); sm['output']=acc(d,b,vs,'VEC3'); changes.append({'clip':a['name'],'max_lift_m':round(max(correction),4)})
write(p,d,b); (ROOT/'reports/mobile_v03_ground_correction.json').write_text(json.dumps(changes,indent=2)); print(len(changes),'clips adjusted')
