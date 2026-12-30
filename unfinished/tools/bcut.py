"""bcut.py : joins the light pieces to the parts of the game model, drops what no camera above the ground sees in any pose, cleans doubled faces -> buk_geo.blend (meshes L_*, each in the axes of its own pivot)"""
from bparts import *; import time,numpy as np,bpy,bmesh; t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True)
from mathutils import Vector as V,Matrix; from mathutils.bvhtree import BVHTree; import nudge,ldup,glob
scene('l_'); pose(*POSES[0]); D=bpy.data.objects; obs=[o for o in D if o.type=='MESH']; T=lambda me:sum(len(p.vertices)-2 for p in me.polygons); see={}
NP_={o.name:len(o.data.polygons) for o in obs}      # answers for a piece that was changed since do not count
def add_(z):
    for n in z.files:
        if NP_.get(n)==len(z[n]): see[n]=see.get(n,np.zeros(len(z[n]),bool))|z[n]
for i in range(len(POSES)):
    add_(np.load(W+f'see_{i}.npz'))
    if (KUP or M3 or TOR) and os.path.exists(W+f'see_miss_{i}.npz'): add_(np.load(W+f'see_miss_{i}.npz'))      # faces the ray test (bmiss.py) still found missing
for n,k in NP_.items():
    if n not in see: see[n]=np.ones(k,bool); print('not tested, kept whole:',n)
# shared meshes: one answer for all copies
def shared(pre,ring):
    N=[n for n in see if n.startswith(pre)]; S=np.any([see[n] for n in N],0); me=D[N[0]].data
    if ring:      # turning parts: a face counts as seen when any face of the same ring is seen
        K=[(round(math.hypot(p.center.x,p.center.z),3),round(p.center.y,3)) for p in me.polygons]; ok={k for k,s in zip(K,S) if s}; S=np.array([k in ok for k in K])
    for n in N: see[n]=S
    print(pre,'faces kept',int(S.sum()),'of',len(S))
for p in('Buk_Wheel','Buk_Idler','Buk_Sprocket','Buk_Roller'): shared(p,True)
for s in 'LR':      # track: a shoe may slide by one pitch, so it keeps what its neighbours show
    N=sorted(n for n in see if n.startswith(f'Buk_Link_{s}_')); A=np.array([see[n] for n in N]); B=A|np.roll(A,1,0)|np.roll(A,-1,0)
    for n,b in zip(N,B): see[n]=b
def lift(me):
    t=nudge.nudge(me,eps=.003,amin=1e-4,rounds=4); R,_=nudge.find(me); a=sum(v[0] for v in R.values())*1e4; q=[ldup.clean(me) for _ in range(2)]; R=ldup.cover(me); print('   %-10s same plane %.0f -> %.1f cm2, doubled dropped %d lifted %d, left %.2f cm2'%(me.name,t[0],a,q[0][0]+q[1][0],q[0][1]+q[1][1],sum(R.values())/2*1e4))
tot=0; cnt=CNT; out=[]
for part in sum(SETS.values(),()):
    src=sorted((o for o in obs if group(o.name)==part),key=lambda o:o.name)
    if part in cnt: src=src[:1]
    pv=[o for o in D if o.name.split('.')[0]==PIV[part]][0].matrix_world if part in PIV else Matrix.Identity(4); P=pv.inverted(); bm=bmesh.new(); mats=[]; a=0; kp=bm.faces.layers.int.new('link'); bm.faces.layers.int.new('proto'); bm.loops.layers.uv.new('pid')
    for li,o in enumerate(src):
        me=o.data.copy()
        if not part.startswith('Track') and part!='Missile':
            pass
        m2=bmesh.new(); m2.from_mesh(me); m2.faces.ensure_lookup_table(); a+=T(me); pr=m2.faces.layers.int.new('proto'); pi=m2.loops.layers.uv.new('pid'); kd=1 if o.name.startswith('Buk_Link') else 2 if o.name.startswith('Buk_Roller') else 0
        for f in m2.faces:
            f[pr]=kd
            for c_,l_ in enumerate(f.loops): l_[pi].uv=(f.index,c_)
        if part!='Missile': S=see[o.name]; bmesh.ops.delete(m2,geom=[f for f in m2.faces if not S[f.index]],context='FACES')
        l=m2.faces.layers.int.new('link'); mp=[]
        for m in me.materials:
            if m.name not in mats: mats.append(m.name)
            mp.append(mats.index(m.name))
        for f in m2.faces: f.material_index=mp[f.material_index]; f[l]=li
        X=P@o.matrix_world; m2.transform(X)
        if X.determinant()<0: bmesh.ops.reverse_faces(m2,faces=m2.faces[:])
        t=bpy.data.meshes.new('t'); m2.to_mesh(t); m2.free(); bm.from_mesh(t); bpy.data.meshes.remove(t)
    me=bpy.data.meshes.new('L_'+part)
    if part=='Track_L':
        for k_,n_ in((1,'Buk_Link_L_'),(2,'Buk_Roller')): q_=[o for o in obs if o.name.startswith(n_)][0].data.copy(); q_.name='P_'+('Link' if k_==1 else 'Roller'); q_.use_fake_user=True
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(me); bm.free(); [me.materials.append(bpy.data.materials[m]) for m in mats]; me.use_fake_user=True
    if part in LIFT: lift(me)
    b=T(me); n=cnt.get(part,1); tot+=b*n; out.append((part,a,b,n)); print('%-10s %6d -> %6d tris x%d %s'%(part,a,b,n,mats),round(time.time()-t0,1),flush=True)
print('whole vehicle',tot,'triangles',round(time.time()-t0,1))
for o in list(D): D.remove(o)
bpy.ops.wm.save_as_mainfile(filepath=W+'buk_geo.blend')
