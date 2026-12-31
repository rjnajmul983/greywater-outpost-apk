from pathlib import Path
import numpy as np,trimesh,vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/weapon_viewmodels_v04'; O.mkdir(parents=True,exist_ok=True)
files=['WPN_Kestrel_C1_FP_Viewmodel_v04.glb','WPN_Longview_DMR_FP_Viewmodel_v04.glb']
for fn in files:
 s=trimesh.load(M/fn,force='scene'); pts=[]; faces=[]; off=0
 for g in s.geometry.values():
  pts.append(np.asarray(g.vertices)); faces.append(np.asarray(g.faces,dtype=np.int64)+off); off+=len(g.vertices)
 v=np.vstack(pts).astype(np.float32); f=np.vstack(faces); poly=vtk.vtkPolyData(); p=vtk.vtkPoints(); p.SetData(numpy_to_vtk(v,deep=True)); poly.SetPoints(p)
 cells=np.empty((len(f),4),dtype=np.int64); cells[:,0]=3; cells[:,1:]=f; ca=vtk.vtkCellArray(); ca.SetCells(len(f),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
 mapper=vtk.vtkPolyDataMapper(); mapper.SetInputData(poly); actor=vtk.vtkActor(); actor.SetMapper(mapper); actor.GetProperty().SetColor(.16,.18,.18); actor.GetProperty().SetInterpolationToPhong(); actor.GetProperty().SetAmbient(.35); actor.GetProperty().SetDiffuse(.65); actor.GetProperty().SetSpecular(.25); actor.GetProperty().SetSpecularPower(28)
 views=[('side',(3,-.35,.25)),('top',(0,-.35,3)),('muzzle',(0,-3,.25)),('threequarter',(2,-2,1.2))]
 ims=[]
 for label,pos in views:
  ren=vtk.vtkRenderer(); ren.SetBackground(.16,.18,.20); ren.AddActor(actor); rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(640,480); rw.SetMultiSamples(0); rw.AddRenderer(ren)
  cam=ren.GetActiveCamera(); cam.SetPosition(*pos); cam.SetFocalPoint(0,-.30,0); cam.SetViewUp(0,0,1); cam.ParallelProjectionOn(); cam.SetParallelScale(.75); ren.ResetCameraClippingRange(); rw.Render()
  w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.SetInputBufferTypeToRGB(); w.ReadFrontBufferOff(); w.Update(); wr=vtk.vtkPNGWriter(); out=O/(Path(fn).stem+'_'+label+'.png'); wr.SetFileName(str(out)); wr.SetInputConnection(w.GetOutputPort()); wr.Write(); rw.Finalize()
  im=Image.open(out).convert('RGB'); im.thumbnail((240,180)); c=Image.new('RGB',(260,205),'white'); c.paste(im,((260-im.width)//2,3)); ImageDraw.Draw(c).text((8,184),label,fill='black'); ims.append(c)
 sheet=Image.new('RGB',(1040,205),(235,235,235))
 for i,im in enumerate(ims): sheet.paste(im,(i*260,0))
 out=O/(Path(fn).stem+'_contact.jpg'); sheet.save(out,quality=92); print(out.name,out.stat().st_size)
