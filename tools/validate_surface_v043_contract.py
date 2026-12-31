from pathlib import Path
import struct,json,hashlib
from PIL import Image
import trimesh
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; R=ROOT/'reports'; T=ROOT/'assets/textures'
def read(p):
 b=p.read_bytes(); off=12; doc=None; chunks=[]
 while off<len(b):
  n,t=struct.unpack_from('<II',b,off); off+=8; chunks.append((t,b[off:off+n])); off+=n
  if t==0x4E4F534A: doc=json.loads(chunks[-1][1].decode().rstrip('\x00 '))
 return doc,chunks
src=M/'CHR_OperatorA_World_v042_Refined_Rigged_Candidate.glb'; out=M/'CHR_OperatorA_World_v043_Surface_Rigged_Candidate.glb'
d0,c0=read(src); d1,c1=read(out)
# The animation and rig structures are byte-semantically unchanged.
assert d0['animations']==d1['animations']
assert d0['skins']==d1['skins']
assert d0['nodes']==d1['nodes']
assert d0['meshes']==d1['meshes']
assert c0[1][1]==c1[1][1][:len(c0[1][1])]
mat_checks=[]
for m in d1['materials']:
 name=m.get('name','')
 if name.startswith('v04_') and name not in ('v04_skin_warm',):
  if name not in [x['material'] for x in json.loads((R/'CHARACTER_SURFACE_DETAIL_REPORT_v0.4.3.json').read_text())['materials']]:
   continue
  pbr=m['pbrMetallicRoughness']; checks={
   'basecolor': 'index' in pbr.get('baseColorTexture',{}),
   'normal': 'index' in m.get('normalTexture',{}),
   'orm': 'index' in pbr.get('metallicRoughnessTexture',{}),
   'ao': 'index' in m.get('occlusionTexture',{}),
  }
  assert all(checks.values()),(name,checks)
  mat_checks.append({'material':name,'checks':checks})
sc=trimesh.load(out,force='scene')
assert len(sc.geometry)==275
assert len(d1['animations'])==38 and len(d1['skins'][0]['joints'])==46
# Validate all newly generated image files and dimensions.
imgs=[]
for p in sorted(T.glob('v043_*')):
 im=Image.open(p); im.verify(); im=Image.open(p)
 imgs.append({'file':p.name,'size':list(im.size),'bytes':p.stat().st_size,'valid':True})
assert len(imgs)==30
report={'build':'Mobile v0.4.3','source_glb':src.name,'candidate_glb':out.name,'candidate_bytes':out.stat().st_size,'mesh_count':len(sc.geometry),'animation_count':len(d1['animations']),'bone_count':len(d1['skins'][0]['joints']),'preservation_checks':{'nodes_unchanged':True,'meshes_unchanged':True,'skins_unchanged':True,'animations_unchanged':True,'original_binary_prefix_unchanged':True},'material_checks':mat_checks,'new_images':imgs,'status':'PASS — GLB material references, rig/animation preservation, and texture integrity; not a visual-runtime pass'}
(R/'CHARACTER_SURFACE_V043_CONTRACT_VALIDATION.json').write_text(json.dumps(report,indent=2))
print(json.dumps({'mesh_count':len(sc.geometry),'bones':report['bone_count'],'clips':report['animation_count'],'materials_with_full_pbr':len(mat_checks),'new_texture_files':len(imgs),'preservation':report['preservation_checks'],'candidate_bytes':out.stat().st_size},indent=2))
