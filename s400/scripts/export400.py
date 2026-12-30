"""Выгрузка готовых машин С-400: export400.py <t2|p51|r92> <карты: папка 2K или 1K> <blend|glb> <travel|deployed> <файл>
В файле .blend две сцены, Travel и Deployed, и запасная раскраска контейнеров (целиком зелёная)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import assemble400 as A
v, d, kind, pose, out = sys.argv[1:6]
POSE = {'t2': (dict(k=0., j=0.), dict(k=1., j=1., drop=.057)), 'p51': (dict(k=0., j=0.), dict(k=1., j=1., drop=.025)), 'r92': (dict(k=0., j=0., mst=0., yaw=0.), dict(k=1., j=1., mst=1., yaw=0.))}[v]
m, o = A.place(v, d, **POSE[pose == 'deployed']); sc = bpy.context.scene
for x in list(bpy.data.objects):                                            # служебные заготовки в файл не идут
    if x.name not in o: bpy.data.objects.remove(x)
W = {n: x.matrix_world.copy() for n, x in o.items()}
for n, x in o.items(): x.parent = None; x.matrix_world = W[n]; x.data.name = n if x.data.users == 1 else x.data.name; x.name = n
bpy.context.view_layer.update()


def occlusion():
    """Канал R карты ORM как затенение: так его читает glTF."""
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    for m in bpy.data.materials:
        s = next((n for n in m.node_tree.nodes if n.type == 'SEPARATE_COLOR'), None) if m.use_nodes else None
        if s: q = m.node_tree.nodes.new('ShaderNodeGroup'); q.node_tree = g; m.node_tree.links.new(s.outputs[0], q.inputs[0])


if kind == 'glb': occlusion(); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_image_format='AUTO', export_animations=False, export_tangents=False)
else:
    sc.name = 'Deployed'; t = bpy.data.scenes.new('Travel'); c = {n: x.copy() for n, x in o.items()}
    for n, x in c.items(): t.collection.objects.link(x)
    bpy.context.window.scene = t; m.pose(c, **POSE[0]); bpy.context.window.scene = sc; m.pose(o, **POSE[1])
    q = next((x for x in bpy.data.materials if x.name.endswith('_tube')), None); p = f'{d}/tube_color_green.jpg'
    if q and os.path.exists(p):
        q = q.copy(); q.name += '_green'; q.use_fake_user = True
        for n in q.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and '_color' in n.image.filepath: n.image = bpy.data.images.load(p)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('готово', out, os.path.getsize(out) // 1000, 'КБ', len(o), 'деталей')
