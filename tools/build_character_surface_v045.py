"""GREYWATER OUTPOST v0.4.5 — face and body PBR surface-detail pass.
Creates mobile-budget tileable material maps and patches them into a GLB without
re-serializing its skin, skeleton, or animation data. This is an art candidate,
not a photorealistic production asset.
"""
from pathlib import Path
import json, struct, math, hashlib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

ROOT=Path(__file__).resolve().parents[1]
T=ROOT/'assets/textures'; M=ROOT/'assets/models'; R=ROOT/'reports'; S=ROOT/'screenshots/developer/character_v043'
for p in [T,R,S]: p.mkdir(parents=True,exist_ok=True)
SRC=M/'CHR_OperatorA_World_v045_Face_Rigged_Candidate.glb'
OUT=M/'CHR_OperatorA_World_v045_Face_Surface_Rigged_Candidate.glb'
SIZE=1024

# Material profile: base RGB tint, roughness, metallic, microstructure.
PROFILES={
 'v04_trouser_olive': ((75,82,53),.93,0.0,'ripstop'),
 'v04_uniform_olive': ((69,79,50),.91,0.0,'twill'),
 'v04_canvas_coyote': ((105,91,66),.94,0.0,'canvas'),
 'v04_polymer_graphite': ((35,39,38),.79,.04,'polymer'),
 'v04_rubber_black': ((19,21,20),.98,0.0,'rubber'),
 'v04_coated_steel': ((55,61,58),.47,.68,'coated_metal'),
 'v04_brushed_steel': ((93,99,94),.31,.86,'brushed_metal'),
 'v04_plate_carrier': ((67,73,49),.92,0.0,'nylon'),
 'v04_boot_leather': ((63,48,34),.87,.02,'leather'),
 'v04_patch_muted': ((89,91,69),.90,0.0,'woven_patch'),
}

y,x=np.mgrid[0:SIZE,0:SIZE].astype(np.float32)
u=x/SIZE; v=y/SIZE

def periodic_noise(seed, scale):
    rng=np.random.default_rng(seed)
    grid=rng.normal(0,1,(scale,scale)).astype(np.float32)
    # Tileable upsample using periodic coordinates.
    xx=(u*scale)%scale; yy=(v*scale)%scale
    x0=np.floor(xx).astype(int); y0=np.floor(yy).astype(int)
    tx=xx-x0; ty=yy-y0
    x1=(x0+1)%scale; y1=(y0+1)%scale
    a=grid[y0,x0]*(1-tx)+grid[y0,x1]*tx
    b=grid[y1,x0]*(1-tx)+grid[y1,x1]*tx
    return a*(1-ty)+b*ty

def make_maps(name, profile):
    tint, rough, metal, kind=profile
    cached=(T/f'v045_{name}_basecolor.jpg',T/f'v045_{name}_normal.png',T/f'v045_{name}_occlusion_roughness_metallic.png')
    if all(p.exists() for p in cached):
        return cached[0],cached[1],cached[2],Image.open(cached[0]).convert('RGB'),Image.open(cached[1]).convert('RGB'),Image.open(cached[2]).convert('RGB')
    seed=int(hashlib.sha256(name.encode()).hexdigest()[:8],16)
    rng=np.random.default_rng(seed)
    # Start from a material-specific neutral tint, not a flat color.
    n1=periodic_noise(seed+1,8); n2=periodic_noise(seed+2,32); n3=periodic_noise(seed+3,128)
    broad=np.clip(1 + .030*n1 + .012*n2 + .006*n3, .84,1.16)
    height=np.zeros((SIZE,SIZE),np.float32)
    color_var=np.zeros((SIZE,SIZE),np.float32)
    if kind in ('ripstop','twill','canvas','nylon','woven_patch'):
        # Warp/weft threads; subtle enough to avoid a synthetic checkerboard look.
        freq=76 if kind in ('twill','canvas') else 64
        phase=(seed%997)/997*2*np.pi
        warp=np.cos(2*np.pi*u*freq + .18*np.sin(2*np.pi*v*7+phase))
        weft=np.cos(2*np.pi*v*freq + .16*np.sin(2*np.pi*u*9+phase*.7))
        weave=(warp+weft)*.5
        diagonal=np.cos(2*np.pi*(u+v)*freq*.5+phase)
        if kind=='ripstop':
            gx=np.maximum(0,np.cos(2*np.pi*u*16))**28
            gy=np.maximum(0,np.cos(2*np.pi*v*16))**28
            grid=(gx+gy)*.5
            height += .020*weave + .016*grid
            color_var += 1.8*weave + 1.0*grid
        elif kind=='canvas':
            height += .027*weave + .006*diagonal
            color_var += 2.2*weave
        elif kind=='nylon':
            height += .018*weave + .009*diagonal
            color_var += 1.7*weave
        elif kind=='woven_patch':
            height += .024*weave
            color_var += 2.0*weave
        else:
            height += .022*weave + .008*diagonal
            color_var += 1.8*weave
    elif kind=='leather':
        grain=periodic_noise(seed+7,180)
        pores=periodic_noise(seed+8,300)
        crease=np.sin(2*np.pi*(v*7 + .08*np.sin(u*2*np.pi*3)))
        height += .018*grain + .007*pores + .006*crease
        color_var += 2.8*grain + 1.2*pores
    elif kind=='rubber':
        grain=periodic_noise(seed+9,190)
        height += .022*grain + .009*np.cos(2*np.pi*u*112)*np.cos(2*np.pi*v*112)
        color_var += 1.2*grain
    elif kind=='polymer':
        grain=periodic_noise(seed+10,210)
        height += .012*grain + .004*np.cos(2*np.pi*u*180)
        color_var += 1.0*grain
    elif kind in ('coated_metal','brushed_metal'):
        grain=periodic_noise(seed+11,240)
        if kind=='brushed_metal':
            brush=np.cos(2*np.pi*v*180 + .15*np.sin(u*2*np.pi*8))
            height += .007*brush + .006*grain
            color_var += 1.6*brush + .8*grain
        else:
            scratch=np.cos(2*np.pi*(u*37+v*3)+phase if 'phase' in locals() else 2*np.pi*(u*37+v*3))
            height += .009*grain + .003*scratch
            color_var += 1.1*grain
    # Very subtle embedded grime and wear, avoiding random bright noise.
    dirt=periodic_noise(seed+21,5)
    dirtmask=np.clip((dirt-.55)*.18,0,.055)
    wear=periodic_noise(seed+22,13)
    wear_mask=np.clip((wear-.72)*.11,0,.035)
    rgb=np.zeros((SIZE,SIZE,3),np.float32)
    for c,base in enumerate(tint):
        channel=base*broad + color_var
        channel=channel*(1-dirtmask) + (base*.78)*dirtmask
        channel=channel*(1-wear_mask) + np.minimum(255,base*1.12)*wear_mask
        channel += rng.normal(0,.65,(SIZE,SIZE))
        rgb[:,:,c]=np.clip(channel,0,255)
    base_img=Image.fromarray(rgb.astype(np.uint8),'RGB')
    # Tangent-space normal from the height field; conservative intensity for mobile.
    height += .003*n2 + .0015*n3
    gy,gx=np.gradient(height)
    strength=1.7 if kind in ('canvas','ripstop','twill','nylon','woven_patch') else 1.15
    nx=-gx*strength; ny=-gy*strength; nz=np.ones_like(nx)
    norm=np.sqrt(nx*nx+ny*ny+nz*nz)
    normal=np.stack([nx/norm*.5+.5,ny/norm*.5+.5,nz/norm*.5+.5],axis=-1)
    normal_img=Image.fromarray(np.uint8(np.clip(normal*255,0,255)),'RGB')
    # glTF metallic-roughness packing: R=AO, G=roughness, B=metallic.
    ao=np.clip(1-.12*dirtmask-.04*wear_mask,0,1)
    roughmap=np.clip(rough + .035*n2 + .012*n3,0,1)
    metalmap=np.full((SIZE,SIZE),metal,np.float32)
    if kind=='leather': roughmap-=.04*np.clip(n2,0,1)
    if kind=='coated_metal': metalmap += .035*n3
    if kind=='brushed_metal': roughmap += .025*np.abs(np.cos(2*np.pi*v*180))
    mr=np.stack([ao, np.clip(roughmap,0,1), np.clip(metalmap,0,1)],axis=-1)
    mr_img=Image.fromarray(np.uint8(np.clip(mr*255,0,255)),'RGB')
    base_path=T/f'v045_{name}_basecolor.jpg'; normal_path=T/f'v045_{name}_normal.png'; mr_path=T/f'v045_{name}_occlusion_roughness_metallic.png'
    base_img.save(base_path,quality=94,optimize=True,subsampling=0)
    normal_img.save(normal_path,optimize=True)
    # MR map at half resolution for mobile memory and bandwidth savings.
    mr_img.resize((512,512),Image.Resampling.LANCZOS).save(mr_path,optimize=True)
    return base_path,normal_path,mr_path,base_img,normal_img,mr_img

# GLB helpers. We append new image payloads and rewrite only material texture indices;
# all existing accessors, bufferViews, nodes, skins, inverse-bind matrices and clips stay byte-identical.
def read_glb(path):
    b=path.read_bytes(); assert b[:4]==b'glTF'
    _,ver,total=struct.unpack_from('<4sII',b,0); assert ver==2 and total==len(b)
    off=12; doc=None; binary=b''
    while off<len(b):
        n,typ=struct.unpack_from('<II',b,off); off+=8; chunk=b[off:off+n]; off+=n
        if typ==0x4E4F534A: doc=json.loads(chunk.decode('utf-8').rstrip('\x00 '))
        elif typ==0x004E4942: binary=chunk
    return doc,binary

def write_glb(path,doc,binary):
    doc['buffers'][0]['byteLength']=len(binary)
    j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    j+=b' '*((4-len(j)%4)%4); binary+=b'\x00'*((4-len(binary)%4)%4)
    total=12+8+len(j)+8+len(binary)
    with path.open('wb') as f:
        f.write(struct.pack('<4sII',b'glTF',2,total)); f.write(struct.pack('<II',len(j),0x4E4F534A)); f.write(j); f.write(struct.pack('<II',len(binary),0x004E4942)); f.write(binary)

def append_image(doc,binary,payload,mime,name):
    binary+=b'\x00'*((4-len(binary)%4)%4); offset=len(binary); binary+=payload
    bvi=len(doc.setdefault('bufferViews',[])); doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(payload)})
    ii=len(doc.setdefault('images',[])); doc['images'].append({'name':name,'bufferView':bvi,'mimeType':mime})
    ti=len(doc.setdefault('textures',[])); doc['textures'].append({'name':name,'sampler':0,'source':ii})
    return ti,binary

doc,binary=read_glb(SRC)
if not doc.get('samplers'):
    doc['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]
mat_by_name={m.get('name'): (i,m) for i,m in enumerate(doc.get('materials',[]))}
records=[]; preview=[]
for name,profile in PROFILES.items():
    if name not in mat_by_name: raise RuntimeError(f'Material missing in GLB: {name}')
    i,mat=mat_by_name[name]
    bp,npth,mp,bimg,nimg,mimg=make_maps(name,profile)
    bdata=bp.read_bytes(); ndata=npth.read_bytes(); mdata=mp.read_bytes()
    bti,binary=append_image(doc,binary,bdata,'image/jpeg',f'v045_{name}_basecolor')
    nti,binary=append_image(doc,binary,ndata,'image/png',f'v045_{name}_normal')
    mti,binary=append_image(doc,binary,mdata,'image/png',f'v045_{name}_orm')
    pbr=mat.setdefault('pbrMetallicRoughness',{})
    pbr['baseColorTexture']={'index':bti,'texCoord':0}
    pbr['metallicRoughnessTexture']={'index':mti,'texCoord':0}
    pbr['roughnessFactor']=float(profile[1]); pbr['metallicFactor']=float(profile[2])
    mat['normalTexture']={'index':nti,'texCoord':0,'scale':0.42}
    mat['occlusionTexture']={'index':mti,'texCoord':0,'strength':0.65}
    mat.setdefault('extras',{})['surfaceProfile']='v0.4.5 procedural microdetail; offline material candidate, requires PBR runtime review'
    records.append({'material':name,'basecolor':bp.name,'normal':npth.name,'orm':mp.name,'basecolor_bytes':bp.stat().st_size,'normal_bytes':npth.stat().st_size,'orm_bytes':mp.stat().st_size,'basecolor_resolution':[SIZE,SIZE],'normal_resolution':[SIZE,SIZE],'orm_resolution':[512,512]})
    # material map thumbnail row
    thumbs=[]
    for im in (bimg,nimg,mimg):
        t=im.convert('RGB'); t.thumbnail((220,220)); card=Image.new('RGB',(230,250),(235,235,235)); card.paste(t,((230-t.width)//2,5)); thumbs.append(card)
    preview.append((name,thumbs))
write_glb(OUT,doc,binary)

# Contact sheet: each material gets base colour / normal / ORM preview.
cols=3; rows=len(preview)*1; sheet=Image.new('RGB',(cols*230,rows*250),(225,225,225)); draw=ImageDraw.Draw(sheet)
for r,(name,thumbs) in enumerate(preview):
    for c,im in enumerate(thumbs): sheet.paste(im,(c*230,r*250))
    draw.text((8,r*250+230),name,fill=(15,15,15))
sheet.save(S/'operator_v045_material_map_contact_sheet.jpg',quality=92)

report={'build':'Mobile v0.4.5','source':SRC.name,'output':OUT.name,'output_bytes':OUT.stat().st_size,'source_animation_count':len(read_glb(SRC)[0].get('animations',[])),'patched_animation_count':len(doc.get('animations',[])),'source_skin_count':len(read_glb(SRC)[0].get('skins',[])),'patched_skin_count':len(doc.get('skins',[])),'materials':records,'material_count':len(records),'new_images':len(records)*3,'new_textures':len(records)*3,'mobile_budget_note':'Base colour 1024px JPEG; normal 1024px PNG; packed AO/roughness/metallic 512px PNG.','limitations':['Procedural microdetail is not scanned or hand-authored material art.','No live Three.js PBR shader or physical phone review was performed.','This does not make the character photorealistic; it is a material candidate.']}
(R/'CHARACTER_SURFACE_DETAIL_REPORT_v0.4.5.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'output':str(OUT),'bytes':OUT.stat().st_size,'materials':len(records),'new_images':len(records)*3,'animations':len(doc.get('animations',[])),'skins':len(doc.get('skins',[]))},indent=2))
