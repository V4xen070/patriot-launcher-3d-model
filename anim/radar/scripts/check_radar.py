"""Проверка рига и клипов радара: python check_radar.py [sweep | клипы...]
Земля, качение колёс, касания деталей из разных подвижных узлов, рывки, петли, целость исходных мешей. sweep: допустимые углы поворота, сцепки и хода."""
import bpy, json, hashlib, time
import fcl
from common_radar import *
import clips_radar as clips
from bake_radar import assign
from rig_radar import set_pose
GROUPS = (('антенна', ('Antenna', 'Lift_Rod')), ('кунг', ('Shelter', 'Lift_Body')), ('опоры', ('RadarOut_',)), ('прицеп', ('Radar_',)), ('тягач', ('Cab', 'Tractor', 'Wheel_', 'Hub_')))
grp = lambda n: next(g for g, p in GROUPS if n.startswith(p))
SKIP = {frozenset(('антенна', 'опоры')), }


def sig(me):
    h = hashlib.sha256()
    for a, d, t in ((me.vertices, 'co', 3), (me.loops, 'vertex_index', 1), (me.polygons, 'loop_total', 1)): b = np.empty(len(a) * t, np.float32 if t == 3 else np.int32); a.foreach_get(d, b); h.update(b.tobytes())
    for u in me.uv_layers: b = np.empty(len(u.data) * 2, np.float32); u.data.foreach_get('uv', b); h.update(b.tobytes())
    return h.hexdigest()


def load():
    O = [o for o in bpy.context.scene.objects if o.type == 'MESH' and 'Decals' not in o.name and o.name not in ('Tractor_Lamps',)]; G = {}
    for o in O:
        me = o.data
        if me.name not in G:
            me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); m = fcl.BVHModel(); t = t.reshape(-1, 3); m.beginModel(len(v), len(t)); m.addSubModel(v, t); m.endModel(); G[me.name] = (v, m, t)
    return O, {o.name: G[o.data.name] for o in O}


def mats(O): g = bpy.context.evaluated_depsgraph_get(); return {o.name: np.array(o.evaluated_get(g).matrix_world) for o in O}


def touch(W, V, stop=1):
    """Пары деталей из разных узлов, чьи поверхности пересекаются."""
    B = {n: (lambda w: (w.min(0), w.max(0)))(V[n][0] @ M[:3, :3].T + M[:3, 3]) for n, M in W.items()}; N = list(W); C = {}; r = set()
    def obj(n):
        if n not in C: M = W[n]; s = np.linalg.norm(M[:3, 0]); C[n] = fcl.CollisionObject(V[n][1] if abs(s - 1) < 1e-4 else scaled(n, V, s), fcl.Transform(M[:3, :3] / s, M[:3, 3]))
        return C[n]
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            ga, gb = grp(a), grp(b)
            if ga == gb or (B[a][0] > B[b][1]).any() or (B[b][0] > B[a][1]).any(): continue
            if fcl.collide(obj(a), obj(b), fcl.CollisionRequest(num_max_contacts=1), fcl.CollisionResult()): r.add((a, b))
    return r


_S = {}
def scaled(n, V, s):
    k = (id(V[n][0]), round(float(s), 5))
    if k not in _S:
        m = fcl.BVHModel(); v, t = V[n][0] * s, V[n][2]; m.beginModel(len(v), len(t)); m.addSubModel(v, t); m.endModel(); _S[k] = m
    return _S[k]


def zero():
    for o in bpy.context.scene.objects:
        if o.animation_data and o.animation_data.action: o.animation_data.action = None
    for q in ('CTRL_Drive', 'CTRL_Steer', 'CTRL_Hitch', 'CTRL_Azimuth', 'CTRL_Elevation'): bpy.data.objects[q].rotation_euler = (0, 0, 0)
    bpy.data.objects['CTRL_Drive'].location = (0, REAR, 0)


if __name__ == '__main__':
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=RIGR); sc = bpy.context.scene; zero(); O, V = load(); vl = sc.view_layers[0]; ob = bpy.data.objects; base = set()
    for e in (0., 1.): set_pose(e); vl.update(); base |= touch(mats(O), V)
    print('касаний в исходных позах модели:', len(base), sorted(base)[:12])
    if sys.argv[1:] == ['sweep']:
        set_pose(1.); R = {}
        for a in range(-180, 181, 3):
            ob['CTRL_Azimuth'].rotation_euler.z = math.radians(a); vl.update(); [R.setdefault(p, []).append(a) for p in touch(mats(O), V) - base]
        print('азимут, новые касания:', *[f'\n   {p}: {v}' for p, v in sorted(R.items())]); ob['CTRL_Azimuth'].rotation_euler.z = 0; set_pose(0.); R = {}
        for a in range(-90, 91, 5):
            ob['CTRL_Hitch'].rotation_euler.z = math.radians(a); vl.update(); [R.setdefault(p, []).append(a) for p in touch(mats(O), V) - base]
        print('сцепка, новые касания:', *[f'\n   {p}: {v}' for p, v in sorted(R.items())]); ob['CTRL_Hitch'].rotation_euler.z = 0; R = {}
        for i in range(41):
            set_pose(i / 40, 0.); vl.update(); [R.setdefault(p, []).append(round(i / 40, 3)) for p in touch(mats(O), V) - base]
        print('опоры, новые касания:', *[f'\n   {p}: {v}' for p, v in sorted(R.items())]); R = {}
        for i in range(46):
            set_pose(1., i / 45); vl.update(); [R.setdefault(p, []).append(round(67.5 * i / 45, 1)) for p in touch(mats(O), V) - base]
        print('антенна, новые касания:', *[f'\n   {p}: {v}' for p, v in sorted(R.items())]); print(round(time.time() - t0), 's'); sys.exit()
    bpy.ops.wm.open_mainfile(filepath=SRC_RADAR); src = {o.data.name: sig(o.data) for o in bpy.data.scenes['Deployed'].objects if o.type == 'MESH'}; bpy.ops.wm.open_mainfile(filepath=RIGR); sc = bpy.context.scene; bad = [o.name for o in sc.objects if o.type == 'MESH' and src.get(o.data.name) != sig(o.data)]; print('исходных мешей', len(src), 'изменено', bad); _S.clear(); O, V = load(); ob = bpy.data.objects; res = dict(source_meshes=len(src), changed=bad)
    from scipy.spatial import ConvexHull
    H = {}
    for o in O: v = V[o.name][0]; H[o.name] = H.get(o.data.name) if o.data.name in H else v[ConvexHull(v).vertices]; H[o.data.name] = H[o.name]
    for name in sys.argv[1:] or clips.NAMES:
        k, meta = clips.get(name); assign(name); N = len(k['t']); F_ = sorted(set(np.linspace(0, N - 1, min(N, 49)).round().astype(int).tolist())); low = 9.; slip = 0.; new = {}; first = None
        for j, i in enumerate(F_):
            sc.frame_set(i + 1); W = mats(O); first = first or W; low = min(low, min(((H[a] @ W[a][2, :3]) + W[a][2, 3]).min() for a in W)); [new.setdefault(p, []).append(round(float(k['t'][i]), 2)) for p in touch(W, V) - base]
        if np.ptp(k['roll']) > 1e-6 and name != 'drive_loop':
            C = []
            for i in range(N): sc.frame_set(i + 1); g = bpy.context.evaluated_depsgraph_get(); C.append([np.array(ob[f'ROLL_{w[0]}'].evaluated_get(g).matrix_world) for w in WHEELS])
            C = np.array(C); P = C[:, :, :3, 3]; ax = C[:, :, :3, 0]; mv = np.diff(P, axis=0); a = ax[:-1] + ax[1:]; a /= np.linalg.norm(a, axis=2, keepdims=True); s = np.abs((mv * np.cross(a, (0, 0, 1.))).sum(2)); dr = np.diff(k['roll'], axis=0) * clips.R_; m = np.abs(dr) > .01; slip = float((np.abs(s - dr)[m] / dr[m]).max())
        jerk = {a: float(np.abs(np.diff(k[a], 2, axis=0)).max()) for a in ('yaw', 'steer', 'hitch', 'az', 'elev', 'out')}; loop = max(float(np.abs(W[a] - first[a]).max()) for a in W) if meta.get('loop') else None
        ok = low > -.005 and slip < .01 and not new and (loop is None or loop < 1e-3) and all(jerk[a] <= (.02 if a == 'out' else .4) for a in jerk)
        res[name] = dict(ok=bool(ok), low_mm=float(low) * 1000, slip=slip, touch={' / '.join(p): t for p, t in new.items()}, jerk=jerk, loop=loop); print('ОК ' if ok else 'НЕТ', f'{name:18s} низ {low * 1000:6.1f} мм  проскальзывание {slip * 100:.3f}%  новые касания {[(p, t[:3], len(t)) for p, t in sorted(new.items())][:6]}  петля {loop}', flush=True)
    json.dump(res, open(os.path.join(RC, os.environ.get('RES', 'check.json')), 'w'), ensure_ascii=False, indent=1); print(round(time.time() - t0), 's')
