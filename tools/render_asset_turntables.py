"""Offline inspection renders from actual generated GLB mesh geometry.
These are developer asset-inspection renders, NOT gameplay screenshots.
"""
from pathlib import Path
import numpy as np
import trimesh, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT=Path(__file__).resolve().parents[1]
MODELS=ROOT/'assets'/'models'; OUT=ROOT/'screenshots'/'developer'; OUT.mkdir(parents=True,exist_ok=True)

def color_for(mesh):
    mat=getattr(mesh.visual,'material',None)
    tex=getattr(mat,'baseColorTexture',None) if mat else None
    if tex is not None:
        arr=np.asarray(tex.convert('RGB') if hasattr(tex,'convert') else tex)
        rgb=arr.reshape(-1,3).mean(axis=0)/255
        return np.clip(rgb,0.12,.82)
    return np.array([.42,.48,.40])

def render(path, elev, azim, out):
    scene=trimesh.load(path,force='scene')
    fig=plt.figure(figsize=(10,7),facecolor='#10171d')
    ax=fig.add_subplot(111,projection='3d',facecolor='#10171d')
    allv=[]
    for name,mesh in scene.geometry.items():
        if len(mesh.faces)==0: continue
        verts=np.asarray(mesh.vertices); faces=np.asarray(mesh.faces)
        allv.append(verts)
        tri=verts[faces]
        normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); norms=np.linalg.norm(normals,axis=1); norms[norms==0]=1
        normals=normals/norms[:,None]
        light=np.array([-.35,-.5,.8]); light/=np.linalg.norm(light)
        shade=.34+.66*np.clip(normals@light,0,1)
        base=np.clip(color_for(mesh)*1.8,0,1)
        cols=np.clip(base[None,:]*shade[:,None],0,1)
        poly=Poly3DCollection(tri,facecolors=cols,edgecolors=(.05,.07,.07,.18),linewidths=.12)
        ax.add_collection3d(poly)
    if not allv: return
    v=np.vstack(allv); lo=v.min(axis=0); hi=v.max(axis=0); center=(lo+hi)/2; span=max(hi-lo); r=span*.43
    ax.set_xlim(center[0]-r,center[0]+r); ax.set_ylim(center[1]-r,center[1]+r); ax.set_zlim(center[2]-r,center[2]+r)
    ax.set_box_aspect((1,1,1)); ax.view_init(elev=elev,azim=azim)
    ax.set_axis_off(); ax.set_title(path.stem.replace('_',' '),color='white',fontsize=13,pad=12)
    fig.tight_layout(pad=0)
    fig.savefig(out,dpi=150,facecolor=fig.get_facecolor(),bbox_inches='tight'); plt.close(fig)

files=['WPN_Kestrel_C1_Prototype.glb','WPN_Longview_DMR_Prototype.glb','G01_Pulse_Grenade_Prototype.glb','CHR_OperatorA_World_Prototype.glb','CHR_OperatorA_FP_Arms_Prototype.glb','ENV_001_Rural_House_Prototype.glb','ENV_002_Warehouse_Prototype.glb','ENV_005_Watchtower_Prototype.glb','ENV_009_Woodland_Tree_Prototype.glb','ENV_003_Barracks_Prototype.glb','ENV_004_Supply_Shed_Prototype.glb','ENV_006_Roadside_Hut_Prototype.glb','ENV_012_Fence_Straight_Prototype.glb','ENV_012_Fence_Gate_Prototype.glb','ENV_011_Rock_Cluster_Prototype.glb','ENV_010_Bush_Grass_Prototype.glb','ENV_014_Stream_Bank_Prototype.glb','ENV_007_Dirt_Road_Straight_Prototype.glb','ENV_008_Asphalt_Patch_Prototype.glb','ENV_015_Ridge_Terrain_Prototype.glb','ENV_013_Loot_Crate_Prototype.glb','ENV_013_Weathered_Barrel_Prototype.glb','ENV_Greywater_Terrain_Prototype.glb','CHR_OperatorA_World_Rigged_CANDIDATE.glb','CHR_OperatorA_FP_Arms_Rigged_CANDIDATE.glb','WPN_Kestrel_C1_Viewmodel_Rigged_CANDIDATE.glb','WPN_Longview_DMR_Viewmodel_Rigged_CANDIDATE.glb']
for fn in files:
 p=MODELS/fn
 for label,elev,az in [('front',18,0),('side',12,90),('back',18,180),('top',78,0),('threequarter',24,42)]:
  out=OUT/(p.stem+'_'+label+'.png')
  render(p,elev,az,out)
  print(out.relative_to(ROOT),out.stat().st_size)
