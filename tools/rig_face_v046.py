from pathlib import Path
import ast,json,struct,re,math
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; MODELS=ROOT/'assets/models'; REPORT=ROOT/'reports'
source=ROOT/'tools/build_character_v042.py'; text=source.read_text(); tree=ast.parse(text); selected=[]
for node in tree.body:
    if isinstance(node,ast.FunctionDef) and node.name in {'read_glb','add_bin','accessor','qxyz','invbind','nearest_bone_weights','rig_and_animate'}: selected.append(node)
    elif isinstance(node,ast.Assign):
        if any(isinstance(t,ast.Name) and t.id in {'BONES','BIDX','HEADS'} for t in node.targets): selected.append(node)
ns={'np':np,'json':json,'struct':struct,'re':re,'math':math,'Path':Path}
exec(compile('\n\n'.join(ast.get_source_segment(text,n) for n in selected),str(source),'exec'),ns)
src=MODELS/'CHR_OperatorA_World_v046_Multiview_Face_Source.glb'; dst=MODELS/'CHR_OperatorA_World_v046_Multiview_Face_Rigged_Candidate.glb'
result=ns['rig_and_animate'](src,dst)
result.update({'quality':'MULTI-VIEW UV FACE CANDIDATE; NOT PHOTOREAL','source':src.name,'rigged':True,'runtime_playback':'NOT TESTED'})
(REPORT/'FACE_RIG_BUILD_v0.4.6.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
