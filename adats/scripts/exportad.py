"""Выгрузка: exportad.py <карты: папка 2K или 1K> <blend|glb|phases> <travel|combat> <файл>. В .blend две сцены: Travel и Deployed. phases: гусеницы в четырёх положениях внутри шага звена."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import assemblead as A
d, kind, pose, out = sys.argv[1:5]; sc = bpy.context.scene


def occlusion():
    """Канал R карты ORM как затенение: так его читает glTF."""
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    for m in bpy.data.materials:
        s = next((n for n in m.node_tree.nodes if n.type == 'SEPARATE_COLOR'), None) if m.use_nodes else None
        if s: q = m.node_tree.nodes.new('ShaderNodeGroup'); q.node_tree = g; m.node_tree.links.new(s.outputs[0], q.inputs[0])


def write(): occlusion(); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_image_format='AUTO', export_animations=False, export_tangents=False)


if kind == 'phases':
    import bgear; m, src = A.build(d); B = bgear.Belt(); o = {}
    for s in (1, -1):
        for i in range(4): n = f'ADATS_Track_{"L" if s > 0 else "R"}_{i}'; o[n] = bgear.track(src['Link'], n, s, B.pitch * i / 4)
    for x in list(bpy.data.objects):
        if x.name not in o: bpy.data.objects.remove(x)
    for x in o.values(): sc.collection.objects.link(x)
    print('шаг звена', round(B.pitch, 6), 'звеньев', B.N); write()
else:
    m, o = A.place(d, **A.POSE[pose])
    for x in list(bpy.data.objects):
        if x.name not in o: bpy.data.objects.remove(x)
    W = {n: x.matrix_world.copy() for n, x in o.items()}
    for n, x in o.items(): x.parent = None; x.matrix_world = W[n]; x.data.name = n if x.data.users == 1 else x.data.name; x.name = n
    bpy.context.view_layer.update()
    if kind == 'glb': write()
    else:
        sc.name = 'Deployed'; t = bpy.data.scenes.new('Travel'); c = {n: x.copy() for n, x in o.items()}
        for x in c.values(): t.collection.objects.link(x)
        bpy.context.window.scene = t; m.pose(c, **A.POSE['travel']); bpy.context.window.scene = sc; m.pose(o, **A.POSE['combat']); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
T = {n: len(x.data.loop_triangles) if x.data.calc_loop_triangles() is None else 0 for n, x in o.items()}; print('готово', out, os.path.getsize(out) // 1000, 'КБ', len(o), 'деталей', sum(T.values()), 'треугольников, больше всех', max(T, key=T.get), max(T.values()))
