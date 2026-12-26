"""orient.py : outward(me) turns loose pieces whose faces look inwards"""
import math,numpy as np; from mathutils import Vector as V; from mathutils.bvhtree import BVHTree
def outward(me,rays=24000):
    """turn loose pieces whose faces look inwards: closed ones by their volume, open ones by what rays from outside meet first"""
    vs=[v.co.copy() for v in me.vertices]; ps=[tuple(p.vertices) for p in me.polygons]; par=list(range(len(vs)))
    def find(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for p in ps:
        for v in p[1:]: par[find(v)]=find(p[0])
    comp=[find(p[0]) for p in ps]; ed={}; vol={}; fr={}; bk={}
    for c,p in zip(comp,ps):
        for i in range(len(p)): k=tuple(sorted((p[i],p[(i+1)%len(p)]))); e=ed.setdefault(k,[c,0]); e[1]+=1
        for i in range(1,len(p)-1): vol[c]=vol.get(c,0)+vs[p[0]].dot(vs[p[i]].cross(vs[p[i+1]]))/6
    opened={c for c,n in ed.values() if n!=2}
    if opened:
        v=np.array([q[:] for q in vs]); lo,hi=v.min(0),v.max(0); bt=BVHTree.FromPolygons(vs,ps); r=np.random.default_rng(2); R=float(np.linalg.norm(hi-lo))
        for _ in range(rays):
            z=r.uniform(-1,1); a=r.uniform(0,2*math.pi); q=math.sqrt(1-z*z); d=V((q*math.cos(a),q*math.sin(a),z)); h=bt.ray_cast(V(r.uniform(lo,hi))-d*R*1.1,d)
            if h[0] is None: continue
            k=comp[h[2]]; dd=h[1].dot(d); t=bk if dd>.02 else fr if dd<-.02 else None
            if t is not None: t[k]=t.get(k,0)+1
    bad={c for c in vol if (c not in opened and vol[c]<-1e-9) or (c in opened and bk.get(c,0)>2.5*fr.get(c,0) and bk.get(c,0)>=2)}; n=0
    for p,c in zip(me.polygons,comp):
        if c in bad: p.flip(); n+=1
    me.update(); return len(bad),len(vol),n
def _comps(me):
    par=list(range(len(me.vertices)))
    def find(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for p in me.polygons:
        r=find(p.vertices[0])
        for v in p.vertices[1:]: par[find(v)]=r
    return [find(p.vertices[0]) for p in me.polygons]
def sheets(me,ndir=70,both=.10,seed=4,extra=()):
    """open pieces: compares how freely both sides can be seen; turns the piece when its back is the open side and doubles the faces of thin sheets that show both sides. returns (turned pieces, doubled faces)"""
    import bmesh
    comp=np.array(_comps(me)); ed={}
    for c,p in zip(comp,me.polygons):
        q=p.vertices
        for i in range(len(q)): k=tuple(sorted((q[i],q[(i+1)%len(q)]))); e=ed.setdefault(k,[c,0]); e[1]+=1
    opened={c for c,n in ed.values() if n!=2}
    if not opened: return 0,0
    vs=[v.co.copy() for v in me.vertices]; fs=[tuple(p.vertices) for p in me.polygons]
    for e,M in extra:      # other parts in the way, in the coordinates of this one
        n=len(vs); vs+=[M@v.co for v in e.vertices]; fs+=[tuple(i+n for i in p.vertices) for p in e.polygons]
    bt=BVHTree.FromPolygons(vs,fs); rng=np.random.default_rng(seed); DD=[]
    for i in range(ndir): z=1-2*(i+.5)/ndir; q=math.sqrt(1-z*z); a=i*2.399963; DD.append((q*math.cos(a),q*math.sin(a),z))
    DD=np.array(DD); DD=DD[DD[:,2]>-.25]; F=np.zeros(len(me.polygons)); B=F.copy(); A=np.array([p.area for p in me.polygons])
    for p in me.polygons:
        if comp[p.index] not in opened or p.area<1e-8: continue
        q=[vs[i] for i in p.vertices]; n=p.normal; m=int(min(6,max(2,p.area/.004))); nn=np.array(n[:]); s=DD@nn
        for _ in range(m):
            w=rng.dirichlet(np.ones(len(q))); x=sum((v*float(t) for v,t in zip(q,w)),V((0,0,0)))
            for sg,R in((1,F),(-1,B)):
                d=DD[s*sg>.05]; o=x+n*(.0012*sg)
                if len(d): R[p.index]+=sum(bt.ray_cast(o,V(t),30)[0] is None for t in d)/len(d)/m
    turn=set(); dbl=set()
    for c in opened:
        k=np.flatnonzero(comp==c); a=A[k].sum()
        if a<1e-8: continue
        f,b=(F[k]*A[k]).sum()/a,(B[k]*A[k]).sum()/a
        if b>f*1.15+.01: turn.add(c); f,b=b,f; back=F
        else: back=B
        if b>both and b>.25*f: dbl|={int(i) for i in k if back[i]>.04}
    bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); fl=[bm.faces[i] for i in range(len(comp)) if comp[i] in turn]
    if fl: bmesh.ops.reverse_faces(bm,faces=fl)
    if dbl:
        g=bmesh.ops.duplicate(bm,geom=[bm.faces[i] for i in sorted(dbl)])['geom']; bmesh.ops.reverse_faces(bm,faces=[x for x in g if isinstance(x,bmesh.types.BMFace)])
    bm.to_mesh(me); bm.free(); me.update(); return len(turn),len(dbl)
