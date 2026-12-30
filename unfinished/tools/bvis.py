"""bvis.py : share of the sky directions from which every face of the light Buk can be seen (travel and combat pose, the larger one) -> face attribute 'vis' in buk_geo.blend"""
from bscene import *; import time,numpy as np,multiprocessing as mp; from mathutils.bvhtree import BVHTree; t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); O=assemble(W+'buk_geo.blend',final=False)
with bpy.data.libraries.load(W+'buk_geo.blend') as(s_,d_): d_.meshes=[n for n in s_.meshes if n.startswith('P_')]
K=[k for k,o in O.items() if o.type=='MESH' and not k.startswith(('Wheel_L2','Wheel_L3','Wheel_L4','Wheel_L5','Wheel_L6','Wheel_R','Idler_R','Sprocket_R','Missile_2','Missile_3','Missile_4','Missile_5','Missile_6','Wheel_L7','Rod_1','Rod_2','Rod_3','Rod_4','Rod_5','Wire_1','Track'))]
DIR=np.array([(math.sqrt(1-z*z)*math.cos(a),math.sqrt(1-z*z)*math.sin(a),z) for z,a in((.05+.95*(i+.5)/44,i*2.399963) for i in range(44))])
def job(k):
    me=O[k].data; v=GV[k]; rng=np.random.default_rng(3); R=np.zeros(len(me.polygons),'f4')
    for p in me.polygons:
        q=v[list(p.vertices)]; tr=[(q[0],q[a],q[a+1]) for a in range(1,len(q)-1)]; c=[np.cross(b-a,e-a) for a,b,e in tr]; n=sum(c); w=np.array([np.linalg.norm(x) for x in c]); l=np.linalg.norm(n)
        if l<1e-9: continue
        n=n/l; dd=DIR[DIR@n>.05]
        if not len(dd): continue
        m=int(min(9,max(2,l/2/.05))); h=0
        for t in rng.choice(len(tr),m,p=w/w.sum()):
            u,z=rng.random(2); u=math.sqrt(u); a,b,e=tr[t]; x=a*(1-u)+b*(u*(1-z))+e*(u*z)+n*.002
            for d in dd: h+=BT.ray_cast(V(x),V(d),40)[0] is None
        R[p.index]=h/(m*max(len(dd),18))
    return k,R
vis={}
for ps in VISP:
    pose_l(O,*ps,final=False); vs=[];fs=[];GV={}
    for k,o in O.items():
        if o.type!='MESH': continue
        M=np.array(o.matrix_world); v=np.array([x.co[:] for x in o.data.vertices])@M[:3,:3].T+M[:3,3]; GV[k]=v; n=len(vs); vs+=[tuple(p) for p in v]; fs+=[tuple(i+n for i in p.vertices) for p in o.data.polygons]
    BT=BVHTree.FromPolygons(vs,fs)
    with mp.get_context('fork').Pool(4) as pl:
        for k,R in pl.imap_unordered(job,sorted(K,key=lambda k:-len(O[k].data.polygons)),chunksize=1): vis[k]=np.maximum(vis.get(k,0),R)
    print('pose',ps,round(time.time()-t0,1),flush=True)
D=bpy.data.meshes
for k,a in vis.items():
    n='L_'+dict(Wheel_L1='Wheel',Idler_L='Idler',Sprocket_L='Sprocket',Missile_1='Missile',**({} if KUP or TOR else dict(TravelPost='Post'))).get(k,k); me=D[n]; x=me.attributes.get('vis') or me.attributes.new('vis','FLOAT','FACE'); x.data.foreach_set('value',a.astype('f4')); ar=np.array([p.area for p in me.polygons]); print('%-12s area %5.1f | vis<.05 %5.1f  .05-.3 %5.1f  >.3 %5.1f m2'%(n,ar.sum(),ar[a<.05].sum(),ar[(a>=.05)&(a<.3)].sum(),ar[a>=.3].sum()))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for m in D: m.use_fake_user=True
bpy.data.libraries.write(W+'buk_vis.blend',set(m for m in D if m.name.startswith(('L_','P_'))),fake_user=True); print(round(time.time()-t0,1))
