"""Движение 5П85С в GLB: python motion300.py export | check | collide      CAR=63: то же для станции 5Н63С
export: s300/anim/glb/<клип>.glb, детали плоским списком под Root, одна анимация на файл, без текстур (они в модели).
check: открывает файлы заново и сверяет с расчётом. collide: какие детали начинают пересекаться по ходу клипа, чего не было в готовых позах."""
import sys, json, struct
MODE = sys.argv.pop(1) if len(sys.argv) > 1 else 'export'
from clips300 import *
CAR63 = os.environ.get('CAR') == '63'; OUT = os.path.join(ANIM, 'glb63' if CAR63 else 'glb'); SRC = os.path.join(ROOT, 'models', '5N63S_Roblox.blend') if CAR63 else SRC_BLEND
if CAR63: from clips63 import *
P0 = {o: np.array(m) for o, m in json.load(open(os.path.join(CACHE, 'poses63.json' if CAR63 else 'poses.json')))['Travel'].items()}


def load():
    """Походная сцена без родителей, имена как в модели."""
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.open_mainfile(filepath=SRC); O = {o.name.split('.')[0]: o for o in bpy.data.scenes['Travel'].objects if o.type == 'MESH'}
    for o in list(bpy.data.scenes['Deployed'].objects): bpy.data.objects.remove(o)
    bpy.context.window.scene = bpy.data.scenes['Travel']; bpy.data.scenes.remove(bpy.data.scenes['Deployed'])
    for n, o in O.items(): o.parent = None; o.hide_viewport = o.hide_render = False; o.hide_set(False); o.matrix_world = Matrix(P0[n].tolist()); o.name = n
    bpy.context.view_layer.update(); return bpy, O


if MODE == 'export':
    bpy, O = load(); import export_glb as X; X.OUT = OUT; os.makedirs(OUT, exist_ok=True); J0, B0 = X.geometry(os.path.join(CACHE, '_geo.glb')); J0.pop('animations', None)
    for n in NAMES:
        if n.endswith('_real'): continue
        k, info = get(n); X.write(n, J0, B0, matrices(k, P0), np.zeros(len(k['t'])))
elif MODE == 'check':
    from scipy.spatial.transform import Rotation as R, Slerp
    bad = 0
    for n in NAMES:
        p = os.path.join(OUT, n + '.glb')
        if n.endswith('_real'): continue
        b = open(p, 'rb').read(); m = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + m]); B = b[28 + m:]; k, info = get(n); A = matrices(k, P0); t = k['t']; e = 0.; ang = 0.; seen = 0
        def acc(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; w = dict(SCALAR=1, VEC3=3, VEC4=4)[a['type']]; return np.frombuffer(B, np.float32, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
        C = {(c['target']['node'], c['target']['path']): J['animations'][0]['samplers'][c['sampler']] for c in J['animations'][0]['channels']}
        for i, nd in enumerate(J['nodes']):
            if nd['name'] not in A: continue
            seen += 1; M = A[nd['name']]; s = C.get((i, 'translation')); pos = np.repeat(np.array(nd['translation'])[None], len(t), 0) if s is None else np.stack([np.interp(t, acc(s['input'])[:, 0], c) for c in acc(s['output']).T], -1); e = max(e, float(np.abs(pos - M[:, :3, 3]).max()) * 1000)
            s = C.get((i, 'rotation')); q = R.from_quat(np.repeat(np.array(nd['rotation'])[None], len(t), 0)) if s is None else Slerp(acc(s['input'])[:, 0], R.from_quat(acc(s['output'])))(np.clip(t, 0, acc(s['input'])[-1, 0])); ang = max(ang, float(np.degrees((q.inv() * R.from_matrix(M[:, :3, :3] / np.linalg.norm(M[:, :3, :3], axis=1)[:, None])).magnitude().max())))
        ok = e < 1 and ang < .1 and seen == len(P0) and len(J['animations']) == 1; bad += not ok; print('ОК ' if ok else 'НЕТ', f'{n:18s} деталей {seen}, расхождение до {e:.2f} мм и {ang:.3f}°, дорожек {len(C)}, {os.path.getsize(p) / 1e6:.1f} МБ')
    sys.exit(bool(bad))
elif MODE == 'collide':
    bpy, O = load(); from mathutils.bvhtree import BVHTree; V = {}
    for n, o in O.items(): me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); f = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', f); V[n] = np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)], f.reshape(-1, 3).tolist()
    def touching(A, i, G, H):
        W = {n: (V[n][0] @ A[n][i].T)[:, :3] for n in set(G) | set(H)}; T = {n: BVHTree.FromPolygons(W[n].tolist(), V[n][1]) for n in W}; o = {}
        for a in G:
            for b in H:
                if a != b and (W[a].min(0) < W[b].max(0)).all() and (W[b].min(0) < W[a].max(0)).all():
                    c = len(T[a].overlap(T[b]))
                    if c: o[a, b] = c
        return o
    if CAR63:      # антенна и мачта при развёртывании, поворот станции на полный круг
        CIR = still(12., 1); CIR['az'] = np.linspace(0, 360, len(CIR['t'])); A0 = get
        def get(n): return (CIR, {}) if n == 'full_circle' else A0(n)
        BOOM = [n for n in TURN if n != 'Radar_Cabin' and not n.startswith('Duct')] + MAST
    static = [n for n in P0 if n not in BOOM and n not in JACKS and n not in WHEELS and not n.startswith('Lift')]
    for n, G, H, step in ((('deploy_game', [b for b in BOOM if b != 'Mast_Whip'], static + ['Mast_1'], 30), ('deploy_game', JACKS, static + WHEELS, 20), ('full_circle', TURN[:3] + TURN[5:], [s for s in static if s not in TURN] + MAST[:4], 24), ('drive_turn_left', WHEELS[:4], static, 40)) if CAR63 else (('deploy_real', [b for b in BOOM if 'Rig' not in b and 'Cap' not in b] + ['Boom_Rig'], static + WHEELS + ['Lift_Cyl'], 120), ('deploy_real', JACKS, static + WHEELS, 40), ('drive_turn_left', WHEELS[:4], static, 20), ('drive_turn_right', WHEELS[:4], static, 20))):
        k, _ = get(n); A = matrices(k, P0); N = len(k['t']); base = {}; [base.update({q: max(c, base.get(q, 0)) for q, c in touching(A, i, G, H).items()}) for i in ((0, N - 1) if 'deploy' in n else (0,))]; new = {}
        for i in range(step, N - 1, step):
            for q, c in touching(A, i, G, H).items():
                if c > base.get(q, 0) * 1.3 + 4: new.setdefault(q, []).append((round(float(k['t'][i]), 1), c))
        print(n, G[0], '… новых касаний:', {' × '.join(q): v[:4] + ([len(v)] if len(v) > 4 else []) for q, v in new.items()} or 'нет', flush=True)
