"""Apply the existing Operator A glTF skin/animation rig to the refined v0.4.2 art source."""
from pathlib import Path
import ast, json, struct, re, math
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]; MODELS=ROOT/'assets/models'; REPORT=ROOT/'reports'
source=ROOT/'tools/build_character_v042.py'; tree=ast.parse(source.read_text())
selected=[]
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in {'read_glb','add_bin','accessor','qxyz','invbind','nearest_bone_weights','rig_and_animate'}:
        selected.append(node)
    elif isinstance(node,ast.Assign):
        names=[t.id for t in node.targets if isinstance(t,ast.Name)]
        if 'BONES' in names or 'BIDX' in names or 'HEADS' in names:
            selected.append(node)
code='\n\n'.join(ast.get_source_segment(source.read_text(),n) for n in selected)
ns={'np':np,'json':json,'struct':struct,'re':re,'math':math,'Path':Path}
exec(compile(code,str(source),'exec'),ns)
fn=MODELS/'CHR_OperatorA_World_v042_Refined_Source.glb'; out=MODELS/'CHR_OperatorA_World_v042_Refined_Rigged_Candidate.glb'
result=ns['rig_and_animate'](fn,out)
result.update({'quality':'PROCEDURAL ART CANDIDATE — NOT PHOTOREAL','source':fn.name,'rigged':True,'runtime_playback':'NOT TESTED'})
(REPORT/'CHARACTER_RIG_REFINED_v0.4.2.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
