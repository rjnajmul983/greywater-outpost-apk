"""Fast CPU turntable snapshots for selected GLB animation candidate poses."""
from pathlib import Path
import sys, numpy as np
from PIL import Image,ImageDraw
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from inspect_mobile_animation import load,evaluate,get
OUT=ROOT/'screenshots/developer/animation_v03_5'; OUT.mkdir(parents=True,exist_ok=True)

def render_quick(meshes,name,elev,az):
    fig=plt.figure(figsize=(3.6,3.6),facecolor='#182128')
    ax=fig.add_subplot(111,projection='3d',facecolor='#182128')
    allv=[]
    for v,f,c,n in meshes:
        tri=v[f]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-8)
        shade=.4+.6*np.clip(normal@np.array([-.35,-.6,.72]),0,1)
        colors=np.clip(c[None,:]*shade[:,None]*1.5,0,1)
        ax.add_collection3d(Poly3DCollection(tri,facecolors=colors,edgecolors='none'))
        allv.append(v)
    v=np.vstack(allv); center=(v.max(0)+v.min(0))/2; r=max(np.ptp(v,axis=0))*.58
    ax.set_xlim(center[0]-r,center[0]+r); ax.set_ylim(center[1]-r,center[1]+r); ax.set_zlim(center[2]-r,center[2]+r)
    ax.set_box_aspect((1,1,1)); ax.view_init(elev=elev,azim=az); ax.set_axis_off()
    ax.set_title(name.replace('_',' '),color='white',fontsize=8)
    fig.subplots_adjust(left=0,right=1,bottom=0,top=.91)
    fig.savefig(OUT/(name+'.png'),dpi=55,facecolor=fig.get_facecolor()); plt.close(fig)

selected={
 'World':['FallForward','FallBackward','FallLeft','FallRight','GetUpFront','GetUpBack','ReloadEmpty'],
 'FP_Arms':['FallForward','FallBackward','FallLeft','FallRight','GetUpFront','GetUpBack','ReloadEmpty'],
}
report=[]
for kind,names in selected.items():
    data=load(kind); d,b,*_=data
    for name in names:
        full=('World_' if kind=='World' else 'FP_')+name+'_Candidate'
        anim=next(a for a in d['animations'] if a['name']==full)
        dur=max(float(get(d,b,s['input']).max()) for s in anim['samplers'])
        pose=evaluate(data,anim,dur*.6)
        render_quick(pose,full+'_side',12,0)
        if kind=='World': render_quick(pose,full+'_front',12,-90)
        report.append({'asset':kind,'clip':full,'sample_time':round(dur*.6,3),'views':['side','front'] if kind=='World' else ['side'],'render':'CPU skin-evaluated GLB candidate; not gameplay'})
# contact sheet
files=sorted(p for p in OUT.glob('*.png') if any(k in p.name for k in ['FallForward','FallBackward','FallLeft','FallRight','GetUpFront','GetUpBack','ReloadEmpty']))
thumbs=[]
for p in files:
    im=Image.open(p).convert('RGB'); im.thumbnail((180,180))
    tile=Image.new('RGB',(190,205),'#182128'); tile.paste(im,((190-im.width)//2,0))
    ImageDraw.Draw(tile).text((4,184),p.stem[:28],fill='white'); thumbs.append(tile)
cols=4; sheet=Image.new('RGB',(cols*190,((len(thumbs)+cols-1)//cols)*205),'#101820')
for i,t in enumerate(thumbs):sheet.paste(t,((i%cols)*190,(i//cols)*205))
sheet.save(OUT/'fall_getup_reload_contact_sheet.png')
(ROOT/'reports/mobile_v03_5_pose_render_report.json').write_text(__import__('json').dumps(report,indent=2))
print('Rendered',len(report),'poses and',len(files),'views')
