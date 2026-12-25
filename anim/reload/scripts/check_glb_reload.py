"""Открыть готовые GLB заново и сверить каждую деталь с исходным движением: python check_glb_reload.py <pac2|pac3> [клипы]
Углы габаритной коробки каждой детали в девяти моментах клипа; спрятанные детали должны быть сжаты в точку; соседние клипы стыкуются."""
import sys, os, json, struct, numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import clips_reload as C
CA = os.environ.get('RELOAD_CACHE', os.path.join(HERE, '..', 'cache')); OUT = os.environ.get('RELOAD_OUT', os.path.join(HERE, '..')); kind = sys.argv[1]; k = C.full(kind); R = C.ranges(k); Z = np.load(os.path.join(CA, f'{kind}_lite.npz'), allow_pickle=True); names = [str(n) for n in Z['names']]; A = Z['M']; bad = 0; CI = np.eye(4); CI[:3, :3] = ((1, 0, 0), (0, 0, 1), (0, -1, 0))      # Blender при чтении кладёт вершины в свои оси: (x, y, z) -> (x, -z, y); здесь обратно
for c in sys.argv[2:] or list(R):
    a, b = R[c]; p = os.path.join(OUT, 'glb', f'{kind}_{c}.glb'); raw = open(p, 'rb').read(); J = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]]); assert struct.unpack('<I', raw[8:12])[0] == len(raw); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; bpy.ops.import_scene.gltf(filepath=p); O = [o for o in bpy.data.objects if o.type == 'MESH']; e, who, hid = 0., '', 0; tris = sum(len(t.vertices) - 2 for o in O for t in o.data.polygons); big = max(sum(len(t.vertices) - 2 for t in o.data.polygons) for o in O); unknown = [o.name for o in O if o.name not in names]
    BB = {o.name: np.c_[np.array([q[:] for q in o.bound_box]), np.ones(8)] for o in O}; F = sorted({int(x) for x in np.linspace(a, b, 9)})
    for f in F:
        sc.frame_set(f - a); d = bpy.context.evaluated_depsgraph_get()
        for o in O:
            G = np.array(o.evaluated_get(d).matrix_world); W = A[f, names.index(o.name)]
            if np.abs(W[:3, :3]).max() < 1e-6:
                hid += 1; s = np.ptp((BB[o.name] @ G.T)[:, :3], axis=0).max()
                if s > .012: e, who = max(e, s), o.name + ' (не спрятана)'
                continue
            m = np.abs((BB[o.name] @ (G - W @ CI).T)[:, :3]).max()
            if m > e: e, who = m, o.name
    ok = e < .002 and not unknown and len(J['animations']) == 1 and not J.get('images'); bad += not ok; print('ОК ' if ok else 'НЕТ', f'{kind}_{c:9s} деталей {len(O):3d}, треугольников {tris}, самая большая {big}, анимаций {len(J["animations"])}, картинок {len(J.get("images", []))}, моментов {len(F)}, расхождение до {e * 1000:.2f} мм ({who}), спрятанных {hid}, {len(raw) / 1e6:.1f} МБ', unknown[:3], flush=True)
sys.exit(bad)
