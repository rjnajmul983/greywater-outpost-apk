"""Structural and CPU skinning validation for v0.4 GLB candidates.
Not a substitute for browser/Three.js animation playback or human visual QA.
"""
from pathlib import Path
import struct,json,math
import numpy as np
import trimesh
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; OUT=ROOT/'reports'
COMP={5126:np.dtype('<f4'),5123:np.dtype('<u2'),5125:np.dtype('<u4'),5121:np.dtype('u1')}
DIMS={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def read(path):
 b=path.read_bytes(); off=12; doc=None; buf=None
 assert b[:4]==b'glTF'
 while off<len(b):
  n,t=struct.unpack_from('<II',b,off); off+=8; chunk=b[off:off+n]; off+=n
  if t==0x4e4f534a: doc=json.loads(chunk.decode().rstrip('\x00 '))
  elif t==0x004e4942: buf=chunk
 return doc,buf
def acc(doc,buf,i):
 a=doc['accessors'][i]; bv=doc['bufferViews'][a['bufferView']]; dt=COMP[a['componentType']]; d=DIMS[a['type']]
 off=bv.get('byteOffset',0)+a.get('byteOffset',0); stride=bv.get('byteStride',dt.itemsize*d)
 arr=np.ndarray((a['count'],d),dtype=dt,buffer=buf,offset=off,strides=(stride,dt.itemsize))
 return np.array(arr,copy=True)
def qmat(q):
 x,y,z,w=q; n=x*x+y*y+z*z+w*w
 if n<1e-12:return np.eye(4)
 s=2/n
 xx=x*x*s; yy=y*y*s; zz=z*z*s; xy=x*y*s; xz=x*z*s; yz=y*z*s; wx=w*x*s; wy=w*y*s; wz=w*z*s
 m=np.eye(4); m[:3,:3]=[[1-yy-zz,xy-wz,xz+wy],[xy+wz,1-xx-zz,yz-wx],[xz-wy,yz+wx,1-xx-yy]]
 return m
def local_matrix(node):
 t=np.array(node.get('translation',[0,0,0]),float); r=node.get('rotation',[0,0,0,1]); sc=np.array(node.get('scale',[1,1,1]),float)
 m=qmat(r); m[:3,:3]=m[:3,:3]@np.diag(sc); m[:3,3]=t; return m
def hierarchy(doc, overrides=None):
 nodes=doc['nodes']; parent={}
 for i,n in enumerate(nodes):
  for c in n.get('children',[]): parent[c]=i
 cache={}
 def world(i):
  if i in cache:return cache[i]
  n=nodes[i]; lm=overrides.get(i,local_matrix(n)) if overrides else local_matrix(n)
  cache[i]=world(parent[i])@lm if i in parent else lm
  return cache[i]
 for i in range(len(nodes)): world(i)
 return cache,parent
def get_skin_mats(doc,buf,skin_idx,world,mesh_world):
 skin=doc['skins'][skin_idx]; joints=skin['joints']; ibm=acc(doc,buf,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
 invmesh=np.linalg.inv(mesh_world)
 return np.array([invmesh@world[j]@ibm[k] for k,j in enumerate(joints)])
def skin_mesh(doc,buf,node,world,pose_name='bind'):
 mesh=doc['meshes'][node['mesh']]; mats=get_skin_mats(doc,buf,node['skin'],world,np.eye(4))
 outputs=[]; original=[]; wsum=[]
 for prim in mesh['primitives']:
  p=acc(doc,buf,prim['attributes']['POSITION']).astype(float); j=acc(doc,buf,prim['attributes']['JOINTS_0']).astype(int); w=acc(doc,buf,prim['attributes']['WEIGHTS_0']).astype(float)
  wsum.append(np.abs(w.sum(1)-1).max())
  ph=np.column_stack([p,np.ones(len(p))]); out=np.zeros((len(p),3))
  for k in range(4):
   jj=j[:,k]; transformed=np.einsum('nij,nj->ni',mats[jj],ph)[:,:3]; out+=transformed*w[:,k,None]
  outputs.append(out); original.append(p)
 return np.vstack(original),np.vstack(outputs),max(wsum or [0])
def validate(path):
 doc,buf=read(path); loaded=trimesh.load(path,force='scene')
 assert len(loaded.geometry)>0
 assert len(doc.get('skins',[]))>=1 and len(doc.get('animations',[]))>0
 nodes=doc['nodes']; world,parent=hierarchy(doc)
 mesh_nodes=[n for n in nodes if 'mesh' in n and 'skin' in n]
 assert len(mesh_nodes)>0
 bind_err=0.; max_werr=0.; vertices=0
 for n in mesh_nodes:
  orig,out,werr=skin_mesh(doc,buf,n,world); vertices+=len(orig); max_werr=max(max_werr,werr); bind_err=max(bind_err,float(np.max(np.linalg.norm(orig-out,axis=1))))
 assert bind_err<1e-4, f'bind pose drift {bind_err}'
 assert max_werr<1e-4, f'weight sum error {max_werr}'
 # animation structure and sampled CPU deformation checks
 clip_results=[]
 for ai,anim in enumerate(doc['animations']):
  key_times=[]
  for s in anim['samplers']:
   times=acc(doc,buf,s['input']).ravel(); values=acc(doc,buf,s['output'])
   assert len(times)==len(values) and np.all(np.diff(times)>0)
   key_times.extend(times.tolist())
  assert key_times, f'clip without keys: {anim.get("name")}'
  sample_times=sorted(set([min(key_times),float(np.median(key_times)),max(key_times)]))
  maxdisp=0.; minz=1e9; maxcoord=0.
  for st in sample_times:
   overrides={}
   for ch in anim['channels']:
    sm=anim['samplers'][ch['sampler']]; ts=acc(doc,buf,sm['input']).ravel(); vals=acc(doc,buf,sm['output'])
    ix=int(np.argmin(np.abs(ts-st))); val=vals[ix]
    ni=ch['target']['node']; base=overrides.get(ni,local_matrix(nodes[ni])).copy(); pathprop=ch['target']['path']
    if pathprop=='rotation':
     rot=qmat(val); base[:3,:3]=rot[:3,:3]
    elif pathprop=='translation':
     base[:3,3]=val
    overrides[ni]=base
   wmat,_=hierarchy(doc,overrides)
   for n in mesh_nodes:
    orig,out,_=skin_mesh(doc,buf,n,wmat)
    if len(out):
     maxdisp=max(maxdisp,float(np.max(np.linalg.norm(out-orig,axis=1))))
     minz=min(minz,float(out[:,2].min())); maxcoord=max(maxcoord,float(np.max(np.abs(out))))
  assert np.isfinite(maxdisp) and np.isfinite(minz) and maxcoord<100
  clip_results.append({'name':anim.get('name'),'samples':len(sample_times),'max_vertex_displacement_m':round(maxdisp,4),'min_z_m':round(minz,4),'max_abs_coordinate_m':round(maxcoord,4)})
 ground_contact_pass=True
 if 'World' in path.name:
  ground_contact_pass=all(c['min_z_m']>=-1e-4 for c in clip_results)
  assert ground_contact_pass, 'world animation ground penetration detected'
 return {'file':path.name,'bytes':path.stat().st_size,'mesh_nodes':len(mesh_nodes),'vertices':vertices,'bones':len(doc['skins'][0]['joints']),'clips':len(doc['animations']),'bind_pose_max_error_m':bind_err,'max_weight_sum_error':max_werr,'roundtrip_meshes':len(loaded.geometry),'ground_contact_pass':ground_contact_pass,'clip_results':clip_results,'status':'STRUCTURAL + CPU SKIN + GROUND CONTACT PASS; NOT VISUAL RUNTIME PASS'}

results=[]
for f in ['CHR_OperatorA_World_v045_Face_Surface_Rigged_Candidate.glb','CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb']:
 results.append(validate(M/f))
(OUT/'CHARACTER_V045_FACE_CPU_SKIN_VALIDATION.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print(json.dumps(results,indent=2))
