"""texkit.py : UV layout, baking of helper maps (position, normal, shade, edges, material number) and painting in numpy. Small fittings take their colour from shared swatches."""
import sys,os,time; sys.path.insert(0,'/root/work/src'); import numpy as np; from kit import *; from PIL import Image,ImageDraw,ImageFont; from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt
SW=.034      # strip at the bottom of the sheet with the swatches
def small_faces(o,lim=.055):
    """faces of small fittings (bolts, screws, thin rods): bounding box of the solid is small"""
    me=o.data; n=len(me.polygons); g=np.zeros(n,int); me.attributes['grp'].data.foreach_get('value',g); co=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); ls=np.zeros(n,int); lt=np.zeros(n,int); me.polygons.foreach_get('loop_start',ls); me.polygons.foreach_get('loop_total',lt); lv=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',lv)
    fl=np.repeat(g,lt); u,inv=np.unique(fl,return_inverse=True); lo=np.full((len(u),3),1e9); hi=-lo; np.minimum.at(lo,inv,co[lv]); np.maximum.at(hi,inv,co[lv]); d=np.sort(hi-lo,1); sm=(d[:,2]<lim)|((d[:,1]<.030)&(d[:,2]<.40)); q=np.zeros(n,int); me.attributes['sw'].data.foreach_get('value',q); return sm[np.searchsorted(u,g)]|(q>0)
def layout(objs,margin=.0014,angle=66):
    """one sheet for several objects"""
    t=time.time(); vl=bpy.context.view_layer; bpy.ops.object.select_all(action='DESELECT'); S={}
    for o in objs:
        me=o.data
        while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
        me.uv_layers.new(name='UVMap'); s=small_faces(o); S[o.name]=s; me.polygons.foreach_set('select',~s); me.edges.foreach_set('select',np.zeros(len(me.edges),bool)); me.vertices.foreach_set('select',np.zeros(len(me.vertices),bool)); me.update(); o.select_set(True)
    vl.objects.active=objs[0]; bpy.context.scene.tool_settings.mesh_select_mode=(False,False,True); bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle),island_margin=margin,area_weight=0,correct_aspect=True,scale_to_bounds=False); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=margin,shape_method='CONVEX')
    for _ in range(2): bpy.ops.uv.pack_islands(rotate=True,rotate_method='CARDINAL',scale=True,margin_method='FRACTION',margin=margin,shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT'); A=U=0
    for o in objs:
        me=o.data; uv=np.zeros(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); uv[:,1]=SW+uv[:,1]*(1-SW); lt=np.zeros(len(me.polygons),int); me.polygons.foreach_get('loop_total',lt); sm=np.repeat(S[o.name],lt); uv[sm]=(-2,-2); me.uv_layers[0].data.foreach_set('uv',uv.ravel())
    print('uv %.0f s, small faces %d of %d'%(time.time()-t,sum(s.sum() for s in S.values()),sum(len(s) for s in S.values()))); return S
def swatches(objs,S,mats):
    """small fittings point at a flat colour cell of their material"""
    for o in objs:
        me=o.data; s=S[o.name]; uv=np.zeros(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); ls=np.zeros(len(me.polygons),int); me.polygons.foreach_get('loop_start',ls); lt=np.zeros(len(me.polygons),int); me.polygons.foreach_get('loop_total',lt); mi=np.zeros(len(me.polygons),int); me.polygons.foreach_get('material_index',mi); names=[m.name for m in me.materials]
        for f in np.nonzero(s)[0]:
            c=mats.index(names[mi[f]]); n=lt[f]; x=(c+.5)*SW; a=np.arange(n)*2*np.pi/n; uv[ls[f]:ls[f]+n]=np.stack([x+.28*SW*np.cos(a),SW*.5+.28*SW*np.sin(a)],1)
        me.uv_layers[0].data.foreach_set('uv',uv.ravel())
def bake(objs,mats,res=2048,ao=48,dist=.6,bev=.006,others=()):
    """returns dict of maps res x res (rows from the bottom)"""
    S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.device='CPU'; S.render.threads_mode='FIXED'; S.render.threads=2; S.cycles.use_denoising=False; S.render.bake.margin=0; S.render.bake.use_clear=True; S.render.bake.use_selected_to_active=False; M_={}
    W=S.world or bpy.data.worlds.new('w'); S.world=W; W.light_settings.distance=dist
    for i,n in enumerate(mats):
        m=bpy.data.materials.get(n) 
        if not m: continue
        m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); out=nt.nodes.new('ShaderNodeOutputMaterial'); em=nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0],out.inputs[0]); geo=nt.nodes.new('ShaderNodeNewGeometry'); bv=nt.nodes.new('ShaderNodeBevel'); bv.samples=6; bv.inputs['Radius'].default_value=bev; dt=nt.nodes.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; nt.links.new(geo.outputs['Normal'],dt.inputs[0]); nt.links.new(bv.outputs[0],dt.inputs[1])
        cid=nt.nodes.new('ShaderNodeCombineXYZ'); cid.inputs[0].default_value=(i+1)/64; nt.links.new(dt.outputs['Value'],cid.inputs[1]); cid.inputs[2].default_value=1; ti=nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active=ti; M_[n]=(nt,em,geo,cid,ti)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]; R={}
    for k,typ,smp in(('pos','EMIT',1),('nor','EMIT',1),('id','EMIT',8),('ao','AO',ao)):
        t=time.time(); im=bpy.data.images.new('bk_'+k,res,res,alpha=True,float_buffer=True,is_data=True); S.cycles.samples=smp
        for nt,em,geo,cid,ti in M_.values():
            ti.image=im; src={'pos':geo.outputs['Position'],'nor':geo.outputs['Normal'],'id':cid.outputs[0]}.get(k)
            if src: nt.links.new(src,em.inputs[0])
        bpy.ops.object.bake(type=typ); a=np.empty(res*res*4,np.float32); im.pixels.foreach_get(a); R[k]=a.reshape(res,res,4)[...,:3].copy(); bpy.data.images.remove(im); print('bake',k,'%.0f s'%(time.time()-t),flush=True)
    idm=np.rint(R['id'][...,0]*64).astype(int); cov=R['id'][...,2]>.5
    return dict(pos=R['pos'],nor=R['nor'],id=np.where(cov,idm-1,-1),edge=np.clip(1-R['id'][...,1],0,1),ao=R['ao'][...,0],cov=cov)
# ---- painting helpers
_L={}
def noise(P,f,seed=0,oct=3,st=(1,1,1),gain=.5):
    """smooth noise 0..1 at 3D points, f = cells per metre"""
    N=48; out=0; am=1; s=0
    for o in range(oct):
        k=(seed,o)
        if k not in _L: _L[k]=np.random.default_rng(seed*97+o).random((N,N,N)).astype(np.float32)
        c=[(P[...,i]*f*st[i]*2**o+13.7*o+100).ravel() for i in range(3)]; c=[q%N for q in c]; out=out+am*map_coordinates(_L[k],c,order=1,mode='grid-wrap').reshape(P.shape[:-1]); s+=am; am*=gain
    return out/s
def step(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def mix(a,b,t): t=np.asarray(t)[...,None]; return a*(1-t)+np.asarray(b,np.float32)*t
def grow(a,cov,px=6):
    """extends the islands outwards so that small mip levels stay clean"""
    d,(i,j)=distance_transform_edt(~cov,return_indices=True); return a[i,j]
def normal_from(h,cov,strength):
    """tangent space normal (green up) from a height map in metres, strength = pixels per metre"""
    gy,gx=np.gradient(h); n=np.stack([-gx*strength,-gy*strength,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); n[~cov]=(0,0,1); return n
def density(objs,res):
    a=u=0
    for o in objs:
        me=o.data; me.calc_loop_triangles(); uv=np.zeros(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); tl=np.zeros(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('loops',tl); ar=np.zeros(len(me.loop_triangles)); me.loop_triangles.foreach_get('area',ar); q=uv[tl.reshape(-1,3)]; ok=q[:,0,0]>-1; e=q[:,1]-q[:,0]; f=q[:,2]-q[:,0]; a+=ar[ok].sum(); u+=np.abs(e[:,0]*f[:,1]-e[:,1]*f[:,0])[ok].sum()/2
    return math.sqrt(u*res*res/a),u
def lin(c): c=np.asarray(c,np.float32)/255; return c      # colours are painted directly in sRGB values
def save(dst,name,C,Rg,Mt,N,q=93):
    os.makedirs(dst,exist_ok=True); f=lambda a:Image.fromarray(np.clip(a*255+.5,0,255).astype('uint8')[::-1])
    f(C).save('%s/%s_Color.jpg'%(dst,name),quality=q,subsampling=0); f(N*.5+.5).save('%s/%s_Normal.jpg'%(dst,name),quality=95,subsampling=0); f(Rg).save('%s/%s_Roughness.jpg'%(dst,name),quality=q); f(Mt).save('%s/%s_Metalness.jpg'%(dst,name),quality=q)
def half(src,dst):
    os.makedirs(dst,exist_ok=True)
    for f in os.listdir(src):
        im=Image.open(src+'/'+f); im.resize((im.width//2,im.height//2),Image.LANCZOS).save(dst+'/'+f,quality=94,subsampling=0)
def weather(npz,mats,BASE,ROU,MET,name,out,light=('white',),painted=('white','gray','bgray'),rust=1.0,seed=0,extra=None,dust=(158,152,136),dustk=.22,dirtk=.42,chip=(148,146,140)):
    """paints one texture set from the helper maps: tone, dirt in corners, dust, run marks, worn edges, rust. light = paints that stay cleaner"""
    t=time.time(); D=np.load(npz); P,Nn,ID,ao,ed,cov=[D[q] for q in('pos','nor','id','ao','edge','cov')]; dens=float(D['dens']); res=ID.shape[0]
    C=np.zeros((res,res,3),np.float32); Rg=np.full((res,res),.6,np.float32); Mt=np.zeros((res,res),np.float32); ids={n:ID==i for i,n in enumerate(mats)}
    for n,m in ids.items(): C[m]=lin(BASE[n]); Rg[m]=ROU[n]; Mt[m]=MET.get(n,0)
    z=np.zeros((res,res),bool); paintd=z.copy(); w=z.copy()
    for n in painted: paintd|=ids.get(n,z)
    for n in light: w|=ids.get(n,z)
    s=seed*50; n1=noise(P,1.3,1+s,4); n2=noise(P,9,2+s,4); n3=noise(P,60,3+s,2); st=noise(P,14,4+s,3,st=(1,1,.10)); st2=noise(P,30,5+s,2,st=(1,1,.07)); dn=np.clip(Nn[...,2],-1,1); ao2=np.clip(ao,0,1); conc=step(1-ao2,.35,.95)
    C*=(1+(n1-.5)*np.where(w,.05,.13)+(n2-.5)*np.where(w,.05,.11)+(n3-.5)*np.where(w,.02,.05))[...,None]
    C=np.where(paintd[...,None],mix(C,lin((104,98,86)),conc*np.where(w,dirtk*.66,dirtk)*step(n2,.25,.75)),C); C*=(1-.20*conc)[...,None]
    up=step(dn,.35,.95); C=np.where((paintd)[...,None],mix(C,lin(dust),up*np.where(w,dustk*.45,dustk)*step(n1+.3*(n2-.5),.40,.75)),C)
    side=step(1-np.abs(dn),.35,.9); run=step(st,.60,.80)*side; C=np.where(paintd[...,None],mix(C,lin((92,86,76)),run*np.where(w,.16,.20)),C)
    e=step(ed*(.35+1.3*n2),.10,.30)*step(ao2,.08,.35)*paintd; k=.45+.55*min(1,rust)
    ch=e*step(n2,.46,.68)*.85*k; C=mix(C,lin(chip),ch*.75); rs=np.clip(e*step(noise(P,16,8+s,3),.52,.68)*.9*rust,0,1); Mt=np.maximum(Mt,ch*.35*(1-rs)); Rg=Rg*(1-ch*.3)
    C=mix(C,lin((112,68,42)),rs*.85); Rg=np.where(rs>.2,np.maximum(Rg,.82),Rg)
    rr=step(st2,.70,.86)*side*step(noise(P,2.6,9+s,2),.60,.78)*.55*rust*paintd; C=mix(C,lin((118,76,50)),np.clip(rr,0,1)); rp=step(noise(P,34,10+s,3),.76,.84)*step(noise(P,3,11+s,2),.58,.72)*paintd*.8*rust; C=mix(C,lin((98,58,38)),np.clip(rp,0,1)); Rg=np.maximum(Rg,rp*.85)
    h=(n3-.5)*.00012+(n2-.5)*.0002-ch*.00022+rp*.0002; X=dict(P=P,N=Nn,ids=ids,C=C,R=Rg,M=Mt,h=h,n1=n1,n2=n2,n3=n3,cov=cov,ao=ao2,conc=conc,ed=ed,seed=s,w=w,paintd=paintd)
    if extra: extra(X); C,Rg,Mt,h=X['C'],X['R'],X['M'],X['h']
    C=np.clip(C,0,1); Rg=np.clip(Rg+(n2-.5)*.16+conc*.10+up*.06*paintd,.12,1); n=int(round(SW*res)); rng=np.random.default_rng(3)
    for i,q in enumerate(mats):      # swatches for the small fittings
        s_=(slice(0,n),slice(i*n,(i+1)*n)); g=gaussian_filter(rng.random((n,n)),3); g=(g-g.min())/(np.ptp(g)+1e-6); C[s_]=lin(BASE[q])*(.90+.12*g[...,None]); Rg[s_]=ROU[q]+.06*(g-.5); Mt[s_]=MET.get(q,0); cov[s_]=True; h[s_]=0
    N=normal_from(np.where(cov,h,0),cov,dens); er=distance_transform_edt(cov)<1.5; N[er]=(0,0,1)      # no slope across island borders
    d,(i,j)=distance_transform_edt(~cov,return_indices=True); C,Rg,Mt,N=[q[i,j] for q in(C,Rg,Mt,N)]; save(out,name,C,Rg,Mt,N); print(name,'painted %.0f s'%(time.time()-t),flush=True)
def assign(objs,name,tex):
    """final material: one per texture set"""
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.6
    def T(k,sock,data):
        i=nt.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load('%s/%s_%s.jpg'%(tex,name,k)); i.image.colorspace_settings.name='Non-Color' if data else 'sRGB'; i.label=k; return i
    nt.links.new(T('Color',0,False).outputs[0],b.inputs['Base Color']); nt.links.new(T('Roughness',0,True).outputs[0],b.inputs['Roughness']); nt.links.new(T('Metalness',0,True).outputs[0],b.inputs['Metallic']); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map='UVMap'; nt.links.new(T('Normal',0,True).outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal'])
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index',np.zeros(len(o.data.polygons),int))
        
        for q in('grp','sw'):
            if q in o.data.attributes: o.data.attributes.remove(o.data.attributes[q])
    return m
