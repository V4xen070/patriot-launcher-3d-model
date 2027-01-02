"""Выгрузка: python mk_export.py <модуль> <папка карт 2K|1K> <glb|blend> <поза> <файл>. В .blend по сцене на каждую позу из POSE."""
from mk import *
m = start(); import mk_model; d, kind, pose, out = sys.argv[2:6]; out = os.path.abspath(out); sc = bpy.context.scene; o = mk_model.load(m, d, m.POSE[pose]); W = {n: x.matrix_world.copy() for n, x in o.items()}
for x in list(bpy.data.objects):
    if x.name not in o: bpy.data.objects.remove(x)
if kind == 'glb':
    for n, x in o.items(): x.parent = None; x.matrix_world = W[n]                       # в игре детали лежат рядом, не цепочкой
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    for mt in bpy.data.materials:
        s = next((n for n in mt.node_tree.nodes if n.type == 'SEPARATE_COLOR'), None) if mt.node_tree else None
        if s: q = mt.node_tree.nodes.new('ShaderNodeGroup'); q.node_tree = g; mt.node_tree.links.new(s.outputs[0], q.inputs[0])
    bpy.context.view_layer.update(); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_animations=False, export_tangents=False)
else:
    sc.name = pose
    for k in m.POSE:
        if k == pose: continue
        t = bpy.data.scenes.new(k); c = {n: x.copy() for n, x in o.items()}
        for n, x in c.items(): t.collection.objects.link(x); x.parent = c[next(q for q in o if o[q] is o[n].parent)] if o[n].parent else None
        bpy.context.window.scene = t; m.pose(c, **m.POSE[k])
    bpy.context.window.scene = sc; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
T = {n: len(x.data.polygons) for n, x in o.items()}; print('готово', out, os.path.getsize(out) // 1000, 'КБ |', len(o), 'деталей |', sum(T.values()), 'треугольников | самая тяжёлая', max(T, key=T.get), max(T.values()))
