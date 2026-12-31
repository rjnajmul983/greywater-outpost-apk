"""Validate candidate glTF skin, weight and animation channel structure."""
from pathlib import Path
import json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_mobile_animation_candidate import read,get
FILES=[
 'CHR_OperatorA_World_Rigged_CANDIDATE.glb',
 'CHR_OperatorA_FP_Arms_Rigged_CANDIDATE.glb',
 'WPN_Kestrel_C1_Viewmodel_Rigged_CANDIDATE.glb',
 'WPN_Longview_DMR_Viewmodel_Rigged_CANDIDATE.glb',
 'CHR_OperatorA_World_MobileV03_CANDIDATE.glb',
 'CHR_OperatorA_FP_Arms_MobileV03_CANDIDATE.glb',
]
results=[]
for fn in FILES:
    p=ROOT/'assets/models'/fn; d,b=read(p)
    skins=d.get('skins',[]); animations=d.get('animations',[])
    assert len(skins)==1, f'{fn}: expected exactly one skin'
    skin=skins[0]; joint_count=len(skin['joints']); assert joint_count>0
    mesh_nodes=[n for n in d['nodes'] if 'mesh' in n]
    assert mesh_nodes and all('skin' in n for n in mesh_nodes), f'{fn}: unskinned mesh node'
    primitive_count=0; vertex_count=0; blended_vertex_count=0
    for n in mesh_nodes:
        for prim in d['meshes'][n['mesh']]['primitives']:
            attrs=prim['attributes']; assert 'JOINTS_0' in attrs and 'WEIGHTS_0' in attrs, f'{fn}: missing skin attributes'
            pos=get(d,b,attrs['POSITION']); joints=get(d,b,attrs['JOINTS_0']); weights=get(d,b,attrs['WEIGHTS_0'])
            assert len(joints)==len(pos)==len(weights)
            assert joints.max()<joint_count and joints.min()>=0
            assert np.isfinite(weights).all() and weights.min()>=0
            assert np.allclose(weights.sum(1),1,atol=1e-4)
            blended_vertex_count += int(np.sum((weights>1e-5).sum(1)>1))
            vertex_count += len(pos); primitive_count += 1
    ibm=d['accessors'][skin['inverseBindMatrices']]
    assert ibm['type']=='MAT4' and ibm['count']==joint_count
    channel_count=0; key_count=0
    for anim in animations:
        assert anim.get('channels') and anim.get('samplers'), f'{fn}: empty clip'
        for ch in anim['channels']:
            assert 0<=ch['target']['node']<len(d['nodes'])
            sm=anim['samplers'][ch['sampler']]
            times=get(d,b,sm['input']).reshape(-1); values=get(d,b,sm['output'])
            assert len(times)>=2 and np.all(np.diff(times)>0)
            assert np.isfinite(values).all()
            expected='VEC4' if ch['target']['path']=='rotation' else 'VEC3'
            assert d['accessors'][sm['output']]['type']==expected
            if ch['target']['path']=='rotation': assert np.allclose(np.linalg.norm(values,axis=1),1,atol=1e-4)
            channel_count+=1; key_count+=len(times)
    results.append({'file':fn,'bones':joint_count,'mesh_nodes':len(mesh_nodes),'primitives':primitive_count,
      'vertices':vertex_count,'vertices_with_multiple_bone_weights':blended_vertex_count,
      'animations':len(animations),'channels':channel_count,'keys':key_count,'result':'PASS'})
report={'results':results,'overall':'PASS' if len(results)==len(FILES) else 'FAIL',
  'scope':'GLB skin structure, weights, inverse bind matrices and animation channels; not visual or runtime proof'}
(ROOT/'reports/rigged_glb_validation_v03_5.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
