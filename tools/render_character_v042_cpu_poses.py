"""CPU-skinned GLB pose inspection. Developer evidence, not Three.js gameplay capture."""
from pathlib import Path
import sys, numpy as np, trimesh, vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).resolve().parent))
from validate_character_v042_refined import read,acc,local_matrix,qmat,hierarchy,skin_mesh
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/character_v042/cpu_pose_inspection'; O.mkdir(parents=True,exist_ok=True)
path=M/'CHR_OperatorA_World_v042_Refined_Rigged_Candidate.glb'; doc,buf=read(path); source_scene=trimesh.load(path,force='scene')
# map clips to representative key time fractions
wanted=[('A_Walk_RifleReady_v04',.5),('A_Sprint_RifleReady_v04',.5),('A_Crouch_Idle_v04',.5),('A_Prone_Idle_v04',.5),('A_Fall_Forward_v04',1.0),('A_GetUp_Front_v04',.35),('A_Reload_Tactical_v04',.58),('A_Aim_Rifle_v04',1.0)]
mesh_nodes=[n for n in doc['nodes'] if 'mesh' in n and 'skin' in n]

def pose_world(anim,fraction):
 # evaluate each channel at nearest authored key, preserving both rotation and translation
 times_all=[]
 for sm in anim['samplers']:
  times_all.extend(acc(doc,buf,sm['input']).ravel().tolist())
 target=min(times_all)+fraction*(max(times_all)-min(times_all)); overrides={}
 for ch in anim['channels']:
  sm=anim['samplers'][ch['sampler']]; ts=acc(doc,buf,sm['input']).ravel(); vals=acc(doc,buf,sm['output']); ix=int(np.argmin(np.abs(ts-target))); val=vals[ix]
  ni=ch['target']['node']; base=overrides.get(ni,local_matrix(doc['nodes'][ni])).copy(); prop=ch['target']['path']
  if prop=='rotation': base[:3,:3]=qmat(val)[:3,:3]
  elif prop=='translation': base[:3,3]=val
  overrides[ni]=base
 return hierarchy(doc,overrides)[0],float(target)

def vtk_poly(vertices,faces):
 poly=vtk.vtkPolyData(); pts=vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.asarray(vertices,dtype=np.float32),deep=True)); poly.SetPoints(pts)
 faces=np.asarray(faces,dtype=np.int64); cells=np.empty((len(faces),4),dtype=np.int64); cells[:,0]=3; cells[:,1:]=faces
 ca=vtk.vtkCellArray(); ca.SetCells(len(faces),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
 normals=vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.ConsistencyOn(); normals.AutoOrientNormalsOn(); normals.SplittingOff(); normals.Update(); return normals.GetOutput()

def render_pose(anim_name,fraction,label,view,campos):
 anim=next(a for a in doc['animations'] if a['name']==anim_name); wm,t=pose_world(anim,fraction)
 ren=vtk.vtkRenderer(); ren.SetBackground(.15,.17,.18); ren.SetBackground2(.36,.39,.40); ren.GradientBackgroundOn()
 rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(320,320); rw.SetMultiSamples(0); rw.AddRenderer(ren)
 all_points=[]; all_faces=[]; offset=0; minz=1e9; maxz=-1e9; vertices_count=0
 for node in mesh_nodes:
  orig,out,werr=skin_mesh(doc,buf,node,wm); vertices_count+=len(out); minz=min(minz,float(out[:,2].min())); maxz=max(maxz,float(out[:,2].max()))
  geom=source_scene.geometry.get(node.get('name'))
  if geom is None: continue
  faces=np.asarray(geom.faces,dtype=np.int64)[::4]
  all_points.append(out); all_faces.append(faces+offset); offset+=len(out)
  mat=getattr(geom.visual,'material',None); tex=getattr(mat,'baseColorTexture',None) if mat else None
  rgb=np.asarray(tex.convert('RGB') if tex is not None and hasattr(tex,'convert') else tex).reshape(-1,3).mean(0)/255 if tex is not None else np.array([.42,.47,.39])

 pts=np.vstack(all_points).astype(np.float32); faces=np.vstack(all_faces)
 poly=vtk.vtkPolyData(); vpts=vtk.vtkPoints(); vpts.SetData(numpy_to_vtk(pts,deep=True)); poly.SetPoints(vpts)
 cells=np.empty((len(faces),4),dtype=np.int64); cells[:,0]=3; cells[:,1:]=faces
 ca=vtk.vtkCellArray(); ca.SetCells(len(faces),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
 normals=vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.ConsistencyOn(); normals.AutoOrientNormalsOn(); normals.SplittingOff(); normals.Update()
 mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(normals.GetOutputPort()); mapper.ScalarVisibilityOff()
 actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.GetProperty().SetColor(.34,.40,.31); actor.GetProperty().SetInterpolationToPhong(); actor.GetProperty().SetAmbient(.25); actor.GetProperty().SetDiffuse(.75); actor.GetProperty().SetSpecular(.12); actor.GetProperty().SetSpecularPower(18); ren.AddActor(actor)
 for pos in [(-3,-4,5),(4,2,3)]:
  light=vtk.vtkLight(); light.SetPosition(*pos); light.SetFocalPoint(0,0,1); light.SetIntensity(.75); ren.AddLight(light)
 cam=ren.GetActiveCamera(); cam.SetPosition(*campos); cam.SetFocalPoint(0,0,.95); cam.SetViewUp(0,0,1); cam.ParallelProjectionOn(); cam.SetParallelScale(1.35); ren.ResetCameraClippingRange()
 rw.Render(); w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.SetInputBufferTypeToRGB(); w.ReadFrontBufferOff(); w.Update(); writer=vtk.vtkPNGWriter(); out=O/f'{label}_{view}.png'; writer.SetFileName(str(out)); writer.SetInputConnection(w.GetOutputPort()); writer.Write(); rw.Finalize()
 return out,{'clip':anim_name,'sample_time_s':t,'view':view,'vertices':vertices_count,'triangles':len(faces),'min_z_m':minz,'max_z_m':maxz}

items=[]; meta=[]
for clip,fraction in wanted:
 label=clip.replace('A_','').replace('_v04','')
 for view,pos in [('side',(5.5,-1.8,1.25))]:
  p,m=render_pose(clip,fraction,label,view,pos); items.append(p); meta.append(m); print(p.name,p.stat().st_size,m['min_z_m'],m['max_z_m'])
# contact sheet
cards=[]
for p in items:
 im=Image.open(p).convert('RGB'); im.thumbnail((180,180)); c=Image.new('RGB',(200,210),'white'); c.paste(im,((200-im.width)//2,3)); ImageDraw.Draw(c).text((7,189),p.stem[:28],fill='black'); cards.append(c)
sheet=Image.new('RGB',(800,210),(235,235,235))
for i,c in enumerate(cards): sheet.paste(c,((i%4)*200,0))
sheet.save(O/'v042_refined_cpu_animation_pose_contact.jpg',quality=92)
(ROOT/'reports'/'CHARACTER_V042_REFINED_CPU_POSE_RENDER.json').write_text(__import__('json').dumps(meta,indent=2))
print('CONTACT',O/'v042_refined_cpu_animation_pose_contact.jpg')
