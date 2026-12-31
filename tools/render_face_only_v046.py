"""Offline developer inspection of v0.4.6 head mesh only; not gameplay evidence."""
from pathlib import Path
import numpy as np, trimesh, vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/character_v046'; O.mkdir(parents=True,exist_ok=True)
sc=trimesh.load(M/'CHR_OperatorA_World_v046_Multiview_Face_Rigged_Candidate.glb',force='scene')
ren=vtk.vtkRenderer(); ren.SetBackground(.12,.14,.16); ren.SetBackground2(.32,.34,.36); ren.GradientBackgroundOn()
rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(1000,1000); rw.AddRenderer(ren); rw.SetMultiSamples(0)
for node in sc.graph.nodes_geometry:
    if 'Head_Sculpt_v046_MultiView' not in node: continue
    tr,gn=sc.graph[node]; m=sc.geometry[gn].copy(); m.apply_transform(tr)
    poly=vtk.vtkPolyData(); pts=vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.asarray(m.vertices,dtype=np.float32),deep=True)); poly.SetPoints(pts)
    f=np.asarray(m.faces,dtype=np.int64); cells=np.empty((len(f),4),dtype=np.int64); cells[:,0]=3; cells[:,1:]=f
    ca=vtk.vtkCellArray(); ca.SetCells(len(f),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
    uv=np.asarray(m.visual.uv,dtype=np.float32); ta=numpy_to_vtk(uv,deep=True); ta.SetNumberOfComponents(2); ta.SetName('TextureCoordinates'); poly.GetPointData().SetTCoords(ta)
    normals=vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.ConsistencyOn(); normals.AutoOrientNormalsOn(); normals.SplittingOff(); normals.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(normals.GetOutputPort()); actor=vtk.vtkActor(); actor.SetMapper(mapper)
    tex=m.visual.material.baseColorTexture; arr=np.flipud(np.asarray(tex.convert('RGB'),dtype=np.uint8)).copy(); h,w,_=arr.shape
    im=vtk.vtkImageData(); im.SetDimensions(w,h,1); im.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,3); im.GetPointData().SetScalars(numpy_to_vtk(arr.reshape(-1,3),deep=True,array_type=vtk.VTK_UNSIGNED_CHAR))
    vt=vtk.vtkTexture(); vt.SetInputData(im); vt.InterpolateOn(); vt.RepeatOn(); actor.SetTexture(vt); actor.GetProperty().SetColor(1,1,1); actor.GetProperty().SetInterpolationToPhong(); actor.GetProperty().SetSpecular(.15); actor.GetProperty().SetSpecularPower(24); ren.AddActor(actor)
for pos,intensity in [((-2,-3,3),1.0),((2,1,2),.45),((0,3,0),.2)]:
    l=vtk.vtkLight(); l.SetPosition(*pos); l.SetFocalPoint(0,0,1.82); l.SetIntensity(intensity); ren.AddLight(l)
views=[('front',(0,-1.2,1.82)),('left',(-1.2,0,1.82)),('right',(1.2,0,1.82)),('back',(0,1.2,1.82)),('threequarter',(1,-1.2,2.0))]
outs=[]
for name,pos in views:
    c=ren.GetActiveCamera(); c.SetPosition(*pos); c.SetFocalPoint(0,0,1.82); c.SetViewUp(0,0,1); c.ParallelProjectionOn(); c.SetParallelScale(.18); ren.ResetCameraClippingRange(); rw.Render()
    wif=vtk.vtkWindowToImageFilter(); wif.SetInput(rw); wif.SetInputBufferTypeToRGB(); wif.ReadFrontBufferOff(); wif.Update()
    out=O/f'OperatorA_v046_head_only_{name}.png'; wr=vtk.vtkPNGWriter(); wr.SetFileName(str(out)); wr.SetInputConnection(wif.GetOutputPort()); wr.Write(); outs.append(out)
# Contact sheet
sheet=Image.new('RGB',(1500,660),(230,230,230)); d=ImageDraw.Draw(sheet)
for i,p in enumerate(outs):
    im=Image.open(p).convert('RGB'); im.thumbnail((290,610)); x=i*300+(300-im.width)//2; sheet.paste(im,(x,0)); d.text((i*300+8,625),p.stem,fill='black')
sheet.save(O/'face_only_v046_five_angle_contact.jpg',quality=94)
print({'rendered':len(outs),'files':[p.name for p in outs],'source':'actual v0.4.6 GLB head mesh, offline VTK render'})
