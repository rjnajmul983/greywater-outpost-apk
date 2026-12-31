from pathlib import Path
import numpy as np,trimesh,vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/fp_grip_inspection_v04'; O.mkdir(parents=True,exist_ok=True)
arms=trimesh.load(M/'CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb',force='scene')
weapon=trimesh.load(M/'WPN_Kestrel_C1_FP_Viewmodel_v04.glb',force='scene')
for _g in weapon.geometry.values(): _g.apply_translation([.17,-.72,-.07])
def poly_for(meshes):
 pts=[]; faces=[]; off=0
 for g in meshes:
  pts.append(np.asarray(g.vertices)); faces.append(np.asarray(g.faces,dtype=np.int64)+off); off+=len(g.vertices)
 v=np.vstack(pts).astype(np.float32); f=np.vstack(faces); poly=vtk.vtkPolyData(); p=vtk.vtkPoints(); p.SetData(numpy_to_vtk(v,deep=True)); poly.SetPoints(p)
 cells=np.empty((len(f),4),dtype=np.int64); cells[:,0]=3; cells[:,1:]=f; ca=vtk.vtkCellArray(); ca.SetCells(len(f),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
 normals=vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.ConsistencyOn(); normals.AutoOrientNormalsOn(); normals.SplittingOff(); normals.Update(); return normals.GetOutput()
arm_geoms=list(arms.geometry.values()); sleeve=[g for g in arm_geoms if any(k in g.metadata.get('name', '') for k in ['Sleeve','Cuff'])]
# trimesh metadata may not retain names; use the scene geometry dictionary keys instead.
sleeve=[g for n,g in arms.geometry.items() if 'Sleeve' in n or 'Cuff' in n]
hands=[g for n,g in arms.geometry.items() if 'Glove' in n or 'Finger' in n or 'Thumb' in n]
polyS=poly_for(sleeve); polyH=poly_for(hands); polyW=poly_for(list(weapon.geometry.values()))
def actor(poly,color,ambient=.25,diffuse=.75,spec=.12):
 m=vtk.vtkPolyDataMapper();m.SetInputData(poly);a=vtk.vtkActor();a.SetMapper(m);a.GetProperty().SetColor(*color);a.GetProperty().SetInterpolationToPhong();a.GetProperty().SetAmbient(ambient);a.GetProperty().SetDiffuse(diffuse);a.GetProperty().SetSpecular(spec);a.GetProperty().SetSpecularPower(20);return a
actors=[actor(polyS,(.29,.36,.25)),actor(polyH,(.10,.11,.10),.3,.7,.08),actor(polyW,(.16,.18,.19),.22,.78,.3)]
views=[('right_side',(3.2,-.95,.32)),('left_support_side',(-3.2,-.95,.32)),('threequarter',(2.4,-3.0,1.0))]
ims=[]
for label,pos in views:
 ren=vtk.vtkRenderer();ren.SetBackground(.13,.15,.17);ren.SetBackground2(.36,.39,.41);ren.GradientBackgroundOn()
 for a in actors:ren.AddActor(a)
 for lp in [(-3,-4,5),(4,2,3)]:
  light=vtk.vtkLight();light.SetPosition(*lp);light.SetFocalPoint(.1,-.8,-.1);light.SetIntensity(.8);ren.AddLight(light)
 rw=vtk.vtkRenderWindow();rw.SetOffScreenRendering(1);rw.SetSize(900,700);rw.SetMultiSamples(0);rw.AddRenderer(ren)
 cam=ren.GetActiveCamera();cam.SetPosition(*pos);cam.SetFocalPoint(.05,-.84,-.12);cam.SetViewUp(0,0,1);cam.ParallelProjectionOn();cam.SetParallelScale(.62);ren.ResetCameraClippingRange();rw.Render()
 w=vtk.vtkWindowToImageFilter();w.SetInput(rw);w.SetInputBufferTypeToRGB();w.ReadFrontBufferOff();w.Update();wr=vtk.vtkPNGWriter();out=O/f'FP_arms_Kestrel_grip_{label}.png';wr.SetFileName(str(out));wr.SetInputConnection(w.GetOutputPort());wr.Write();rw.Finalize()
 im=Image.open(out).convert('RGB');im.thumbnail((320,250));c=Image.new('RGB',(340,280),'white');c.paste(im,((340-im.width)//2,3));ImageDraw.Draw(c).text((8,258),label,fill='black');ims.append(c);print(out.name,out.stat().st_size)
sheet=Image.new('RGB',(1020,280),(235,235,235))
for i,im in enumerate(ims):sheet.paste(im,(i*340,0))
sheet.save(O/'FP_arms_weapon_grip_contact.jpg',quality=92)
print('groups',len(sleeve),len(hands),'weapon meshes',len(weapon.geometry))
