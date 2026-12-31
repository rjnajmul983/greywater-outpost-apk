from pathlib import Path
import numpy as np, trimesh, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT=Path(__file__).resolve().parents[1]; M=ROOT/'assets/models'; O=ROOT/'screenshots/developer'
files=['CHR_OperatorA_World_Rigged_CANDIDATE.glb','CHR_OperatorA_FP_Arms_Rigged_CANDIDATE.glb','WPN_Kestrel_C1_Viewmodel_Rigged_CANDIDATE.glb','WPN_Longview_DMR_Viewmodel_Rigged_CANDIDATE.glb']
def color(mesh):
 tex=getattr(getattr(mesh.visual,'material',None),'baseColorTexture',None)
 if tex is not None:return np.clip(np.asarray(tex.convert('RGB')).reshape(-1,3).mean(0)/255*1.8,0,1)
 return np.array([.55,.6,.5])
for fn in files:
 scene=trimesh.load(M/fn,force='scene'); allv=[]
 for label,elev,az in [('front',18,0),('side',12,90),('back',18,180),('top',78,0),('threequarter',24,42)]:
  fig=plt.figure(figsize=(8,6),facecolor='#10171d'); ax=fig.add_subplot(111,projection='3d',facecolor='#10171d'); allv=[]
  for mesh in scene.geometry.values():
   if not len(mesh.faces):continue
   v=np.asarray(mesh.vertices); f=np.asarray(mesh.faces); allv.append(v); tri=v[f]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); nn=np.linalg.norm(n,axis=1); nn[nn==0]=1; n=n/nn[:,None]; l=np.array([-.35,-.5,.8]); l/=np.linalg.norm(l); shade=.34+.66*np.clip(n@l,0,1); cols=np.clip(color(mesh)[None,:]*shade[:,None],0,1); ax.add_collection3d(Poly3DCollection(tri,facecolors=cols,edgecolors=(.05,.07,.07,.18),linewidths=.12))
  v=np.vstack(allv); lo=v.min(0); hi=v.max(0); c=(lo+hi)/2; r=max(hi-lo)*.43; ax.set_xlim(c[0]-r,c[0]+r); ax.set_ylim(c[1]-r,c[1]+r); ax.set_zlim(c[2]-r,c[2]+r); ax.set_box_aspect((1,1,1)); ax.view_init(elev=elev,azim=az); ax.set_axis_off(); ax.set_title(fn.replace('.glb','').replace('_',' '),color='white',fontsize=11); fig.tight_layout(pad=0); out=O/(Path(fn).stem+'_'+label+'.png'); fig.savefig(out,dpi=120,facecolor=fig.get_facecolor(),bbox_inches='tight'); plt.close(fig); print(out.name)
