"""bglb.py FILE.glb... : what a game would load: parts, triangles, pivots, materials, pictures, box, UV range, empty or tiny faces"""
import bpy,sys,os,json,struct,numpy as np; from collections import Counter
for f in sys.argv[1:]:
    d=open(f,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; g=json.loads(d[20:20+n]); N=[x.get('name') for x in g['nodes']]; dup=[k for k,v in Counter(N).items() if v>1]
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update(); O=[o for o in bpy.data.objects if o.type=='MESH']; T=lambda me:sum(len(p.vertices)-2 for p in me.polygons); u={o.data for o in O}
    bb=np.array([(o.matrix_world@v.co)[:] for o in O for v in o.data.vertices]); rng=[]; deg=0; nou=[]
    for me in u:
        if not me.uv_layers: nou.append(me.name); continue
        q=np.zeros(len(me.loops)*2,'f4'); me.uv_layers[0].data.foreach_get('uv',q); rng.append((q.min(),q.max())); deg+=sum(p.area<1e-9 for p in me.polygons)
    low={o.name:round(min((o.matrix_world@v.co).z for v in o.data.vertices),4) for o in O if 'Track' in o.name}
    print(os.path.basename(f),round(len(d)/1e6,2),'MB | parts',len(O),'unique',len(u),'tris',sum(T(o.data) for o in O),'biggest',max((T(m),m.name) for m in u),'| double names',dup,'| no uv',nou,'uv %.4f..%.4f'%(min(a for a,_ in rng),max(b for _,b in rng)),'| tiny faces',deg,'| box',bb.min(0).round(3).tolist(),bb.max(0).round(3).tolist(),'size',np.ptp(bb,0).round(3).tolist(),'| track bottom',low)
    print('   images',[(i.get('name'),i.get('mimeType')) for i in g.get('images',[])],'materials',[(m['name'],m.get('alphaMode','OPAQUE'),m.get('doubleSided',False)) for m in g['materials']]); par={o.name:o.parent.name if o.parent else None for o in bpy.data.objects}; print('   tree',{k:v for k,v in par.items() if '_Wheel' not in k})
