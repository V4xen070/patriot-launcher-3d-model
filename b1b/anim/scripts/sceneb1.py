"""Планы роликов B-1B: путь самолёта и ракет, камеры, свет форсажа, дым из-под колёс при касании. Клипы стоят на месте, путь добавляется здесь так же, как в игре.
Скорости и дальности кадра подобраны на глаз для ролика: это постановка, не расчёт полёта."""
from kb1 import *
import clipsb1 as K, clips400 as C, functools
az, el = math.radians(-118), math.radians(37); SUN = (math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)); NF = 24; OCC = 32.; ALT = 2620.; SWAP = .6; FAR = np.eye(4); FAR[2, 3] = -5000.; s_ = K.smooth
TO, LD = K.TO, K.LD


def look(o, a, roll=0.): o = np.asarray(o, float); f = np.asarray(a, float) - o; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.)); r /= np.linalg.norm(r); u = np.cross(r, f); c, s = math.cos(roll), math.sin(roll); return o, np.column_stack((r * c + u * s, u * c - r * s, f))


@functools.lru_cache(None)
def clip(n): k, i = K.get(n); return k


@functools.lru_cache(None)
def path(s):
    """Путь начала координат модели по кадрам: x, y, z, курс (рад)."""
    q = SHOTS[s]; k = clip(q['clip']); t = k['t']; n = len(t); o = np.zeros(n); v = q.get('v'); V = k['v'] if v is None else np.full(n, float(v)); x = np.concatenate(([0], np.cumsum((V[1:] + V[:-1]) / 2))) / 30 if q['mode'] != 2 else o; z = k['h'] if q['mode'] == 1 and v is None else o + q.get('z', ALT if q['mode'] == 0 else 0.); psi = o
    if 'rate' in q: psi = np.cumsum(k['lean'] / np.abs(k['lean']).max()) / 30 * math.radians(q['rate']); x, y = np.cumsum(np.cos(psi) * V) / 30, np.cumsum(np.sin(psi) * V) / 30
    else: y = o
    if q['clip'] == 'approach': z = 96 - 4.2 * t
    return np.stack((x + q.get('x0', 0.), y, z, psi), -1)


def at(s, f): p = path(s); i = np.arange(len(p)); return np.array([np.interp(f, i, p[:, j]) for j in range(4)])
def body(s, f): k = clip(SHOTS[s]['clip']); p = at(s, f); i = np.arange(len(k['t'])); x, y, a = (np.interp(f, i, k[q]) for q in ('x', 'y', 'yaw')); return p[:3] + (x, y, 0), p[3] + math.radians(a)


def free(u, i, n):
    """Ракета после сброса относительно точки сброса, летящей вместе с самолётом: проваливается, выравнивается и уходит вперёд. Просто красивая дуга для игры."""
    q = np.clip(u - .42, 0, 1.2); g = np.clip(u - 1.4, 0, None); side = ((i % 3) - 1) * 1. + ((i // 3) % 3 - 1) * .35; x = -.45 * q * q + 7.5 * g * g / (1 + .22 * g); y = .12 * q * (1, -1)[i % 2] + side * 2.3 * g * g / (1 + .30 * g) * (n > 3); a = np.minimum(u, 1.1); z = -(K.PUSH * a + .5 * K.FALL * a * a) - 12.2 * .85 * (1 - np.exp(-np.clip(u - 1.1, 0, None) / .85)); return np.stack((x, y, z), -1)


@functools.lru_cache(None)
def _track(s, i):
    """Мировой путь ракеты i по кадрам после сброса и её повороты."""
    q = SHOTS[s]; k = clip(q['clip']); t0, b, j = k['drop'][i]; A = C.load(q['clip'])[f'Msl_{b}{j}']; f0 = int(round(t0 * 30)); p = path(s); V = (p[1, :3] - p[0, :3]) * 30; t = k['t']; u = np.clip(t - t0, 0, None); w = A[f0][:3, 3] + p[f0, :3] + V * (t - t0)[:, None] + free(u, i, len(k['drop'])); return f0, u, w


def world(s, M0):
    q = SHOTS[s]; k = clip(q['clip']); A = C.load(q['clip']); p = path(s); n = len(p); N = sorted(A); W = np.tile(np.eye(4), (n, 1, 1)); c, e = np.cos(p[:, 3]), np.sin(p[:, 3]); W[:, 0, 0], W[:, 0, 1], W[:, 1, 0], W[:, 1, 1], W[:, :3, 3] = c, -e, e, c, p[:, :3]; M = {o: W @ np.asarray(A[o], float) for o in N}; t = k['t']; P = {a: M0[a] for a in M0}
    for i in range(NF):
        for a in ('Body', 'Wing_L', 'Wing_R', 'Fin'): M[f'F{i:02d}_{a}'] = np.tile(FAR, (n, 1, 1))
    if k['drop']:
        B = K.missile(P, 40.)
        for i, (t0, b, j) in enumerate(k['drop']):
            f0, u, w = _track(s, i); on = t >= t0 + SWAP; M[f'Msl_{b}{j}'][on] = FAR; ix = np.minimum((np.arange(n) - f0).clip(0), len(B['Missile_Body']) - 1)
            for a in ('Body', 'Wing_L', 'Wing_R', 'Fin'): T = np.tile(np.eye(4), (n, 1, 1)); T[:, :3, 3] = w; M[f'F{i:02d}_{a}'][on] = (T @ B['Missile_' + a][ix])[on]
    N = sorted(M); b = np.stack([p[:, 0] + k['x'], p[:, 1] + k['y'], p[:, 2]], -1); r = np.random.default_rng(4); fl = np.array([q['fire'](x) for x in t]) if 'fire' in q else np.zeros(n); return N, np.stack([M[o] for o in N], 1), b, fl * r.uniform(.90, 1.06, n)


# ---------- камеры ----------
def hand(s, t, a=.0012): r = np.random.default_rng(sum(map(ord, s))); w, p = r.uniform(1.2, 5.5, (2, 4)), r.uniform(0, 6.28, (2, 4)); return a * np.sin(w * t + p).sum(1) / 2
def cam(s, f):
    q = SHOTS[s]; o, a, lens, roll = q['cam'](s, f, f / 30.); h = hand(s, f / 30., q.get('hand', .0010)); o, R = look(o, a, roll); d = R[:, 2] + R[:, 0] * h[0] + R[:, 1] * h[1]; o, R = look(o, o + d, roll); return o, R, lens / 36.
def mix(t, a, b, A, B): return np.asarray(A, float) + (np.asarray(B, float) - np.asarray(A, float)) * float(s_(np.array((t - a) / (b - a))))
def chase(a, b, O0, O1, A0, A1, l0, l1=None, roll=0.):
    """Камера летит рядом: смещение от самолёта O, куда смотрит A, фокусное l. Поворачивает вместе с курсом, но не кренится."""
    def g(s, f, t): p = at(s, f); c, e = math.cos(p[3]), math.sin(p[3]); R = np.array(((c, -e, 0), (e, c, 0), (0, 0, 1))); o = p[:3] + R @ mix(t, a, b, O0, O1); o[2] = max(o[2], 1.3) if p[2] < 500 else o[2]; return o, p[:3] + R @ mix(t, a, b, A0, A1), float(mix(t, a, b, l0, l1 or l0)), roll
    return g
def fixed(o, l0, l1, a, b, up=3.5, lag=0., lead=0., near=0.):
    """Оператор стоит на земле и ведёт самолёт. near: на этом расстоянии объектив как задан, издалека он приближает."""
    def g(s, f, t): w, y = body(s, f - lag * 30); O = o(s) if callable(o) else o; return O, w + (lead * math.cos(y), lead * math.sin(y), up), float(mix(t, a, b, l0, l1)) * (max(1., np.linalg.norm(w - O) / near) ** .8 if near else 1.), 0.
    return g
def xat(s, t): return at(s, t * 30)[0]
def follow(s, f, t): f0, u, w = _track(s, 0); i = np.arange(len(w)); m = np.array([np.interp(f, i, w[:, j]) for j in range(3)]); o = m + mix(t, 3., 7.6, (9.5, -8.5, -1.2), (-10.5, -5.5, 2.6)); return o, m + mix(t, 2.9, 4.6, (0, 0, 1.7), (1.2, 0, .1)), float(mix(t, 3, 6, 30, 34)), 0.


BURN = lambda t: float(s_(np.array((t - 1.9) / .5)) * (1 - s_(np.array((t - 23.4) / .7))))
SHOTS = dict(
    taxi=dict(sunE=5.6, sky=1.15, clip='taxi_left', a=0, b=330, mode=2, cam=fixed((78., 26., 2.3), 34, 40, 2, 10)),
    taxi_top=dict(clip='taxi_left', a=30, b=300, mode=2, hand=.0004, cam=lambda s, f, t: (np.array((-30., 8., 78.)), np.array((14., 14., 0.)), 29., 0.)),
    controls=dict(clip='controls_check', a=6, b=450, mode=2, cam=chase(0, 15, (-37, -25, 7.5), (-31, -33, 9.5), (-7, -2, 3.8), (-5, -3, 3.6), 30, 28)),
    run=dict(clip='takeoff', a=36, b=330, mode=1, fire=BURN, cam=chase(2, 10.5, (39, -30, 2.0), (-2, -47, 2.4), (5, 0, 4.2), (-1, 0, 4.0), 27, 31)),
    lift=dict(clip='takeoff', a=342, b=585, mode=1, fire=BURN, cam=fixed(lambda s: np.array((xat(s, 15.8) + 45, -88., 1.9)), 44, 56, 12, 19, up=4.5, near=100.)),
    gear=dict(clip='takeoff', a=522, b=861, mode=1, fire=BURN, cam=chase(17.5, 28.5, (24, -40, -7), (6, -48, -9), (1, 0, 2.6), (-2, 0, 3.), 36, 33)),
    to_top=dict(clip='takeoff', a=372, b=630, mode=1, fire=BURN, hand=.0004, cam=chase(12, 21, (-72, -14, 92), (-72, -14, 92), (10, 0, 0), (10, 0, 0), 32)),
    sweep=dict(clip='sweep_back', a=0, b=270, mode=0, v=190, cam=chase(0, 9, (-33, -40, 20), (-24, -26, 37), (0, 0, 2), (-3, 0, 1), 28, 27)),
    turn=dict(clip='turn_fast_right', a=0, b=240, mode=0, v=270, rate=7.5, fire=lambda t: 1., cam=chase(0, 8, (-46, -27, 11), (-52, -20, 15), (2, -1, 1.2), (4, -1, 1.2), 28.5, 30)),
    flyby=dict(clip='flight_fast', a=0, b=180, mode=1, v=262, z=58., x0=-760., fire=lambda t: 1., cam=fixed((0., -150., 2.0), 50, 58, 0, 5.5, up=3., near=105.)),
    launch=dict(clip='launch_three', a=0, b=276, mode=0, v=190, cam=chase(0, 9, (27, -25, -9.5), (12, -34, -11), (3, 0, -.6), (0, 0, -3.6), 28, 25)),
    missile=dict(clip='launch_one', a=82, b=238, mode=0, v=190, cam=follow),
    salvo=dict(clip='launch_salvo', a=45, b=510, mode=0, v=190, hand=.0004, sunE=8.4, sky=.95, cam=chase(1, 17, (-52, -10, 80), (-46, 10, 88), (15, 0, 0), (21, 0, 0), 28.5, 26)),
    approach=dict(clip='approach', a=15, b=345, mode=1, cam=chase(0, 11, (46, -36, -9), (30, -44, -13), (0, 0, 2.6), (0, 0, 2.6), 33, 33)),
    land=dict(clip='landing', a=45, b=270, mode=1, cam=fixed(lambda s: np.array((xat(s, 5.0) + 70, -86., 1.9)), 50, 46, 2, 7, up=3.6, near=100.)),
    land_side=dict(clip='landing', a=186, b=420, mode=1, cam=chase(6, 14, (-34, -40, 3.2), (6, -44, 2.4), (-2, 0, 4), (0, 0, 4), 31, 29)),
)


class Puffs:
    """Дым из-под колёс в момент касания: клубы остаются над полосой, растут и тают."""
    def __init__(s, shot):
        from scipy.ndimage import gaussian_filter; s.L = []; r = np.random.default_rng(8); u = np.linspace(-1, 1, 128); d = np.hypot(*np.meshgrid(u, u)); s.K = [(np.clip(1 - d, 0, 1) ** .8 * np.clip(.55 + .33 * sum(g / g.std() * w for g, w in ((lambda g: (g - g.mean(), w))(gaussian_filter(r.random((128, 128)), f, mode='wrap')) for f, w in ((13, 1.), (6, .7), (2.6, .35)))), 0, 1.3)).astype(np.float32) for _ in range(6)]
        if SHOTS[shot]['clip'] != 'landing': return
        t0 = LD['down']
        for y in (-1, 1):
            for q in np.sort(np.r_[r.uniform(t0 + .02, t0 + .55, 90), r.uniform(t0 + .5, t0 + 1.4, 26)]): x = xat(shot, q) + K.XM + r.normal(0, .8); s.L.append((q, x, y * K.YM + r.normal(0, .35), r.uniform(5, 16), r.uniform(-1.2, 1.2), r.uniform(.7, 1.5), int(r.integers(6)), r.uniform(0, 360), r.uniform(-12, 12), 1. if q < t0 + .5 else .45))
        for q in r.uniform(LD['nose'] + 2.75, LD['nose'] + 3.05, 24): s.L.append((q, xat(shot, q) + K.XN + r.normal(0, .5), r.normal(0, .25), r.uniform(4, 12), r.uniform(-1, 1), r.uniform(.5, .9), int(r.integers(6)), r.uniform(0, 360), r.uniform(-12, 12), .45))

    def draw(s, im, al, t, c):
        import cv2; o, R, f = c; H, W = al.shape
        if not s.L: return im
        A = np.zeros((H, W), np.float32)
        for q in s.L:
            g = t - q[0]
            if not 0 < g < 4.5: continue
            z = q[5] * (.35 + 1.25 * (1 - math.exp(-g / .8)) + .22 * g); P = np.array((q[1] + q[3] * (1 - math.exp(-g / .5)) + WIND[0] * .5 * g, q[2] + q[4] * g * .5 + WIND[1] * .5 * g, z * .55 + .22 * g)) - o; e = R.T @ P
            if e[2] < 2: continue
            px = z / e[2] * f * W; X, Y = W / 2 + e[0] / e[2] * f * W, H / 2 - e[1] / e[2] * f * W; S = int(2.5 * px)
            if S < 3 or S > 2200: continue
            m = cv2.warpAffine(s.K[q[6]], cv2.getRotationMatrix2D((64, 64), q[7] + q[8] * g, 1), (128, 128)); m = cv2.resize(m, (S, S)) * .20 * min(1, g * 8) * (1 - g / 4.5) ** 1.6 * q[9]; X, Y = int(X - S / 2), int(Y - S / 2); x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + S, W), min(Y + S, H)
            if x1 > x0 and y1 > y0: z_ = A[y0:y1, x0:x1]; z_ += (1 - z_) * m[y0 - Y:y1 - Y, x0 - X:x1 - X]
        w = (A * (1 - .75 * al))[..., None]; return im * (1 - w) + np.array((.60, .61, .63), np.float32) * w
