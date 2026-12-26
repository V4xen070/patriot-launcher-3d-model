"""l1k.py : the same maps at half the size (normals are averaged as directions, not as colours)"""
import os,glob,numpy as np; from PIL import Image
import sys as _s; _s.path.insert(0,'WORK/src/buk'); from var import W,PFX,NAME,OUTD,VAR,SH as VSH; O=OUTD; os.makedirs(O+'textures_1K',exist_ok=True)
for f in sorted(glob.glob(O+'textures/*.jpg')):
    a=Image.open(f); w,h=a.size; n=os.path.basename(f); q=np.asarray(a.convert('RGB' if a.mode!='L' else 'L')).astype('f4')
    if a.mode!='L' and ('Normal' in n):
        q=q/127.5-1; q=q[0::2,0::2]+q[1::2,0::2]+q[0::2,1::2]+q[1::2,1::2]; q/=np.maximum(np.linalg.norm(q,axis=2,keepdims=True),1e-6); r=((q+1)*127.5).round().clip(0,255).astype('u1')
    elif 'Color' in n:
        l=(q/255)**2.2; l=(l[0::2,0::2]+l[1::2,0::2]+l[0::2,1::2]+l[1::2,1::2])/4; r=(l**(1/2.2)*255).round().clip(0,255).astype('u1')
    else: r=((q[0::2,0::2]+q[1::2,0::2]+q[0::2,1::2]+q[1::2,1::2])/4).round().astype('u1')
    Image.fromarray(r).save(O+'textures_1K/'+n,quality=93,subsampling=0 if 'Normal' in n else 1); print(n,(w,h),'->',r.shape[:2])
