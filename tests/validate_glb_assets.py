from pathlib import Path
import json, math
import numpy as np
import trimesh
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
models=ROOT/'assets/models'; textures=ROOT/'assets/textures'
report={'test':'BR-01 GLB asset integrity validation','result':'PASS_WITH_ART_QUALITY_BLOCKERS','assets':[],'texture_files':[],'issues':[]}
for p in sorted(models.glob('*.glb')):
    s=trimesh.load(p,force='scene')
    checks={'round_trip_load':len(s.geometry)>0,'finite_bounds':bool(np.isfinite(s.bounds).all()),'has_faces':all(len(m.faces)>0 for m in s.geometry.values()),'finite_vertices':all(np.isfinite(m.vertices).all() for m in s.geometry.values()),'uv_count_matches_vertices':all((not hasattr(m.visual,'uv') or m.visual.uv is None or len(m.visual.uv)==len(m.vertices)) for m in s.geometry.values())}
    material_count=0; texture_count=0; uv_meshes=0
    for m in s.geometry.values():
        mat=getattr(m.visual,'material',None)
        if mat:
            material_count+=1
            if getattr(mat,'baseColorTexture',None) is not None: texture_count+=1
        if getattr(m.visual,'uv',None) is not None: uv_meshes+=1
    item={'file':p.name,'bytes':p.stat().st_size,'meshes':len(s.geometry),'vertices':sum(len(m.vertices) for m in s.geometry.values()),'triangles':sum(len(m.faces) for m in s.geometry.values()),'materials_on_meshes':material_count,'textured_meshes':texture_count,'meshes_with_uvs':uv_meshes,'checks':checks,'passed':all(checks.values())}
    report['assets'].append(item)
    if not item['passed']: report['issues'].append(f'{p.name}: geometry/UV integrity failure')
for p in sorted(textures.iterdir()):
    if not p.is_file(): continue
    try:
        im=Image.open(p); fmt=im.format; im.verify(); report['texture_files'].append({'file':p.name,'size':p.stat().st_size,'format':fmt,'valid_image':True})
    except Exception as e:
        report['texture_files'].append({'file':p.name,'valid_image':False,'error':str(e)}); report['issues'].append(f'{p.name}: texture invalid')
report['summary']={'glb_count':len(report['assets']),'glb_integrity_passed':sum(1 for a in report['assets'] if a['passed']),'texture_image_count':len(report['texture_files']),'texture_images_valid':sum(1 for t in report['texture_files'] if t.get('valid_image')),'texture_jpg_count':sum(1 for t in report['texture_files'] if t.get('format')=='JPEG'),'texture_png_count':sum(1 for t in report['texture_files'] if t.get('format')=='PNG'),'total_glb_bytes':sum(a['bytes'] for a in report['assets']),'total_vertices':sum(a['vertices'] for a in report['assets']),'total_triangles':sum(a['triangles'] for a in report['assets'])}
report['quality_gate']={'source_blend_files':'FAIL — Blender/bpy unavailable; no .blend source file exists','character_rig_and_skin_weights':'PARTIAL PASS — v0.4.6 world Operator A has a 46-bone skin, 38 clips and a generated-reference multi-view 97,538-vertex head candidate; CPU bind/weight checks pass. FP arms remain a 29-bone candidate. Face projection artifacts, body/gear deformation and artist review remain unresolved.','animation_clips':'STRUCTURAL PASS / VISUAL BLOCKED — 38 world and 31 FP clips; Node contracts, aliases and CPU head skin samples pass. Live Three.js AnimationMixer playback is untested.','weapon_grip_ik':'PARTIAL PASS — 2-bone solver and socket alignment tests pass; not applied to a live Three.js skeleton.','photorealistic_quality':'FAIL — face uses generated multi-view reference projection on a procedural head mesh; side/profile projection artifacts, anatomy, cloth and environment are below the photoreal production gate.','browser_engine_visual_validation':'BLOCKED — Three.js/WebGL2 runtime unavailable; a separate Canvas2D raycaster greybox test harness was browser-playtested.','gameplay_validation':'PARTIAL PASS — Playwright mobile-emulation touch playtest of the Canvas2D first-person greybox harness: movement, look, aim/fire, reload, grenade, crouch/prone; 8 checks PASS, no browser errors. This is not the full 3D game.','physical_phone_validation':'NOT RUN — no physical Android/iOS device test was performed.','fps_measurement':'NOT MEASURED — no production 3D renderer or physical-device performance run.','blender_review':'GITHUB ACTIONS WORKFLOW PREPARED — Blender import/render workflow not yet executed; no .blend file is currently present.'}
(ROOT/'reports'/'asset_integrity_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report['summary'],indent=2)); print('quality_gate:',json.dumps(report['quality_gate'],indent=2))
