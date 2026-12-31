"""roland_make.py : assembles the XM975 Roland from its shells: hull, running gear, tracks along the path round the wheels, casemate, turret with arms and antennas"""
import sys; sys.path.insert(0,'/root/work/src'); import roland_build as B, roland_turret as U; from roland_turret import *; import numpy as np
PITCH=.1524; NL=79; TKX=1.395; OUTW=.053      # OUTW: ground side of the pad below the pin line
def path(sag):
    """pin line round sprocket, road wheels and idler, seen from the left side; anticlockwise in (y,z): back on the ground, forward on top"""
    e=.024; rs=PITCH*NT/2/pi; W=[(y,WZ,WR+e) for y in WY]; I=(*IDL,RI+e); S=(*SPR,rs); P=[]
    def tangent(a,b):      # outer tangent, both circles on its left
        d=np.subtract(b[:2],a[:2]); L=np.hypot(*d); u=d/L; n=np.array((u[1],-u[0])); s=(a[2]-b[2])/L; c=math.sqrt(1-s*s); m=n*c+u*s; return np.add(a[:2],m*a[2]),np.add(b[:2],m*b[2])
    def arc(c,p,q):
        a=math.atan2(p[1]-c[1],p[0]-c[0]); b=math.atan2(q[1]-c[1],q[0]-c[0]); b+=2*pi*(b<a-1e-6); k=max(2,int((b-a)/.02)); return [(c[0]+c[2]*math.cos(a+(b-a)*i/k),c[1]+c[2]*math.sin(a+(b-a)*i/k)) for i in range(k+1)]
    s0,w0=tangent(S,W[0]); w6,i0=tangent(W[-1],I); g=[(y,WZ-WR-e) for y in(WY[0],WY[-1])]
    # upper run: from the idler over the wheel tops, sagging between the supports
    tops=[(y,WZ+WR+e) for y in WY[::-1]]; i1,t0=tangent(I,W[-1]) if 0 else (None,None); up=[]
    p0=np.array((I[0],I[1]+I[2])); k=np.array((S[0],S[1]+S[2])); sup=[p0]+[np.array(t) for t in tops[1:-1]]+[k]
    for a,b in zip(sup,sup[1:]):
        L=abs(b[0]-a[0]); h=sag*L*L; up+=[tuple(a+(b-a)*t-np.array((0,h*4*t*(1-t)))) for t in np.linspace(0,1,24)[:-1]]
    up.append(tuple(k)); P=arc(S,k,s0)+arc(W[0],w0,g[0])+[tuple(np.add(g[0],np.subtract(g[1],g[0])*t)) for t in np.linspace(0,1,40)[1:-1]]+arc(W[-1],g[1],w6)+arc(I,i0,p0)+up[1:]
    P=np.array(P); return P[np.r_[True,np.hypot(*np.diff(P,axis=0).T)>1e-5]]
def walk(pa,P,N,s0=0.):
    Z=np.r_[pa,pa[:1]]; d=np.hypot(*np.diff(Z,axis=0).T); L=np.r_[0,np.cumsum(d)]; T=L[-1]; at=lambda q:np.array((np.interp(q%T,L,Z[:,0]),np.interp(q%T,L,Z[:,1]))); q=s0; pins=[at(q)]
    for i in range(N):
        a,b=q+P*.98,q+P*1.12
        for _ in range(40):
            c=(a+b)/2
            if np.hypot(*(at(c)-pins[-1]))<P: a=c
            else: b=c
        q=a; pins.append(at(q))
    return np.array(pins),q-s0-T
def solve():
    """number of shoes and slack that close the chain"""
    best=None
    for n in range(74,86):
        lo,hi=0.,.12
        if walk(path(lo),PITCH,n)[1]<0: continue      # chain too short
        if walk(path(hi),PITCH,n)[1]>0: continue
        for _ in range(30): m=(lo+hi)/2; lo,hi=(m,hi) if walk(path(m),PITCH,n)[1]>0 else (lo,m)
        best=(n,m) if best is None else best
    return best
def make(tracks=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); root=bpy.data.objects.new(PFX+'Root',None); bpy.context.scene.collection.objects.link(root); O={}; T={}
    def put(p,o=(0,0,0),par=root): T[p.name]=p.tris(); O[p.name]=p.obj(o,par); return O[p.name]
    for f in(B.hull,B.front,B.casemate): p=f(); up(p); put(p)
    for s in(1,-1): p=B.door(s); up(p); put(p,(s*(B.BAY[1]+.012),0,ROOF+.019+UPZ))
    L=V((0,0,UPZ)); parts=[('Wheel',B.road_wheel,[(y,WZ) for y in WY]),('Idler',B.idler,[IDL]),('Sprocket',lambda:B.sprocket(PITCH),[SPR])]
    for nm,f,at in parts:
        for sd,s in(('L',1),('R',-1)):
            for i,(y,z) in enumerate(at):
                p=f(); p.name=PFX+nm+('_%s%d'%(sd,i+1) if nm=='Wheel' else '_'+sd); R=M.Diagonal((s,1,1,1))
                for v in p.bm.verts: v.co=(R@v.co)+V((s*TKX,y,z))+L
                if s<0: bmesh.ops.reverse_faces(p.bm,faces=p.bm.faces)
                put(p,V((s*TKX,y,z))+L)
    n,sag=solve(); pins,_=walk(path(sag),PITCH,n); lk=B.link(PITCH); print('shoes',n,'sag per m2 %.4f'%sag,'shoe tris',lk.tris())
    if tracks:
        for sd,s in(('L',1),('R',-1)):
            p=Part(PFX+'Track_'+sd)
            for a,b in zip(pins,pins[1:]):
                d=(b-a)/np.hypot(*(b-a)); T_m=M(((1,0,0,s*TKX),(0,d[0],-d[1],a[0]),(0,d[1],d[0],a[1]+UPZ),(0,0,0,1))); c=lk.bm.copy(); mp={}
                for v in c.verts: mp[v]=p.bm.verts.new(T_m@v.co)
                for f in c.faces: q=p.bm.faces.new([mp[v] for v in f.verts]); q.material_index=p.m(lk.mats[f.material_index]); q.smooth=True; q[p.L]=f[c.faces.layers.int['grp']]
                c.free()
            put(p,(s*TKX,0,0))
    # turret
    ax=ORG+V((0,.156,UPZ)); W0=M.Translation(ORG+L); D={}
    def tp(p,o,par):
        for v in p.bm.verts: v.co=W0@v.co
        return put(p,W0@V(o),par)
    tu=tp(U.turret(),(0,.156,0),root)
    for s,q in((1,'L'),(-1,'R')): tp(U.crank(s),(0,U.AX.y,U.AX.z),tu); a=tp(U.arm(s),PIVOT+V((s*.80,0,0)),tu); t=tp(U.tube(s),(s*1.021,-.029,.70),a); tp(U.cap(s),(s*1.021,U.TY0,.70),t); tp(U.cap(s,True),(s*1.021,U.TY0+U.TLEN,.70),t); m=tp(U.missile(s),(s*1.021,-.076,.70),t); tp(U.wings(s),(s*1.021,-.076,.70),m)
    tp(U.drum(),DRUM,tu); tp(U.search(),SAX,tu); return root,O,T,dict(n=n,sag=sag,pins=pins)
if __name__=='__main__':
    r,O,T,K=make(); print(T,'TOTAL',sum(T.values()),'max',max(T.values())); bpy.ops.wm.save_as_mainfile(filepath='/root/work/out/roland_raw.blend')
