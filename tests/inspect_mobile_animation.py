"""CPU glTF skin evaluation and actual pose renders; not a gameplay test."""
import sys,json,io
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
from PIL import Image,ImageDraw
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'tools'))
from build_mobile_animation_candidate import read,get
OUT=ROOT/'screenshots/developer/animation_v03_5'; OUT.mkdir(exist_ok=True,parents=True)

def load(kind):
 p=ROOT/'assets/models'/('CHR_OperatorA_'+kind+'_MobileV03_CANDIDATE.glb'); d,b=read(p); parents={c:i for i,n in enumerate(d['nodes']) for c in n.get('children',[])}; skin=d['skins'][0]; ib=get(d,b,skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1); meshes=[]; blends=0
 for i,n in enumerate(d['nodes']):
  if 'mesh' not in n:continue
  for pr in d['meshes'][n['mesh']]['primitives']:
   a=pr['attributes']; v=get(d,b,a['POSITION']); j=get(d,b,a['JOINTS_0']); w=get(d,b,a['WEIGHTS_0']); f=get(d,b,pr['indices']).reshape(-1,3); assert np.allclose(w.sum(1),1,atol=1e-6) and j.max()<len(ib) and w.min()>=0 and f.max()<len(v); blends+=int(np.sum((w>1e-5).sum(1)>1)); mat=d['materials'][pr['material']]; col=np.array([.5,.52,.46]); tex=mat.get('pbrMetallicRoughness',{}).get('baseColorTexture')
   if tex:
    im=d['images'][d['textures'][tex['index']]['source']]; bv=d['bufferViews'][im['bufferView']]; start=bv.get('byteOffset',0); col=np.array(Image.open(io.BytesIO(b[start:start+bv['byteLength']])).convert('RGB')).mean((0,1))/255
   meshes.append((v,j,w,f,col,n['name']))
 return d,b,parents,skin,ib,meshes,blends

def evaluate(data,anim=None,t=0):
 d,b,parents,skin,ib,meshes,_=data; trs=[(np.array(n.get('translation',[0,0,0]),float),np.array(n.get('rotation',[0,0,0,1]),float)) for n in d['nodes']]
 if anim:
  for ch in anim['channels']:
   sm=anim['samplers'][ch['sampler']]; times=get(d,b,sm['input']).ravel(); vals=get(d,b,sm['output']); assert np.all(np.diff(times)>0) and np.isfinite(vals).all(); i=ch['target']['node']; pos,rot=trs[i]; t0=np.clip(t,times[0],times[-1]);
   if ch['target']['path']=='rotation':
    assert np.allclose(np.linalg.norm(vals,axis=1),1,atol=1e-5); rot=Slerp(times,Rotation.from_quat(vals))([t0]).as_quat()[0]
   else:pos=np.array([np.interp(t0,times,vals[:,k]) for k in range(3)])
   trs[i]=(pos,rot)
 cache={}
 def glob(i):
  if i not in cache:
   pos,rot=trs[i]; m=np.eye(4); m[:3,:3]=Rotation.from_quat(rot).as_matrix(); m[:3,3]=pos; cache[i]=glob(parents[i])@m if i in parents else m
  return cache[i]
 mats=np.stack([glob(i) for i in skin['joints']])@ib; out=[]
 for v,j,w,f,c,n in meshes:
  hv=np.c_[v,np.ones(len(v))]; p=np.einsum('nkij,nj->nki',mats[j],hv); p=np.einsum('nk,nki->ni',w,p)[:,:3]; assert np.isfinite(p).all(); out.append((p,f,c,n))
 return out

def render(meshes,name,elev,az,kind):
 fig=plt.figure(figsize=(5,5),facecolor='#182128'); ax=fig.add_subplot(111,projection='3d',facecolor='#182128'); allv=[]
 for v,f,c,n in meshes:
  tri=v[f]; normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-8); shade=.40+.60*np.clip(normal@np.array([-.35,-.6,.72]),0,1); colors=np.clip(c[None,:]*shade[:,None]*1.5,0,1); ax.add_collection3d(Poly3DCollection(tri,facecolors=colors,edgecolors='none')); allv.append(v)
 v=np.vstack(allv); center=(v.max(0)+v.min(0))/2; r=max(np.ptp(v,axis=0))*.55; ax.set_xlim(center[0]-r,center[0]+r); ax.set_ylim(center[1]-r,center[1]+r); ax.set_zlim(center[2]-r,center[2]+r); ax.set_box_aspect((1,1,1)); ax.view_init(elev=elev,azim=az); ax.set_axis_off(); ax.set_title(name.replace('_',' '),color='white',fontsize=9); fig.subplots_adjust(left=0,right=1,bottom=0,top=.92); fig.savefig(OUT/(name+'.png'),dpi=95,facecolor=fig.get_facecolor()); plt.close(fig)

if __name__=='__main__':
 report=[]
 for kind in ['World','FP_Arms']:
  data=load(kind); d,b,_,_,_,meshes,blends=data; rest=evaluate(data); err=max(float(np.abs(v-m[0]).max()) for (v,*_),m in zip(rest,meshes)); assert err<1e-5 and blends>0; samples=0; minz=1e9; flagged=[]
  for a in d['animations']:
   dur=max(float(get(d,b,s['input']).max()) for s in a['samplers']); local_min=1e9
   for t in np.linspace(0,dur,9):
    pose=evaluate(data,a,t); samples+=1; local_min=min(local_min,min(float(v[:,2].min()) for v,*_ in pose))
   minz=min(minz,local_min)
   if kind=='World' and local_min<-.06:flagged.append({'clip':a['name'],'min_z_m':round(local_min,3)})
   render_clips=['ArmedIdle','Walk','Jog','Sprint','Backpedal','StrafeLeft','StrafeRight','CrouchWalk','CrouchIdle','ProneIdle','ProneCrawl','SitIdle','Fall','FallForward','FallBackward','FallLeft','FallRight','GetUp','GetUpFront','GetUpBack','StumbleBackward','StumbleLeft','StumbleRight','Reload','ReloadEmpty','Throw','Land','ADS_Enter']
   if '--no-render' not in sys.argv and any(a['name']==prefix+'_'+n+'_Candidate' for prefix in ['World','FP'] for n in render_clips):
    t=dur*.55
    pose=evaluate(data,a,t); render(pose,a['name']+'_side',12,0,kind); render(pose,a['name']+'_front',12,-90,kind)
  for label,e,az in ([] if '--no-render' in sys.argv else [('front',8,-90),('back',8,90),('left',8,180),('right',8,0),('threequarter',15,-45)]):render(rest,kind+'_rest_'+label,e,az,kind)
  report.append({'asset':kind,'clips':len(d['animations']),'sampled_poses':samples,'blended_vertices':blends,'bind_pose_max_error_m':err,'structural_and_finite_skinning':'PASS','ground_penetration_flags':flagged,'visual_quality':'NOT PASSED; no runtime or motion capture'})
 (ROOT/'reports/mobile_v03_cpu_skin_test.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
 if '--no-render' in sys.argv:sys.exit(0)
 files=sorted(OUT.glob('*.png')); thumbs=[]
 for p in files:
  if p.name=='contact_sheet.png':continue
  im=Image.open(p).convert('RGB'); im.thumbnail((220,220)); tile=Image.new('RGB',(240,245),'#182128'); tile.paste(im,((240-im.width)//2,0)); ImageDraw.Draw(tile).text((4,226),p.stem.replace('_Candidate','')[:36],fill='white'); thumbs.append(tile)
 cols=6; sheet=Image.new('RGB',(cols*240,((len(thumbs)+cols-1)//cols)*245),'#101820')
 for i,t in enumerate(thumbs):sheet.paste(t,((i%cols)*240,(i//cols)*245))
 sheet.save(OUT/'contact_sheet.png')
