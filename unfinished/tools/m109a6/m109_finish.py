"""m109_finish.py : joins the three texture sets of the M109A6, copies wheels, lays both tracks shoe by shoe, writes GLB, BLEND, USDZ, the 1K maps, one shoe as npz and anim/m109a6/vehicle.json"""
import sys; sys.path.insert(0,'/root/work/src'); import finish as F; from finish import *; import json,shutil; import m109_bake as BK, m109_make as K, m109_build as B
PRE='M109A6_'; NAME='M109A6_lite'; REPO='/home/user/patriot-launcher-3d-model'
def clean(me,mat):
    me.materials.clear(); me.materials.append(mat); me.polygons.foreach_set('material_index',np.zeros(len(me.polygons),np.int32))
    for a in('grp','sw'):
        if a in me.attributes: me.attributes.remove(me.attributes[a])
def assemble():
    K.make(tracks=False); O={o.name:o for o in bpy.data.objects}; mt={}
    for k in('M109A6_Run','M109A6_Hull','M109A6_Turret'): mt[k]=material(k)
    for k in('M109A6_Hull','M109A6_Turret','M109A6_Run'):
        n=[PRE+q for q in BK.SETS[k]]
        with bpy.data.libraries.load('/root/work/out/uv_%s.blend'%k) as (a,b): b.meshes=[m for m in a.meshes if m.split('.')[0] in n]
        for me in b.meshes:
            q=me.name.split('.')[0]
            if q==PRE+'Link': link=me
            else: O[q].data=me
    for q in BK.SETS['M109A6_Hull']: clean(O[PRE+q].data,mt['M109A6_Hull'])
    for q in BK.SETS['M109A6_Turret']: clean(O[PRE+q].data,mt['M109A6_Turret'])
    half=M.Rotation(pi,4,'Z')      # the other side is the same part turned round, so the maps are not mirrored
    for nm,src,L,R in(('Wheel','Wheel_L4',['Wheel_L%d'%i for i in range(1,8)],['Wheel_R%d'%i for i in range(1,8)]),('Idler','Idler_L',['Idler_L'],['Idler_R']),('Sprocket','Sprocket_L',['Sprocket_L'],['Sprocket_R'])):
        me=O[PRE+src].data; clean(me,mt['M109A6_Run'])
        if nm=='Sprocket':      # the hub edge lay in the very plane of the toothed ring and showed as a black band: sink it 6 mm. m109_hull.py has the new numbers, this line serves the maps baked before
            q=[v for v in me.vertices if abs(abs(v.co.x)-.162)<4e-4 and (abs(math.hypot(v.co.y,v.co.z)-.150)<4e-4 or abs(math.hypot(v.co.y,v.co.z)-.165)<4e-4)]; print('HUB EDGE',len(q))
            for v in q: v.co.x*=.156/.162
        mr=me.copy(); mr.transform(half)
        for q in L: O[PRE+q].data=me
        for q in R: O[PRE+q].data=mr
        me.name=PRE+nm+'_L'; mr.name=PRE+nm+'_R'
    for i,q in enumerate(['Wheel_%s%d'%(s,k) for s in'LR' for k in range(1,8)]+['Idler_R','Sprocket_R']): O[PRE+q].rotation_euler[0]=math.radians((i*137.5)%360) if 'Spr' not in q else 2*pi*4/B.NT      # every wheel stands at its own angle, so the dirt does not line up
    clean(link,mt['M109A6_Run']); link.transform(M.Translation(V((3.2,0,.5)))); n,sag=K.solve(); pa=K.path(sag); pins,_=K.walk(pa,K.PITCH,n); root=O[PRE+'Root']
    for sd,s in(('L',1),('R',-1)):
        bpy.ops.object.select_all(action='DESELECT'); L=[]
        for a,b in zip(pins,pins[1:]):
            d=(b-a)/np.hypot(*(b-a)); o=bpy.data.objects.new('lk',link.copy()); o.data.transform(M(((1,0,0,s*K.TKX),(0,d[0],-d[1],a[0]),(0,d[1],d[0],a[1]+B.UPZ),(0,0,0,1)))); bpy.context.scene.collection.objects.link(o); o.select_set(True); L.append(o)
        bpy.context.view_layer.objects.active=L[0]; bpy.ops.object.join(); o=L[0]; o.name=o.data.name=PRE+'Track_'+sd; o.parent=root; o.matrix_parent_inverse=M.Identity(4); o.location=(0,0,0); O[o.name]=o
    for o in list(bpy.data.objects):
        if not o.name.startswith(PRE): bpy.data.objects.remove(o)
        else:
            o.hide_render=False
            if o.type=='MESH' and '_Wheel_' not in o.name and '_Idler_' not in o.name and '_Sprocket_' not in o.name: o.data.name=o.name
    link.name='shoe'; link.use_fake_user=True; S=shoe(link); bpy.data.meshes.remove(link)
    for _ in range(3): bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
    bpy.context.view_layer.update(); return {o.name:o for o in bpy.data.objects},S,(n,sag)
def shoe(me):
    """one shoe with its final UV: triangles, welded corners"""
    me.calc_loop_triangles(); n=len(me.loop_triangles); li=np.empty(n*3,int); me.loop_triangles.foreach_get('loops',li); vi=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); nn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',nn); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv)
    p,nr,uv=co.reshape(-1,3)[vi[li]],nn.reshape(-1,3)[li],uv.reshape(-1,2)[li]; key=np.round(np.c_[p*1e5,nr*1e3,uv*1e5]).astype(np.int64); _,i,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); return dict(p=p[i],n=nr[i],uv=uv[i],f=inv.reshape(-1,3).astype(np.uint16))
def vehicle(n,sag,lamps):
    """pivots are in the GLB; here: track phases, rolling radii, channels"""
    pa=K.path(sag); PH=40; tab=[]; err=[]
    for k in range(PH+1): q,e=K.walk(pa,K.PITCH,n,-K.PITCH*k/PH); err.append(e); tab.append([[round(float(a),5),round(float(b)+B.UPZ,5)] for a,b in q[:-1]])
    print('closing error over the phases, mm: %.2f .. %.2f'%(min(err)*1e3,max(err)*1e3))
    W=dict(name='M109A6',glb='lite/%s.glb'%NAME,prefix=PRE,pitch=K.PITCH,links=n,teeth=B.NT,track_material='M109A6_Run',track={s:dict(x=x*K.TKX,pins=tab) for s,x in(('L',1),('R',-1))},gauge=2*K.TKX,roll=dict(Wheel=B.WR,Idler=round(B.RI+.024,4),Sprocket=round(B.NT*K.PITCH/2/pi,5)),turret=dict(part='Turret',travel=0.),
      plume=dict(gun=1,big=1.,wide=1.,glow=1.),
      channels=dict(gun=dict(rest=B.GR,name='ствол, подъём, °',what='0 горизонтально, вверх плюс. В файле модели ствол лежит в стопоре под 4,6°'),rec=dict(rest=0.,name='откат ствола, м',what='0 на месте, 0,7 откатился назад'),lock=dict(rest=0.,name='походный стопор, °',what='0 поднят и держит ствол, 78 откинут назад и лежит над носом корпуса')),
      spins=dict(Lock=dict(chan='lock',axis='X',sign=-1.)),lamps=lamps,title='M109A6 «Паладин»',title_shot='fire',view=dict(shadow=13,shadowR=17),orm_q=88,nrm_q=90,gun=dict(rest=B.GR,trun=[B.TRUN.x,B.TRUN.y,round(B.TRUN.z+B.UPZ,4)],muzzle=5.55,recoil=.7),
      rules=['башню крутить только после того, как ствол поднят выше 6°, а стопор откинут','ствол ходит от -3 до 75°, башня крутится без ограничений','стопор поднимать только при башне прямо (0) и стволе выше 6°, потом опустить ствол на 4,6°'])
    d=REPO+'/anim/m109a6'; os.makedirs(d,exist_ok=True); json.dump(W,open(d+'/vehicle.json','w'),ensure_ascii=False,separators=(',',':')); print('vehicle.json',os.path.getsize(d+'/vehicle.json')//1024,'KB')
if __name__=='__main__':
    O,S,(n,sag)=assemble(); f='%s/%s'%(DST,NAME); [os.makedirs(DST+q,exist_ok=True) for q in('/textures','/textures_1K')]
    T={k:sum(len(p.vertices)-2 for p in o.data.polygons) for k,o in O.items() if o.type=='MESH'}; print('TRIS',sum(T.values()),max(T.values()),T); np.savez('/root/work/out/shoe_m109a6.npz',**S)
    z=B.UPZ; vehicle(n,sag,dict(red=[[x,2.523,1.42+z] for x in(1.41,1.32,-1.32,-1.41)],red_r=.026,head=[[s*1.465,-3.215,1.125+z] for s in(1,-1)],head_r=.040))
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=f+'.glb',export_format='GLB',export_image_format='AUTO',export_yup=True,export_apply=False,export_animations=False,export_cameras=False,export_lights=False,export_extras=False,export_materials='EXPORT')
    [half(k) for k in BK.SETS]; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f+'.blend',compress=True); q=f+'_iPad.usdz'
    bpy.ops.wm.usd_export(filepath=q,export_animation=False,export_materials=True,generate_preview_surface=True,export_textures_mode='NEW',overwrite_textures=True,relative_paths=True,root_prim_path='/Root',convert_orientation=True,export_global_forward_selection='NEGATIVE_Z',export_global_up_selection='Y'); print({x:round(os.path.getsize(f+x)/1e6,2) for x in('.glb','.blend','_iPad.usdz')})
