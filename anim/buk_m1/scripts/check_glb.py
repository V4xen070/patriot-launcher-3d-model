"""Проверка готового GLB: файл открывается в пустом Blender, каждый клип сравнивается с расчётом по нескольким кадрам. python check_glb.py <link.npz>"""
import bpy
from mathutils import Matrix
from clips_buk import *
import export_glb as X
p = os.path.join(X.OUT, X.NAME + '_anim.glb'); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; bpy.ops.import_scene.gltf(filepath=p, import_pack_images=False, merge_vertices=False); D = bpy.data.objects
print('деталей', len([o for o in D if o.type == 'MESH']), 'скелетов', len([o for o in D if o.type == 'ARMATURE']), 'клипов', len({t.name for o in D if o.animation_data for t in o.animation_data.nla_tracks})); bad = 0; tris = 0; F0 = min(int(t.strips[0].frame_start) for o in D if o.animation_data for t in o.animation_data.nla_tracks)
for o in D:
    if o.type == 'MESH' and o.name.startswith(PRE): o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
print('треугольников', tris)
# независимая сверка: точки неподвижной гусеницы из выложенной модели должны лежать на звеньях анимированной при нулевом ходе
from scipy.spatial import cKDTree
for s in 'LR' if NL else '':
    m = next(m for m in G['meshes'] if m['name'] == f'{PRE}Track_{s}'); c = G['accessors'][m['primitives'][0]['attributes']['POSITION']]; v = G['bufferViews'][c['bufferView']]; q = np.frombuffer(bytes(BIN), np.float32, c['count'] * 3, v.get('byteOffset', 0) + c.get('byteOffset', 0)).reshape(-1, 3) @ YUP[:3, :3]; d = cKDTree(X.track(s, 0., False)[0]).query(q)[0].max(); bad += d > 1.5e-3; print(f"гусеница {s}: до неподвижной не больше {d * 1e3:.2f} мм  {'ок' if d <= 1.5e-3 else 'ОШИБКА'}")
for cn, (fn, lp) in CLIPS.items():
    k = fn(); n = len(k['t']); seen = 0
    for o in D:
        a = o.animation_data
        if a:
            a.action = None
            for t in a.nla_tracks: t.mute = t.name != cn; seen += t.name == cn
            if o.type == 'ARMATURE':
                for b in o.pose.bones: b.matrix_basis.identity()
    for o in D:      # каналы, которых в клипе нет, стоят в покое
        if o.name in REST: o.matrix_basis = Matrix(REST[o.name].tolist())
    e = et = 0.; F = sorted({0, 1, n // 3, n // 2, n - 2, n - 1})
    for f in F:
        sc.frame_set(f + F0); g = bpy.context.evaluated_depsgraph_get(); c = at(k, f); W = world(c)
        for nm, M in W.items():
            if '_Track_' in nm: continue
            e = max(e, np.abs(np.array(D[nm].evaluated_get(g).matrix_world)[:3] - M[:3]).max() / (1 + np.linalg.norm(M[:3, 3]) / 25))      # улетевшая ракета далеко, там же растёт и погрешность записи углов
        for s, d in (('L', c['dl']), ('R', c['dr'])) if NL else ():
            o = D[f'{PRE}Track_{s}'].evaluated_get(g); m = o.to_mesh(); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]; q = X.track(s, d, False)[0] @ W[PRE + 'Root'][:3, :3].T + W[PRE + 'Root'][:3, 3]; i = int(math.floor(d / PITCH)); v = v.reshape(NL, -1, 3); q = q.reshape(NL, -1, 3); et = max(et, np.abs(v - q[(np.arange(NL) - i) % NL]).max()); o.to_mesh_clear()
    ok = e < 1e-3 and et < 2e-3 and seen; bad += not ok; print(f"{cn:20s} кадров {n:4d}  детали {e * 1e3:.3f} мм  гусеницы {et * 1e3:.3f} мм  {'ок' if ok else 'ОШИБКА'}")
print('ИТОГ', 'ок' if not bad else f'ошибок {bad}')
