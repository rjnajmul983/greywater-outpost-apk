"""Attach starter skeletons and blockout animation clips to procedural GLBs.

This is a Python glTF/GLB post-processor used because Blender is unavailable.
It assigns rigid one-bone weights to the separate mesh parts. This creates a
real glTF skin + animation data for engineering prototypes, but it is NOT a
replacement for continuous production skin weights, animator polish or Blender
source files. All generated outputs are clearly marked CANDIDATE.
"""
from pathlib import Path
import json, struct, math
import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
MODELS=ROOT/'assets/models'

# Each bone: name, world-space head position, parent bone name.
WORLD_BONES=[
 ('root',(0,0,0),None),('pelvis',(0,0,.88),'root'),('spine_01',(0,0,1.08),'pelvis'),('spine_02',(0,0,1.30),'spine_01'),('chest',(0,0,1.48),'spine_02'),('neck',(0,0,1.62),'chest'),('head',(0,0,1.76),'neck'),
 ('clavicle.L',(-.34,0,1.55),'chest'),('upperarm.L',(-.34,0,1.55),'clavicle.L'),('forearm.L',(-.38,-.015,1.28),'upperarm.L'),('hand.L',(-.41,-.04,1.02),'forearm.L'),('finger1.L',(-.45,-.07,.96),'hand.L'),('finger2.L',(-.425,-.07,.96),'hand.L'),('finger3.L',(-.40,-.07,.96),'hand.L'),('finger4.L',(-.375,-.07,.96),'hand.L'),('thumb.L',(-.48,-.05,.99),'hand.L'),
 ('clavicle.R',(.34,0,1.55),'chest'),('upperarm.R',(.34,0,1.55),'clavicle.R'),('forearm.R',(.38,-.015,1.28),'upperarm.R'),('hand.R',(.41,-.04,1.02),'forearm.R'),('finger1.R',(.375,-.07,.96),'hand.R'),('finger2.R',(.40,-.07,.96),'hand.R'),('finger3.R',(.425,-.07,.96),'hand.R'),('finger4.R',(.45,-.07,.96),'hand.R'),('thumb.R',(.48,-.05,.99),'hand.R'),
 ('thigh.L',(-.13,0,1.00),'pelvis'),('calf.L',(-.132,0,.55),'thigh.L'),('foot.L',(-.135,0,.16),'calf.L'),('thigh.R',(.13,0,1.00),'pelvis'),('calf.R',(.132,0,.55),'thigh.R'),('foot.R',(.135,0,.16),'calf.R'),('backpack_socket',(0,.20,1.35),'chest')]
FP_BONES=[('fp_root',(0,0,0),None),('upperarm.L',(-.435,.02,-.42),'fp_root'),('forearm.L',(-.315,-.18,-.12),'upperarm.L'),('hand.L',(-.216,-.42,.02),'forearm.L'),('finger1.L',(-.253,-.49,.01),'hand.L'),('finger2.L',(-.228,-.49,.01),'hand.L'),('finger3.L',(-.203,-.49,.01),'hand.L'),('finger4.L',(-.178,-.49,.01),'hand.L'),('thumb.L',(-.156,-.46,.02),'hand.L'),('upperarm.R',(.435,.02,-.42),'fp_root'),('forearm.R',(.315,-.18,-.12),'upperarm.R'),('hand.R',(.216,-.42,.02),'forearm.R'),('finger1.R',(.178,-.49,.01),'hand.R'),('finger2.R',(.203,-.49,.01),'hand.R'),('finger3.R',(.228,-.49,.01),'hand.R'),('finger4.R',(.253,-.49,.01),'hand.R'),('thumb.R',(.276,-.46,.02),'hand.R')]
WEAPON_BONES=[('weapon_root',(0,0,0),None),('magazine',(-.02,0,-.40),'weapon_root'),('bolt',(.20,0,.10),'weapon_root')]

def read_glb(path):
 b=path.read_bytes();
 if b[:4]!=b'glTF': raise ValueError('bad GLB magic')
 off=12; doc=None; binary=None
 while off<len(b):
  n,t=struct.unpack_from('<II',b,off); off+=8; chunk=b[off:off+n]; off+=n
  if t==0x4e4f534a: doc=json.loads(chunk.decode('utf-8').rstrip('\x00 '))
  elif t==0x004e4942: binary=bytearray(chunk)
 if doc is None or binary is None: raise ValueError('missing GLB JSON/BIN')
 return doc,binary

def add_bin(doc,binary,data,target=None):
 while len(binary)%4: binary.append(0)
 off=len(binary); raw=bytes(data); binary.extend(raw)
 bv={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
 if target is not None: bv['target']=target
 doc.setdefault('bufferViews',[]).append(bv)
 return len(doc['bufferViews'])-1

def add_accessor(doc,bv,component,typ,count,mins=None,maxs=None):
 a={'bufferView':bv,'componentType':component,'count':count,'type':typ}
 if mins is not None:a['min']=mins
 if maxs is not None:a['max']=maxs
 doc.setdefault('accessors',[]).append(a)
 return len(doc['accessors'])-1

def tmat(p):
 x,y,z=p
 return [1,0,0,0, 0,1,0,0, 0,0,1,0, -x,-y,-z,1]

def q_euler(rx=0,ry=0,rz=0):
 # XYZ Euler -> quaternion x,y,z,w
 cx,sx=math.cos(rx/2),math.sin(rx/2); cy,sy=math.cos(ry/2),math.sin(ry/2); cz,sz=math.cos(rz/2),math.sin(rz/2)
 return [sx*cy*cz-cx*sy*sz,cx*sy*cz+sx*cy*sz,cx*cy*sz-sx*sy*cz,cx*cy*cz+sx*sy*sz]

def map_world(name):
 n=name.lower()
 if 'thigh' in n:return 'thigh.L' if n.startswith('l_') else 'thigh.R'
 if 'knee' in n or 'calf' in n:return 'calf.L' if n.startswith('l_') else 'calf.R'
 if 'boot' in n:return 'foot.L' if n.startswith('l_') else 'foot.R'
 if 'shoulder' in n or 'upperarm' in n:return 'upperarm.L' if n.startswith('l_') else 'upperarm.R'
 if 'forearm' in n:return 'forearm.L' if n.startswith('l_') else 'forearm.R'
 if 'glovepalm' in n:return 'hand.L' if n.startswith('l_') else 'hand.R'
 if 'finger_' in n:
  side='L' if n.startswith('l_') else 'R'; idx=int(n.rsplit('_',1)[1])+1; return f'finger{idx}.{side}'
 if 'thumb' in n:return 'thumb.L' if n.startswith('l_') else 'thumb.R'
 if 'pelvis' in n:return 'pelvis'
 if 'backpack' in n or 'strap' in n:return 'backpack_socket'
 if 'head' in n or 'helmet' in n or 'face' in n:return 'head'
 if 'neck' in n or 'collar' in n:return 'neck'
 if 'torso' in n:return 'spine_02'
 if 'chest' in n or 'vest' in n or 'pouch' in n:return 'chest'
 return 'spine_02'

def map_fp(name):
 n=name.lower(); side='L' if n.startswith('l_') else 'R'
 if 'upperarm' in n:return f'upperarm.{side}'
 if 'forearm' in n:return f'forearm.{side}'
 if 'finger_' in n:return f'finger{int(n.rsplit("_",1)[1])+1}.{side}'
 if 'thumb' in n:return f'thumb.{side}'
 return f'hand.{side}'

def map_weapon(name):
 return 'magazine' if ('magazine' in name.lower() or 'mag_rib' in name.lower()) else 'weapon_root'

def anim_sets(kind):
 if kind=='world':
  return {
   'A_Idle_Blockout':{'chest':[(0,0,0),(0,0,.012),(0,0,0)],'spine_02':[(0,0,0),(0,0,.006),(0,0,0)]},
   'A_Walk_Blockout':{'upperarm.L':[(.24,0,0),(-.24,0,0),(.24,0,0)],'upperarm.R':[(-.24,0,0),(.24,0,0),(-.24,0,0)],'thigh.L':[(-.32,0,0),(.32,0,0),(-.32,0,0)],'thigh.R':[(.32,0,0),(-.32,0,0),(.32,0,0)]},
   'A_Run_Blockout':{'upperarm.L':[(.48,0,0),(-.48,0,0),(.48,0,0)],'upperarm.R':[(-.48,0,0),(.48,0,0),(-.48,0,0)],'thigh.L':[(-.58,0,0),(.58,0,0),(-.58,0,0)],'thigh.R':[(.58,0,0),(-.58,0,0),(.58,0,0)]},
   'A_Aim_Blockout':{'upperarm.L':[(.0,0,-.28),(.0,0,-.28),(.0,0,-.28)],'upperarm.R':[(.0,0,.28),(.0,0,.28),(.0,0,.28)]},
   'A_Fire_Blockout':{'chest':[(.02,0,0),(-.04,0,0),(0,0,0)],'upperarm.L':[(.05,0,0),(-.06,0,0),(0,0,0)],'upperarm.R':[(.05,0,0),(-.06,0,0),(0,0,0)]},
   'A_Reload_Blockout':{'forearm.L':[(0,0,0),(.3,0,.15),(-.12,0,-.08)],'hand.L':[(0,0,0),(0,-.08,-.03),(0,.02,.01)]},
   'A_Grenade_Throw_Blockout':{'upperarm.R':[(0,0,0),(-.45,0,.35),(.4,0,-.1)],'forearm.R':[(0,0,0),(-.55,0,.25),(.25,0,-.2)]}}
 if kind=='fp':
  return {
   'FP_Idle_Blockout':{'upperarm.L':[(0,0,0),(.01,0,0),(0,0,0)],'upperarm.R':[(0,0,0),(-.01,0,0),(0,0,0)]},
   'FP_ADS_Enter_Blockout':{'upperarm.L':[(0,0,0),(.02,0,-.04),(.01,0,-.03)],'upperarm.R':[(0,0,0),(-.02,0,.04),(-.01,0,.03)]},
   'FP_Fire_Recoil_Blockout':{'upperarm.L':[(0,0,0),(-.08,0,0),(0,0,0)],'upperarm.R':[(0,0,0),(-.08,0,0),(0,0,0)]},
   'FP_Reload_Blockout':{'forearm.L':[(0,0,0),(.25,0,.12),(-.10,0,-.08)],'hand.L':[(0,0,0),(0,-.06,-.04),(0,.02,.02)]},
   'FP_Grenade_Throw_Blockout':{'upperarm.R':[(0,0,0),(-.35,0,.35),(.35,0,-.15)],'forearm.R':[(0,0,0),(-.55,0,.25),(.25,0,-.25)]}}
 if kind=='weapon':
  return {
   'Weapon_Idle_Blockout':{'weapon_root':[(0,0,0),(0,0,.005),(0,0,0)]},
   'Weapon_Fire_Recoil_Blockout':{'weapon_root':[(0,0,0),(.035,0,0),(0,0,0)]},
   'Weapon_ADS_Blockout':{'weapon_root':[(0,0,0),(0,0,0),(0,0,0)]},
   'Weapon_Reload_Blockout':{'magazine':[(0,0,0),(0,0,-.20),(0,0,-.28)]}}

def build(src, dst, bones, kind, mapfn):
 doc,binbuf=read_glb(src)
 nodes=doc['nodes']; mesh_nodes=[(i,n) for i,n in enumerate(nodes) if 'mesh' in n]
 bone_names=[b[0] for b in bones]; bone_idx={n:i for i,n in enumerate(bone_names)}
 # append skin attributes to every primitive, based on its owning node name
 for ni,node in mesh_nodes:
  bname=mapfn(node.get('name',''))
  if bname not in bone_idx:bname=bone_names[0]
  ji=bone_idx[bname]
  mesh=doc['meshes'][node['mesh']]
  for prim in mesh['primitives']:
   pos_acc=doc['accessors'][prim['attributes']['POSITION']]; count=pos_acc['count']
   joints=np.zeros((count,4),dtype='<u2'); joints[:,0]=ji
   weights=np.zeros((count,4),dtype='<f4'); weights[:,0]=1.0
   jbv=add_bin(doc,binbuf,joints.tobytes(),34962); jacc=add_accessor(doc,jbv,5123,'VEC4',count,[int(ji),0,0,0],[int(ji),0,0,0])
   wbv=add_bin(doc,binbuf,weights.tobytes(),34962); wacc=add_accessor(doc,wbv,5126,'VEC4',count,[0,0,0,0],[1,0,0,0])
   prim['attributes']['JOINTS_0']=jacc; prim['attributes']['WEIGHTS_0']=wacc
  node['skin']=0
 # build skeleton node hierarchy with local translation from world-space joint heads
 bone_node_indices=[]; bone_heads={b[0]:np.array(b[1],dtype=float) for b in bones}; children={b[0]:[] for b in bones}
 for name,head,parent in bones:
  idx=len(nodes); bone_node_indices.append(idx)
  n={'name':name,'translation':list(map(float,head)) if parent is None else list(map(float,bone_heads[name]-bone_heads[parent]))}
  nodes.append(n)
  if parent: children[parent].append(idx)
 # Add children arrays after all node indices known
 for i,(name,head,parent) in enumerate(bones):
  if children[name]: nodes[bone_node_indices[i]]['children']=children[name]
 root_idx=len(nodes); nodes.append({'name':'BR01_Skeleton_Root','children':[bone_node_indices[i] for i,b in enumerate(bones) if b[2] is None]})
 # Inverse bind matrices use world-space joint translations; local matrices are translation-only.
 ibm=[]
 for name,head,parent in bones: ibm.extend(tmat(head))
 ibm=np.array(ibm,dtype='<f4')
 ibv=add_bin(doc,binbuf,ibm.tobytes()); iba=add_accessor(doc,ibv,5126,'MAT4',len(bones))
 doc.setdefault('skins',[]).append({'name':f'{kind}_prototype_skin','joints':bone_node_indices,'skeleton':root_idx,'inverseBindMatrices':iba})
 # add root to default scene
 scene=doc['scenes'][doc.get('scene',0)]; scene.setdefault('nodes',[]).append(root_idx)
 # animation clips
 animations=[]
 for aname, tracks in anim_sets(kind).items():
  times=np.array([0,.5,1],dtype='<f4'); tv=add_bin(doc,binbuf,times.tobytes()); ta=add_accessor(doc,tv,5126,'SCALAR',3,[0],[1])
  samplers=[]; channels=[]
  for bname, eulers in tracks.items():
   if bname not in bone_idx: continue
   q=np.array([q_euler(*e) for e in eulers],dtype='<f4')
   ov=add_bin(doc,binbuf,q.tobytes()); oa=add_accessor(doc,ov,5126,'VEC4',3)
   si=len(samplers); samplers.append({'input':ta,'output':oa,'interpolation':'LINEAR'})
   channels.append({'sampler':si,'target':{'node':bone_node_indices[bone_idx[bname]],'path':'rotation'}})
  if channels: animations.append({'name':aname,'samplers':samplers,'channels':channels})
 doc['animations']=doc.get('animations',[])+animations
 # Update buffer length and metadata
 doc['buffers'][0]['byteLength']=len(binbuf)
 doc.setdefault('asset',{})['generator']='BR-01 procedural GLB rig post-processor (rigid prototype weights)'
 doc['asset'].setdefault('extras',{})['quality']='CANDIDATE_ONLY — rigid one-bone mesh-part weights; requires production skinning and animation QA'
 # Write GLB with aligned chunks
 j=json.dumps(doc,separators=(',',':')).encode('utf-8')
 while len(j)%4:j+=b' '
 while len(binbuf)%4:binbuf.append(0)
 total=12+8+len(j)+8+len(binbuf)
 out=bytearray(struct.pack('<4sII',b'glTF',2,total))
 out.extend(struct.pack('<II',len(j),0x4e4f534a)); out.extend(j)
 out.extend(struct.pack('<II',len(binbuf),0x004e4942)); out.extend(binbuf)
 dst.write_bytes(out)
 # integrity + skin metadata check
 d2,b2=read_glb(dst); sc=trimesh.load(dst,force='scene')
 if len(sc.geometry)==0 or len(d2.get('skins',[]))<1 or not d2.get('animations'):
  raise RuntimeError(f'Rigged candidate integrity failed: {dst.name}')
 return {'source':src.name,'output':dst.name,'mesh_nodes':len(mesh_nodes),'bones':len(bones),'animations':[a['name'] for a in animations],'bytes':dst.stat().st_size,'roundtrip_meshes':len(sc.geometry),'skin_count':len(d2['skins']),'status':'CANDIDATE — rigid weights, not production rig'}

results=[]
results.append(build(MODELS/'CHR_OperatorA_World_Prototype.glb',MODELS/'CHR_OperatorA_World_Rigged_CANDIDATE.glb',WORLD_BONES,'world',map_world))
results.append(build(MODELS/'CHR_OperatorA_FP_Arms_Prototype.glb',MODELS/'CHR_OperatorA_FP_Arms_Rigged_CANDIDATE.glb',FP_BONES,'fp',map_fp))
for src,name in [('WPN_Kestrel_C1_Prototype.glb','WPN_Kestrel_C1_Viewmodel_Rigged_CANDIDATE.glb'),('WPN_Longview_DMR_Prototype.glb','WPN_Longview_DMR_Viewmodel_Rigged_CANDIDATE.glb')]:
 results.append(build(MODELS/src,MODELS/name,WEAPON_BONES,'weapon',map_weapon))
(ROOT/'reports'/'rigged_candidate_report.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print(json.dumps(results,indent=2))
