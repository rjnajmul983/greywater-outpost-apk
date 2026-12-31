from pathlib import Path
import re,struct,json
ROOT=Path(__file__).resolve().parents[1]
s=(ROOT/'src/animation/ThreeMixerAdapter.mjs').read_text()
pairs=dict(re.findall(r"(World_[A-Za-z0-9]+_Candidate|FP_[A-Za-z0-9]+_Candidate): '([^']+)'",s))
def names(path):
 b=path.read_bytes(); off=12; doc=None
 while off<len(b):
  n,t=struct.unpack_from('<II',b,off); off+=8; c=b[off:off+n]; off+=n
  if t==0x4e4f534a: doc=json.loads(c.decode().rstrip('\x00 '))
 return {a['name'] for a in doc.get('animations',[])}
world=names(ROOT/'assets/models/CHR_OperatorA_World_v04_Rigged_Candidate.glb')
fp=names(ROOT/'assets/models/CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb')
missing=[]
for key,target in pairs.items():
 present=world if key.startswith('World_') else fp
 if target not in present: missing.append((key,target))
result={'world_aliases':sum(k.startswith('World_') for k in pairs),'fp_aliases':sum(k.startswith('FP_') for k in pairs),'world_clips':len(world),'fp_clips':len(fp),'missing':missing,'result':'PASS' if not missing else 'FAIL'}
print(json.dumps(result,indent=2))
if missing: raise SystemExit(1)
