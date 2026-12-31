"""Фон роликов B-1B на каждый кадр: небо, облака слоями, земля с дымкой, холмы, полоса или стоянка. Всё процедурное, чужих картинок нет.
Мир: X вперёд по полосе, Z вверх, земля z=0. Камера: точка o, матрица R (столбцы: вправо, вверх, вперёд), f = фокус / ширина кадра."""
import numpy as np, math
from numba import njit, prange
N = 1024


def tile(seed, lo, hi, p=1.7):
    """Бесшовный шум: спектр от lo до hi волн на плитку, среднее 0, разброс 1."""
    r = np.random.default_rng(seed); k = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None]) * N; a = np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** p, 0); q = np.fft.irfft2(a * np.exp(2j * np.pi * r.random(a.shape)), (N, N)); return (q / q.std()).astype(np.float32)


def mips(a):
    """Плитка и её уменьшенные копии подряд в одном массиве одинакового размера: уровень выбирается по размеру точки на земле."""
    o = [a]
    while len(o) < 9: b = o[-1]; b = (b + np.roll(b, -1, 0) + np.roll(b, -1, 1) + np.roll(np.roll(b, -1, 0), -1, 1)) / 4 if len(o) == 1 else blur(b, 2 ** (len(o) - 1)); o.append(b.astype(np.float32))
    return np.stack(o)


def blur(b, s): b = (b + np.roll(b, s, 0)) / 2; return (b + np.roll(b, s, 1)) / 2


def tile3(seed, n, lo, hi, p):
    """Объёмный бесшовный шум и его сглаженные копии: дальние облака берут гладкую, чтобы не рябило."""
    r = np.random.default_rng(seed); a = np.fft.fftfreq(n) * n; k = np.sqrt(a[:, None, None] ** 2 + a[None, :, None] ** 2 + (np.fft.rfftfreq(n) * n)[None, None] ** 2); o = []; ph = np.exp(2j * np.pi * r.random(k.shape)); A = np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** p, 0) * ph; sd = np.fft.irfftn(A, (n,) * 3, (0, 1, 2)).std()
    for q in range(6): o.append((np.fft.irfftn(A * np.exp(-(k * 2 ** q / n * 1.3) ** 2), (n,) * 3, (0, 1, 2)) / sd).astype(np.float32))
    return np.stack(o)


V3 = tile3(5, 96, 2, 40, 2.35); CL = np.stack([tile(3, 1, 9, 1.6), tile(7, 2, 40, 1.5), tile(11, 2, 200, 1.35)]); GR = np.stack([mips(tile(21, 2, 300, 1.2)), mips(tile(22, 1, 500, .75))])


@njit(fastmath=True, inline='always')
def tap(T, u, v):
    u = u - math.floor(u); v = v - math.floor(v); x = u * N; y = v * N; i = int(x); j = int(y); a = x - i; b = y - j; i &= N - 1; j &= N - 1; k = (i + 1) & (N - 1); l = (j + 1) & (N - 1); return (T[j, i] * (1 - a) + T[j, k] * a) * (1 - b) + (T[l, i] * (1 - a) + T[l, k] * a) * b


@njit(fastmath=True, inline='always')
def ss(a, b, x): x = min(1., max(0., (x - a) / (b - a))); return x * x * (3 - 2 * x)


@njit(fastmath=True, inline='always')
def gr(G, q, x, y, size, w):
    """Шум земли: size метров на плитку, w размер точки кадра на земле."""
    m = max(0., math.log2(max(w * N / size, 1e-6)) + .5); i = min(8, int(m)); f = min(1., m - i); k = min(8, i + 1); return tap(G[q, i], x / size, y / size) * (1 - f) + tap(G[q, k], x / size, y / size) * f


@njit(fastmath=True, inline='always')
def dens(C, x, y): return tap(C[0], x / 21000., y / 21000.) * .95 + tap(C[1], x / 7300. + .3, y / 7300.) * .55 + tap(C[2], x / 1900. + .1, y / 1900. + .7) * .30


@njit(fastmath=True, inline='always')
def tap3(T, x, y, z):
    n = T.shape[0]; x = (x - math.floor(x)) * n; y = (y - math.floor(y)) * n; z = (z - math.floor(z)) * n; i, j, k = int(x), int(y), int(z); a, b, c = x - i, y - j, z - k; i %= n; j %= n; k %= n; i1, j1, k1 = (i + 1) % n, (j + 1) % n, (k + 1) % n; u = 1 - a
    return ((T[k, j, i] * u + T[k, j, i1] * a) * (1 - b) + (T[k, j1, i] * u + T[k, j1, i1] * a) * b) * (1 - c) + ((T[k1, j, i] * u + T[k1, j, i1] * a) * (1 - b) + (T[k1, j1, i] * u + T[k1, j1, i1] * a) * b) * c


@njit(fastmath=True, inline='always')
def rho(C, V, x, y, z, h, cover, w):
    """Плотность облака: снизу плоское, кверху собирается в купола. w: размер шага, по нему выбирается гладкость шума."""
    if h < 0 or h > 1: return 0.
    d = tap(C[0], x / 21000., y / 21000.) * .95 + tap(C[1], x / 7300. + .3, y / 7300.) * .42 - cover - (1.25 * (h - .10) ** 2 if h > .10 else 34 * (h - .10) ** 2)
    if d < -1.1: return 0.
    S = 1500.; m = max(0., math.log2(max(w * 96 / S, 1e-3))); q = min(4, int(m)); f = min(1., m - q); d += (tap3(V[q], x / S, y / S, z / S) * (1 - f) + tap3(V[q + 1], x / S, y / S, z / S) * f) * .46
    if w < 70 and d > -.3: d += tap3(V[0], x / 340., y / 340., z / 340.) * .13 * (1 - w / 70)
    return ss(0., .36, d)


@njit(parallel=True, fastmath=True, cache=True)
def clouds(out, O, R, f, W, H, C, V, sun, zb, zt, cover, seed):
    """Луч идёт сквозь слой облаков шагами: свет солнца через облако, тень снизу, дымка вдали. Пишет цвет и сколько фона осталось видно."""
    sx, sy, sz = sun; ox, oy, oz = O; th = zt - zb; sk = .0135 / min(3.4, max(1., f / 1.2))      # длинный объектив: шаг мельче, иначе рябь
    for j in prange(H):
        for i in range(W):
            u, v = (i + .5 - W / 2) / W / f, (H / 2 - j - .5) / W / f; dx, dy, dz = R[0, 0] * u + R[0, 1] * v + R[0, 2], R[1, 0] * u + R[1, 1] * v + R[1, 2], R[2, 0] * u + R[2, 1] * v + R[2, 2]; n = 1 / math.sqrt(dx * dx + dy * dy + dz * dz); dx *= n; dy *= n; dz *= n; r = g = b = 0.; tr = 1.
            if abs(dz) > 1e-4:
                t0, t1 = (zb - oz) / dz, (zt - oz) / dz
                if t0 > t1: t0, t1 = t1, t0
                t = max(0., t0); t1 = min(t1, 52000.); jt = 52.9829189 * ((.06711056 * i + .00583715 * j) % 1.); jt -= math.floor(jt); t += jt * max(24., sk * t)
                while t < t1 and tr > .015:
                    ds = max(24., sk * t); q = t; z0 = oz + dz * q; h = (z0 - zb) / th; x, y = ox + dx * q, oy + dy * q; p = rho(C, V, x, y, z0, h, cover, ds)
                    if p > .003:
                        al = 1 - math.exp(-p * ds * .0125); s = rho(C, V, x + sx * 70., y + sy * 70., z0 + sz * 70., h + sz * 70. / th, cover, max(ds, 40.)) * .6 + rho(C, V, x + sx * 210., y + sy * 210., z0 + sz * 210., h + sz * 210. / th, cover, max(ds, 80.)) * .9; li = math.exp(-1.35 * s); am = .34 + .34 * max(0., h); cr, cg, cb = am * .74 + .70 * li, am * .90 + .655 * li, am * 1.12 + .575 * li
                        z = 1 - math.exp(-q / 21000.); cr, cg, cb = cr * (1 - z) + .47 * z, cg * (1 - z) + .60 * z, cb * (1 - z) + .76 * z; w = tr * al * ss(52000., 30000., q); r += w * cr; g += w * cg; b += w * cb; tr -= w
                    t += ds
            out[j, i, 0], out[j, i, 1], out[j, i, 2], out[j, i, 3] = r, g, b, tr


@njit(fastmath=True, inline='always')
def sky(dx, dy, dz, sx, sy, sz):
    h = max(dz, 0.) ** .55; m = max(0., dx * sx + dy * sy + dz * sz); g = .34 * m ** 8 + .5 * m ** 90 + (26. if m > .99996 else 0.); return .47 * (1 - h) + .055 * h + g, .60 * (1 - h) + .155 * h + g * .92, .76 * (1 - h) + .42 * h + g * .76


@njit(fastmath=True, inline='always')
def ridge(C, az, k): return (tap(C[1], az * .31831 + k * .37, k * .21) * .55 + tap(C[2], az * .477465 + k * .13, k * .43) * .22 + 1.15) * (.016 - .0045 * k)


@njit(fastmath=True, inline='always')
def line(d, half, w): return min(1., max(0., (half - abs(d)) / w + .5))      # полоса шириной 2*half, край размыт на размер точки


@njit(fastmath=True, inline='always')
def ground(G, C, x, y, w, wx, wy, mode, cover, sx, sy, sz):
    """mode 1: полоса вдоль X; 2: стоянка из бетонных плит; 0: земля с высоты."""
    n1 = gr(G, 0, x, y, 310., w); n2 = gr(G, 1, x, y, 23., w); n3 = gr(G, 1, x + 7, y + 3, 5.3, w); n4 = gr(G, 0, x, y, 5200., w)
    if mode == 0:
        a = ss(-.9, 1.1, n4); r, g, b = .105 + .12 * a, .115 + .075 * a, .062 + .062 * a; n5 = gr(G, 0, x + 900, y, 27000., w); q = ss(.3, 1.3, n5); r, g, b = r * (1 - q) + .055 * q, g * (1 - q) + .078 * q, b * (1 - q) + .045 * q
        i, j = math.floor(x / 820. + .15 * n4), math.floor(y / 540. + .1 * n4); h = math.sin(i * 12.9898 + j * 78.233) * 43758.5453; h -= math.floor(h); k = (.80 + .42 * h) * (1 + .16 * n1); fld = ss(-.7, .1, n5 + .6 * n4); k = k * (1 - fld) + (1 + .14 * n1) * fld; r *= k * (1.10 - .2 * (h > .6)); g *= k; b *= k
    else:
        a = ss(-1., 1.2, n1); r, g, b = .150 + .075 * a, .152 + .028 * a, .068 + .022 * a; k = 1 + .22 * n2 + .20 * n3; r *= k; g *= k; b *= k; hw = 30. if mode == 1 else 95.; e = line(y, hw + 7.5, wy + .4 + .3 * abs(n3))
        if e > 0:
            Q = 7.62; fx, fy = x / Q - math.floor(x / Q), y / Q - math.floor(y / Q); jx, jy = min(fx, 1 - fx) * Q, min(fy, 1 - fy) * Q; cx, cy = math.floor(x / Q), math.floor(y / Q); h = math.sin(cx * 41.3 + cy * 17.7) * 43758.5; h -= math.floor(h)
            v = (.215 if mode == 1 else .235) * (.93 + .14 * h * max(0., 1 - w / 3)) * (1 + .085 * n2 + .05 * n3 + .06 * n1); stain = ss(1.5, 3.4, gr(G, 0, x + 50, y + 9, 67., w) + .25 * n3); v *= 1 - .34 * stain; jo = max(line(jx, .022, wx + .012) * min(1., .05 / (wx + .01)), line(jy, .022, wy + .012) * min(1., .05 / (wy + .01))); v *= 1 - .62 * jo; p, q, s = v * 1.02, v * .985, v * .90
            if mode == 1:
                rub = math.exp(-((abs(y) - 2.3) / 1.0) ** 2) * (.55 + .2 * n1) * (.6 + .4 * ss(-1, 1, gr(G, 1, x * .06, y * 2.2, 13., wy))); k = 1 - .55 * min(1., max(0., rub)); p *= k; q *= k; s *= k; sh = 1 - line(y, 30., wy + .1); p, q, s = p * (1 - .45 * sh), q * (1 - .45 * sh), s * (1 - .43 * sh)
                m = x / 61. - math.floor(x / 61.); m = max(line(y, .45, wy + .05) * line((m - .5) * 61., 18.3, wx + .1), line(abs(y) - 28.2, .45, wy + .05)); f = x - 300. * math.floor(x / 300.); m = max(m, line(abs(y) - 12.5, 3.0, wy + .05) * line(f - 40., 22., wx + .1) * (1. if math.floor(x / 300.) % 3 == 0 else 0.)); m *= .88 - .20 * ss(.2, 1.6, n2 + .5 * n3); p, q, s = p * (1 - m) + .62 * m, q * (1 - m) + .62 * m, s * (1 - m) + .59 * m
            else: m = line(y, .085, wy + .02) * (.9 - .3 * ss(.2, 1.4, n3)) * min(1., .2 / (wy + .05)); p, q, s = p * (1 - m) + .56 * m, q * (1 - m) + .37 * m, s * (1 - m) + .045 * m
            r, g, b = r * (1 - e) + p * e, g * (1 - e) + q * e, b * (1 - e) + s * e
    return r, g, b


@njit(parallel=True, fastmath=True, cache=True)
def draw(out, O, RR, f, W, H, C, G, sun, mode, zb, zt, cover, occ, body, hz, cl):
    """O: точки камеры за время открытого затвора. occ: карта заслонения под самолётом (вид сверху), body: x, y, курс, полуразмер, сила."""
    ns = len(O); sx, sy, sz = sun; mvx, mvy = abs(O[ns - 1, 0] - O[0, 0]) / max(1, ns - 1) * 1.3, abs(O[ns - 1, 1] - O[0, 1]) / max(1, ns - 1) * 1.3
    for j in prange(H):
        for i in range(W):
            u, v = (i + .5 - W / 2) / W / f, (H / 2 - j - .5) / W / f; R = RR[0]; dx, dy, dz = R[0, 0] * u + R[0, 1] * v + R[0, 2], R[1, 0] * u + R[1, 1] * v + R[1, 2], R[2, 0] * u + R[2, 1] * v + R[2, 2]; n = 1 / math.sqrt(dx * dx + dy * dy + dz * dz); dx *= n; dy *= n; dz *= n; sr = sg = sb = 0.
            vx = 0.
            if ns > 1 and RR.shape[0] > 1: vx = (abs(RR[ns - 1][0, 2] - RR[0][0, 2]) + abs(RR[ns - 1][1, 2] - RR[0][1, 2])) / (ns - 1) * 1.3
            m = ns if dz < .03 else 1      # небо почти не смазывается
            for q in range(m):
                if q > 0 and RR.shape[0] > 1: R = RR[q]; dx, dy, dz = R[0, 0] * u + R[0, 1] * v + R[0, 2], R[1, 0] * u + R[1, 1] * v + R[1, 2], R[2, 0] * u + R[2, 1] * v + R[2, 2]; n = 1 / math.sqrt(dx * dx + dy * dy + dz * dz); dx *= n; dy *= n; dz *= n
                ox, oy, oz = O[q, 0], O[q, 1], O[q, 2]; tr = 1.; r = g = b = 0.; far = 1e9
                if dz < -1e-5: far = -oz / dz
                if cl.shape[0] == H: r, g, b, tr = cl[j, i, 0], cl[j, i, 1], cl[j, i, 2], cl[j, i, 3]
                if dz < -1e-5 and far < 3e5:
                    x, y = ox + dx * far, oy + dy * far; px = far / W / f; w = px / math.sqrt(-dz); lon = px / max(-dz, 1e-4); hd = math.sqrt(dx * dx + dy * dy) + 1e-6; wx = px + lon * abs(dx) / hd + (mvx + vx * far); wy = px + lon * abs(dy) / hd + mvy; p, qg, s = ground(G, C, x, y, w, wx, wy, mode, cover, sx, sy, sz); lt = 1.0
                    if cover > -5: d = dens(C, x + sx / sz * zb, y + sy / sz * zb); lt = 1 - .55 * ss(cover + .1, cover + .60, d)
                    amb = 1.
                    if body[4] > 0:
                        bx, by = x - body[0], y - body[1]; c, e = math.cos(body[2]), math.sin(body[2]); a1, a2 = (bx * c + by * e) / body[3], (-bx * e + by * c) / body[3]
                        if abs(a1) < 1 and abs(a2) < 1: M_ = occ.shape[0]; amb = 1 - body[4] * occ[min(M_ - 1, int((a2 + 1) / 2 * M_)), min(M_ - 1, int((a1 + 1) / 2 * M_))]
                    k = (.27 * amb + .73 * lt * (.6 + .4 * amb)) * 1.55; p, qg, s = p * k, qg * k, s * k; fg = 1 - math.exp(-(far / hz) ** 1.25); fr, fgr, fb = (.47, .60, .76) if mode == 0 else (.255, .335, .375); r += tr * (p * (1 - fg) + fr * fg); g += tr * (qg * (1 - fg) + fgr * fg); b += tr * (s * (1 - fg) + fb * fg)
                else:
                    p, qg, s = sky(dx, dy, dz, sx, sy, sz)
                    if mode > 0 and dz < .06:      # два ряда далёких холмов
                        az = math.atan2(dy, dx)
                        for k in range(2):
                            h = ridge(C, az, k); a = ss(h + .0006, h - .0006, dz)
                            if k == 0: kr, kg, kb = .33, .43, .55
                            else: kr, kg, kb = .225, .30, .345
                            p, qg, s = p * (1 - a) + kr * a, qg * (1 - a) + kg * a, s * (1 - a) + kb * a
                    r += tr * p; g += tr * qg; b += tr * s
                sr += r; sg += g; sb += b
            out[j, i, 0], out[j, i, 1], out[j, i, 2] = sr / m, sg / m, sb / m


OCC0 = np.zeros((4, 4), np.float32)
def frame(O, R, f, W, H, sun, mode=0, zb=1450., zt=2150., cover=.35, occ=None, body=None, hz=9000.):
    o = np.empty((H, W, 3), np.float32); cl = np.empty((1, 1, 4), np.float32); O = np.atleast_2d(np.asarray(O, float)); R = np.asarray(R, float).reshape(-1, 3, 3)
    if cover > -5: import cv2; w, h = W // 3, H // 3; q = np.empty((h, w, 4), np.float32); clouds(q, O[len(O) // 2], R[len(R) // 2], float(f), w, h, CL, V3, np.asarray(sun, float), zb, zt, cover, 0); cl = cv2.resize(cv2.GaussianBlur(q, (0, 0), .95), (W, H), interpolation=cv2.INTER_CUBIC)      # облака мягкие: трети размера хватает
    draw(o, O, R, float(f), W, H, CL, GR, np.asarray(sun, float), mode, zb, zt, cover, OCC0 if occ is None else occ, np.asarray(body if body is not None else (0, 0, 0, 1, 0), float), hz, cl); return o


def look(o, a, roll=0.):
    f = np.asarray(a, float) - o; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.)); r /= np.linalg.norm(r); u = np.cross(r, f); c, s = math.cos(roll), math.sin(roll); return np.column_stack((r * c + u * s, u * c - r * s, f))


if __name__ == '__main__':
    import sys, time, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../anim/scripts'))
    from PIL import Image; az, el = math.radians(60), math.radians(36); sun = (math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)); W, H = 960, 540; L = []
    for nm, o, a, f, kw in (('взлёт', (-30, -60, 2.2), (0, 0, 4), 1.0, dict(mode=1, hz=5200)), ('стоянка', (30, 18, 6), (0, 0, 2), .9, dict(mode=2, hz=5200)), ('полёт', (35, 25, 2610), (0, 0, 2600), 1.0, {}), ('сверху', (-60, 20, 2670), (0, 0, 2600), .9, {}), ('низ', (20, 30, 2580), (0, 0, 2600), .9, {}), ('полоса сверху', (-40, -30, 60), (10, 0, 0), .9, dict(mode=1, hz=5200))):
        t = time.time(); q = frame(np.array(o, float), look(np.array(o, float), a), f, W, H, sun, **kw); print(nm, round(time.time() - t, 2), 'с', q.mean((0, 1))); from compose import grade; L.append(grade(q, exposure=.4))
    Image.fromarray((np.vstack([np.hstack(L[i:i + 2]) for i in (0, 2, 4)]).clip(0, 1) * 255).astype(np.uint8)).save(sys.argv[1], quality=88)
