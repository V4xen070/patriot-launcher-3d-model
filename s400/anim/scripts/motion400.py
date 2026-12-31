"""Движение С-400 в GLB: CAR=t2|p51|r92 python motion400.py export | check | collide
export: s400/anim/glb/<машина>/<клип>.glb, детали плоским списком под Root, одна анимация на файл, 30 к/с, без текстур (они в модели).
check: открывает файлы заново и сверяет с расчётом. collide: какие детали начинают пересекаться по ходу клипа, чего не было в крайних позах."""
import sys, json, struct
MODE = sys.argv.pop(1) if len(sys.argv) > 1 else 'export'
import clips400 as C; from k400 import *
WHO = dict(t2='5P85T2', p51='51P6', r92='92N6', m='9P78', k='9P701', ms='MSHORAD', ad='ADATS', b1='B1B')[CAR]; OUT = os.path.join(ANIM, 'glb', WHO); P0 = C.rest(); W0 = min((n for n in P0 if n.startswith('Wheel')), default='Hull' if 'Hull' in P0 else min(P0))


def load():
    """Походная сцена без родителей, имена как в модели."""
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.open_mainfile(filepath=MODEL_BLEND); sc = bpy.data.scenes['Travel']; bpy.context.window.scene = sc
    for o in list(bpy.data.scenes['Deployed'].objects): bpy.data.objects.remove(o)
    bpy.data.scenes.remove(bpy.data.scenes['Deployed']); O = {o.name.split('.')[0]: o for o in sc.objects if o.type == 'MESH'}; assert set(O) == set(P0), set(O) ^ set(P0)
    for n, o in O.items(): o.parent = None; o.hide_viewport = o.hide_render = False; o.hide_set(False); o.matrix_world = Matrix(P0[n].tolist()); o.name = n
    bpy.context.view_layer.update(); return bpy, O


if MODE == 'export':
    bpy, O = load(); import export_glb as X; X.OUT = OUT; os.makedirs(OUT, exist_ok=True); J0, B0 = X.geometry(os.path.join(CACHE, f'_geo_{CAR}.glb')); J0.pop('animations', None)
    for n in C.NAMES: A = C.load(n); X.write(n, J0, B0, A, np.zeros(len(A[W0])))
elif MODE == 'check':
    from scipy.spatial.transform import Rotation as R, Slerp
    bad = 0
    for n in C.NAMES:
        p = os.path.join(OUT, n + '.glb'); b = open(p, 'rb').read(); m = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + m]); B = b[28 + m:]; A = C.load(n); t = np.arange(len(A[W0])) / 30; e = ang = es = 0.; seen = 0
        def acc(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; w = dict(SCALAR=1, VEC3=3, VEC4=4)[a['type']]; return np.frombuffer(B, np.float32, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
        Q = {(c['target']['node'], c['target']['path']): J['animations'][0]['samplers'][c['sampler']] for c in J['animations'][0]['channels']}
        for i, nd in enumerate(J['nodes']):
            if nd['name'] not in A: continue
            seen += 1; M = A[nd['name']]; ln = np.linalg.norm(M[:, :3, :3], axis=1)
            def lin(path, d): s = Q.get((i, path)); return np.repeat(np.array(nd.get(path, d), float)[None], len(t), 0) if s is None else np.stack([np.interp(t, acc(s['input'])[:, 0], c) for c in acc(s['output']).T], -1)
            e = max(e, float(np.abs(lin('translation', (0, 0, 0)) - M[:, :3, 3]).max()) * 1000); es = max(es, float(np.abs(lin('scale', (1, 1, 1)) - ln).max()))
            s = Q.get((i, 'rotation')); q = R.from_quat(np.repeat(np.array(nd.get('rotation', (0, 0, 0, 1)))[None], len(t), 0)) if s is None else Slerp(acc(s['input'])[:, 0], R.from_quat(acc(s['output'])))(np.clip(t, 0, acc(s['input'])[-1, 0])); ang = max(ang, float(np.degrees((q.inv() * R.from_matrix(M[:, :3, :3] / ln[:, None])).magnitude().max())))
        ok = e < 1 and ang < .1 and es < .01 and seen == len(P0) and len(J['animations']) == 1; bad += not ok; print('ОК ' if ok else 'НЕТ', f'{WHO} {n:18s} деталей {seen}, расхождение до {e:.2f} мм, {ang:.3f}°, размер {es:.4f}; дорожек {len(Q)}, из них размера {sum(p == "scale" for _, p in Q)}; {os.path.getsize(p) / 1e6:.1f} МБ', flush=True)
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
    N = lambda *p: [n for n in P0 if n.startswith(p)]; W = N('Wheel'); JK = N('Jack', 'Pad', 'Leg'); MOVE = N('Turret', 'Feed', 'Antenna', 'Strut', 'Rail', 'Post') if CAR == 'r92' else [n for n in N('Boom', 'Tube') if 'Cap' not in n]; MS = N('Mast'); ST = [n for n in P0 if n not in W + JK + MOVE + MS + N('Lift', 'Tube')]; F = 2 * 2 * C.STEER
    if CAR == 'ms':      # M-SHORAD: башня со всем, что на ней, против корпуса и радаров; рули; рампа
        TR = N('Turret', 'Gun', 'Pod', 'Hell', 'Sight', 'Commander'); FX = N('Hull', 'Radar', 'Driver', 'Kit', 'Wire'); JOBS = [('turret_left', TR, FX, 15), ('turret_right', TR, FX, 15), ('track', TR, FX, 24), ('track', N('Pod', 'Gun', 'Hell', 'Sight'), N('Turret', 'Pod', 'Gun', 'Hell', 'Sight', 'Commander'), 24), ('hatches', N('Ramp', 'Driver', 'Commander'), FX + N('Turret', 'Wheel'), 14), ('drive_turn_left', W[:4], FX, 40), ('drive_turn_right', W[:4], FX, 40)]
    elif CAR == 'b1':      # B-1B: стойки в нишах, крыло над гондолами, ракеты и барабаны в отсеках
        GR = N('MainGear', 'Bogie', 'MainWheel', 'Brace', 'NoseGear', 'NoseWheel'); FX = N('Body', 'Nacelle', 'Canard'); WG = N('Wing', 'Flaps', 'Slats', 'Spoilers'); BD = N('Bay'); JOBS = [('takeoff', GR, FX + N('MainDoor', 'LegDoor', 'NoseDoor'), 24), ('approach', GR, FX + N('MainDoor', 'LegDoor', 'NoseDoor'), 12), ('sweep_back', WG, FX + N('Stab', 'Nozzle'), 20), ('landing', WG, FX, 40), ('takeoff', WG, FX, 60), ('launch_three', N('Msl', 'Drum'), FX + BD, 5), ('launch_salvo', N('Msl', 'Drum'), FX + BD, 20), ('taxi_left', N('NoseGear', 'NoseWheel', 'Bogie', 'MainWheel'), FX + N('NoseDoor', 'MainDoor', 'LegDoor'), 40)]
    elif CAR in 'mk':      # Искандер: створки, двери, стрелы и груз против корпуса и друг друга; колёса на полном вывороте
        RF_ = N('Roof_L', 'Roof_R', 'Grate', 'Link'); DR = N('Door', 'Flap'); AR = N('Arm', 'Cyl', 'Rod', 'Missile', 'Band', 'Can', 'Cap'); FX = N('Hull', 'Frame', 'Cab', 'Roof_Kit', 'Net'); JOBS = [(n, RF_ + DR, FX + AR, 12) for n in ('deploy_both', 'stow_after')] + [('deploy_both', DR, RF_, 12), ('deploy_both', AR, FX, 12), ('stow_after', AR, FX + RF_, 20), ('deploy_both', N('Leg'), FX + W, 12), ('drive_turn_left', W[:4], FX, 40), ('drive_turn_right', W[:4], FX, 40)]
    elif CAR == 'r92': JOBS = [('deploy_game', N('Antenna', 'Strut', 'Feed'), ST + MS, 24), ('deploy_game', JK, ST + W, 20), ('full', MOVE, ST + MS, 24)]
    else: JOBS = [('deploy_game', MOVE, ST + W + N('Lift_Cyl', 'Lift_Frame'), 24), ('deploy_game', JK, ST + W, 20), ('drive_turn_left', W[:F // 2], ST, 40), ('drive_turn_right', W[:F // 2], ST, 40)] + ([('drive_turn_left', N('Trailer', 'Tube', 'Boom'), N('T_', 'Spare') + W[:6], 30)] if CAR == 't2' else [])
    for n, G, H, step in JOBS:
        if n == 'full':      # полный круг станции в боевом положении
            k = C.blank(12., 1); k['az'] = np.linspace(0, 360, len(k['t'])); A = C.matrices(k, C_RIG) if (C_RIG := C.Rig()) else None
        else: A = C.load(n)
        L = len(A[W0]); base = {}; [base.update({q: max(c, base.get(q, 0)) for q, c in touching(A, i, G, H).items()}) for i in ((0, L - 1) if 'deploy' in n or CAR == 'b1' else (0,))]; new = {}
        for i in range(step, L - 1, step):
            for q, c in touching(A, i, G, H).items():
                if c > base.get(q, 0) * 1.3 + 4: new.setdefault(q, []).append((round(i / 30, 1), c))
        print(WHO, n, G[0], '… новых касаний:', {' × '.join(q): v[:4] + ([len(v)] if len(v) > 4 else []) for q, v in new.items()} or 'нет', flush=True)
