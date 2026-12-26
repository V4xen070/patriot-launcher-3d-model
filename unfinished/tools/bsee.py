"""bsee.py POSE... : which faces of the light Buk a camera above the ground can see in a pose -> see_POSE.npz (one array per object)"""
from bparts import *; import time,numpy as np,bpy,multiprocessing as mp; t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
from mathutils import Vector as V; from mathutils.bvhtree import BVHTree
scene('l_'); D=bpy.data.objects; obs=[o for o in D if o.type=='MESH']; DIR=[]
for i in range(400):
    z=1-2*(i+.5)/400; q=math.sqrt(1-z*z); a=i*2.399963
    if z>-.14: DIR.append((q*math.cos(a),q*math.sin(a),z))
DIR=np.array(DIR)
def rim(q):
    c=sum(q[1:],q[0].copy())/len(q); P=list(q)+[(a+b)/2 for a,b in zip(q,q[1:]+q[:1])]; o=[]
    for p in P: d=c-p; l=np.linalg.norm(d); o.append(p+d*min(.5,max(.03,.004/max(l,1e-6))))
    return o
def free(o,d):
    """the way to the camera is free: sheets that show the camera their back do not count, the engine does not draw them"""
    for _ in range(14):
        l,m,k,s=BT.ray_cast(o,d,40)
        if l is None: return True
        if m.dot(d)>0 or any(q[1].dot(d)>.02 for q in BT.find_nearest_range(l,5e-5)): return False      # a sheet with two sides blocks the way
        o=l+d*2e-5
    return False
def job(name):
    o=D[name]; rng=np.random.default_rng(len(name)*7); S=np.zeros(len(o.data.polygons),bool); v=GV[name]
    for p in o.data.polygons:
        q=v[list(p.vertices)]; n=np.zeros(3)
        for a in range(1,len(q)-1): n+=np.cross(q[a]-q[0],q[a+1]-q[0])
        ar=np.linalg.norm(n)/2
        if ar<1e-9: continue
        n/=2*ar; k=int(min(24,max(3,ar/.008))); tr=[(q[0],q[a],q[a+1]) for a in range(1,len(q)-1)]; w=np.array([np.linalg.norm(np.cross(b-a,c-a)) for a,b,c in tr]); w/=w.sum(); dd=DIR[DIR@n>.03]; PT=[]
        for t in rng.choice(len(tr),k,p=w): u,z=rng.random(2); u=math.sqrt(u); a,b,c=tr[t]; PT.append(a*(1-u)+b*(u*(1-z))+c*(u*z))
        for x in PT+rim(list(q)):
            x=x+n*.0015; h=0
            for d in dd[rng.permutation(len(dd))]:
                if free(V(x),V(d)): h=1; break
            if h: S[p.index]=True; break
    return name,S
for ip in map(int,sys.argv[1:]):
    pose(*POSES[ip]); act=[o for o in obs if not o.hide_render]; vs=[];fs=[]; GV={}
    for o in act: M=np.array(o.matrix_world); v=np.array([x.co[:] for x in o.data.vertices])@M[:3,:3].T+M[:3,3]; GV[o.name]=v; n=len(vs); vs+=[tuple(p) for p in v]; fs+=[tuple(i+n for i in p.vertices) for p in o.data.polygons]
    BT=BVHTree.FromPolygons(vs,fs); N=[o.name for o in act if group(o.name)!='Missile' and (ip==0 or group(o.name) in MOV)]; N.sort(key=lambda n:-len(D[n].data.polygons)); R={}
    # big meshes in slices would be nicer; the pool takes the largest first
    with mp.get_context('fork').Pool(4) as pl:
        for n,S in pl.imap_unordered(job,N,chunksize=1 if len(N)<60 else 4): R[n]=S
    np.savez(W+f'see_{ip}.npz',**R); print('pose',ip,'objects',len(R),'faces seen',sum(int(s.sum()) for s in R.values()),'of',sum(len(s) for s in R.values()),round(time.time()-t0,1),flush=True)
