"""cull.py : removes faces that no camera outside can see (they lie inside other solids)"""
from kit import *; from mathutils.bvhtree import BVHTree; import numpy as np,time
def dirs(n,seed=1):
    i=np.arange(n)+.5; z=1-i/n; ph=np.pi*(1+5**.5)*i; r=np.sqrt(1-z*z); return [V(q) for q in np.stack([r*np.cos(ph),r*np.sin(ph),z],1)]
def cull(objs,n1=14,n2=150,far=60):
    """objs are tested together; faces with no free line to the outside are deleted"""
    t=time.time(); vs=[];ps=[]; info=[]
    for o in objs:
        me=o.data; b=len(vs); mw=o.matrix_world; vs+=[mw@v.co for v in me.vertices]; ps+=[[b+i for i in p.vertices] for p in me.polygons]; info.append((o,len(me.polygons)))
    T=BVHTree.FromPolygons(vs,ps); D1,D2=dirs(n1),dirs(n2); k=0; tot=cut=0; import random; rng=random.Random(5)
    for o,n in info:
        bm=bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); mw=o.matrix_world; dead=[]
        for f in bm.faces:
            no=f.normal; 
            if no.length<.5: dead.append(f); continue
            R=frame(no); c=f.calc_center_median(); q=[v.co for v in f.verts]; k=len(q); P=[c]+[c.lerp(v,.94) for v in q]+[c.lerp((q[i]+q[i-1])/2,.94) for i in range(k)]
            L=max((q[i]-q[i-1]).length for i in range(k))
            if L>.03:      # larger faces get more test points so that partly covered ones stay
                m=min(36,int(L/.02)+4)
                for j in range(m): i=rng.randrange(1,k-1); a,b=rng.random(),rng.random(); a,b=(1-a,1-b) if a+b>1 else (a,b); P.append(q[0]+(q[i]-q[0])*a+(q[i+1]-q[0])*b)
            P=[mw@w+no*2e-4 for w in P]; ok=False
            for p in P[:1]:
                for d in D1:
                    if d.z>.05 and T.ray_cast(p,R@d,far)[0] is None: ok=True; break
            if not ok:
                for p in P:
                    for d in D2:
                        if T.ray_cast(p,R@d,far)[0] is None: ok=True; break
                    if ok: break
            if not ok: dead.append(f)
        a=sum(len(f.verts)-2 for f in bm.faces); c_=sum(len(f.verts)-2 for f in dead); tot+=a; cut+=c_; bmesh.ops.delete(bm,geom=dead,context='FACES'); bm.to_mesh(o.data); bm.free(); o.data.update()
    print('cull %s: %d -> %d tris, %.0f s'%(objs[0].name,tot,tot-cut,time.time()-t),flush=True)
