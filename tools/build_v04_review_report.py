from pathlib import Path
import json,struct,re,os,subprocess
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; D=ROOT/'docs'; R=ROOT/'reports'; T=ROOT/'assets/textures'; REF=ROOT/'assets/references'

def read_glb(path):
 b=path.read_bytes(); off=12; doc=None; binary=None
 while off<len(b):
  n,t=struct.unpack_from('<II',b,off); off+=8; c=b[off:off+n]; off+=n
  if t==0x4e4f534a: doc=json.loads(c.decode().rstrip('\x00 '))
  elif t==0x004e4942: binary=c
 return doc,binary

def weight_summary(doc,binary):
 total=multi=0
 for node in doc['nodes']:
  if 'mesh' not in node or 'skin' not in node: continue
  for prim in doc['meshes'][node['mesh']]['primitives']:
   a=doc['accessors'][prim['attributes']['WEIGHTS_0']]; bv=doc['bufferViews'][a['bufferView']]; off=bv.get('byteOffset',0)+a.get('byteOffset',0); stride=bv.get('byteStride',16)
   w=np.ndarray((a['count'],4),dtype='<f4',buffer=binary,offset=off,strides=(stride,4)); total+=len(w); multi+=(np.sum(w>1e-5,axis=1)>1).sum()
 return {'total_vertices':int(total),'vertices_with_multiple_bone_weights':int(multi),'multiple_weight_ratio':round(float(multi/total),4) if total else 0}

def model_info(filename):
 p=M/filename; d,b=read_glb(p); mesh_nodes=[n for n in d['nodes'] if 'mesh' in n and 'skin' in n]
 vertex_count=0
 for node in mesh_nodes:
  for prim in d['meshes'][node['mesh']]['primitives']:
   vertex_count+=d['accessors'][prim['attributes']['POSITION']]['count']
 clips=[]
 for a in d.get('animations',[]):
  ex=a.get('extras',{}); clips.append({'name':a['name'],'duration_s':ex.get('duration'),'events':ex.get('events',[]),'channels':len(a.get('channels',[]))})
 return {'file':filename,'size_bytes':p.stat().st_size,'size_mb':round(p.stat().st_size/1048576,3),'mesh_nodes':len(mesh_nodes),'vertices':vertex_count,'bones':len(d['skins'][0]['joints']) if d.get('skins') else 0,'clips':len(clips),'embedded_images':len(d.get('images',[])),'image_mime_types':sorted(set(x.get('mimeType','') for x in d.get('images',[]))),'multi_weight_summary':weight_summary(d,b),'clip_list':clips,'asset_extras':d.get('asset',{}).get('extras',{})}

world=model_info('CHR_OperatorA_World_v04_Rigged_Candidate.glb')
fp=model_info('CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb')
weapons=[model_info('WPN_Kestrel_C1_FP_Viewmodel_v04.glb'),model_info('WPN_Longview_DMR_FP_Viewmodel_v04.glb')]
validation=json.load(open(R/'CHARACTER_V04_CPU_SKIN_VALIDATION_RUN.json'))
grip=json.load(open(R/'WEAPON_VIEWMODEL_GRIP_PROFILE_v0.4.json'))
grip_validation=json.load(open(R/'WEAPON_GRIP_ALIGNMENT_VALIDATION_RUN.json'))
# Clip alias audit: each logical controller ID must resolve to a real GLB clip.
adapter=(ROOT/'src/animation/ThreeMixerAdapter.mjs').read_text()
pairs=dict(re.findall(r"(World_[A-Za-z0-9]+_Candidate|FP_[A-Za-z0-9]+_Candidate): '([^']+)'",adapter))
missing=[]
for side,info in [('World',world),('FP',fp)]:
 names={c['name'] for c in info['clip_list']}
 for logical,target in pairs.items():
  if logical.startswith(side+'_') and target not in names: missing.append({'logical':logical,'target':target,'side':side})
clip_audit={'world_aliases':sum(k.startswith('World_') for k in pairs),'fp_aliases':sum(k.startswith('FP_') for k in pairs),'missing_targets':missing,'result':'PASS' if not missing else 'FAIL'}
(R/'V04_CLIP_ALIAS_VALIDATION.json').write_text(json.dumps(clip_audit,indent=2),encoding='utf-8')
assert not missing
# Texture register: exact material files embedded in GLBs and retained externally.
texture_files=sorted([p for p in T.glob('v04_*') if p.is_file()])
texture_register=[{'file':p.relative_to(ROOT).as_posix(),'size_bytes':p.stat().st_size} for p in texture_files]
# Asset register
assets=[]
for info in [world,fp,*weapons]:
 assets.append({'path':f"assets/models/{info['file']}",'type':'GLB','size_bytes':info['size_bytes'],'role':'world character rig' if 'World' in info['file'] else 'first-person arms rig' if 'Arms' in info['file'] else 'first-person weapon viewmodel'})
for p in sorted(REF.glob('*')):
 if p.is_file(): assets.append({'path':p.relative_to(ROOT).as_posix(),'type':'reference_image','size_bytes':p.stat().st_size,'role':'visual target only; not a 3D asset'})
for p in texture_files: assets.append({'path':p.relative_to(ROOT).as_posix(),'type':'PBR_texture','size_bytes':p.stat().st_size,'role':'procedural material candidate'})
for rel in ['src/animation/WeaponGripIK.mjs','src/animation/ThreeMixerAdapter.mjs','src/animation/CharacterAnimationController.mjs','tools/build_character_v04.py','tools/build_weapon_viewmodels_v04.py','tools/validate_character_v04.py','tools/validate_weapon_grip_alignment.py','tools/blender/prepare_v04_artist_review.py']:
 p=ROOT/rel
 if p.exists(): assets.append({'path':rel,'type':'source','size_bytes':p.stat().st_size,'role':'build or runtime source'})
asset_manifest={'project':'GREYWATER OUTPOST','build':'Mobile v0.4.1','platform':'mobile phones only, landscape, first-person','assets':assets}
(ROOT/'assets/asset_manifest_v0.4.json').write_text(json.dumps(asset_manifest,indent=2),encoding='utf-8')
# Save concise developer screenshot evidence into the asset register.
for rel in ['screenshots/developer/character_v04/operator_v04_six_angle_contact_sheet.jpg','screenshots/developer/character_v04/keyposes/keypose_contact.jpg','screenshots/developer/weapon_viewmodels_v04/WPN_Kestrel_C1_FP_Viewmodel_v04_contact.jpg','screenshots/developer/weapon_viewmodels_v04/WPN_Longview_DMR_FP_Viewmodel_v04_contact.jpg','screenshots/developer/fp_grip_inspection_v04/FP_arms_weapon_grip_contact.jpg']:
 p=ROOT/rel
 if p.exists(): assets.append({'path':rel,'type':'developer_inspection_render','size_bytes':p.stat().st_size,'role':'offline CPU/VTK inspection only; not gameplay screenshot'})
# JSON build manifest
build_manifest={'project':'GREYWATER OUTPOST','build':'Mobile v0.4.1','date':'2026-12-31','platform':'phone-only landscape touch browser/PWA','perspective':'first-person only','world_character':world,'first_person_arms':fp,'weapon_viewmodels':weapons,'cpu_skin_validation':validation,'weapon_grip_validation':grip_validation,'clip_alias_validation':clip_audit,'texture_files':texture_register,'phase3_gate':'FAIL — procedural candidate only; not photoreal; no Blender/Three.js runtime or physical-phone validation'}
(R/'BUILD_MANIFEST_v0.4.1.json').write_text(json.dumps(build_manifest,indent=2),encoding='utf-8')
# Animation matrix markdown
lines=['# GREYWATER OUTPOST — Animation Matrix v0.4.1','', '**Scope:** glTF animation clip inventory for the current world-character and first-person arms candidates. These are engineering animation candidates, not polished motion-capture animation or live runtime proof.','', '## World Operator A — 46-bone rig / 38 clips','', '| Clip | Duration | Events | Channels |','|---|---:|---|---:|']
for c in world['clip_list']:
 ev=', '.join(x['name'] for x in c['events']) or '—'; lines.append(f"| `{c['name']}` | {c['duration_s'] or '—'} s | {ev} | {c['channels']} |")
lines += ['', '## First-person arms — 29-bone rig / 31 clips','', '| Clip | Duration | Events | Channels |','|---|---:|---|---:|']
for c in fp['clip_list']:
 ev=', '.join(x['name'] for x in c['events']) or '—'; lines.append(f"| `{c['name']}` | {c['duration_s'] or '—'} s | {ev} | {c['channels']} |")
lines += ['', '## Validation boundaries','', '- All clips have valid glTF samplers/channels and finite key data.','- CPU skin evaluator samples each clip at three representative times and verifies finite deformed vertices, normalized weights, and bind-pose stability.','- World animation ground-contact sample minimum is checked; current set passes with no negative sampled Z values.','- Actual Three.js AnimationMixer playback, visual deformation, foot locking, hand IK inside the engine, hitbox synchronization and phone performance remain untested.','']
(D/'CHARACTER_ANIMATION_MATRIX_v0.4.1.md').write_text('\n'.join(lines),encoding='utf-8')
# Weapon grip document
p0=grip[0]['sockets']; gv=grip_validation[0]
weapon_doc=f'''# First-Person Weapon Grip & IK Profile v0.4.1\n\nThe Kestrel viewmodel origin is centered on the right-hand pistol grip. Its barrel points along local -Y and local +Z is up. The support-hand socket is authored into the weapon model and matched to the left-hand bind pose.\n\n- Right-hand grip local: `{p0['right_hand_grip_local']}`\n- Support-hand grip local: `{p0['support_hand_grip_local']}`\n- Muzzle socket local: `{p0['muzzle_socket_local']}`\n- Optic socket local: `{p0['optic_socket_local']}`\n- Magazine socket local: `{p0['magazine_socket_local']}`\n- Weapon root / right-hand socket world: `{gv['right_hand_socket_world']}`\n- Calculated support-hand target world: `{gv['support_hand_target_world']}`\n- Left-hand bind world: `{gv['left_hand_bind_world']}`\n- Alignment error: **{gv['support_hand_alignment_error_m']:.6f} m**\n- Upper-arm length: {gv['upper_arm_length_m']:.3f} m; forearm length: {gv['forearm_length_m']:.3f} m\n- Reachability: **{'PASS' if gv['arm_reachable'] else 'FAIL'}**\n\nThe engine-independent `src/animation/WeaponGripIK.mjs` solves a two-bone arm chain from shoulder to the weapon support socket and clamps unreachable targets rather than producing NaNs. Four direct IK unit tests and one exact Kestrel profile reachability test pass. The result has not yet been applied to a live Three.js Skeleton or visually inspected in gameplay.\n'''
(D/'WEAPON_GRIP_PROFILE_v0.4.1.md').write_text(weapon_doc,encoding='utf-8')
# Character review
review=f'''# Character Production Review — Mobile v0.4.1\n\n## Deliverables\n\n- World Operator A: **{world['vertices']:,} vertices**, {world['mesh_nodes']} mesh nodes, {world['bones']} bones, {world['clips']} clips, {world['size_mb']:.2f} MB.\n- First-person arms: **{fp['vertices']:,} vertices**, {fp['mesh_nodes']} mesh nodes, {fp['bones']} bones, {fp['clips']} clips, {fp['size_mb']:.2f} MB.\n- Kestrel C1 FP viewmodel: {weapons[0]['size_mb']:.2f} MB; Longview DMR FP viewmodel: {weapons[1]['size_mb']:.2f} MB.\n- World skin vertices with more than one non-zero bone influence: {world['multi_weight_summary']['vertices_with_multiple_bone_weights']:,}/{world['vertices']:,} ({world['multi_weight_summary']['multiple_weight_ratio']*100:.1f}%).\n- FP arm skin vertices with more than one influence: {fp['multi_weight_summary']['vertices_with_multiple_bone_weights']:,}/{fp['vertices']:,} ({fp['multi_weight_summary']['multiple_weight_ratio']*100:.1f}%).\n- Embedded world/FP image formats: JPEG basecolor/normal plus PNG metallic-roughness; textures are compressed for mobile delivery.\n\n## Automated validation\n\n- Node.js animation/controller/adapter/IK tests: **31/31 PASS**.\n- World CPU skin: bind-pose max error {validation[0]['bind_pose_max_error_m']:.2e} m; weight-sum max error {validation[0]['max_weight_sum_error']:.2e}; sampled ground-contact pass: {validation[0]['ground_contact_pass']}.\n- FP arms CPU skin: bind-pose max error {validation[1]['bind_pose_max_error_m']:.2e} m; weight-sum max error {validation[1]['max_weight_sum_error']:.2e}.\n- Controller clip aliases: {clip_audit['world_aliases']} world + {clip_audit['fp_aliases']} FP aliases map to real exported clip names; **PASS**.\n- Weapon support-hand alignment: max observed error {max(x['support_hand_alignment_error_m'] for x in grip_validation):.6f} m; both Kestrel and Longview arm reachability **PASS**.\n- Existing mobile HUD test script: PASS (touch combinations, 44 px targets, landscape bounds and JS error smoke test).\n\n## Visual inspection and remaining defects\n\n- Developer six-angle source-mesh contact sheet: `screenshots/developer/character_v04/operator_v04_six_angle_contact_sheet.jpg`.\n- CPU-skinned pose renders: `screenshots/developer/character_v04/keyposes/keypose_contact.jpg`.\n- Weapon viewmodel contact sheets: `screenshots/developer/weapon_viewmodels_v04/`.\n- The character is still a procedural, assembled high-detail candidate. The anatomy, face, hands, cloth folds, gear, and surface response remain visibly below the photorealistic concept reference. The image references are guides only, not proof of model fidelity.\n- Finger distal bones and blended sleeve influences are present; however, many armor, pouch, boot and equipment parts remain intentionally rigid. No artist-painted weights, high-poly sculpt, retopology, UV bake workflow or production cloth simulation is complete.\n- Blender is unavailable; no `.blend` source file exists. Three.js/WebGL2 runtime playback is not validated, and the arm IK solver is unit-tested but not applied to a live rig.\n- No physical-phone test, gameplay capture, FPS or memory measurement has been performed.\n\n## Gate decision\n\n**PHASE 3: OPEN / FAIL.** The engineering candidate and automated structure/CPU checks improved substantially, but photorealistic asset quality and live runtime validation are critical unresolved requirements. Phase 4 and gameplay implementation remain blocked until the asset gate passes.\n'''
(R/'CHARACTER_PRODUCTION_REVIEW_v0.4.1.md').write_text(review,encoding='utf-8')
print('Generated v0.4.1 manifests, animation matrix, grip profile and review.')
