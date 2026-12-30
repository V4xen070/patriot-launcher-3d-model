"""Проверка выгруженных файлов: check_export.py файл.glb|.usdz|.blend ... : треугольники, материалы, развёртка, вырожденные грани, габарит"""
import sys, os, bpy, numpy as np
for f in sys.argv[1:]:
    if f.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=f)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=f) if f.endswith('.glb') else bpy.ops.wm.usd_import(filepath=f)
    for sc in bpy.data.scenes:
        bpy.context.window.scene = sc; bpy.context.view_layer.update()
        O = [o for o in sc.objects if o.type == 'MESH']; T = {}; bad = nouv = multi = 0; lo, hi = np.full(3, 9e9), np.full(3, -9e9)
        for o in O:
            me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); T[o.name] = n; v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); t = np.empty(n * 3, 'i4'); me.loop_triangles.foreach_get('vertices', t); q = v[t.reshape(-1, 3)]
            bad += int((np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) < 1e-10).sum()); nouv += not me.uv_layers; multi += len([m for m in me.materials if m]) != 1
            m = np.array(o.matrix_world); w = v @ m[:3, :3].T + m[:3, 3]; lo = np.minimum(lo, w.min(0)); hi = np.maximum(hi, w.max(0))
        im = sorted({(i.size[0], i.size[1]) for i in bpy.data.images if i.size[0]}); big = max(T, key=T.get)
        print(os.path.basename(f), sc.name, '| мешей', len(O), 'разных', len({o.data.name for o in O}), '| треугольников', sum(T.values()), 'самый тяжёлый', big, T[big], '| >20000:', [k for k in T if T[k] > 20000], '| не один материал:', multi, '| без развёртки:', nouv, '| вырожденных:', bad, '| габарит', (hi - lo).round(2).tolist(), 'низ', round(float(lo[2]), 3), '| карты', im, f'| {os.path.getsize(f) / 1e6:.0f} МБ')
