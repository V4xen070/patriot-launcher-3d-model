"""Выгрузка: exportb1.py <карты: папка 2K или 1K> <blend|glb|missile> <ground|flight> <файл>. В .blend две сцены: Travel (стоянка) и Deployed (полёт, отсеки открыты)."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s300/scripts')]
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import assembleb1 as A, b1b; from mathutils import Matrix as M
d, kind, pose, out = sys.argv[1:5]; POSE = {'ground': b1b.POSE['ground'], 'flight': dict(sweep=25., gear=0., squat=(-.12, -.30, -.30), bay1=1., bay2=1., bay3=1.)}


def occlusion():
    """Канал R карты ORM как затенение: так его читает glTF."""
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    for m in bpy.data.materials:
        s = next((n for n in m.node_tree.nodes if n.type == 'SEPARATE_COLOR'), None) if m.use_nodes else None
        if s: q = m.node_tree.nodes.new('ShaderNodeGroup'); q.node_tree = g; m.node_tree.links.new(s.outputs[0], q.inputs[0])


def write(): occlusion(); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_image_format='AUTO', export_animations=False, export_tangents=False)


o = A.build(d); sc = bpy.context.scene; fly = o.pop('_fly')
if kind == 'missile':
    import bsys, lib; [lib.PARTS.pop(n, None) for n in list(fly)]; b1b.lib.LITE = True; bsys.flying(); P = {n: lib.PARTS[n].pivot.copy() for n in fly}
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    o = {n: bpy.data.objects.new(n, me) for n, me in fly.items()}
    for n, x in o.items(): sc.collection.objects.link(x); x.matrix_world = M.Translation(P[n])
else: b1b.pose(o, **POSE[pose])
W = {n: x.matrix_world.copy() for n, x in o.items()}
for n, x in o.items(): x.parent = None; x.matrix_world = W[n]; x.data.name = n if x.data.users == 1 else x.data.name; x.name = n
bpy.context.view_layer.update()
if kind != 'blend': write()
else:
    REL = {n: (W[p].inverted() @ W[n] if p else W[n]) for n, (_, p) in A.parts().items()}
    sc.name = 'Deployed'; t = bpy.data.scenes.new('Travel'); c = {n: x.copy() for n, x in o.items()}
    for x in c.values(): t.collection.objects.link(x)
    TR = A.parts()
    def pose_to(c, kw):      # детали уже без родителей: матрицы считаются по цепочке
        B = b1b.bases(**kw); G = {}
        def g(n):
            if n not in G: p, a = TR[n]; L = M.Translation(p) @ (B[n] if n in B else M.Rotation(2 * b1b.math.pi * int(n[-1]) / 8, 4, 'X') if n.startswith('Msl_') else M.Identity(4)); G[n] = g(a) @ M.Translation(-TR[a][0]) @ L if a else L
            return G[n]
        for n, x in c.items(): x.matrix_world = g(n)
    bpy.context.window.scene = t; pose_to(c, POSE['ground']); bpy.context.window.scene = sc; pose_to(o, POSE['flight']); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
T = {n: len(x.data.loop_triangles) if x.data.calc_loop_triangles() is None else 0 for n, x in o.items()}; print('готово', out, os.path.getsize(out) // 1000, 'КБ', len(o), 'деталей', sum(T.values()), 'треугольников, больше всех', max(T, key=T.get), max(T.values()))
