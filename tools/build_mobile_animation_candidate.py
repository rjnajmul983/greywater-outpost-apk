"""Generate new engineering candidates without modifying v0.2 files.
Z-up prototype coordinates. Continuous garment sleeves/trousers, blended joint
weights, full-body/FP pose curves. NOT production art or motion capture.
"""
from pathlib import Path
import json,struct,math
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[1]; MODELS=ROOT/'assets/models'

def read(path):
 b=path.read_bytes(); i=12; d=None; buf=None
 while i<len(b):
  n,t=struct.unpack_from('<II',b,i); i+=8; c=b[i:i+n]; i+=n
  if t==0x4e4f534a:d=json.loads(c)
  if t==0x004e4942:buf=bytearray(c)
 return d,buf

def write(path,d,b):
 while len(b)%4:b.append(0)
 d['buffers'][0]['byteLength']=len(b)
 j=json.dumps(d,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
 path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(b))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(b),0x004e4942)+b)

def acc(d,b,a,typ,target=None,bounds=False):
 a=np.ascontiguousarray(a); b.extend(b'\0'*(-len(b)%4)); off=len(b); b.extend(a.tobytes()); v={'buffer':0,'byteOffset':off,'byteLength':a.nbytes}
 if target:v['target']=target
 d['bufferViews'].append(v); x={'bufferView':len(d['bufferViews'])-1,'componentType':{'f':5126,'H':5123,'I':5125}[a.dtype.char],'count':len(a),'type':typ}
 if bounds:x.update(min=np.atleast_1d(a.min(axis=0)).tolist(),max=np.atleast_1d(a.max(axis=0)).tolist())
 d['accessors'].append(x); return len(d['accessors'])-1

def get(d,b,i):
 a=d['accessors'][i]; v=d['bufferViews'][a['bufferView']]; dt={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]; n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]; return np.frombuffer(b,dtype=dt,count=a['count']*n,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n).copy()

def sleeve(d,b,name,points,radii,ids,material,parent,blend_width=.25):
 # ring surface with continuous topology, wrinkle variation, UV seam duplication
 p=np.array(points); N=35; S=24; t=np.linspace(0,1,N); dist=np.linalg.norm(np.diff(p,axis=0),axis=1); knots=np.r_[0,np.cumsum(dist)]/dist.sum(); verts=[]; uv=[]; weights=[]; joints=[]
 for k,u in enumerate(t):
  c=np.array([np.interp(u,knots,p[:,i]) for i in range(3)]); j=min(np.searchsorted(knots,u,side='right')-1,len(p)-2); axis=p[j+1]-p[j]; axis/=np.linalg.norm(axis); x=np.array([1.,0,0]); x-=axis*(x@axis); x/=np.linalg.norm(x); y=np.cross(axis,x)
  radius=np.interp(u,knots,radii); mid=knots[1]; w=np.clip((u-mid+blend_width/2)/blend_width,0,1); w=w*w*(3-2*w)
  for l in range(S+1):
   a=2*np.pi*l/S; fold=1+.035*np.sin(55*u+2*a)+.018*np.cos(9*a+27*u); verts.append(c+radius*fold*(np.cos(a)*x+.91*np.sin(a)*y)); uv.append([l/S,u]); joints.append([ids[0],ids[1],0,0]); weights.append([1-w,w,0,0])
 faces=[]
 for k in range(N-1):
  for l in range(S):
   a=k*(S+1)+l; z=a+S+1; faces.extend([[a,a+1,z],[a+1,z+1,z]])
 v=np.array(verts,dtype='<f4'); f=np.array(faces,dtype='<u4'); m=trimesh.Trimesh(v,f,process=False)
 # outward orientation check for the first ring; correct winding if needed
 if np.dot(m.face_normals[0],v[f[0]].mean(0)-p[0])<0: f=f[:,::-1]; m=trimesh.Trimesh(v,f,process=False)
 attrs={'POSITION':acc(d,b,v,'VEC3',34962,True),'NORMAL':acc(d,b,np.asarray(m.vertex_normals,dtype='<f4'),'VEC3',34962),'TEXCOORD_0':acc(d,b,np.array(uv,dtype='<f4'),'VEC2',34962),'JOINTS_0':acc(d,b,np.array(joints,dtype='<u2'),'VEC4',34962),'WEIGHTS_0':acc(d,b,np.array(weights,dtype='<f4'),'VEC4',34962)}
 d['meshes'].append({'name':name,'primitives':[{'attributes':attrs,'indices':acc(d,b,f.ravel(),'SCALAR',34963,True),'material':material,'mode':4}]}); d['nodes'].append({'name':name,'mesh':len(d['meshes'])-1,'skin':0}); parent['children'].append(len(d['nodes'])-1)

def clip(d,b,name,frames,loop=False):
 # frames: seconds, bone euler degrees, optional local translation delta
 lookup={n['name']:i for i,n in enumerate(d['nodes'])}; names=set().union(*(set(f[1]) for f in frames)); ts=np.array([f[0] for f in frames],dtype='<f4'); ti=acc(d,b,ts,'SCALAR',bounds=True); sam=[]; ch=[]
 for bone in sorted(names):
  if bone not in lookup:raise ValueError(bone)
  vals=np.array([f[1].get(bone,(0,0,0)) for f in frames]); q=Rotation.from_euler('xyz',vals,degrees=True).as_quat().astype('<f4'); out=acc(d,b,q,'VEC4'); sam.append({'input':ti,'output':out,'interpolation':'LINEAR'}); ch.append({'sampler':len(sam)-1,'target':{'node':lookup[bone],'path':'rotation'}})
 trans=set().union(*(set(f[2]) if len(f)>2 else set() for f in frames))
 for bone in sorted(trans):
  idx=lookup[bone]; base=np.array(d['nodes'][idx].get('translation',[0,0,0])); v=np.array([base+np.array(f[2].get(bone,(0,0,0)) if len(f)>2 else (0,0,0)) for f in frames],dtype='<f4'); out=acc(d,b,v,'VEC3'); sam.append({'input':ti,'output':out,'interpolation':'LINEAR'}); ch.append({'sampler':len(sam)-1,'target':{'node':idx,'path':'translation'}})
 d['animations'].append({'name':name,'samplers':sam,'channels':ch,'extras':{'loop':loop,'quality':'engineering pose candidate, not motion capture'}})

def world_clips(d,b):
 def stance(lean=12,hip=12,knee=24):
  return {'spine_01':(lean,0,0),'head':(-lean*.7,0,0),'thigh.L':(-hip,0,0),'thigh.R':(-hip,0,0),'calf.L':(knee,0,0),'calf.R':(knee,0,0),'foot.L':(hip-knee,0,0),'foot.R':(hip-knee,0,0),'upperarm.L':(-48,0,-12),'upperarm.R':(-37,0,12),'forearm.L':(-55,0,0),'forearm.R':(-66,0,0)}
 ready=stance(); crouch=stance(22,58,105); prone={'root':(90,0,0),'spine_01':(-8,0,0),'head':(-30,0,0),'upperarm.L':(-65,0,-20),'upperarm.R':(-65,0,20),'forearm.L':(-65,0,0),'forearm.R':(-65,0,0),'calf.L':(-8,0,0),'calf.R':(-8,0,0)}
 def frame(t,p,z=0):return (t,p,{'root':(0,0,z)})
 def merge(p,**kw):return {**p,**kw}
 clip(d,b,'World_ArmedIdle_Candidate',[frame(0,ready,-.04),frame(.8,merge(ready,chest=(2,0,0)),-.04),frame(1.6,ready,-.04)],True)
 for name,period,amp,lean,base,z in [('Walk',1.08,23,10,12,-.04),('Jog',.82,38,17,18,-.07),('Sprint',.64,53,26,22,-.09),('CrouchWalk',1.32,16,24,53,-.43),('Backpedal',1.2,17,8,14,-.05),('StrafeLeft',1.12,16,12,15,-.05),('StrafeRight',1.12,16,12,15,-.05)]:
  frames=[]
  for i in range(13):
   a=2*np.pi*i/12; p=stance(lean,base,base*1.65); side=1 if name=='StrafeLeft' else -1 if name=='StrafeRight' else 0; direction=-1 if name=='Backpedal' else 1
   for s,phase in [('L',a),('R',a+np.pi)]:
    swing=amp*np.sin(phase)*direction; knee=base*1.65+max(0,np.sin(phase+.65))*amp*.95
    p['thigh.'+s]=(-base-swing*(1-abs(side)*.75),0,side*amp*.65*np.sin(phase)); p['calf.'+s]=(knee,0,0); p['foot.'+s]=(base-knee+swing*.4,0,0)
   p['chest']=(0,2*np.sin(a),2*np.sin(a)); frames.append(frame(period*i/12,p,z+.024*np.cos(2*a)))
  clip(d,b,'World_'+name+'_Candidate',frames,True)
 for name,frames in {
 'CrouchEnter':[frame(0,ready,-.04),frame(.22,stance(17,35,64),-.22),frame(.55,crouch,-.43)],
 'CrouchExit':[frame(0,crouch,-.43),frame(.22,stance(17,35,64),-.22),frame(.55,ready,-.04)],
 'CrouchIdle':[frame(0,crouch,-.43),frame(.8,merge(crouch,chest=(2,0,0)),-.43),frame(1.6,crouch,-.43)],
 'ProneEnter':[frame(0,crouch,-.43),frame(.35,merge(crouch,root=(35,0,0)),-.3),frame(.9,prone,.23)],
 'ProneIdle':[frame(0,prone,.23),frame(1,merge(prone,chest=(1,0,0)),.23),frame(2,prone,.23)],
 'ProneCrawl':[frame(0,prone,.23),frame(.55,merge(prone,**{'thigh.L':(0,0,-16),'calf.L':(-30,0,0),'forearm.R':(-45,0,0)}),.23),frame(1.1,prone,.23)],
 'ProneExit':[frame(0,prone,.23),frame(.45,merge(crouch,root=(35,0,0)),-.3),frame(1,crouch,-.43)],
 'SitEnter':[frame(0,ready,-.04),frame(.45,stance(12,55,80),-.35),frame(.9,stance(4,85,92),-.48)],
 'SitIdle':[frame(0,stance(4,85,92),-.48),frame(1,stance(5,85,92),-.48),frame(2,stance(4,85,92),-.48)],
 'SitExit':[frame(0,stance(4,85,92),-.48),frame(.45,stance(12,55,80),-.35),frame(.9,ready,-.04)],
 'Jump':[frame(0,ready,-.04),frame(.16,stance(20,36,65),-.19),frame(.38,stance(8,35,48),.45),frame(.68,ready,.18)],
 'Land':[frame(0,ready,.04),frame(.13,stance(22,42,72),-.25),frame(.45,ready,-.04)],
 'Stumble':[frame(0,ready,-.04),frame(.25,merge(ready,root=(18,0,12)),-.15),frame(.65,ready,-.04)],
 'Fall':[frame(0,ready,-.04),frame(.28,merge(ready,root=(-30,0,15)),-.25),frame(.8,{'root':(-90,0,0),'calf.L':(12,0,0),'calf.R':(20,0,0)},.24)],
 'GetUp':[frame(0,{'root':(-90,0,0)},.24),frame(.45,merge(crouch,root=(-35,0,0)),-.36),frame(1.15,ready,-.04)],
 'LeanLeft':[frame(0,ready,-.04),frame(.25,merge(ready,spine_01=(12,-15,0)),-.04),frame(.6,ready,-.04)],
 'LeanRight':[frame(0,ready,-.04),frame(.25,merge(ready,spine_01=(12,15,0)),-.04),frame(.6,ready,-.04)],
 'Aim':[frame(0,ready,-.04),frame(.25,merge(ready,**{'upperarm.L':(-60,0,-12),'upperarm.R':(-55,0,12)}),-.04)],
 'Fire':[frame(0,ready,-.04),frame(.06,merge(ready,chest=(4,0,0)),-.04),frame(.2,ready,-.04)],
 'Reload':[frame(0,ready,-.04),frame(.4,merge(ready,**{'forearm.L':(-20,0,25)}),-.04),frame(1.15,merge(ready,**{'forearm.L':(-72,0,-15)}),-.04),frame(1.7,ready,-.04)],
 'Switch':[frame(0,ready,-.04),frame(.3,merge(ready,**{'upperarm.L':(-20,0,-15),'upperarm.R':(-15,0,15)}),-.04),frame(.7,ready,-.04)],
 'Throw':[frame(0,ready,-.04),frame(.4,merge(ready,**{'upperarm.R':(-105,0,20),'forearm.R':(-80,0,0)}),-.04),frame(.65,merge(ready,**{'upperarm.R':(-130,0,5),'forearm.R':(-10,0,0)}),-.04),frame(1,ready,-.04)],
 'Interact':[frame(0,ready,-.04),frame(.4,merge(ready,**{'upperarm.L':(-70,0,0),'forearm.L':(-15,0,0)}),-.04),frame(.8,ready,-.04)],
 'Heal':[frame(0,ready,-.04),frame(.6,merge(ready,**{'forearm.L':(-80,0,20),'forearm.R':(-85,0,-20)}),-.04),frame(1.6,ready,-.04)],
 'HitReact':[frame(0,ready,-.04),frame(.12,merge(ready,chest=(12,0,10)),-.08),frame(.45,ready,-.04)],
 }.items():clip(d,b,'World_'+name+'_Candidate',frames,name.endswith('Idle') or name=='ProneCrawl')

def fp_clips(d,b):
 for name,dur,peak in [('Idle',2,1),('Walk',1.08,3),('Jog',.82,5),('Sprint',.64,9),('CrouchWalk',1.32,2),('ProneCrawl',1.1,4),('Backpedal',1.2,3),('StrafeLeft',1.12,3),('StrafeRight',1.12,3)]:
  frames=[]
  for i in range(13):
   a=2*np.pi*i/12; frames.append((dur*i/12,{'fp_root':(peak*.4*np.sin(a),peak*.3*np.cos(a),peak*.2*np.sin(a))},{'fp_root':(.003*peak*np.sin(a),0,.002*peak*np.cos(2*a))}))
  clip(d,b,'FP_'+name+'_Candidate',frames,True)
 for name,dur,peak in [('CrouchEnter',.55,4),('CrouchExit',.55,-4),('ProneEnter',.9,12),('ProneExit',1,-12),('SitEnter',.9,6),('SitExit',.9,-6),('Jump',.68,-9),('Land',.45,10),('Stumble',.65,14),('Fall',.8,25),('GetUp',1.15,-20),('LeanLeft',.6,-8),('LeanRight',.6,8),('ADS_Enter',.25,-4),('ADS_Exit',.25,4),('Fire',.2,7),('Reload',1.7,14),('Switch',.7,20),('Throw',1,25),('Interact',.8,10),('Heal',1.6,12),('HitReact',.45,10)]:
  p={'fp_root':(peak,0,peak*.2)}
  if name in ['Reload','Interact','Heal']:p.update({'forearm.L':(20,0,25),'hand.L':(10,0,15)})
  if name=='Throw':p.update({'upperarm.R':(-30,0,25),'forearm.R':(-40,0,0)})
  clip(d,b,'FP_'+name+'_Candidate',[(0,{}),(dur*.4,p),(dur,{})])

def build(kind):
 base='CHR_OperatorA_'+('World' if kind=='world' else 'FP_Arms'); src=MODELS/(base+'_Rigged_CANDIDATE.glb'); dst=MODELS/(base+'_MobileV03_CANDIDATE.glb'); d,b=read(src); skin=d['skins'][0]; lookup={d['nodes'][j]['name']:i for i,j in enumerate(skin['joints'])}; parent=d['nodes'][0]; removed=[]
 for side,sign in [('L',-1),('R',1)]:
  if kind=='world':
   specs=[('Trouser', ['Thigh','Calf'],[(sign*.13,0,.97),(sign*.132,0,.55),(sign*.135,0,.16)],[.106,.086,.066],['thigh','calf']),('Sleeve',['UpperArm','Forearm'],[(sign*.34,0,1.55),(sign*.38,-.015,1.28),(sign*.41,-.04,1.02)],[.099,.077,.058],['upperarm','forearm'])]
  else:specs=[('FPSleeve',['FP_UpperArm','FP_Forearm'],[(sign*.435,.02,-.42),(sign*.315,-.18,-.12),(sign*.216,-.42,.02)],[.11,.085,.06],['upperarm','forearm'])]
  for label,old,pts,rad,bones in specs:
   ns=[i for i in parent['children'] if d['nodes'][i]['name'] in [side+'_'+x for x in old]]; assert len(ns)==2; mat=d['meshes'][d['nodes'][ns[0]]['mesh']]['primitives'][0]['material']; parent['children']=[i for i in parent['children'] if i not in ns]; removed+=ns
   sleeve(d,b,side+'_'+label+'_Continuous',pts,rad,[lookup[x+'.'+side] for x in bones],mat,parent)
 # old nodes remain unreferenced; remove mesh/skin to avoid accidental instantiation
 for i in removed:d['nodes'][i]={'name':d['nodes'][i]['name']+'_retired'}
 d['animations']=[]; (world_clips if kind=='world' else fp_clips)(d,b)
 d['asset']['extras']['quality']='MOBILE_V03_CANDIDATE — blended garment joints, hand/gear still rigid, pose curves not production motion, concept not matched'; write(dst,d,b)
 return {'file':dst.name,'clips':len(d['animations']),'names':[a['name'] for a in d['animations']],'continuous_meshes':len(removed)//2}
if __name__=='__main__':
 results=[build('world'),build('fp')]; (ROOT/'reports/mobile_v03_animation_build.json').write_text(json.dumps(results,indent=2)); print(json.dumps(results,indent=2))
