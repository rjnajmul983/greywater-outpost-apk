from pathlib import Path
import numpy as np, trimesh, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/character_v04'; O.mkdir(parents=True,exist_ok=True)
fn='CHR_OperatorA_World_v04_Source.glb'; scene=trimesh.load(M/fn,force='scene')
tris=[]; cols=[]; allv=[]
for mesh in scene.geometry.values():
 if not len(mesh.faces): continue
 v=np.asarray(mesh.vertices); f=np.asarray(mesh.faces); allv.append(v)
 # sample faces for rapid inspection, preserve full silhouette approximately
 tri=v[f]
 n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); nn=np.linalg.norm(n,axis=1); nn[nn==0]=1; n/=nn[:,None]
 mat=getattr(mesh.visual,'material',None); tex=getattr(mat,'baseColorTexture',None) if mat else None
 if tex is not None:
  base=np.asarray(tex.convert('RGB') if hasattr(tex,'convert') else tex).reshape(-1,3).mean(0)/255
 else: base=np.array([.42,.48,.38])
 light=np.array([-.35,-.5,.8]); light/=np.linalg.norm(light); shade=.32+.68*np.clip(n@light,0,1)
 tris.append(tri); cols.append(np.clip(base[None,:]*shade[:,None]*1.45,0,1))
tri=np.concatenate(tris); fc=np.concatenate(cols); v=np.vstack(allv); lo=v.min(0); hi=v.max(0); c=(lo+hi)/2; span=hi-lo; r=max(span)*.56
views=[('front',16,-90),('back',16,90),('left',12,0),('right',12,180),('threequarter',22,-48),('top',82,0)]
thumbs=[]
for label,elev,azim in views:
 fig=plt.figure(figsize=(7,7),facecolor='#d4d5d1'); ax=fig.add_subplot(111,projection='3d',facecolor='#d4d5d1')
 ax.add_collection3d(Poly3DCollection(tri,facecolors=fc,edgecolors='none',linewidths=0))
 ax.set_xlim(c[0]-r,c[0]+r); ax.set_ylim(c[1]-r,c[1]+r); ax.set_zlim(max(0,c[2]-r),c[2]+r); ax.set_box_aspect((1,1,1)); ax.view_init(elev=elev,azim=azim); ax.set_axis_off(); ax.set_title('Operator A v0.4 — '+label,color='#151515',fontsize=12)
 fig.tight_layout(pad=0); p=O/f'OperatorA_v04_{label}.png'; fig.savefig(p,dpi=100,facecolor=fig.get_facecolor(),bbox_inches='tight'); plt.close(fig); print(p.name,p.stat().st_size)
 im=Image.open(p).convert('RGB'); im.thumbnail((320,320)); canvas=Image.new('RGB',(340,350),'white'); canvas.paste(im,((340-im.width)//2,5)); ImageDraw.Draw(canvas).text((8,328),label,fill='black'); thumbs.append(canvas)
sheet=Image.new('RGB',(1020,700),(235,235,235))
for i,im in enumerate(thumbs): sheet.paste(im,((i%3)*340,(i//3)*350))
sheet.save(O/'operator_v04_six_angle_contact_sheet.jpg',quality=92)
print('CONTACT',O/'operator_v04_six_angle_contact_sheet.jpg')
