from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_mobile_animation_candidate import read,write
from extend_mobile_animation_clips import world_variants,fp_variants,MODELS
for filename,prefix in [('CHR_OperatorA_World_MobileV03_CANDIDATE.glb','World_'),('CHR_OperatorA_FP_Arms_MobileV03_CANDIDATE.glb','FP_')]:
    p=MODELS/filename; d,b=read(p)
    targets={prefix+n+'_Candidate' for n in ['FallLeft','FallRight','StumbleLeft','StumbleRight']}
    d['animations']=[a for a in d['animations'] if a['name'] not in targets]
    write(p,d,b)
world=world_variants(); fp=fp_variants()
print('Rebuilt world:',world)
print('Rebuilt first-person:',fp)
