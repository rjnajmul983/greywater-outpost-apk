"""Build first-person weapon viewmodels with grip-centered origin and GLTF sockets."""
from pathlib import Path
import json,math,struct
import numpy as np
import trimesh
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; R=ROOT/'reports'; M.mkdir(exist_ok=True,parents=True)

def read_glb(p):
 b=p.read_bytes(); off=12; doc=None; buf=None
 while off<len(b):
  n,t=struct.unpack_from('<II',b,off); off+=8; c=b[off:off+n]; off+=n
  if t==0x4e4f534a: doc=json.loads(c.decode().rstrip('\x00 '))
  elif t==0x004e4942: buf=bytearray(c)
 return doc,buf

def write_glb(p,doc,buf):
 doc['buffers'][0]['byteLength']=len(buf); j=json.dumps(doc,separators=(',',':')).encode()
 while len(j)%4:j+=b' '
 while len(buf)%4:buf.append(0)
 out=bytearray(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))); out.extend(struct.pack('<II',len(j),0x4e4f534a)); out.extend(j); out.extend(struct.pack('<II',len(buf),0x004e4942)); out.extend(buf); p.write_bytes(out)

def build(srcname,outname,scale,foregrip_y=-.30):
 src=M/srcname; scene=trimesh.load(src,force='scene')
 grip=scene.geometry['Pistol_Grip'].bounds.mean(0)
 ang=-math.pi/2; c,s=math.cos(ang),math.sin(ang)
 Rz=np.array([[c,-s,0],[s,c,0],[0,0,1]],float)
 S=np.eye(3)*scale
 Trot=Rz@S; offset=-(Trot@grip)
 for name,g in scene.geometry.items():
  if name=='Foregrip': g.apply_translation([0,foregrip_y,0])
  g.vertices=(np.asarray(g.vertices)@Trot.T)+offset
 out=M/outname; scene.export(out,file_type='glb')
 doc,buf=read_glb(out)
 # Add named attachment sockets as empty glTF nodes under the scene's world root.
 root=next((i for i,n in enumerate(doc['nodes']) if n.get('name')=='world'),0)
 profile={
  'coordinate_space':'weapon grip-centered local metres; muzzle points -Y; up +Z',
  'uniform_scale_from_source':scale,
  'source_grip_center':grip.tolist(),
  'right_hand_grip_local':[0,0,0],
  'support_hand_grip_local':(Trot@np.array([.55,foregrip_y,-.30])+offset).tolist(),
  'muzzle_socket_local':(Trot@np.array([1.45,0,-.005])+offset).tolist(),
  'optic_socket_local':(Trot@np.array([.04,0,.37])+offset).tolist(),
  'magazine_socket_local':(Trot@np.array([.03,0,-.50])+offset).tolist(),
  'forward_axis':[0,-1,0],'up_axis':[0,0,1]
 }
 socket_nodes=[]
 for name,key in [('Socket_RightHandGrip','right_hand_grip_local'),('Socket_SupportHandGrip','support_hand_grip_local'),('Socket_Muzzle','muzzle_socket_local'),('Socket_Optic','optic_socket_local'),('Socket_Magazine','magazine_socket_local')]:
  idx=len(doc['nodes']); doc['nodes'].append({'name':name,'translation':profile[key]}); socket_nodes.append(idx)
 doc['nodes'][root].setdefault('children',[]).extend(socket_nodes)
 doc['asset'].setdefault('extras',{})['weaponViewmodelProfile']=profile
 doc['asset']['generator']='GREYWATER OUTPOST Mobile v0.4 weapon viewmodel transform + grip sockets'
 write_glb(out,doc,buf)
 loaded=trimesh.load(out,force='scene')
 assert len(loaded.geometry)>0
 d,_=read_glb(out); socket_names={n.get('name') for n in d['nodes']}
 assert {'Socket_RightHandGrip','Socket_SupportHandGrip','Socket_Muzzle','Socket_Optic','Socket_Magazine'}<=socket_names
 return {'file':out.name,'bytes':out.stat().st_size,'mesh_count':len(loaded.geometry),'sockets':profile}

results=[build('WPN_Kestrel_C1_Prototype.glb','WPN_Kestrel_C1_FP_Viewmodel_v04.glb',.32,-.30),build('WPN_Longview_DMR_Prototype.glb','WPN_Longview_DMR_FP_Viewmodel_v04.glb',.32,-.30)]
(R/'WEAPON_VIEWMODEL_GRIP_PROFILE_v0.4.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print(json.dumps(results,indent=2))
