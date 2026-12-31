"""finish.py ajax|radar [blend|glb|usdz|maps] : final files. Joins the texture sets, adds ORM maps, writes BLEND, GLB, USDZ and the 1K maps"""
import sys,os; sys.path.insert(0,'/root/work/src'); from texkit import *; import zipfile
WHAT=dict(ajax=dict(mod='ajax_bake',pre='NikeAjax_',name='Nike_Ajax_lite'),radar=dict(mod='radar_bake',pre='NikeAjaxRadar_',name='Nike_Ajax_Radar_lite'))
TEX='/root/work/out/tex2k'; ORM='/root/work/out/orm'; DST='/root/work/dist/lite'
def orm(k,q=92):
    """occlusion R (white), roughness G, metalness B in one picture for GLB"""
    os.makedirs(ORM,exist_ok=True); r=np.asarray(Image.open('%s/%s_Roughness.jpg'%(TEX,k)).convert('L')); m=np.asarray(Image.open('%s/%s_Metalness.jpg'%(TEX,k)).convert('L')); f='%s/%s_ORM.jpg'%(ORM,k); Image.fromarray(np.dstack([np.full_like(r,255),r,m])).save(f,quality=q,subsampling=0); return f
def material(k):
    m=bpy.data.materials.new(k); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; m.use_backface_culling=True
    def im(f,data,y): t=nt.nodes.new('ShaderNodeTexImage'); t.location=(-700,y); t.image=bpy.data.images.load(f); t.image.name=os.path.basename(f)[:-4]; t.image.colorspace_settings.name='Non-Color' if data else 'sRGB'; return t
    c=im('%s/%s_Color.jpg'%(TEX,k),0,300); nt.links.new(c.outputs[0],b.inputs['Base Color']); o=im(orm(k),1,0); s=nt.nodes.new('ShaderNodeSeparateColor'); s.location=(-380,0); nt.links.new(o.outputs[0],s.inputs[0]); nt.links.new(s.outputs[1],b.inputs['Roughness']); nt.links.new(s.outputs[2],b.inputs['Metallic'])
    n=im('%s/%s_Normal.jpg'%(TEX,k),1,-320); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.location=(-380,-320); nt.links.new(n.outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],b.inputs['Normal']); return m
def assemble(w):
    """every set is unwrapped in its own copy of the scene: the skeleton of the first one is kept, the meshes of the others replace theirs"""
    W=WHAT[w]; SETS=__import__(W['mod']).SETS; ks=list(SETS); bpy.ops.wm.open_mainfile(filepath='/root/work/out/uv_%s.blend'%ks[0]); O={o.name:o for o in bpy.data.objects}
    for k in ks[1:]:
        n=[W['pre']+q for q in SETS[k]]
        with bpy.data.libraries.load('/root/work/out/uv_%s.blend'%k) as (a,b): b.objects=list(n)
        for o in b.objects: q=O[o.name.split('.')[0]]; q.data=o.data; bpy.data.objects.remove(o)
    for k,v in SETS.items():
        m=material(k)
        for q in v:
            o=O[W['pre']+q]; me=o.data; me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('material_index',np.zeros(len(me.polygons),np.int32)); me.name=o.name; o.hide_render=False
            for a in('grp','sw'):
                if a in me.attributes: me.attributes.remove(me.attributes[a])
    for o in list(bpy.data.objects):
        if not o.name.startswith(W['pre']): bpy.data.objects.remove(o)
    for _ in range(3): bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
    bpy.context.view_layer.update(); return W,{o.name:o for o in bpy.data.objects},SETS
def half(k):
    """the same maps at 1024: normals averaged as directions, colours in linear light"""
    for t in('Color','Normal','Roughness','Metalness'):
        q=np.asarray(Image.open('%s/%s_%s.jpg'%(TEX,k,t))).astype('f4'); f=lambda a:a[0::2,0::2]+a[1::2,0::2]+a[0::2,1::2]+a[1::2,1::2]
        if t=='Normal': q=f(q/127.5-1); q/=np.maximum(np.linalg.norm(q,axis=2,keepdims=True),1e-6); r=(q+1)*127.5
        elif t=='Color': r=(f((q/255)**2.2)/4)**(1/2.2)*255
        else: r=f(q)/4
        Image.fromarray(r.round().clip(0,255).astype('u1')).save('%s/textures_1K/%s_%s.jpg'%(DST,k,t),quality=93,subsampling=0 if t=='Normal' else 1); import shutil; shutil.copy('%s/%s_%s.jpg'%(TEX,k,t),'%s/textures/'%DST)
def run(w):
    W,O,SETS=assemble(w); f='%s/%s'%(DST,W['name']); C=bpy.context
    for o in O.values(): o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f+'.glb',export_format='GLB',export_image_format='AUTO',export_yup=True,export_apply=False,export_animations=False,export_cameras=False,export_lights=False,export_extras=False,export_materials='EXPORT')
    [half(k) for k in SETS]; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f+'.blend',compress=True)
    T={n:sum(len(p.vertices)-2 for p in o.data.polygons) for n,o in O.items() if o.type=='MESH'}; print('TRIS',sum(T.values()),max(T.values()),T)
    q=f+'_iPad.usdz'; bpy.ops.wm.usd_export(filepath=q,export_animation=False,export_materials=True,generate_preview_surface=True,export_textures_mode='NEW',overwrite_textures=True,relative_paths=True,root_prim_path='/Root',convert_orientation=True,export_global_forward_selection='NEGATIVE_Z',export_global_up_selection='Y')
    print({x:round(os.path.getsize(f+x)/1e6,2) for x in('.glb','.blend','_iPad.usdz')}); print([ (i.filename,i.file_size) for i in zipfile.ZipFile(q).infolist()])
if __name__=='__main__': run(sys.argv[1])
