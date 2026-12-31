from pathlib import Path
import sys, numpy as np, trimesh, vtk, json
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/character_v04/keyposes'; O.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).resolve().parent)); from validate_character_v04 import read,acc,local_matrix,qmat,hierarchy,skin_mesh
path=M/'CHR_OperatorA_World_v04_Rigged_Candidate.glb'; doc,buf=read(path); source=trimesh.load(path,force='scene'); mesh_nodes=[n for n in doc['nodes'] if 'mesh' in n and 'skin' in n]
clips=[('A_Crouch_Idle_v04',.5,'crouch'),('A_Prone_Idle_v04',.5,'prone'),('A_Fall_Forward_v04',1,'fall_forward'),('A_GetUp_Front_v04',.35,'getup')]
def world_at(anim,f):
 tsall=[]
 for sm in anim['samplers']: tsall.extend(acc(doc,buf,sm['input']).ravel().tolist())
 target=min(tsall)+f*(max(tsall)-min(tsall)); overrides={}
 for ch in anim['channels']:
  sm=anim['samplers'][ch['sampler']]; ts=acc(doc,buf,sm['input']).ravel(); vals=acc(doc,buf,sm['output']); ix=int(np.argmin(abs(ts-target))); val=vals[ix]; ni=ch['target']['node']; base=overrides.get(ni,local_matrix(doc['nodes'][ni])).copy()
  if ch['target']['path']=='rotation': base[:3,:3]=qmat(val)[:3,:3]
  else: base[:3,3]=val
  overrides[ni]=base
 return hierarchy(doc,overrides)[0]
for cname,f,label in clips:
 anim=next(a for a in doc['animations'] if a['name']==cname); wm=world_at(anim,f); points=[]; faces=[]; off=0; minz=1e9; maxz=-1e9
 for node in mesh_nodes:
  _,v,_=skin_mesh(doc,buf,node,wm); g=source.geometry.get(node.get('name'))
  if g is None: continue
  points.append(v); faces.append(np.asarray(g.faces,dtype=np.int64)+off); off+=len(v); minz=min(minz,float(v[:,2].min())); maxz=max(maxz,float(v[:,2].max()))
 pts=np.vstack(points).astype(np.float32); fc=np.vstack(faces); poly=vtk.vtkPolyData(); p=vtk.vtkPoints(); p.SetData(numpy_to_vtk(pts,deep=True)); poly.SetPoints(p)
 cells=np.empty((len(fc),4),dtype=np.int64); cells[:,0]=3; cells[:,1:]=fc; ca=vtk.vtkCellArray(); ca.SetCells(len(fc),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
 mapper=vtk.vtkPolyDataMapper(); mapper.SetInputData(poly); mapper.ScalarVisibilityOff(); actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.GetProperty().LightingOff(); actor.GetProperty().SetColor(.38,.45,.34)
 ren=vtk.vtkRenderer(); ren.SetBackground(.17,.19,.20); ren.AddActor(actor); rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(420,420); rw.AddRenderer(ren); rw.SetMultiSamples(0)
 cam=ren.GetActiveCamera(); cam.SetPosition(5.5,-1.8,1.25); cam.SetFocalPoint(0,0,.9); cam.SetViewUp(0,0,1); cam.ParallelProjectionOn(); cam.SetParallelScale(1.25); ren.ResetCameraClippingRange(); rw.Render()
 w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.SetInputBufferTypeToRGB(); w.ReadFrontBufferOff(); w.Update(); wr=vtk.vtkPNGWriter(); out=O/f'{label}.png'; wr.SetFileName(str(out)); wr.SetInputConnection(w.GetOutputPort()); wr.Write(); rw.Finalize()
 print(out.name,out.stat().st_size,'z',round(minz,3),round(maxz,3),'tri',len(fc))
ims=[]
for _,_,label in clips:
 im=Image.open(O/f'{label}.png').convert('RGB'); im.thumbnail((200,200)); c=Image.new('RGB',(220,225),'white'); c.paste(im,((220-im.width)//2,0)); ImageDraw.Draw(c).text((8,205),label,fill='black'); ims.append(c)
sheet=Image.new('RGB',(880,225),(235,235,235))
for i,im in enumerate(ims): sheet.paste(im,(i*220,0))
sheet.save(O/'keypose_contact.jpg',quality=92)
