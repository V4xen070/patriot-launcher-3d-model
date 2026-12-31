"""Движение ADATS: матрицы всех деталей по кадрам, 30 к/с. Гусеничный ход: у бортов своя скорость, катки катятся без проскальзывания, звёздочка ведёт звенья зуб в зуб.
python clipsad.py bake -> CACHE/clips/ad_<клип>.npz    python clipsad.py -> проверка краёв, качения, плавности, швов
Поднятые пакеты: фотография White Sands, https://commons.wikimedia.org/wiki/File:Adats_01.jpg . Видео работающей машины со свободной лицензией не нашлось, поэтому скорости башни, антенны и подъёма игровые."""
from kad import *
import clips400 as C
sys.path[:0] = [os.path.join(ROOT, q, 'scripts') for q in ('adats', 'mshorad', 's400', 's300')]
import bhull, bgear as G; from adats import *; import adats as MODEL, lib
from clips400 import ramp, smooth, about, rot, slew, D2, FPSC, spring
BELT = G.Belt(); PITCH = BELT.pitch; WHEELS = [G.nm(k, s) for k in G.KINDS for s in (1, -1)]; XC = (G.AX[0] + G.AX[5]) / 2; CG = np.array((-2.2, 0., 1.25)); TRK = ('ADATS_Track_L', 'ADATS_Track_R')
C.LAP = 13 / 30; LAPN = 21; C.V0D = LAPN * PITCH / C.LAP; C.YWF = G.TY; C.CG = CG      # петля езды: ровно 21 звено, 27 км/ч
KEYS = ('taz', 'lift', 'gun', 'eye', 'radar', 'rec', 'ramp', 'driver')
YAW_V, EL_V, RAD_V = 45., 26., 180.      # градусов в секунду, игровые
AIM = dict(lift=24., gun=16., eye=14.)


def blank(T, **v):
    n = int(round(T * FPSC)) + 1; k = dict(t=np.arange(n) / FPSC); k.update({a: np.zeros(n) for a in ('x', 'y', 'yaw', 'z', 'pitch', 'lean', 'left', 'right')}); k.update({q: np.full(n, float(v.get(q, 0.))) for q in KEYS}); return k


def drive(T, v, w, sub=40):
    """Гусеничный ход. v(t) м/с, w(t) рад/с, плюс влево. Машина крутится вокруг середины опорной поверхности."""
    k = blank(T); n = len(k['t']); px, py, a, L, R = XC, 0., 0., 0., 0.; dt = 1 / FPSC / sub; acc, lat = np.zeros(n), np.zeros(n)
    for i in range(n):
        t = k['t'][i]; k['x'][i], k['y'][i], k['yaw'][i], k['left'][i], k['right'][i] = px - XC * math.cos(a), py - XC * math.sin(a), a / D2, L, R; acc[i] = (v(t + .01) - v(t - .01)) / .02; lat[i] = v(t) * w(t)
        for q in range(sub): s = t + (q + .5) * dt; V_, w_ = float(v(s)), float(w(s)); px += V_ * math.cos(a + w_ * dt / 2) * dt; py += V_ * math.sin(a + w_ * dt / 2) * dt; a += w_ * dt; L += (V_ - w_ * G.TY) * dt; R += (V_ + w_ * G.TY) * dt
    k['pitch'] = spring(-acc * .30, 1 / FPSC); k['lean'] = spring(lat * .40, 1 / FPSC); return k


R_TURN = 9.
def turn(sign): v = 4.6; ts = 1.2; hold = math.pi / 2 * R_TURN / v - ts; a, b = 1., 1. + ts; c = b + hold; T = c + ts + 1.4; return drive(T, lambda t: v, lambda t: sign * v / R_TURN * (smooth((t - a) / ts) - smooth((t - c) / ts))), dict(loop=False, speed=v, radius=R_TURN)
def clip_drive_turn_left(): return turn(1)
def clip_drive_turn_right(): return turn(-1)
def pivot(sign):
    w = math.radians(38.); ts = .7; hold = math.pi / 2 / w - ts; a, b = .4, .4 + ts; c = b + hold; k = drive(c + ts + .9, lambda t: 0., lambda t: sign * w * (smooth((t - a) / ts) - smooth((t - c) / ts))); q = np.abs(np.gradient(k['yaw'], k['t'])) / 38.; k['pitch'] = k['pitch'] + .10 * q * np.sin(2 * math.pi * 4.1 * k['t']); k['lean'] = k['lean'] + .12 * q * np.sin(2 * math.pi * 3.3 * k['t'] + 1); return k, dict(loop=False, speed=38., note='гусеницы идут навстречу друг другу')
def clip_pivot_left(): return pivot(1)
def clip_pivot_right(): return pivot(-1)
def clip_brake_stop(): a, t0 = 3.4, 1.; T = C.V0D / a; return drive(t0 + T + 1.8, lambda t: C.V0D * (1 - min(1., max(0., (t - t0) / T))), lambda t: 0.), dict(loop=False, speed=round(C.V0D, 3), decel=a)


def clip_drive_loop():
    k = blank(C.LAP); a = 2 * math.pi * k['t'] / C.LAP; k['left'] = k['right'] = k['t'] * C.V0D; k['z'] = .008 * np.sin(a) + .004 * np.sin(2 * a + 1); k['pitch'] = .14 * np.sin(a + .8) + .05 * np.sin(2 * a); k['lean'] = .06 * np.sin(a + 2.1); return k, dict(loop=True, speed=round(C.V0D, 3), note=f'машина стоит в нуле, игра двигает её сама; скорость проигрывания = скорость машины / {C.V0D:.2f}')


def clip_idle(): k = blank(4.); t = k['t']; w = 2 * math.pi / 4; k['z'] = .0007 * np.sin(w * 37 * t) + .0004 * np.sin(w * 23 * t + 1); k['pitch'] = .010 * np.sin(w * 29 * t + .5); k['lean'] = .016 * np.sin(w * 31 * t); return k, dict(loop=True)
def clip_radar(): k = blank(2.); k['radar'] = k['t'] * RAD_V; return k, dict(loop=True, speed=RAD_V, note='антенна делает полный оборот за 2 с')
def clip_turret_left(s=1): k = blank(90 / YAW_V + 1.1); k['taz'] = slew(k['t'], .3, s * 90., YAW_V, .5); return k, dict(loop=False, speed=YAW_V)
def clip_turret_right(): return clip_turret_left(-1)


def aim(k, t0, sign=1):
    for i, (q, a) in enumerate(AIM.items()): b = t0 + .10 * i; k[q] = k[q] + sign * a * ramp(k['t'], b, b + max(.5, a / EL_V + .35), .35)


def clip_aim(): k = blank(2.); aim(k, .3); return k, dict(loop=False, note='подъём пакетов, пушки и прицельной головки')
def clip_stow(): k = blank(2., **AIM); aim(k, .3, -1); return k, dict(loop=False, note='aim в обратную сторону')


def clip_track():
    """Показ башни: антенна крутится, башня поворачивается к цели, пакеты и пушка поднимаются, сопровождение, возврат. Головка ведёт цель чуть раньше пакетов."""
    k = blank(12.); t = k['t']; k['radar'] = t * RAD_V; k['taz'] = slew(t, .9, 62., YAW_V, .5) + slew(t, 3.2, -98., 26., .7) + slew(t, 9., 36., YAW_V, .5); up = ramp(t, 1.7, 3.1, .3) - ramp(t, 9.4, 11., .3); w = 5. * np.sin((t - 3.3) * .85) * smooth((t - 3.3) / .8) * (1 - smooth((t - 8.4) / .8))
    k['lift'] = 26 * up + w; k['gun'] = 18 * (ramp(t, 2.0, 3.3, .3) - ramp(t, 9.4, 10.9, .3)) + w; k['eye'] = 20 * (ramp(t, 1.1, 2.0, .3) - ramp(t, 9.6, 10.9, .3)) + np.roll(w, -3) * 1.1; return k, dict(loop=False, note='антенна, поворот к цели, сопровождение, возврат')


def clip_search(): a = 120 / 30. + .5; k = blank(round(2 * (a + .3) * FPSC) / FPSC); t = k['t']; T = t[-1]; k['taz'] = -60 + slew(t, .15, 120., 30., .5) + slew(t, .45 + a, -120., 30., .5); k['lift'][:] = 9.; k['gun'][:] = 7.; k['eye'] = 9 + 5 * np.sin(2 * math.pi * t / T * 4); k['radar'] = 360. * round(RAD_V * T / 360) * t / T; return k, dict(loop=True, speed=30.)


SHOTS = [.5 + i * 60. / GUN['rpm'] for i in range(5)] + [2.9 + i * 60. / GUN['rpm'] for i in range(5)]
def recoil(t, shots=SHOTS):
    """Откат ствола: назад за два кадра, обратно за 0,14 с; к/с низкие, поэтому берётся наибольшее за кадр."""
    y = np.zeros(len(t))
    for s in shots: q = np.asarray(t)[:, None] - s + np.linspace(-1 / FPSC, 0, 9)[None] + 1 / FPSC; y = np.maximum(y, np.where(q < 0, 0, np.where(q < .02, q / .02, np.exp(-np.maximum(q - .02, 0) / .05))).max(1))
    return y * GUN['recoil']


def clip_fire_gun(): k = blank(5.2, **AIM); t = k['t']; k['rec'] = recoil(t); r = k['rec'] / GUN['recoil']; k['pitch'] = -.06 * gauss(r, 1.2); k['gun'] = k['gun'] + .20 * gauss(r, 1.); return k, dict(loop=False, note='две очереди по 5 выстрелов', shots=[round(s, 3) for s in SHOTS])
def clip_hatches(): k = blank(4.4); t = k['t']; k['driver'] = ramp(t, .3, 1.2, .3); k['ramp'] = ramp(t, .6, 3.9, .15); return k, dict(loop=False, note='крышка водителя приоткрывается, кормовая аппарель ложится на землю')
def clip_hatches_close(): k, i = clip_hatches(); return dict(t=k['t'], **{q: v[::-1].copy() for q, v in k.items() if q != 't'}), dict(loop=False, note='hatches в обратную сторону')
def gauss(x, s): from scipy.ndimage import gaussian_filter1d; return gaussian_filter1d(np.asarray(x, float), s, mode='nearest')


NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'pivot_left', 'pivot_right', 'brake_stop', 'idle', 'radar', 'turret_left', 'turret_right', 'track', 'search', 'aim', 'stow', 'fire_gun', 'hatches', 'hatches_close']; COMBAT = ('stow', 'fire_gun')
def get(n): return globals()['clip_' + n]()


class Rig:
    """Детали модели без карт: модуль машины ставит их в позу, отсюда читаются матрицы, поэтому шарниры те же, что в модели."""
    def __init__(s):
        import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); lib.PARTS.clear(); lib.LITE = True; MODEL.build(); s.o = lib.finish(); MODEL.place(s.o); s.b = bpy
        for q in 'LR': s.o['ADATS_Track_' + q] = s.o.pop('Track_' + q)
        s.P = s.at(np.zeros(len(KEYS)))

    def at(s, u): d = dict(zip(KEYS, map(float, u))); MODEL.pose(s.o, yaw=d['taz'], lift=d['lift'], gun=d['gun'], eye=d['eye'], radar=d['radar'], recoil=d['rec'], ramp=d['ramp'], driver=d['driver']); return {n: np.array(x.matrix_world) for n, x in s.o.items()}


def root_body(k):
    n = len(k['t']); root = about(rot('z', k['yaw'] * D2), np.zeros(3), np.stack((k['x'], k['y'], np.zeros(n)), -1)); return root, about(rot('y', k['pitch'] * D2) @ rot('x', k['lean'] * D2), CG, np.stack((np.zeros(n), np.zeros(n), k['z']), -1))


def matrices(k, rig):
    U, ix = np.unique(np.round(np.column_stack([k[q] for q in KEYS]), 6), axis=0, return_inverse=True); ix = ix.ravel(); F = [rig.at(u) for u in U]; L = {o: np.stack([f[o] for f in F])[ix] for o in rig.P}; root, body = root_body(k); A = {}
    for o, M_ in L.items():
        if o in WHEELS:
            j = WHEELS.index(o); kd, s = G.KINDS[j // 2], (1, -1)[j % 2]; d = k['left' if s > 0 else 'right']; r = G.wheel_r(kd); B = body if kd[0] != 'RoadWheel' else np.eye(4); A[o] = root @ B @ np.stack([np.array(G.wheel_m(kd, s, float(q))) for q in d]) if r else None
        elif o in TRK: A[o] = root @ np.broadcast_to(rig.P[o], (len(root), 4, 4))
        else: A[o] = root @ body @ M_
    return A


def links(k):
    """Звенья обеих гусениц для роликов: имя -> матрицы по кадрам. Верхняя ветвь ходит вместе с корпусом, нижняя лежит на земле."""
    root, body = root_body(k); O = {}; n = len(root)
    for s, q, d in ((1, 'L', k['left']), (-1, 'R', k['right'])):
        base = np.floor(d / PITCH); F = np.stack([np.array([np.array(m) for m in BELT.frames(s, float(e))]) for e in d - base * PITCH]); N = F.shape[1]; w = smooth((F[:, :, 2, 3] - .10) / .5)[..., None, None]; F = F * (1 - w) + (body[:, None] @ F) * w; F = root[:, None] @ F
        for i in range(N): O[f'Link_{q}{i:02d}'] = F[np.arange(n), (i - base.astype(int)) % N]      # звено едет дальше, а не прыгает назад каждый шаг
    return O


def bake():
    rig = Rig(); np.savez(os.path.join(C.OUT, CAR + '_rest.npz'), **rig.P)
    for n in NAMES: k, i = get(n); A = matrices(k, rig); np.savez(os.path.join(C.OUT, f'{CAR}_{n}.npz'), **{'M:' + o: m.astype(np.float32) for o, m in A.items()}); print(CAR, n, len(k['t']), 'кадров', flush=True)


load, rest = C.load, C.rest


def check():
    P = rest(); bad = 0; D = load('aim'); print('звеньев', BELT.N, 'шаг', round(PITCH, 5), 'скорость петли', round(C.V0D, 3))
    for nm in NAMES:
        k, info = get(nm); A = load(nm); slip = 0.; t = k['t']
        if nm.startswith(('drive_t', 'brake', 'pivot')):      # путь гусеницы против пути земли под её серединой
            for s, q in ((1, 'left'), (-1, 'right')): c = A['ADATS_Track_L'] @ np.array((XC, s * G.TY, 0, 1.)); d = np.diff(c[:, :3], axis=0); h = np.radians(k['yaw']); h = (h[1:] + h[:-1]) / 2; slip = max(slip, np.abs(d[:, 0] * np.cos(h) + d[:, 1] * np.sin(h) - np.diff(k[q])).max() * 1000)
        q = [o for o in P if o not in WHEELS and o not in ('Barrel', 'Radar')]; jump = max((np.abs(np.diff(A[o][:, :3, 3], 2, axis=0)).max() * FPSC ** 2, o) for o in q); loop = 0.
        if info['loop']: loop = max(np.abs(A[o][0] - A[o][-1]).max() for o in q + ['Radar'])
        if nm == 'drive_loop':      # катки: поворот за петлю кратен шагу рисунка (10 гаек, 11 зубьев, 6 окон)
            for kd, st in (('RoadWheel', 10), ('Sprocket', 11), ('Idler', 6)): x = k['left'][-1] / G.wheel_r((kd, 0)) / (2 * math.pi / st); print('   ', kd, 'за петлю шагов рисунка', round(x, 3))
        z = [o for o in q if o not in TRK]; e0 = 0. if nm in ('idle', 'drive_loop', 'search', 'hatches_close') else max(np.abs(A[o][0] - (D[o][-1] if nm in COMBAT else P[o])).max() for o in z); e1 = max(np.abs(A[o][-1] - (D[o][-1] if nm == 'fire_gun' else P[o])).max() for o in z) if nm in ('stow', 'track', 'hatches_close', 'fire_gun') else 0.
        ok = slip < 2 and loop < 1e-3 and max(e0, e1) < 2e-3 and jump[0] < 22; bad += not ok; print('ОК ' if ok else 'НЕТ', f'{nm:17s}{t[-1]:6.2f} с  скольжение до {slip:.2f} мм  ускорение до {jump[0]:.1f} м/с² ({jump[1]})  шов {loop * 1000:.2f} мм  края {e0 * 1000:.2f} / {e1 * 1000:.2f} мм')
    return bad


if __name__ == '__main__': bake() if sys.argv[1:] == ['bake'] else sys.exit(bool(check()))
