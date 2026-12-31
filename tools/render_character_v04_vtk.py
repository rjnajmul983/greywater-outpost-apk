from pathlib import Path
import numpy as np, trimesh, vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/character_v04'; O.mkdir(parents=True,exist_ok=True)
fn='CHR_OperatorA_World_v04_Source.glb'; scene=trimesh.load(M/fn,force='scene')
ren=vtk.vtkRenderer(); ren.SetBackground(.18,.20,.21); ren.SetBackground2(.42,.44,.44); ren.GradientBackgroundOn()
rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(900,900); rw.AddRenderer(ren); rw.SetMultiSamples(0)
for name,mesh in scene.geometry.items():
    if not len(mesh.faces): continue
    poly=vtk.vtkPolyData(); pts=vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.asarray(mesh.vertices,dtype=np.float32),deep=True)); poly.SetPoints(pts)
    faces=np.asarray(mesh.faces,dtype=np.int64); cells=np.empty((len(faces),4),dtype=np.int64); cells[:,0]=3; cells[:,1:]=faces
    ca=vtk.vtkCellArray(); ca.SetCells(len(faces),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
    normals=vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.ConsistencyOn(); normals.AutoOrientNormalsOn(); normals.SplittingOff(); normals.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(normals.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper)
    mat=getattr(mesh.visual,'material',None); tex=getattr(mat,'baseColorTexture',None) if mat else None
    if tex is not None:
        rgb=np.asarray(tex.convert('RGB') if hasattr(tex,'convert') else tex).reshape(-1,3).mean(0)/255
    else: rgb=np.array([.38,.42,.35])
    actor.GetProperty().SetColor(*np.clip(rgb,0,1)); actor.GetProperty().SetInterpolationToPhong(); actor.GetProperty().SetAmbient(.22); actor.GetProperty().SetDiffuse(.78); actor.GetProperty().SetSpecular(.12); actor.GetProperty().SetSpecularPower(18)
    ren.AddActor(actor)
# lights
key=vtk.vtkLight(); key.SetPosition(-3,-4,5); key.SetFocalPoint(0,0,1); key.SetIntensity(1.0); ren.AddLight(key)
fill=vtk.vtkLight(); fill.SetPosition(4,2,3); fill.SetFocalPoint(0,0,1); fill.SetIntensity(.45); ren.AddLight(fill)
views=[('front',(0,-5.5,1.05)),('back',(0,5.5,1.05)),('left',(-5.5,0,1.05)),('right',(5.5,0,1.05)),('threequarter',(4,-5,2.1)),('top',(0,0,6))]
outs=[]
for label,pos in views:
    cam=ren.GetActiveCamera(); cam.SetPosition(*pos); cam.SetFocalPoint(0,0,1.03); cam.SetViewUp(0,0,1); cam.SetViewAngle(32 if label!='top' else 42); cam.ParallelProjectionOn(); cam.SetParallelScale(1.16 if label!='top' else 1.25); ren.ResetCameraClippingRange()
    rw.Render(); w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.SetInputBufferTypeToRGB(); w.ReadFrontBufferOff(); w.Update()
    writer=vtk.vtkPNGWriter(); out=O/f'OperatorA_v04_VTK_{label}.png'; writer.SetFileName(str(out)); writer.SetInputConnection(w.GetOutputPort()); writer.Write(); outs.append(out); print(out.name,out.stat().st_size)
# contact sheet
ims=[]
for p in outs:
 im=Image.open(p).convert('RGB'); im.thumbnail((300,300)); c=Image.new('RGB',(320,330),'white'); c.paste(im,((320-im.width)//2,4)); ImageDraw.Draw(c).text((8,308),p.stem,fill='black'); ims.append(c)
sheet=Image.new('RGB',(960,660),(235,235,235))
for i,im in enumerate(ims): sheet.paste(im,((i%3)*320,(i//3)*330))
sheet.save(O/'operator_v04_six_angle_contact_sheet.jpg',quality=93)
print('contact',O/'operator_v04_six_angle_contact_sheet.jpg')
