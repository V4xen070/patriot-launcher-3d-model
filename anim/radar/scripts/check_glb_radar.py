"""Открыть выгруженные GLB радара заново и сверить с ригом: python check_glb_radar.py [клипы]. Сравнивает габариты каждой детали по всем её вершинам в пяти моментах."""
import bpy, json, struct
from common_radar import *
import bake_radar as BR
D = os.path.join(OUTR, 'glb')


def pts(o): v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); return np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)]
def box(M, v): w = v @ M[:3].T; return np.concatenate((w.min(0), w.max(0), w.mean(0)))


if __name__ == '__main__':
    names = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(D)); bad = 0; bpy.ops.wm.open_mainfile(filepath=RIGR); R = {}
    for n in names:
        BR.assign(n); sc = bpy.context.scene; O = [o for o in sc.objects if o.type == 'MESH']; F_ = [int(a) for a in np.linspace(sc.frame_start, sc.frame_end, 5)]; q = []; V = {}
        for f in F_: sc.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); q.append({o.name: box(np.array(o.evaluated_get(d).matrix_world), V.setdefault(o.name, pts(o))) for o in O})
        R[n] = (F_, q)
    for n in names:
        bpy.ops.wm.read_factory_settings(use_empty=True); p = os.path.join(D, n + '.glb'); b = open(p, 'rb').read(); J = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]]); sc = bpy.context.scene; sc.render.fps = 30; bpy.ops.import_scene.gltf(filepath=p); F_, q = R[n]; e = 0; miss = set(); V = {}; who = ''
        for f, W in zip(F_, q):
            sc.frame_set(f - F_[0]); d = bpy.context.evaluated_depsgraph_get()
            for k, M in W.items():
                o = bpy.data.objects.get(k)
                if o is None: miss.add(k); continue
                m = np.abs(box(np.array(o.evaluated_get(d).matrix_world), V.setdefault(k, pts(o))) - M)[:6].max()
                if m > e: e, who = m, k
        ok = e < .002 and not miss and len(J.get('animations', [])) == 1; bad += not ok; print('ОК ' if ok else 'НЕТ', f'{n:20s} деталей {len(q[0])}, анимаций {len(J.get("animations", []))}, картинок {len(J.get("images", []))}, расхождение до {e * 1000:.2f} мм ({who})', sorted(miss)[:4], flush=True)
    sys.exit(bad)
