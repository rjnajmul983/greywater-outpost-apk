from pathlib import Path
import numpy as np, trimesh, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image, ImageOps, ImageDraw
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer/character_v04'; O.mkdir(parents=True,exist_ok=True)
files=['CHR_OperatorA_World_v04_Source.glb','CHR_OperatorA_World_v04_Rigged_Candidate.glb','CHR_OperatorA_FP_Arms_v04_Source.glb','CHR_OperatorA_FP_Arms_v04_Rigged_Candidate.glb']
views=[('front',16,0),('back',16,180),('left',12,90),('right',12,-90),('threequarter',22,42),('top',82,0)]
def color(mesh):
 mat=getattr(mesh.visual,'material',None); tex=getattr(mat,'baseColorTexture',None) if mat else None
 if tex is not None:
  a=np.asarray(tex.convert('RGB') if hasattr(tex,'convert') else tex).reshape(-1,3).mean(0)/255
  return np.clip(a*1.55,.05,.9)
 return np.array([.48,.52,.44])
def render(fn,label,elev,azim):
 scene=trimesh.load(M/fn,force='scene'); fig=plt.figure(figsize=(8,8),facecolor='#d0d0d0'); ax=fig.add_subplot(111,projection='3d',facecolor='#d0d0d0'); allv=[]
 for mesh in scene.geometry.values():
  if len(mesh.faces)==0: continue
  v=np.asarray(mesh.vertices); f=np.asarray(mesh.faces); allv.append(v); tri=v[f]
  n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); nn=np.linalg.norm(n,axis=1); nn[nn==0]=1; n/=nn[:,None]
  light=np.array([-.35,-.5,.8]); light/=np.linalg.norm(light); shade=.30+.70*np.clip(n@light,0,1)
  cols=np.clip(color(mesh)[None,:]*shade[:,None],0,1)
  ax.add_collection3d(Poly3DCollection(tri,facecolors=cols,edgecolors=(.12,.13,.12,.13),linewidths=.035))
 v=np.vstack(allv); lo=v.min(0); hi=v.max(0); c=(lo+hi)/2; span=hi-lo; r=max(span)*.55
 ax.set_xlim(c[0]-r,c[0]+r); ax.set_ylim(c[1]-r,c[1]+r); ax.set_zlim(max(0,c[2]-r),c[2]+r); ax.set_box_aspect((1,1,1)); ax.view_init(elev=elev,azim=azim); ax.set_axis_off(); ax.set_title(f'{fn.replace("_"," ")} | {label}',fontsize=9,color='#111')
 fig.tight_layout(pad=0); out=O/(Path(fn).stem+'_'+label+'.png'); fig.savefig(out,dpi=120,facecolor=fig.get_facecolor(),bbox_inches='tight'); plt.close(fig); return out
outs=[]
for fn in files[:2]:
 for label,e,a in views:
  p=render(fn,label,e,a); outs.append(p); print(p.name,p.stat().st_size)
# contact sheet 3 columns, use 320x320 thumbnails
thumbs=[]
for p in outs:
 im=Image.open(p).convert('RGB'); im.thumbnail((320,320)); canvas=Image.new('RGB',(340,350),'white'); canvas.paste(im,((340-im.width)//2,5)); d=ImageDraw.Draw(canvas); d.text((8,328),p.stem[:48],fill='black'); thumbs.append(canvas)
sheet=Image.new('RGB',(340*3,350*((len(thumbs)+2)//3)),(235,235,235))
for i,im in enumerate(thumbs): sheet.paste(im,((i%3)*340,(i//3)*350))
sheet.save(O/'operator_v04_six_angle_contact_sheet.jpg',quality=92)
print('CONTACT',O/'operator_v04_six_angle_contact_sheet.jpg')
