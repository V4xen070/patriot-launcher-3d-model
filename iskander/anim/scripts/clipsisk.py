"""Движение «Искандера»: матрицы всех деталей по кадрам, 30 к/с. CAR=m | k. Езда и повороты общие с С-400 (clips400.py, то же шасси).
python clipsisk.py bake -> CACHE/clips/<машина>_<клип>.npz    python clipsisk.py -> проверка краёв, качения, плавности, швов
Темп по видео: подъём К 5,7°/с (Капустин Яр, 90° за 16 с), М 4,7-6,5°/с; стрела К после пуска опускается 7,7°/с (ролик Р-500). Игровое развёртывание ускорено в 3 раза.
Ход крыши, дверей и опор на свободных видео целиком не снят: крайние положения с фотографий, темп игровой."""
from kisk import *
import clips400 as C
from clips400 import blank, ramp, smooth, drive, turn, about, rot, D2, FPSC, CG, WHEELS
KEYS = ('legs', 'roofL', 'roofR', 'doorL', 'doorR', 'aL', 'aR', 'sL', 'sR', 'cL', 'cR'); RATE, DOWN, FAST = 90 / 16., 7.7, 3.; COVER = 118.


def rest_keys(k, on=0., gone=0.):
    """Дополнительные дорожки: опоры, створки крыши, двери, стрелы (доля от 90°), сдвиг контейнера вниз, крышка."""
    n = len(k['t']); v = dict(legs=on, roofL=on, roofR=0., doorL=on, doorR=0., aL=on, aR=0., sL=on, sR=0., cL=0., cR=0.); k.update({q: np.full(n, float(v[q])) for q in KEYS}); return k


def raise_(k, side, t0, a, fast=FAST):
    """Крыша и дверь, затем подъём и у К опускание контейнера на упор. Возвращает время конца."""
    t = k['t']; T = 90 / RATE / fast; k['roof' + side] = ramp(t, t0, t0 + 1.7, .25); k['door' + side] = ramp(t, t0 + .35, t0 + 2.3, .20); t1 = t0 + 1.9; k['a' + side] = ramp(t, t1, t1 + T, .10)
    if not MM: k['s' + side] = ramp(t, t1 + T + .15, t1 + T + .75, .3)
    return t1 + T + (0 if MM else .75)


def lower(k, side, t0, fast=FAST):
    """Обратно: контейнер вверх по стреле, стрела вниз, дверь и крыша закрываются."""
    t = k['t']; T = 90 / RATE / fast; s = 0 if MM else .6; k['s' + side] = 1 - ramp(t, t0, t0 + .5, .3) if s else k['s' + side]; k['a' + side] = 1 - ramp(t, t0 + s, t0 + s + T, .10); t1 = t0 + s + T; k['door' + side] = 1 - ramp(t, t1 + .05, t1 + 2.0, .20); k['roof' + side] = 1 - ramp(t, t1 + .5, t1 + 2.3, .25); return t1 + 2.3


def clip_deploy_game(): k = rest_keys(blank(10.4 if MM else 11.2)); k['legs'] = ramp(k['t'], .3, 1.5, .2); raise_(k, 'L', 1.0, 'L'); return k, dict(loop=False, note='опоры, левая створка крыши и дверь, подъём левой стрелы; подъём ускорен в 3 раза против видео')
def clip_deploy_both(): k = rest_keys(blank(11.4 if MM else 12.2)); k['legs'] = ramp(k['t'], .3, 1.5, .2); raise_(k, 'L', 1.0, 'L'); raise_(k, 'R', 1.9, 'R'); return k, dict(loop=False, note='обе стрелы, правая начинает на 0,9 с позже')
def clip_stow_game(): k = rest_keys(blank(10.4 if MM else 11.2), 1.); e = lower(k, 'L', .4); k['legs'] = 1 - ramp(k['t'], e - .4, e + .8, .2); return k, dict(loop=False, note='deploy_game в обратном порядке')


def clip_stow_after():
    """После пуска: у К стрела с пустым контейнером опускается с темпом из ролика 7,7°/с, крышка закрывается по дороге; у М пустая стрела, темп тот же."""
    k = rest_keys(blank(17.2), 1.); t = k['t']; f = DOWN / RATE; k['cL'][:] = 0. if MM else 1.; e = lower(k, 'L', .4, f); k['cL'] = k['cL'] * (1 - ramp(t, 3., 5., .2)); k['legs'] = 1 - ramp(t, e - .4, e + .8, .2); return k, dict(loop=False, gone='L', note='после пуска, стрела пустая; темп опускания с видео')


def clip_cap_open(): k = rest_keys(blank(1.4), 1.); k['cL'] = ramp(k['t'], .15, 1.05, .25); return k, dict(loop=False, note='крышка контейнера откидывается перед пуском')
def clip_idle(): k, i = C.clip_idle(); k['slide'][:] = 0; return rest_keys(k, 1.), i


def wrap(f):
    def g(): k, i = f(); return rest_keys(k), i
    return g


NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'deploy_game', 'deploy_both', 'stow_game', 'stow_after', 'idle'] + ([] if MM else ['cap_open'])
F = dict(drive_loop=wrap(C.clip_drive_loop), drive_turn_left=wrap(C.clip_drive_turn_left), drive_turn_right=wrap(C.clip_drive_turn_right), brake_stop=wrap(C.clip_brake_stop)); F.update({n: globals()['clip_' + n] for n in NAMES if n not in F})
def get(n): return F[n]()


class Rig:
    """Детали модели без карт: модуль машины ставит их в позу, отсюда читаются матрицы, поэтому шарниры те же, что в модели."""
    def __init__(s):
        sys.path[:0] = [os.path.join(ROOT, q, 'scripts') for q in ('iskander', 's400', 's300')]; import bpy, lib, importlib; from mathutils import Matrix; bpy.ops.wm.read_factory_settings(use_empty=True); lib.PARTS.clear(); lib.LITE = True; s.m = importlib.import_module('isk_' + CAR); s.m.build(); o = lib.finish(); __import__('mzkt').wheels(o)
        s.m.pose(o, 0.); bpy.context.view_layer.update(); s.P = {n: np.array(x.matrix_world) for n, x in o.items()}; s.o = {n: type('D', (), {})() for n in o}
        for n, x in s.o.items(): x.matrix_world = Matrix(s.P[n].tolist())

    def at(s, u):
        d = dict(zip(KEYS, map(float, u))); s.m.pose_body(s.o, (d['roofL'], d['roofR']), (d['doorL'], d['doorR']), d['legs']); s.m.pose_arms(s.o, (math.pi / 2 * d['aL'], math.pi / 2 * d['aR']), (0., 0.) if MM else (.30 * d['sL'], .30 * d['sR']), (d['cL'], d['cR'])); return {n: np.array(x.matrix_world) for n, x in s.o.items()}


def matrices(k, rig):
    n = len(k['t']); U, ix = np.unique(np.round(np.column_stack([k[q] for q in KEYS]), 7), axis=0, return_inverse=True); ix = ix.ravel(); FR_ = [rig.at(u) for u in U]; L = {o: np.stack([f[o] for f in FR_])[ix] for o in rig.P}
    root = about(rot('z', k['yaw'] * D2), np.zeros(3), np.stack((k['x'], k['y'], np.zeros(n)), -1)); body = about(rot('y', k['pitch'] * D2) @ rot('x', k['lean'] * D2), CG, np.stack((np.zeros(n), np.zeros(n), k['z']), -1)); A = {}
    for o, M in L.items():
        if o in WHEELS: j = WHEELS.index(o); c = rig.P[o][:3, 3]; A[o] = root @ about(rot('z', k['steer'][:, j]) @ rot('y', k['roll'][:, j]), c) @ rig.P[o]
        else: A[o] = root @ body @ M
    return A


def bake():
    rig = Rig(); np.savez(os.path.join(C.OUT, CAR + '_rest.npz'), **rig.P)
    for n in NAMES: k, i = get(n); A = matrices(k, rig); np.savez(os.path.join(C.OUT, f'{CAR}_{n}.npz'), **{'M:' + o: m.astype(np.float32) for o, m in A.items()}); print(CAR, n, len(k['t']), 'кадров', flush=True)


load, rest = C.load, C.rest


def check():
    P = rest(); bad = 0; D = load('deploy_game')
    for nm in NAMES:
        k, info = get(nm); A = load(nm); slip = side = 0.
        if nm.startswith(('drive_t', 'brake')):
            for j, w in enumerate(WHEELS):
                c = A[w][:, :3, 3]; d = np.diff(c, axis=0); h = k['yaw'] * D2 + k['steer'][:, j]; h = (h[1:] + h[:-1]) / 2; s = d[:, 0] * np.cos(h) + d[:, 1] * np.sin(h); slip = max(slip, np.abs(s - np.diff(k['roll'][:, j]) * C.WR[j]).max() * 1000); side = max(side, np.abs(-d[:, 0] * np.sin(h) + d[:, 1] * np.cos(h)).max() * 1000 if j < 2 * C.STEER else 0)
        q = [o for o in P if o not in WHEELS]; jump = max((np.abs(np.diff(A[o][:, :3, 3], 2, axis=0)).max() * FPSC ** 2, o) for o in q); loop = max(np.abs(A[o][0] - A[o][-1]).max() for o in q) if info['loop'] else 0
        start = (lambda o: load('cap_open')[o][-1] if nm == 'stow_after' and not MM else D[o][-1]) if nm in ('stow_game', 'stow_after', 'cap_open') else (lambda o: P[o]); e0 = 0. if nm in ('idle', 'drive_loop') else max(np.abs(A[o][0] - start(o)).max() for o in q); e1 = max(np.abs(A[o][-1] - P[o]).max() for o in q) if nm.startswith('stow') else 0.; low = min(float(A[o][:, 2, 3].min()) for o in q)
        ok = slip < 2 and side < 2 and loop < 1e-3 and max(e0, e1) < 2e-3 and jump[0] < 14; bad += not ok; print('ОК ' if ok else 'НЕТ', f'{nm:17s}{k["t"][-1]:6.2f} с  скольжение до {slip:.2f} / вбок {side:.2f} мм  ускорение до {jump[0]:.1f} м/с² ({jump[1]})  шов {loop * 1000:.2f} мм  края {e0 * 1000:.2f} / {e1 * 1000:.2f} мм  ниже всего {low:.3f}')
    return bad


if __name__ == '__main__': bake() if sys.argv[1:] == ['bake'] else sys.exit(bool(check()))
