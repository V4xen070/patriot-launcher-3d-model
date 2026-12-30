"""bfin.py MODE [camo] : deliverable files of the light Buk-M1 from buk_uv.blend + tex/. MODE: travel | combat (GLB, parts with their own pivots), usdz | usdzc (iPad preview, travel / combat), save (blend with both poses and both paints). Env OUTDIR"""
from bscene import *; import time,numpy as np; from PIL import Image; t0=time.time(); mode=sys.argv[1]; camo=len(sys.argv)>2; OUT=os.environ.get('OUTDIR') or OUTD; TX=OUT+'textures/'; T2=W+'glb_tex/'; os.makedirs(TX,exist_ok=True); os.makedirs(T2,exist_ok=True)
POSE=dict(travel=POSES[0],combat=(28,0,35,0,0)) if TOR else dict(travel=(180,0,0,0),combat=(28,45,90,82)) if not KUP else dict(travel=POSES[0],combat=(28,kpose.OPEN,0,0,0,1) if not KUP3 else (28,kpose.OPEN,0,1,.65,1)); bpy.ops.wm.read_factory_settings(use_empty=True)
def maps():
    for s in SETS:
        for q in('Color','Normal','Roughness','Metalness'):
            a,b=W+f'tex/Buk_{s}_{q}.jpg',TX+f'{PFX}_{s}_{q}.jpg'
            if not os.path.exists(b) or os.path.getmtime(b)<os.path.getmtime(a): open(b,'wb').write(open(a,'rb').read())
        o=T2+f'{PFX}_{s}_ORM.jpg'; r=TX+f'{PFX}_{s}_Roughness.jpg'
        if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(r): r,m=Image.open(r).convert('L'),Image.open(TX+f'{PFX}_{s}_Metalness.jpg').convert('L'); Image.merge('RGB',(Image.new('L',r.size,255),r,m)).save(o,quality=93,subsampling=0)
def mat(s,camo):
    n=f'{PFX}_{s}'+('_camo' if camo else ''); m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n); m.use_nodes=True; m.use_backface_culling=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; A=nt.nodes.new; L=nt.links.new
    def im(f,nc,y): x=A('ShaderNodeTexImage'); x.image=bpy.data.images.load(f,check_existing=True); x.image.colorspace_settings.name='Non-Color' if nc else 'sRGB'; x.location=(-700,y); return x
    L(im(TX+f'{PFX}_{s}_'+('camo_' if camo else '')+'Color.jpg',0,300).outputs[0],b.inputs['Base Color'])
    if mode.startswith('usdz'): L(im(TX+f'{PFX}_{s}_Roughness.jpg',1,0).outputs[0],b.inputs['Roughness']); L(im(TX+f'{PFX}_{s}_Metalness.jpg',1,-150).outputs[0],b.inputs['Metallic'])
    else: q=A('ShaderNodeSeparateColor'); q.location=(-400,0); L(im(T2+f'{PFX}_{s}_ORM.jpg',1,0).outputs[0],q.inputs[0]); L(q.outputs[1],b.inputs['Roughness']); L(q.outputs[2],b.inputs['Metallic'])
    k=A('ShaderNodeNormalMap'); k.location=(-400,-350); L(im(TX+f'{PFX}_{s}_Normal.jpg',1,-350).outputs[0],k.inputs['Color']); L(k.outputs[0],b.inputs['Normal']); return m
def build(pose,camo):
    O=assemble(W+'buk_uv.blend'); seen=set()
    for n,o in O.items():
        if o.type!='MESH' or o.data in seen: continue
        me=o.data; seen.add(me); part=me.name.split('.')[0][2:]; s=next(k for k,v in SETS.items() if part in v); me.materials.clear(); me.materials.append(mat(s,camo)); me.polygons.foreach_set('material_index',[0]*len(me.polygons)); [me.attributes.remove(me.attributes[a]) for a in('vis','link','proto','src') if a in me.attributes]; me.name=PFX+'_'+part; me.update()
    pose_l(O,*POSE[pose]); O['Root'].empty_display_size=1.5; return O
def report(O,name):
    T=lambda me:sum(len(p.vertices)-2 for p in me.polygons); v=[o for o in O.values() if o.type=='MESH']; um={o.data for o in v}; bb=np.array([(o.matrix_world@q.co)[:] for o in v if True for q in o.data.vertices]); print(name,'| parts',len(v),'unique',len(um),'tris',sum(T(o.data) for o in v),'unique tris',sum(T(m) for m in um),'biggest',sorted(((T(m),m.name) for m in um),reverse=True)[:3],'| box',bb.min(0).round(3),bb.max(0).round(3),'size',np.ptp(bb,0).round(3),flush=True); assert max(T(m) for m in um)<=20000
if __name__=='__main__':
    maps()
    if mode=='save':
        S={}
        for nm,pose,c in(('Travel','travel',0),)+((('Work','combat',0),) if KUP or TOR else ()):
            sc=bpy.data.scenes.new(nm); bpy.context.window.scene=sc; O=build(pose,c); report(O,nm)
            if S:      # the meshes exist once per paint
                for n,o in O.items():
                    if o.type!='MESH': continue
                    q=S.get((o.data.name.split('.')[0],c))
                    if q and q is not o.data: d=o.data; o.data=q
            for o in O.values():
                if o.type=='MESH': S.setdefault((o.data.name.split('.')[0],c),o.data)
                o.name=o.name.split('.')[0]+{'Travel':'','Work':'_W','Combat':'_C','Travel_camo':'_K','Combat_camo':'_CK'}[nm]
            w=bpy.data.worlds.get('Sky') or bpy.data.worlds.new('Sky'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.60,.73,.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=.85; sc.world=w; su=bpy.data.objects.new('Sun_'+nm,bpy.data.lights.get('Sun') or bpy.data.lights.new('Sun','SUN')); su.data.energy=3.8; su.rotation_euler=(.75,.25,.6); su.location=(0,0,12); sc.collection.objects.link(su)
        for s in list(bpy.data.scenes):
            if s.name not in('Travel','Work'): bpy.data.scenes.remove(s)
        for (n,c),me in S.items(): me.name=n+('_camo' if c else '')
        for _ in range(4): bpy.ops.outliner.orphans_purge(do_recursive=True)
        for i in bpy.data.images: i.pack() if not i.packed_file and i.source=='FILE' else None
        bpy.context.window.scene=bpy.data.scenes['Travel']; f=OUT+NAME+'_lite.blend'; bpy.ops.wm.save_as_mainfile(filepath=f,compress=True); print('blend',round(os.path.getsize(f)/1e6,1),'MB',[(m.name,m.users) for m in bpy.data.materials],round(time.time()-t0,1)); sys.exit()
    ps='combat' if mode in('combat','usdzc') else 'travel'; O=build(ps,camo); NM=NAME+'_lite'+(('_work' if KUP or TOR else '_combat') if ps=='combat' else '')+('_camo' if camo else ''); report(O,NM)
    for c in(bpy.data.meshes,bpy.data.materials):
        for m in list(c):
            if c is bpy.data.meshes: m.use_fake_user=False
            if m.users==0: c.remove(m)
    if mode.startswith('usdz'):
        for o in list(O.values()):      # turns are written into the meshes: the viewer measures the box without them
            if o.type!='MESH': continue
            M=o.matrix_world.copy(); o.data=o.data.copy(); o.data.transform(M); o.data.flip_normals() if M.determinant()<0 else None
        for o in O.values():
            if o.type=='MESH': o.parent=None; o.matrix_world=Matrix()
        for n in('Root',): bpy.data.objects.remove(O[n])
        f=NM+'_iPad.usdz'; bpy.ops.wm.usd_export(filepath=OUT+f,selected_objects_only=False,export_animation=False,export_hair=False,export_uvmaps=True,rename_uvmaps=True,export_normals=True,export_materials=True,generate_preview_surface=True,export_textures_mode='NEW',overwrite_textures=True,relative_paths=True,convert_orientation=True,export_global_forward_selection='NEGATIVE_Z',export_global_up_selection='Y',root_prim_path='/'+PFX,export_lights=False,export_cameras=False,convert_world_material=False,triangulate_meshes=True)
    else:
        f=NM+'.glb'; bpy.ops.export_scene.gltf(filepath=OUT+f,export_format='GLB',use_selection=False,export_apply=False,export_tangents=False,export_normals=True,export_texcoords=True,export_image_format='AUTO',export_yup=True,export_animations=False,export_cameras=False,export_lights=False)
    print(f,round(os.path.getsize(OUT+f)/1e6,2),'MB',round(time.time()-t0,1),'s')
