"""Texture-aware VTK inspection renderer for GREYWATER OUTPOST v0.4.2.
Renders source GLB geometry with its embedded base-colour UV textures; not a game capture.
"""
from pathlib import Path
import numpy as np, trimesh, vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[1]
M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/character_v043'
O.mkdir(parents=True,exist_ok=True)
fn='CHR_OperatorA_World_v043_Surface_Rigged_Candidate.glb'; scene=trimesh.load(M/fn,force='scene')
ren=vtk.vtkRenderer(); ren.SetBackground(.10,.12,.13); ren.SetBackground2(.32,.34,.35); ren.GradientBackgroundOn()
rw=vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(800,800); rw.AddRenderer(ren); rw.SetMultiSamples(0)
tex_count=0; no_uv=0; texture_cache={}
for node_name in scene.graph.nodes_geometry:
    transform, geom_name=scene.graph[node_name]
    mesh=scene.geometry[geom_name].copy(); mesh.apply_transform(transform)
    if not len(mesh.faces): continue
    poly=vtk.vtkPolyData(); pts=vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.asarray(mesh.vertices,dtype=np.float32),deep=True)); poly.SetPoints(pts)
    faces=np.asarray(mesh.faces,dtype=np.int64); cells=np.empty((len(faces),4),dtype=np.int64); cells[:,0]=3; cells[:,1:]=faces
    ca=vtk.vtkCellArray(); ca.SetCells(len(faces),numpy_to_vtkIdTypeArray(cells.ravel(),deep=True)); poly.SetPolys(ca)
    uv=getattr(mesh.visual,'uv',None)
    if uv is not None and len(uv)==len(mesh.vertices):
        uv=np.asarray(uv,dtype=np.float32).copy()
        tarr=numpy_to_vtk(uv,deep=True); tarr.SetNumberOfComponents(2); tarr.SetName('TextureCoordinates'); poly.GetPointData().SetTCoords(tarr)
    else: no_uv+=1
    normals=vtk.vtkPolyDataNormals(); normals.SetInputData(poly); normals.ConsistencyOn(); normals.AutoOrientNormalsOn(); normals.SplittingOff(); normals.Update()
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(normals.GetOutputPort())
    actor=vtk.vtkActor(); actor.SetMapper(mapper)
    mat=getattr(mesh.visual,'material',None); base=getattr(mat,'baseColorTexture',None) if mat else None
    if base is not None and uv is not None:
        key=getattr(mat,'name',None) or id(mat)
        texture=texture_cache.get(key)
        if texture is None:
            img=np.asarray(base.convert('RGB') if hasattr(base,'convert') else base,dtype=np.uint8)
            img=np.flipud(img).copy(); h,w,_=img.shape
            vtkimg=vtk.vtkImageData(); vtkimg.SetDimensions(w,h,1); vtkimg.AllocateScalars(vtk.VTK_UNSIGNED_CHAR,3)
            vtkimg.GetPointData().SetScalars(numpy_to_vtk(img.reshape(-1,3),deep=True,array_type=vtk.VTK_UNSIGNED_CHAR))
            texture=vtk.vtkTexture(); texture.SetInputData(vtkimg); texture.InterpolateOn(); texture.RepeatOn(); texture_cache[key]=texture
        actor.SetTexture(texture); tex_count+=1
        actor.GetProperty().SetColor(1,1,1)
    else:
        factor=getattr(mat,'baseColorFactor',None) if mat else None
        if factor is not None and len(factor)>=3: rgb=np.array(factor[:3],dtype=float)/255 if max(factor[:3])>1 else np.array(factor[:3],dtype=float)
        else: rgb=np.array([.38,.42,.35])
        actor.GetProperty().SetColor(*np.clip(rgb,0,1))
    prop=actor.GetProperty(); prop.SetInterpolationToPhong(); prop.SetAmbient(.18); prop.SetDiffuse(.82); prop.SetSpecular(.18); prop.SetSpecularPower(28)
    if mat:
        prop.SetRoughness(float(getattr(mat,'roughnessFactor',.8) or .8)); prop.SetMetallic(float(getattr(mat,'metallicFactor',0) or 0))
    ren.AddActor(actor)
# Studio lights
for pos,intensity in [((-3,-4,5),1.0),((4,2,3),.55),((0,4,2),.25)]:
    light=vtk.vtkLight(); light.SetPosition(*pos); light.SetFocalPoint(0,0,1); light.SetIntensity(intensity); ren.AddLight(light)
views=[('front',(0,-5.5,1.05),1.18),('back',(0,5.5,1.05),1.18),('left',(-5.5,0,1.05),1.18),('right',(5.5,0,1.05),1.18),('threequarter',(4,-5,2.1),1.18),('top',(0,0,6),1.28)]
outs=[]
for label,pos,scale in views:
    cam=ren.GetActiveCamera(); cam.SetPosition(*pos); cam.SetFocalPoint(0,0,1.03); cam.SetViewUp(0,1,0) if label=='top' else cam.SetViewUp(0,0,1); cam.SetViewAngle(32); cam.ParallelProjectionOn(); cam.SetParallelScale(scale); ren.ResetCameraClippingRange()
    rw.Render(); w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.SetInputBufferTypeToRGB(); w.ReadFrontBufferOff(); w.Update()
    writer=vtk.vtkPNGWriter(); out=O/f'OperatorA_v043_surface_texture_{label}.png'; writer.SetFileName(str(out)); writer.SetInputConnection(w.GetOutputPort()); writer.Write(); outs.append(out)
# Portrait close-up
cam=ren.GetActiveCamera(); cam.SetPosition(0,-2.45,1.84); cam.SetFocalPoint(0,-.01,1.82); cam.SetViewUp(0,0,1); cam.SetViewAngle(19); cam.ParallelProjectionOff(); ren.ResetCameraClippingRange(); rw.SetSize(900,900); rw.Render()
w=vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.SetInputBufferTypeToRGB(); w.ReadFrontBufferOff(); w.Update(); writer=vtk.vtkPNGWriter(); portrait=O/'OperatorA_v043_surface_face_closeup_texture.png'; writer.SetFileName(str(portrait)); writer.SetInputConnection(w.GetOutputPort()); writer.Write(); outs.append(portrait)
# Contact sheet
cards=[]
for p in outs:
 im=Image.open(p).convert('RGB'); im.thumbnail((360,360)); card=Image.new('RGB',(380,395),'white'); card.paste(im,((380-im.width)//2,5)); ImageDraw.Draw(card).text((8,375),p.stem,fill='black'); cards.append(card)
sheet=Image.new('RGB',(1140,1185),(230,230,230))
for i,im in enumerate(cards): sheet.paste(im,((i%3)*380,(i//3)*395))
sheet.save(O/'operator_v043_surface_texture_contact_sheet.jpg',quality=94)
print({'source':fn,'geometry':len(scene.geometry),'texture_mapped_meshes':tex_count,'meshes_without_uv':no_uv,'unique_textures':len(texture_cache),'renders':[p.name for p in outs]})
