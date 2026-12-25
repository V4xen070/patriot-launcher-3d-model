"""Выгрузка готовой С-300ПС: export.py <карты: папка 4K или 2K> <blend|glb|usdz> <поза 0|1> <файл> [n63: станция 5Н63С | lite: лёгкая 5П85С]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import assemble, ps, lib
d, kind, dep, out = sys.argv[1:5]; S63 = 'n63' in sys.argv; ps = __import__('n63') if S63 else ps; o = (assemble.build63 if S63 else assemble.build85 if 'lite' in sys.argv else assemble.build)(d); ps.pose(o, dep == '1'); sc = bpy.context.scene
for x in list(bpy.data.objects):                                            # служебные заготовки в файл не идут
    if x.name not in o: bpy.data.objects.remove(x)
for x in o.values(): x.data.name = x.name
if S63 and kind != 'blend':                                                  # лестница и штырь мачты в походе сняты
    for n in [n for n, x in o.items() if x.hide_render]: bpy.data.objects.remove(o.pop(n))


def occlusion():
    """Канал R карты ORM как затенение: так его читает glTF."""
    g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    for m in bpy.data.materials:
        s = next((n for n in m.node_tree.nodes if n.type == 'SEPARATE_COLOR'), None) if m.use_nodes else None
        if s: q = m.node_tree.nodes.new('ShaderNodeGroup'); q.node_tree = g; m.node_tree.links.new(s.outputs[0], q.inputs[0])


if kind == 'glb':
    occlusion(); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True, export_image_format='AUTO', export_animations=False, export_tangents=False)
elif kind == 'usdz':
    bpy.ops.wm.usd_export(filepath=out, export_animation=False, export_materials=True, generate_preview_surface=True, export_textures_mode='NEW', overwrite_textures=True, relative_paths=True, convert_orientation=True, export_global_forward_selection='NEGATIVE_Z', export_global_up_selection='Y')
else:
    sc.name = 'Deployed'; ps.pose(o, True); t = bpy.data.scenes.new('Travel'); c = {n: x.copy() for n, x in o.items()}                        # вторая сцена: те же сетки в походной позе
    for n, x in c.items(): t.collection.objects.link(x)
    for n, x in o.items():
        if x.parent: c[n].parent = next(c[k] for k, y in o.items() if y == x.parent); c[n].matrix_parent_inverse = x.matrix_parent_inverse.copy()
    bpy.context.window.scene = t; ps.pose(c, False); bpy.context.window.scene = sc
    m = next((x for x in bpy.data.materials if x.name == 'M_tube'), None); p = f'{d}/tube_color_parade.jpg'                                       # парадная труба: серая целиком, крышка красная
    if os.path.exists(p):
        q = m.copy(); q.name = 'M_tube_parade'; q.use_fake_user = True
        for n in q.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and '_color' in n.image.filepath: n.image = bpy.data.images.load(p)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('готово', out, os.path.getsize(out) // 1000, 'КБ', len(o), 'деталей')
