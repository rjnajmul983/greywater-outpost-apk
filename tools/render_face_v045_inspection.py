from pathlib import Path
import numpy as np, trimesh, vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/character_v045/face_only'; O.mkdir(parents=True,exist_ok=True)
scene=trimesh.load(M/'CHR_OperatorA_World_v045_Face_Surface_Rigged_Candidate.glb',force='scene')
keep=['Head_Sculpt_v045_ReferenceDerived']
ren=vtk.vtkRenderer(); ren.SetBackground(.12,.14,.15); ren.SetBackground2(.34,.36,.37); ren.GradientBackgroundOn()
rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(900,900); rw.AddRenderer(ren); rw.SetMultiSamples(0)
for node in keep:
    transform,gname=scene.graph[node]; mesh=scene.geometry[gname].copy(); mesh.apply_transform(transform)
    poly=vtk.vtkPolyData(); pts=vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.asarray(mesh.vertices,dtype=np.float32),deep=True)); poly.SetPoints(pts)
    faces=np.asarray(mesh.faces,dtype=np.int64); cells=np.empty((len(faces),4),np.int64); cells[:,0]=3; cells[:,1:]=faces
    ca=vtk.vtkCellArray(); ca.SetCells(len(faces),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
    uv=np.asarray(mesh.visual.uv,dtype=np.float32); arr=numpy_to_vtk(uv,deep=True); arr.SetNumberOfComponents(2); arr.SetName('TCoords'); poly.GetPointData().SetTCoords(arr)
    normals=vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.ConsistencyOn(); normals.AutoOrientNormalsOn(); normals.SplittingOff(); normals.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(normals.GetOutputPort()); actor=vtk.vtkActor(); actor.SetMapper(mapper)
    mat=mesh.visual.material; im=mat.baseColorTexture.convert('RGB'); a=np.flipud(np.asarray(im,dtype=np.uint8)).copy(); h,w,_=a.shape
    vi=vtk.vtkImageData(); vi.SetDimensions(w,h,1); vi.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,3); vi.GetPointData().SetScalars(numpy_to_vtk(a.reshape(-1,3),deep=True,array_type=vtk.VTK_UNSIGNED_CHAR))
    tex=vtk.vtkTexture(); tex.SetInputData(vi); tex.InterpolateOn(); tex.RepeatOn(); actor.SetTexture(tex); actor.GetProperty().SetColor(1,1,1); actor.GetProperty().SetInterpolationToPhong(); actor.GetProperty().SetAmbient(.22); actor.GetProperty().SetDiffuse(.78); actor.GetProperty().SetSpecular(.15); actor.GetProperty().SetSpecularPower(32); ren.AddActor(actor)
for pos,intensity in [((-1,-2,2),1.0),((1,1,1.5),.5),((0,2,2),.25)]:
 l=vtk.vtkLight(); l.SetPosition(*pos); l.SetFocalPoint(0,0,1.82); l.SetIntensity(intensity); ren.AddLight(l)
views=[('front',(0,-.85,1.82),(0,0,1)),('threequarter',(.62,-.72,2.0),(0,0,1)),('left',(-.85,0,1.82),(0,0,1)),('right',(.85,0,1.82),(0,0,1)),('back',(0,.85,1.82),(0,0,1))]
outs=[]
for label,pos,up in views:
 cam=ren.GetActiveCamera(); cam.SetPosition(*pos); cam.SetFocalPoint(0,0,1.82); cam.SetViewUp(*up); cam.SetViewAngle(27); cam.ParallelProjectionOff(); cam.SetClippingRange(.01,10); rw.Render()
 wfilter=vtk.vtkWindowToImageFilter(); wfilter.SetInput(rw); wfilter.SetInputBufferTypeToRGB(); wfilter.ReadFrontBufferOff(); wfilter.Update(); p=O/f'OperatorA_face_v045_{label}.png'; writer=vtk.vtkPNGWriter(); writer.SetFileName(str(p)); writer.SetInputConnection(wfilter.GetOutputPort()); writer.Write(); outs.append(p)
thumbs=[]
for p in outs:
 im=Image.open(p).convert('RGB'); im.thumbnail((320,320)); card=Image.new('RGB',(340,360),'white'); card.paste(im,((340-im.width)//2,4)); ImageDraw.Draw(card).text((8,338),p.stem,fill='black'); thumbs.append(card)
sheet=Image.new('RGB',(1020,720),(225,225,225))
for i,im in enumerate(thumbs): sheet.paste(im,((i%3)*340,(i//3)*360))
sheet.save(O/'face_five_angle_contact.jpg',quality=94)
print({'head_mesh':keep[0],'views':[p.name for p in outs],'contact':str(O/'face_five_angle_contact.jpg')})
