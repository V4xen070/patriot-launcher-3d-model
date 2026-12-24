"""Камеры роликов радара. python cams_radar.py <камера> <ширина> <клип> <out.json>
PAN: камера стоит на месте и ведёт машину. Фон для неё снимается один раз широкой полосой (камера *_plate), кадр вырезается из неё точным пересчётом: точка съёмки одна, параллакса нет."""
from common_radar import *
from scene import CAMS, TO_SUN, SUN_E
CAMS.update({
    'rdeploy': dict(loc=(17.6, -13.4, 2.2), tgt=(-.37, -.97, 2.33), lens=40, shift=0),   # развёртывание, спереди слева
    'rface': dict(loc=(7.6, -8.6, 4.3), tgt=(.25, 1.6, 4.1), lens=38, shift=0),          # антенна крупно, видно ячейки
    'rrear': dict(loc=(15.5, 17.6, 3.4), tgt=(.2, 3.2, 3.0), lens=35, shift=0),          # сворачивание, сзади слева
    'raz': dict(loc=(15.5, -14.0, 6.6), tgt=(.2, .2, 2.8), lens=34, shift=0),            # поворот кунга
    'rrts': dict(loc=(25, -17, 30), tgt=(0, 1.6, 1.6), lens=49, shift=0),                # вид из стратегии
})
# loc: где стоит камера. zoom: какую часть ширины кадра занимает машина, lens: пределы фокусного, clip: чей путь она ведёт (по нему считается размер полосы фона)
PAN = {'rturn': dict(clip='drive_turn_left', loc=(33, -47, 2.3), zoom=.70, lens=(31, 52), z=2.3, soft=1.2),
       'rturntop': dict(clip='drive_turn_right', loc=(-80, -95, 105), zoom=.62, zoomy=.62, lens=(90, 230), z=1.6, soft=1.4),      # сверху издалека, почти без перспективы, как в стратегии
       'rbrake': dict(clip='brake_stop', loc=(7.6, 7.4, 2.1), zoom=0, lens=(27, 27), z=2.45, soft=.7, ahead=-7.)}
BOX = [(sx * 1.7, y, z) for sx in (-1, 1) for y in (-8.8, -1.6, 2.2, 9.2) for z in (0., 3.6)]      # углы машины в походном положении


def look(o, t): z = np.asarray(o, float) - np.asarray(t, float); z /= np.linalg.norm(z); x = np.cross((0, 0, 1.), z); x /= np.linalg.norm(x); return np.column_stack((x, np.cross(z, x), z))


def pan_cams(name, clip, sub=4, fps=30, shutter=.5):
    """На каждый кадр и подкадр: поворот камеры 3x3 и фокусное в долях ширины кадра. Цель и зум сглажены, чтобы камера не дёргалась."""
    import clips_radar as clips; from scipy.ndimage import gaussian_filter1d
    c = PAN[name]; k = clips.get(clip)[0]; n = len(k['t']); o = np.array(c['loc'], float); T, Z = [], []
    for i in range(n):
        q, h = math.radians(k['yaw'][i]), math.radians(k['yaw'][i] + k['hitch'][i]); R = lambda a: np.array(((math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a)))); p0 = np.array((k['x'][i], k['y'][i] + REAR)); H = p0 + R(q) @ (0, HITCH[1] - REAR)
        W_ = np.array([np.r_[(p0 + R(q) @ (x, y - REAR)) if y < 0 else (H + R(h) @ (x, y - HITCH[1])), z] for x, y, z in BOX])
        if 'ahead' in c: t = np.r_[H + R(h) @ (0, -c['ahead'] * 1. + 0.), c['z']]
        else: a = np.unwrap(np.arctan2(W_[:, 0] - o[0], W_[:, 1] - o[1])); m = (a.min() + a.max()) / 2; d = np.linalg.norm(W_[:, :2].mean(0) - o[:2]); t = np.r_[o[:2] + d * np.array((math.sin(m), math.cos(m))), c['z']]
        v = (W_ - o) @ look(o, t); T.append(t); g = (v[:, 2] < 0).all(); Z.append(np.clip(min(c['zoom'] / np.ptp(v[:, 0] / -v[:, 2]), c.get('zoomy', 9.) * 9 / 16 / np.ptp(v[:, 1] / -v[:, 2])) if g and c['lens'][0] < c['lens'][1] else 9. if g else 0., c['lens'][0] / 36, c['lens'][1] / 36))
    s = c['soft'] * 30 / 2.5; T = gaussian_filter1d(np.array(T), s, axis=0, mode='nearest'); Z = gaussian_filter1d(np.log(Z), s * 1.6, mode='nearest'); st = 30 / fps; g = np.arange(n)
    return [[(look(o, [np.interp(f, g, T[:, i]) for i in range(3)]), float(math.exp(np.interp(f, g, Z)))) for f in ((q + s_ / sub * shutter) * st for s_ in range(sub))] for q in range(int((n - 1) / st) + 1)]


_P = {}
def plate(name, W):
    """Полоса фона: ширина, высота, фокусное в точках, куда смотрит. Размер ровно такой, чтобы накрыть все кадры."""
    if (name, W) in _P: return _P[name, W]
    c = PAN[name]; o = np.array(c['loc'], float); L = [q for f in pan_cams(name, c['clip'], 2)[::4] + pan_cams(name, c['clip'], 2)[-1:] for q in f]; f0 = max(f for _, f in L) * W; E = np.array([(x, y) for x in (-.5, 0, .5) for y in (-.5 * 9 / 16, 0, .5 * 9 / 16)]); V = np.concatenate([np.c_[E / f, -np.ones(9)] @ r.T for r, f in L]); a = np.unwrap(np.arctan2(V[:, 0], V[:, 1])); a = (a - a[0] + math.pi) % (2 * math.pi) - math.pi + a[0]; m = (a.min() + a.max()) / 2
    e = 0. if o[2] < 20 else (lambda q: (q.min() + q.max()) / 2)(V[:, 2] / np.hypot(V[:, 0], V[:, 1])); t = o + 10 * np.array((math.sin(m), math.cos(m), e)); u = V @ look(o, t); x, y = np.abs(u[:, 0] / u[:, 2]).max(), np.abs(u[:, 1] / u[:, 2]).max(); _P[name, W] = tuple(int(math.ceil(2 * q * f0 / 16) * 16 + 16) for q in (x, y)) + (f0, t); return _P[name, W]


if __name__ == '__main__':
    import json; from webcam import cam_json
    n, W, clip, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]; fps = int(os.environ.get('OUTFPS', 30)); sub = int(os.environ.get('SUB', 3))
    if n in PAN:
        c = PAN[n]; o = cam_json(dict(loc=c['loc'], tgt=plate(n, W)[3], lens=c['lens'][0], shift=0), W); L = pan_cams(n, clip, sub, fps); M = np.tile(np.eye(4), (len(L), sub, 1, 1)); M[:, :, :3, :3] = np.array([[a[0] for a in b] for b in L]); M[:, :, :3, 3] = c['loc']; o['frames'] = [dict(M=[m.T.ravel().round(7).tolist() for m in a], f=[round(q[1], 6) for q in b]) for a, b in zip(M, L)]
    else: o = cam_json(CAMS[n], W)
    json.dump(o, open(out, 'w'))
