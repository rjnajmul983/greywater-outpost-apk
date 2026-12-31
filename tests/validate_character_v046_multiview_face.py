"""Fast structural + CPU skin validation focused on the new Operator A head mesh."""
from pathlib import Path
import json,struct
import numpy as np
from PIL import Image
from io import BytesIO
ROOT=Path(__file__).resolve().parents[1]; P=ROOT/'assets/models/CHR_OperatorA_World_v046_Multiview_Face_Rigged_Candidate.glb'; OUT=ROOT/'reports/CHARACTER_V046_MULTIVIEW_FACE_VALIDATION.json'
COMP={5121:np.dtype('u1'),5123:np.dtype('<u2'),5125:np.dtype('<u4'),5126:np.dtype('<f4')}; DIMS={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def read_glb(p):
 b=p.read_bytes(); assert b[:4]==b'glTF'; off=12; doc=None; blob=None
 while off<len(b):
  n,t=struct.unpack_from('<II',b,off); off+=8; chunk=b[off:off+n]; off+=n
  if t==0x4e4f534a:doc=json.loads(chunk.decode().rstrip('\x00 '))
  elif t==0x004e4942:blob=chunk
 return doc,blob
def acc(d,b,i):
 a=d['accessors'][i]; v=d['bufferViews'][a['bufferView']]; dt=COMP[a['componentType']]; n=DIMS[a['type']]; off=v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',dt.itemsize*n)
 x=np.ndarray((a['count'],n),dtype=dt,buffer=b,offset=off,strides=(stride,dt.itemsize)); x=np.array(x,copy=True).astype(np.float64)
 if a.get('normalized'):
  if a['componentType']==5121:x/=255
  elif a['componentType']==5123:x/=65535
 return x
def qmat(q):
 x,y,z,w=q; m=np.eye(4); m[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]; return m
def local(n):
 if 'matrix' in n:return np.array(n['matrix'],float).reshape(4,4).T
 t=np.array(n.get('translation',[0,0,0]),float); s=np.array(n.get('scale',[1,1,1]),float); m=qmat(n.get('rotation',[0,0,0,1])); m[:3,:3]=m[:3,:3]@np.diag(s); m[:3,3]=t; return m
def world_mats(d,over=None):
 nodes=d['nodes']; par={}
 for i,n in enumerate(nodes):
  for c in n.get('children',[]):par[c]=i
 cache={}
 def get(i):
  if i in cache:return cache[i]
  lm=(over or {}).get(i,local(nodes[i])); cache[i]=get(par[i])@lm if i in par else lm; return cache[i]
 for i in range(len(nodes)):get(i)
 return cache
def skin_positions(d,b,headnode,over=None):
 nodes=d['nodes']; skin=d['skins'][headnode['skin']]; w=world_mats(d,over); meshW=w[next(i for i,n in enumerate(nodes) if n is headnode)]; ib=acc(d,b,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1); inv=np.linalg.inv(meshW); mats=np.array([inv@w[j]@ib[k] for k,j in enumerate(skin['joints'])])
 prim=d['meshes'][headnode['mesh']]['primitives'][0]; p=acc(d,b,prim['attributes']['POSITION']); j=acc(d,b,prim['attributes']['JOINTS_0']).astype(int); ww=acc(d,b,prim['attributes']['WEIGHTS_0']); ph=np.column_stack([p,np.ones(len(p))]); out=np.zeros_like(p)
 for k in range(4):out+=(np.einsum('nij,nj->ni',mats[j[:,k]],ph)[:,:3])*ww[:,k,None]
 return p,out,ww,j
D,B=read_glb(P); nodes=D['nodes']; head=next(n for n in nodes if n.get('name')=='Head_Sculpt_v046_MultiView'); prim=D['meshes'][head['mesh']]['primitives'][0]; attrs=prim['attributes']; assert all(k in attrs for k in ['POSITION','JOINTS_0','WEIGHTS_0','TEXCOORD_0'])
p,o,w,j=skin_positions(D,B,head); bind_err=float(np.max(np.linalg.norm(p-o,axis=1))); werr=float(np.max(np.abs(w.sum(1)-1))); assert bind_err<1e-4 and werr<1e-4 and j.max()<len(D['skins'][0]['joints'])
uv=acc(D,B,attrs['TEXCOORD_0']); assert np.isfinite(uv).all() and uv.min()>=-1e-5 and uv.max()<=1.00001
# Validate all animation tracks; CPU skin sample head only for idle, walk, sprint, reload, prone.
for a in D['animations']:
 for s in a['samplers']:
  ts=acc(D,B,s['input']).ravel(); vals=acc(D,B,s['output']); assert len(ts)==len(vals) and len(ts)>=2 and np.all(np.diff(ts)>0) and np.isfinite(vals).all()
selected={'A_Idle_Combat_v04','A_Walk_RifleReady_v04','A_Sprint_RifleReady_v04','A_Prone_Idle_v04','A_Reload_Tactical_v04'}; samples=[]
for a in D['animations']:
 if a.get('name') not in selected:continue
 times=[]
 for s in a['samplers']:times.extend(acc(D,B,s['input']).ravel().tolist())
 t=float(np.median(times)); over={}
 for ch in a['channels']:
  sm=a['samplers'][ch['sampler']]; ts=acc(D,B,sm['input']).ravel(); vals=acc(D,B,sm['output']); ix=int(np.argmin(abs(ts-t))); ni=ch['target']['node']; base=over.get(ni,local(nodes[ni])).copy(); path=ch['target']['path']
  if path=='rotation':base[:3,:3]=qmat(vals[ix])[:3,:3]
  elif path=='translation':base[:3,3]=vals[ix]
  over[ni]=base
 p2,o2,_,_=skin_positions(D,B,head,over); disp=float(np.max(np.linalg.norm(o2-p2,axis=1))); assert np.isfinite(disp); samples.append({'clip':a['name'],'median_time':t,'head_max_displacement_m':disp})
assert len(samples)==len(selected)
# Embedded face base-color dimensions and bytes.
mat=next(m for m in D['materials'] if m.get('name')=='v046_multiview_reference_derived_skin'); texidx=mat['pbrMetallicRoughness']['baseColorTexture']['index']; imgidx=D['textures'][texidx]['source']; im=D['images'][imgidx]; bv=D['bufferViews'][im['bufferView']]; payload=B[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]; image=Image.open(BytesIO(payload)); dims=image.size
assert dims==(1024,2048)
report={'file':P.name,'bytes':P.stat().st_size,'head_mesh_vertices':len(p),'head_mesh_triangles':D['accessors'][prim['indices']]['count']//3 if 'indices' in prim else 'non-indexed','world_bones':len(D['skins'][0]['joints']),'world_animation_clips':len(D['animations']),'head_bind_pose_max_error_m':bind_err,'head_weight_sum_max_error':werr,'head_uv_range':[float(uv.min()),float(uv.max())],'face_albedo_resolution':dims,'sampled_clips':samples,'result':'PASS_STRUCTURAL_CPU_SKIN_MULTIVIEW_FACE; VISUAL_PHOTOREAL_GATE_NOT_PASSED'}
OUT.write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
