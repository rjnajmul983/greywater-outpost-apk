from pathlib import Path
import json,math,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; R=ROOT/'reports'
profiles=json.load(open(R/'WEAPON_VIEWMODEL_GRIP_PROFILE_v0.4.json'))
shoulder=np.array([-.18,-.28,-.28]); elbow=np.array([-.05,-.58,-.15]); left_hand=np.array([.074,-.97,-.033]); right_hand=np.array([.17,-.72,-.07])
upper=float(np.linalg.norm(elbow-shoulder)); lower=float(np.linalg.norm(left_hand-elbow))
results=[]
for item in profiles:
 s=np.array(item['sockets']['support_hand_grip_local']); target=right_hand+s; err=float(np.linalg.norm(target-left_hand))
 b=(M/item['file']).read_bytes(); n,t=struct.unpack_from('<II',b,12); doc=json.loads(b[20:20+n].decode().rstrip()); names={x.get('name') for x in doc['nodes']}
 assert {'Socket_RightHandGrip','Socket_SupportHandGrip','Socket_Muzzle'}<=names
 reachable=float(np.linalg.norm(target-shoulder))<=upper+lower
 results.append({'weapon':item['file'],'right_hand_socket_world':right_hand.tolist(),'support_hand_target_world':target.tolist(),'left_hand_bind_world':left_hand.tolist(),'support_hand_alignment_error_m':err,'upper_arm_length_m':upper,'forearm_length_m':lower,'target_distance_m':float(np.linalg.norm(target-shoulder)),'arm_reachable':reachable,'status':'PASS' if err<.005 and reachable else 'FAIL'})
assert all(x['status']=='PASS' for x in results)
(R/'WEAPON_GRIP_ALIGNMENT_VALIDATION.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print(json.dumps(results,indent=2))
