"""bturn.py : like bwind.py fix, but a face is turned only when it is seen from behind more often than from the front (rays from outside, above the ground). Reads the state before bwind (buk_uv.blend1), writes buk_uv.blend"""
from bscene import *; import numpy as np, shutil; from mathutils.bvhtree import BVHTree; from bwind import wrong
fn=W+'buk_uv.blend'; src=W+'buk_uv_before_turn.blend'
if not os.path.exists(src): shutil.copy(fn+'1',src)
bpy.ops.wm.open_mainfile(filepath=src); rng=np.random.default_rng(1); D=rng.normal(size=(400,3)); D/=np.linalg.norm(D,axis=1)[:,None]
for me in sorted(bpy.data.meshes,key=lambda m:m.name):
    if not me.name.startswith(('L_','P_')): continue
    bad=wrong(me)
    if not bad: continue
    T=BVHTree.FromPolygons([v.co[:] for v in me.vertices],[p.vertices[:] for p in me.polygons]); t=[]; K=dict(front=0,back=0,none=0)
    for f in bad:
        p=me.polygons[f]; c=p.center.copy(); n=p.normal.copy(); see=[0,0]
        for d in D:
            d=V(d); s=d.dot(n)
            if d.z<-.05 or abs(s)<.1: continue
            h=T.ray_cast(c+d*6,-d,6.5)
            if h[0] is not None and (h[0]-c).length<.004: see[int(s<0)]+=1
        k='none' if not any(see) else 'back' if see[1]>see[0] else 'front'; K[k]+=1; t+=[f] if k=='back' else []
    [me.polygons[f].flip() for f in t]; me.update(); print(me.name,'suspects',len(bad),K,'turned',len(t),'%.0f cm2'%(sum(me.polygons[f].area for f in t)*1e4),flush=True)
bpy.ops.wm.save_as_mainfile(filepath=fn,compress=True)
