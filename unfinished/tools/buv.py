"""buv.py : triangulates the light Buk meshes, unwraps them and packs two texture sets (hull, turret) -> buk_uv.blend
track shoes and support rollers are unwrapped once and shared by all copies (layer 'pid' knows the face of the original); islands have their real size times a weight: what a camera from above hardly sees gets few texels"""
from bparts import *; import bpy,bmesh,time,numpy as np; from mathutils import Vector as V; t0=time.time(); bpy.ops.wm.open_mainfile(filepath=W+'buk_vis.blend'); D=bpy.data.objects
ME={m.name:m for m in bpy.data.meshes if m.name.startswith(('L_','P_'))}; [setattr(m,'use_fake_user',True) for m in ME.values()]
sc=bpy.data.scenes.new('uv'); bpy.context.window.scene=sc; RES=2048; vis=np.load(W+'vis.npz') if os.path.exists(W+'vis.npz') else {}
WT={'Missile':1.05,'Wheel':1.0,'Idler':.9,'Sprocket':.9,'P_Link':1.5,'P_Roller':.6,'Mast':.75,'Lift_0':.8,'Lift_1':.7,'Lift_2':.7,'Post':.8}
if KUP: WT={'Wheel':.95,'Idler':.9,'Sprocket':.9,'P_Link':1.5,'P_Roller':.6,'Mast_1':.6,'Mast_2':.6,'Mast_3':.6,'Array':1.,'Top':1.,'Post':1.}
if TOR: WT={'Wheel':.9,'Idler':.85,'Sprocket':.85,'P_Link':1.4,'P_Roller':.55,'Search':.58,'Column':.85,'Radar':1.0}
def tri(me):
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm,faces=bm.faces[:],quad_method='BEAUTY',ngon_method='BEAUTY'); bad=[f for f in bm.faces if f.calc_area()<1e-9]; bmesh.ops.delete(bm,geom=bad,context='FACES')
    for f in bm.faces: f.smooth=True
    for e in bm.edges: e.smooth=len(e.link_faces)==2 and e.calc_face_angle(3)<math.radians(42)
    bm.to_mesh(me); bm.free(); me.update()
def islands(bm,uv):
    par=list(range(len(bm.faces)))
    def find(a):
        while par[a]!=a: par[a]=par[par[a]]; a=par[a]
        return a
    for e in bm.edges:
        if len(e.link_loops)<2: continue
        L=[(l,l.link_loop_next) if l.vert==e.verts[0] else (l.link_loop_next,l) for l in e.link_loops]; a=L[0]
        for b in L[1:]:
            if (a[0][uv].uv-b[0][uv].uv).length<1e-6 and (a[1][uv].uv-b[1][uv].uv).length<1e-6: par[find(a[0].face.index)]=find(b[0].face.index)
    G={}
    for f in bm.faces: G.setdefault(find(f.index),[]).append(f)
    return list(G.values())
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
SP=[0]
def metres(me,k):
    am=next((i for i,m in enumerate(me.materials) if m.name.startswith('array')),-1); bm=bmesh.new(); bm.from_mesh(me); uv=bm.loops.layers.uv['UVMap']; vl=bm.faces.layers.float.get('vis'); bm.faces.ensure_lookup_table(); n=0
    for I in islands(bm,uv):
        a=sum(f.calc_area() for f in I); u=0
        for f in I: p=[l[uv].uv for l in f.loops]; u+=abs((p[1]-p[0]).cross(p[2]-p[0]))/2
        s=max((f[vl] if vl else .6) for f in I) if a<.02 else sum((f[vl] if vl else .6)*f.calc_area() for f in I)/max(a,1e-9); w=(.24+.76*ss(.02,.40,s))*k*(.74 if I[0].material_index==am else 1)*((1.55 if a>2.5 and me.name=='L_Array' else 1.15 if a>1 and me.name=='L_Top' else 1) if KUP else 1)
        q=math.sqrt(a/max(u,1e-12))*w; P=[l[uv].uv.copy() for f in I for l in f.loops]; c=V((min(p.x for p in P),min(p.y for p in P))); SP[0]+=1; o=V((SP[0]%40*14,SP[0]//40*14)); n+=1
        for f in I:
            for l in f.loops: l[uv].uv=(l[uv].uv-c)*q+o
    bm.to_mesh(me); bm.free(); return n
def split_proto(me):
    """faces that come from shared originals do not take part in the unwrapping"""
    a=me.attributes['proto']; v=np.zeros(len(me.polygons),'i4'); a.data.foreach_get('value',v); return v
for s,names in SETS.items():
    obs=[]; own=['L_'+n for n in names if not n.startswith('Track')]+(['P_Link','P_Roller'] if s=='hull' else [])
    for n in own:
        me=ME[n]
        if n=='L_Hull':      # rollers go out of the unwrapped mesh and come back afterwards
            pr=split_proto(me); r=me.copy(); r.name='R_Hull'; r.use_fake_user=True; ME['R_Hull']=r
            for m,keep in((me,pr==0),(r,pr==2)):
                bm=bmesh.new(); bm.from_mesh(m); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[f for f in bm.faces if not keep[f.index]],context='FACES'); bm.to_mesh(m); bm.free()
        if n.startswith('P_'): me['nf']=len(me.polygons); q=me.attributes.new('src','INT','FACE'); q.data.foreach_set('value',np.arange(len(me.polygons),dtype='i4')); c=me.uv_layers.new(name='cid'); [setattr(c.data[l],'uv',(p.index,i)) for p in me.polygons for i,l in enumerate(p.loop_indices)]
        tri(me); [me.uv_layers.remove(u) for u in list(me.uv_layers) if u.name not in('pid','cid')]; me.uv_layers.new(name='UVMap'); me.uv_layers.active=me.uv_layers['UVMap']; o=D.new('u_'+n,me); sc.collection.objects.link(o); obs.append(o)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active=obs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(float(os.environ.get('ANG','58'))),margin_method='SCALED',rotate_method='AXIS_ALIGNED',island_margin=0,area_weight=.6,correct_aspect=False,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    ni=sum(metres(o.data,WT.get(o.data.name.replace('L_',''),1)) for o in obs)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM',rotate=True,rotate_method='CARDINAL',scale=True,merge_overlap=False,margin_method='FRACTION',margin=1.7/RES,pin=False,shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    if s=='hull':      # hand the finished coordinates to the copies
        for n,k in(('Track_L','P_Link'),('Track_R','P_Link'),('R_Hull','P_Roller')):
            p=ME[k]; src=np.zeros(len(p.polygons),'i4'); cid=np.zeros(len(p.loops)*2,'f4'); p.uv_layers['cid'].data.foreach_get('uv',cid); u=np.zeros(len(p.loops)*2,'f4'); p.uv_layers['UVMap'].data.foreach_get('uv',u); T={(int(a),int(b)):tuple(c) for (a,b),c in zip(cid.reshape(-1,2),u.reshape(-1,2))}
            me=ME.get('L_'+n) or ME[n]; tri(me); q=np.zeros(len(me.loops)*2,'f4'); me.uv_layers['pid'].data.foreach_get('uv',q); w=me.uv_layers.new(name='UVMap'); w.data.foreach_set('uv',np.array([T[(int(a),int(b))] for a,b in q.reshape(-1,2)],'f4').ravel()); me.update()
        bm=bmesh.new(); bm.from_mesh(ME['L_Hull']); mats=[m.name for m in ME['L_Hull'].materials]; r=ME['R_Hull']; t=r.copy(); bm.from_mesh(t); bm.to_mesh(ME['L_Hull']); bm.free()
    best=0; used=0; lo=9; hi=-9; tr=0
    for o in obs:
        me=o.data; u=np.zeros(len(me.loops)*2,'f4'); me.uv_layers['UVMap'].data.foreach_get('uv',u); u=u.reshape(-1,3,2); a=u[:,1]-u[:,0]; b=u[:,2]-u[:,0]; q=np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])/2; ar=np.array([p.area for p in me.polygons]); lo=min(lo,u.min()); hi=max(hi,u.max()); used+=q.sum(); k=ar>.02; tr+=len(me.polygons)
        if k.any(): best=max(best,np.median(np.sqrt(q/ar)[k]))
    print('%-6s %2d meshes %4d islands used %.0f %%  visible surfaces %.0f px/m at %d  uv %.4f..%.4f tris %d  %.1fs'%(s,len(obs),ni,used*100,best*RES,RES,lo,hi,tr,time.time()-t0),flush=True)
for n in list(ME):
    if n.startswith('L_'):
        me=ME[n]; [me.uv_layers.remove(u) for u in list(me.uv_layers) if u.name!='UVMap']; print(n,len(me.polygons),end='; ')
print(); bpy.ops.wm.save_as_mainfile(filepath=W+os.environ.get('UVF','buk_uv.blend'))
