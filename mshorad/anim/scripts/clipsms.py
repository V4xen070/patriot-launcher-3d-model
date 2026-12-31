"""Движение M-SHORAD: матрицы всех деталей по кадрам, 30 к/с. Качение и повороты считает общий код С-400 (clips400.py) с осями «Страйкера».
python clipsms.py bake -> CACHE/clips/ms_<клип>.npz    python clipsms.py -> проверка краёв, качения, плавности, швов
Углы подъёма и независимый ход пусковой слева: фотографии DVIDS 6516520, 6612524 и ролик 774744. Темп очереди: звук ролика 978160.
Скорость башни, люков и рампы на свободных видео целиком не снята, она игровая."""
from kms import *
import clips400 as C
AX4 = (0., -1.22, -2.80, -4.02); HZ_ = .522
C.AXF, C.YWF, C.RF = AX4, 1.125, HZ_; C.STEER = 2; C.T2 = C.R92 = False; C.REAR = (AX4[2] + AX4[3]) / 2; C.CG = np.array((-2.2, 0., 1.15)); C.AX = np.array([a for a in AX4 for _ in (0, 1)]); C.SY = np.array([1, -1] * 4); C.NW = C.NF = 8; C.WR = np.full(8, HZ_); C.WY = C.SY * C.YWF
WHEELS = C.WHEELS = [f'Wheel_{"LR"[j]}{i + 1}' for i in range(4) for j in (0, 1)]; C.LAP = 13 / 30; C.V0D = 2 * math.pi * HZ_ / C.LAP; C.R_TURN = 11.; C.KIN = True      # 27 км/ч
from clips400 import blank, ramp, smooth, drive, about, rot, slew, D2, FPSC, CG
KEYS = ('taz', 'gun', 'pod', 'hell', 'saz', 'sel', 'rec', 'hatch', 'driver', 'ramp', 'gone')
YAW_V, EL_V = 45., 30.      # градусов в секунду, игровые


def rest_keys(k, **v):
    n = len(k['t']); k.update({q: np.full(n, float(v.get(q, 0.))) for q in KEYS}); return k


AIM = dict(gun=20., pod=20., hell=12.)      # поза пуска, она же в сцене Deployed


def aim(k, t0, sign=1, **to):
    """Подъём: пушка, контейнер и левая пусковая идут порознь, как на съёмке."""
    for i, q in enumerate(('gun', 'pod', 'hell')):
        a = to.get(q, AIM[q]); b = t0 + .12 * i; u = ramp(k['t'], b, b + max(.5, a / EL_V + .35), .35); k[q] = k[q] + sign * a * u
    return t0 + .24 + max(.5, max(AIM.values()) / EL_V + .35)


def turn(sign): v = 4.6; ts = 1.3; hold = math.pi / 2 * C.R_TURN / v - ts; a, b = 1., 1. + ts; c = b + hold; T = c + ts + 1.6; return rest_keys(drive(T, lambda t: v, lambda t: sign / C.R_TURN * (smooth((t - a) / ts) - smooth((t - c) / ts)))), dict(loop=False, speed=v, radius=C.R_TURN)
def clip_drive_loop(): k, i = C.clip_drive_loop(); i['speed'] = round(C.V0D, 3); return rest_keys(k), i
def clip_drive_turn_left(): return turn(1)
def clip_drive_turn_right(): return turn(-1)
def clip_brake_stop(): a, t0 = 3.4, 1.; T = C.V0D / a; return rest_keys(drive(t0 + T + 1.8, lambda t: C.V0D * (1 - min(1., max(0., (t - t0) / T))), lambda t: 0.)), dict(loop=False, speed=round(C.V0D, 3), decel=a)
def clip_idle(): k, i = C.clip_idle(); return rest_keys(k), i
def clip_turret_left(s=1): k = rest_keys(blank(90 / YAW_V + .5 + .6)); k['taz'] = slew(k['t'], .3, s * 90., YAW_V, .5); return k, dict(loop=False, speed=YAW_V)
def clip_turret_right(): return clip_turret_left(-1)
def clip_aim(): k = rest_keys(blank(2.2)); aim(k, .3); return k, dict(loop=False, note='подъём пушки, контейнера и левой пусковой перед стрельбой')
def clip_stow(): k = rest_keys(blank(2.2), **AIM); aim(k, .3, -1); return k, dict(loop=False, note='aim в обратную сторону')


def clip_track():
    """Показ башни: поворот к цели, подъём, сопровождение, возврат. Прицел ведёт цель чуть раньше башни."""
    k = rest_keys(blank(11.)); t = k['t']; Y = np.interp(t, (0, .4, 11), (0, 0, 0)); A = slew(t, .5, 62., YAW_V, .5); B = slew(t, 2.6, -96., 26., .7); D = slew(t, 8.0, 34., YAW_V, .5); k['taz'] = A + B + D
    up = ramp(t, 1.0, 2.3, .3) - ramp(t, 8.3, 9.8, .3); w = 5. * np.sin((t - 2.6) * .9) * smooth((t - 2.6) / .8) * (1 - smooth((t - 7.4) / .8)); k['gun'] = 24 * up + w; k['pod'] = 22 * up + w; k['hell'] = 30 * (ramp(t, 1.4, 2.9, .3) - ramp(t, 8.4, 10.1, .3)); k['saz'] = np.gradient(gauss(k['taz'], 6), t) * .14; k['sel'] = 9 * up + .4 * w; return k, dict(loop=False, note='поворот к цели, сопровождение, возврат')


def clip_search(): a = 120 / 30. + .5; k = rest_keys(blank(round(2 * (a + .3) * FPSC) / FPSC)); t = k['t']; k['taz'] = -60 + slew(t, .15, 120., 30., .5) + slew(t, .45 + a, -120., 30., .5); k['gun'][:] = k['pod'][:] = 8.; k['hell'][:] = 8.; k['saz'] = 14 * np.sin(2 * math.pi * t / t[-1] * 3); return k, dict(loop=True, speed=30.)


SHOTS = [.5 + i * 60. / GUN['rpm'] for i in range(5)] + [2.9 + i * 60. / GUN['rpm'] for i in range(5)]
def recoil(t, shots=SHOTS):
    """Откат ствола: назад за два кадра, обратно за 0,14 с; к/с низкие, поэтому берётся наибольшее за кадр."""
    y = np.zeros(len(t))
    for s in shots: q = np.asarray(t)[:, None] - s + np.linspace(-1 / FPSC, 0, 9)[None] + 1 / FPSC; y = np.maximum(y, np.where(q < 0, 0, np.where(q < .02, q / .02, np.exp(-np.maximum(q - .02, 0) / .05))).max(1))
    return y * GUN['recoil']


def clip_fire_gun(): k = rest_keys(blank(5.2), **AIM); t = k['t']; k['rec'] = recoil(t); r = k['rec'] / GUN['recoil']; k['pitch'] = -.10 * gauss(r, 1.2); k['gun'] = k['gun'] + .22 * gauss(r, 1.); return k, dict(loop=False, note='две очереди по 5 выстрелов', shots=[round(s, 3) for s in SHOTS])
def clip_hatches(): k = rest_keys(blank(4.4)); t = k['t']; k['driver'] = ramp(t, .3, 1.5, .3); k['hatch'] = ramp(t, .6, 1.9, .3); k['ramp'] = ramp(t, .8, 3.9, .15); return k, dict(loop=False, note='люки водителя и командира, кормовая рампа')
def clip_hatches_close(): k, i = clip_hatches(); return dict(t=k['t'], **{q: v[::-1].copy() for q, v in k.items() if q != 't'}), dict(loop=False, note='hatches в обратную сторону')
def gauss(x, s): from scipy.ndimage import gaussian_filter1d; return gaussian_filter1d(np.asarray(x, float), s, mode='nearest')


NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'idle', 'turret_left', 'turret_right', 'track', 'search', 'aim', 'stow', 'fire_gun', 'hatches', 'hatches_close']; COMBAT = ('stow', 'fire_gun')
def get(n): return globals()['clip_' + n]()


class Rig:
    """Детали модели без карт: модуль машины ставит их в позу, отсюда читаются матрицы, поэтому шарниры те же, что в модели."""
    def __init__(s):
        sys.path[:0] = [os.path.join(ROOT, q, 'scripts') for q in ('mshorad', 's400', 's300')]; import bpy, lib; bpy.ops.wm.read_factory_settings(use_empty=True); lib.PARTS.clear(); lib.LITE = True; import mshorad; s.m = mshorad; s.m.build(); s.o = lib.finish(); s.m.place(s.o); s.b = bpy; s.P = s.at(np.zeros(len(KEYS)))

    def at(s, u): d = dict(zip(KEYS, map(float, u))); s.m.pose(s.o, yaw=d['taz'], gun=d['gun'], pod=d['pod'], hell=d['hell'], sight=(d['saz'], d['sel']), recoil=d['rec'], hatch=d['hatch'], driver=d['driver'], ramp=d['ramp']); return {n: np.array(x.matrix_world) for n, x in s.o.items()}


def matrices(k, rig):
    n = len(k['t']); U, ix = np.unique(np.round(np.column_stack([k[q] for q in KEYS]), 6), axis=0, return_inverse=True); ix = ix.ravel(); FR_ = [rig.at(u) for u in U]; L = {o: np.stack([f[o] for f in FR_])[ix] for o in rig.P}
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
    P = rest(); bad = 0; D = load('aim')
    for nm in NAMES:
        k, info = get(nm); A = load(nm); slip = side = 0.
        if nm.startswith(('drive_t', 'brake')):
            for j, w in enumerate(WHEELS):
                c = A[w][:, :3, 3]; d = np.diff(c, axis=0); h = k['yaw'] * D2 + k['steer'][:, j]; h = (h[1:] + h[:-1]) / 2; s = d[:, 0] * np.cos(h) + d[:, 1] * np.sin(h); slip = max(slip, np.abs(s - np.diff(k['roll'][:, j]) * C.WR[j]).max() * 1000); side = max(side, np.abs(-d[:, 0] * np.sin(h) + d[:, 1] * np.cos(h)).max() * 1000 if j < 4 else 0)
        q = [o for o in P if o not in WHEELS and o != 'GunBarrel']; jump = max((np.abs(np.diff(A[o][:, :3, 3], 2, axis=0)).max() * FPSC ** 2, o) for o in q); loop = max(np.abs(A[o][0] - A[o][-1]).max() for o in q) if info['loop'] else 0
        e0 = 0. if nm in ('idle', 'drive_loop', 'search', 'hatches_close') else max(np.abs(A[o][0] - (D[o][-1] if nm in COMBAT else P[o])).max() for o in q); e1 = max(np.abs(A[o][-1] - (D[o][-1] if nm == 'fire_gun' else P[o])).max() for o in q) if nm in ('stow', 'track', 'hatches_close', 'fire_gun') else 0.; low = min(float(A[o][:, 2, 3].min()) for o in q)
        ok = slip < 2 and side < 2 and loop < 1e-3 and max(e0, e1) < 2e-3 and jump[0] < 22; bad += not ok; print('ОК ' if ok else 'НЕТ', f'{nm:17s}{k["t"][-1]:6.2f} с  скольжение до {slip:.2f} / вбок {side:.2f} мм  ускорение до {jump[0]:.1f} м/с² ({jump[1]})  шов {loop * 1000:.2f} мм  края {e0 * 1000:.2f} / {e1 * 1000:.2f} мм')
    return bad


if __name__ == '__main__': bake() if sys.argv[1:] == ['bake'] else sys.exit(bool(check()))
