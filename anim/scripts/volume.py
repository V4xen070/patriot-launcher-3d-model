"""Рендер объёма (дым, пыль, огонь) и сборка кадра поверх проходов Cycles."""
import json, math, os
import numpy as np, numba as nb, zstandard as zstd
from scipy.ndimage import gaussian_filter
from smoke_sim import tri, fm, AX, can_point, nozzle, CANS, UP
from common import *
F = np.float32


def load_frame(simdir, meta, f):
    raw = open(os.path.join(simdir, (f if isinstance(f, str) else f'f_{f:04d}') + '.zst'), 'rb').read(); age = np.frombuffer(raw[:8], F); b = zstd.ZstdDecompressor().decompress(raw[8:], max_output_size=2 ** 31)
    n = meta['n']; N = n[0] * n[1] * n[2]; a = np.frombuffer(b[:3 * N], np.uint8).reshape(3, *n); dec = ((np.arange(256) / 255.) ** 2 * 2.).astype(F)
    h = [m // 2 for m in n]; d = np.frombuffer(b[3 * N:], np.int16).reshape(6, *h).astype(F) / 200.
    return [np.ascontiguousarray(dec[q]) for q in a], np.ascontiguousarray(d), age


def noise_volume(n=96, seed=2):
    """Бесшовный шум с крупными клубами (инвертированный Worley) и мелкой рябью."""
    r = np.random.default_rng(seed); out = np.zeros((n,) * 3, F); g = np.stack(np.meshgrid(*[np.arange(n) / n] * 3, indexing='ij'), -1)
    from scipy.spatial import cKDTree
    for cells, a in ((5, .55), (10, .30), (21, .15)):
        c = (np.stack(np.meshgrid(*[np.arange(cells)] * 3, indexing='ij'), -1).reshape(-1, 3) + r.random((cells ** 3, 3))) / cells
        d, _ = cKDTree(c % 1., boxsize=1.).query(g.reshape(-1, 3), workers=-1); out += a * (1 - np.clip(d.reshape(n, n, n) * cells / 1.05, 0, 1)).astype(F)
    lo, hi = np.percentile(out, (2, 98)); return np.clip((out - lo) / (hi - lo), 0, 1).astype(F)


@nb.njit(inline='always', **fm)
def wrap3(f, x, y, z):
    n = f.shape[0]; x = (x - math.floor(x)) * n; y = (y - math.floor(y)) * n; z = (z - math.floor(z)) * n
    i, j, k = int(x), int(y), int(z); a, b, c = x - i, y - j, z - k
    if i >= n: i -= n
    if j >= n: j -= n
    if k >= n: k -= n
    I = i + 1 if i + 1 < n else 0; J = j + 1 if j + 1 < n else 0; K = k + 1 if k + 1 < n else 0
    f00 = f[i, j, k] * (1 - c) + f[i, j, K] * c; f01 = f[i, J, k] * (1 - c) + f[i, J, K] * c; f10 = f[I, j, k] * (1 - c) + f[I, j, K] * c; f11 = f[I, J, k] * (1 - c) + f[I, J, K] * c
    return (f00 * (1 - b) + f01 * b) * (1 - a) + (f10 * (1 - b) + f11 * b) * a


@nb.njit(parallel=True, **fm)
def sweep(sig, d, dx, out):
    """Оптическая толщина в направлении d (d.z > 0), послойно сверху вниз."""
    nx, ny, nz = sig.shape; sx, sy = d[0] / d[2], d[1] / d[2]; ds = dx / d[2]; out[:, :, nz - 1] = 0
    for k in range(nz - 2, -1, -1):
        for i in nb.prange(nx):
            x = i + sx; a = int(math.floor(x)); fa = x - a
            for j in range(ny):
                y = j + sy; b = int(math.floor(y)); fb = y - b; t = 0.
                for q in range(4):
                    p, r = a + (q & 1), b + (q >> 1)
                    if 0 <= p < nx and 0 <= r < ny: t += (fa if q & 1 else 1 - fa) * (fb if q >> 1 else 1 - fb) * (out[p, r, k + 1] + sig[p, r, k + 1] * ds)
                out[i, j, k] = t


@nb.njit(parallel=True, **fm)
def half(a, k, out):
    """Половинная сетка: среднее по 2x2x2, умноженное на k."""
    nx, ny, nz = out.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for l in range(nz):
                I, J, L = 2 * i, 2 * j, 2 * l; out[i, j, l] = k * .125 * (a[I, J, L] + a[I + 1, J, L] + a[I, J + 1, L] + a[I + 1, J + 1, L] + a[I, J, L + 1] + a[I + 1, J, L + 1] + a[I, J + 1, L + 1] + a[I + 1, J + 1, L + 1])


@nb.njit(parallel=True, **fm)
def mix_sig(a, b, ka, kb, f, out):
    for i in nb.prange(a.shape[0]):
        for j in range(a.shape[1]):
            for k in range(a.shape[2]): out[i, j, k] = (ka * a[i, j, k] + kb * b[i, j, k])


@nb.njit(parallel=True, **fm)
def fade3(a, x, y, z):
    for i in nb.prange(a.shape[0]):
        for j in range(a.shape[1]):
            q = x[i] * y[j]
            for k in range(a.shape[2]): a[i, j, k] *= q * z[k]


@nb.njit(parallel=True, **fm)
def heat(T, out):
    """Мощность свечения на половинной сетке."""
    nx, ny, nz = out.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for l in range(nz):
                s = 0.
                for q in range(8): t = T[2 * i + (q & 1), 2 * j + ((q >> 1) & 1), 2 * l + (q >> 2)] - .12; s += t ** 1.6 if t > 0 else 0.
                out[i, j, l] = s * .125


@nb.njit(parallel=True, **fm)
def blocks(a, b, c, bs):
    nx, ny, nz = a.shape; m = ((nx + bs - 1) // bs, (ny + bs - 1) // bs, (nz + bs - 1) // bs); o = np.zeros(m, np.uint8)
    for I in nb.prange(m[0]):
        for i in range(max(0, I * bs - 1), min(nx, (I + 1) * bs + 2)):
            for j in range(ny):
                for k in range(nz):
                    if a[i, j, k] > 4e-3 or b[i, j, k] > 4e-3 or c[i, j, k] > .02:
                        for J in range(max(0, (j - 1) // bs), min(m[1] - 1, (j + 1) // bs) + 1):
                            for K in range(max(0, (k - 1) // bs), min(m[2] - 1, (k + 1) // bs) + 1): o[I, J, K] = 1
    return o


@nb.njit(parallel=True, **fm)
def stretch(D, dx, out):
    """Насколько растянуты смещения шума: 1 = целый шум, 0 = размазан в полосы."""
    _, nx, ny, nz = D.shape; q = .25 / dx
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                a, b, c, d, e, f = max(i - 1, 0), min(i + 1, nx - 1), max(j - 1, 0), min(j + 1, ny - 1), max(k - 1, 0), min(k + 1, nz - 1)
                for m in range(2):
                    g = 0.
                    for r in range(3): t = D[m * 3 + r]; g += (t[b, j, k] - t[a, j, k]) ** 2 + (t[i, d, k] - t[i, c, k]) ** 2 + (t[i, j, f] - t[i, j, e]) ** 2
                    g *= q * q; out[m, i, j, k] = 1. / (1. + .22 * g)


@nb.njit(inline='always', **fm)
def hg(c, g): return (1 - g * g) / (1 + g * g - 2 * g * c) ** 1.5 * .0795775


@nb.njit(inline='always', **fm)
def flame_rgb(t):
    """Цвет пламени по условной температуре: белый, жёлтый, оранжевый, тёмно-красный."""
    t = max(t, 0.); return t ** 1.7, t ** 3.1 * .50, t ** 6.0 * .16


@nb.njit(inline='always', **fm)
def tri4(f, x, y, z):
    """Четыре поля из одной ячейки сразу: дым, пыль, жар, толщина до солнца."""
    nx, ny, nz, _ = f.shape; x = min(max(x, 0.), nx - 1.001); y = min(max(y, 0.), ny - 1.001); z = min(max(z, 0.), nz - 1.001); i, j, k = int(x), int(y), int(z); a, b, c = x - i, y - j, z - k
    w0, w1, w2, w3, w4, w5, w6, w7 = (1 - a) * (1 - b) * (1 - c), (1 - a) * (1 - b) * c, (1 - a) * b * (1 - c), (1 - a) * b * c, a * (1 - b) * (1 - c), a * (1 - b) * c, a * b * (1 - c), a * b * c
    p = lambda m: w0 * f[i, j, k, m] + w1 * f[i, j, k + 1, m] + w2 * f[i, j + 1, k, m] + w3 * f[i, j + 1, k + 1, m] + w4 * f[i + 1, j, k, m] + w5 * f[i + 1, j, k + 1, m] + w6 * f[i + 1, j + 1, k, m] + w7 * f[i + 1, j + 1, k + 1, m]
    return p(0), p(1), p(2), p(3)


@nb.njit(parallel=True, **fm)
def march(o3, b0, b1, b2, W, H, dist, M4, H10, w0, w1, occ, lo, dx, bs, nv, par, sunc, tosun, skyc, gndc, fl, seed, out, mask):
    """Проход луча сквозь дым. mask = 0: пиксель не считать, оставить как есть."""
    nx, ny, nz, _ = M4.shape; mx, my, mz, _ = H10.shape; two = par.shape[0] > 15; hx, hy, hz = lo[0] + nx * dx, lo[1] + ny * dx, lo[2] + nz * dx; ks, kd, kf, amp, f1, f2, glowk = par[0], par[1], par[2], par[3], par[4], par[5], par[6]
    for py in nb.prange(H):
        c10 = np.empty(10, np.float32)
        for px in range(W):
            if not mask[py, px]: continue
            d0, d1, d2 = b0[0] + (px + .5) * b1[0] + (py + .5) * b2[0], b0[1] + (px + .5) * b1[1] + (py + .5) * b2[1], b0[2] + (px + .5) * b1[2] + (py + .5) * b2[2]
            q = 1 / math.sqrt(d0 * d0 + d1 * d1 + d2 * d2); d0 *= q; d1 *= q; d2 *= q
            tn, tf = 0., dist[py, px]
            for (o, d, a, b) in ((o3[0], d0, lo[0], hx), (o3[1], d1, lo[1], hy), (o3[2], d2, lo[2], hz)):
                if abs(d) < 1e-7: d = 1e-7
                u, v = (a - o) / d, (b - o) / d
                if u > v: u, v = v, u
                tn = max(tn, u); tf = min(tf, v)
            if tn >= tf: out[py, px, 0] = 0; out[py, px, 1] = 0; out[py, px, 2] = 0; out[py, px, 3] = 1; continue
            h = dx * par[11]; s1 = (px * 73856093) ^ (py * 19349663) ^ (seed * 83492791); jit = ((s1 * 1103515245 + 12345) & 0x7fffffff) / 2147483647.
            t = tn + h * jit; Tr = 1.; R = G = B = 0.; cs = d0 * tosun[0] + d1 * tosun[1] + d2 * tosun[2]
            p1, p2, p3 = .62 * hg(cs, .55) + .38 * hg(cs, -.18), .7 * hg(cs, .28) + .3 * hg(cs, -.08), .0795775
            while t < tf and Tr > .010:
                hq = h if Tr > .45 else (h * 1.5 if Tr > .18 else h * 2.4)
                X, Y, Z = o3[0] + d0 * t, o3[1] + d1 * t, o3[2] + d2 * t; x, y, z = (X - lo[0]) / dx - .5, (Y - lo[1]) / dx - .5, (Z - lo[2]) / dx - .5
                I, J, K = min(max(int((x + .5) / bs), 0), occ.shape[0] - 1), min(max(int((y + .5) / bs), 0), occ.shape[1] - 1), min(max(int((z + .5) / bs), 0), occ.shape[2] - 1)
                if not occ[I, J, K]: t += h * 2.2; continue
                a, b, tt, st = tri4(M4, x, y, z); base = a + b
                if base < .004 and tt < .02: t += h; continue
                qx, qy, qz = min(max((x - .5) / 2, 0.), mx - 1.001), min(max((y - .5) / 2, 0.), my - 1.001), min(max((z - .5) / 2, 0.), mz - 1.001); ci, cj, ck = int(qx), int(qy), int(qz); u, v, w_ = qx - ci, qy - cj, qz - ck
                for c in range(10): c10[c] = ((H10[ci, cj, ck, c] * (1 - w_) + H10[ci, cj, ck + 1, c] * w_) * (1 - v) + (H10[ci, cj + 1, ck, c] * (1 - w_) + H10[ci, cj + 1, ck + 1, c] * w_) * v) * (1 - u) + ((H10[ci + 1, cj, ck, c] * (1 - w_) + H10[ci + 1, cj, ck + 1, c] * w_) * (1 - v) + (H10[ci + 1, cj + 1, ck, c] * (1 - w_) + H10[ci + 1, cj + 1, ck + 1, c] * w_) * v) * u
                n = 0.; ww = 1e-4; ns = 0.; relief = par[10] if Tr * (ks * a + kd * b) * hq > .004 else 0.
                for q_ in range(2):
                    w = w0 if q_ == 0 else w1
                    if w > .02:
                        w *= c10[6 + q_]; ww += w; A, BB, C = X + c10[3 * q_], Y + c10[3 * q_ + 1], Z + c10[3 * q_ + 2]
                        n += w * (.60 * wrap3(nv, A * f1, BB * f1, C * f1) + .40 * wrap3(nv, A * f2 + .31, BB * f2 + .17, C * f2 + .73))
                        if relief > 0:      # тот же шум на шаг ближе к солнцу: мелкие клубы затеняют друг друга
                            A += tosun[0] * .30; BB += tosun[1] * .30; C += tosun[2] * .30; ns += w * (.60 * wrap3(nv, A * f1, BB * f1, C * f1) + .40 * wrap3(nv, A * f2 + .31, BB * f2 + .17, C * f2 + .73))
                fw = min(1., ww * 1.5); am = amp * fw; n /= ww; ns /= ww; rl = 1. if relief <= 0. else min(1.45, max(.35, 1 - relief * fw * (ns - n)))
                e = min(1., base * 1.6); m = max(0., min(1.7, e * (1 + am * .5) + (n - .52) * am * (1.35 - .75 * e + .75 * min(1., tt * 1.6)))) / max(e, .05); m = min(m, 2.2)
                a *= m; b *= m; tm = tt * (.45 + 1.05 * n); hot = min(1., max(0., (tm - .30) / .55)); sg = (ks * a + kd * b) * (1 - .90 * hot)
                if tm > .05:
                    er, eg, eb = flame_rgb(tm); em = kf * min(1., (tm - .05) * 2.2) * min(1., a * 3 + .25)
                else: er = eg = eb = em = 0.
                if sg > 1e-4 or em > 0:
                    l = 3.3 * (p1 * math.exp(-st) + .50 * p2 * math.exp(-.30 * st) + .22 * p3 * math.exp(-.075 * st))
                    pw = 1 - .42 * math.exp(-1.2 * sg); l *= pw * rl
                    sk = c10[8]; gl = c10[9] * glowk; fa = a * ks / (sg + 1e-6); fb = 1 - fa
                    w2 = min(1., max(0., (Z - par[18]) / par[19])) if two else 0.      # второй цвет выше заданной высоты: чёрный выброс из трубы у С-300
                    r_, g_, b_ = .74 * fa + (par[12] * (1 - w2) + (par[15] * w2 if two else 0.)) * fb, .695 * fa + (par[13] * (1 - w2) + (par[16] * w2 if two else 0.)) * fb, .625 * fa + (par[14] * (1 - w2) + (par[17] * w2 if two else 0.)) * fb
                    gb = max(0., 1 - Z / 9.) * .5
                    cut = 1 / (1 + par[9] * gl); LR = r_ * ((sunc[0] * l + skyc[0] * sk + gndc[0] * gb * sk) * cut + gl); LG = g_ * ((sunc[1] * l + skyc[1] * sk + gndc[1] * gb * sk) * cut + gl * par[7]); LB = b_ * ((sunc[2] * l + skyc[2] * sk + gndc[2] * gb * sk) * cut + gl * par[8])
                    hh = min(hq, tf - t + 1e-4); k = math.exp(-sg * hh); f = Tr * (1 - k)
                    R += f * LR + Tr * em * er * hh; G += f * LG + Tr * em * eg * hh; B += f * LB + Tr * em * eb * hh; Tr *= k * math.exp(-em * .03 * hh)
                t += hq
            out[py, px, 0] = R; out[py, px, 1] = G; out[py, px, 2] = B; out[py, px, 3] = Tr


@nb.njit(parallel=True, **fm)
def cone(o3, b0, b1, b2, W, H, dist, P, D, L, inten, wid, wg, nv, tim, front, out):
    """Факел за соплом: сам факел тоньше сетки симуляции, поэтому считается отдельно."""
    for py in nb.prange(H):
        for px in range(W):
            d = np.empty(3, np.float32)
            for c in range(3): d[c] = b0[c] + (px + .5) * b1[c] + (py + .5) * b2[c]
            d /= math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
            # ближайшее сближение луча с осью
            w = o3 - P; b = d[0] * D[0] + d[1] * D[1] + d[2] * D[2]; dw = d[0] * w[0] + d[1] * w[1] + d[2] * w[2]; ew = D[0] * w[0] + D[1] * w[1] + D[2] * w[2]; q = 1 - b * b
            tc = (b * ew - dw) / max(q, 1e-4); sc = ew + b * tc
            if sc < -2 or sc > L + 2: continue
            sc = min(max(sc, 0.), L); tc = (P[0] + D[0] * sc - o3[0]) * d[0] + (P[1] + D[1] * sc - o3[1]) * d[1] + (P[2] + D[2] * sc - o3[2]) * d[2]
            rm = 1.75 + wg * 24.; x = w[0] + d[0] * tc - D[0] * sc; y = w[1] + d[1] * tc - D[1] * sc; z = w[2] + d[2] * tc - D[2] * sc
            if x * x + y * y + z * z > rm * rm * 1.3: continue
            hs = min(4., rm / math.sqrt(max(q, .08))); n = 40; h = 2 * hs / n; r_ = g_ = b_ = 0.
            for i in range(n):
                t = tc - hs + (i + .5) * h
                if t > dist[py, px] or t < 0: continue
                X, Y, Z = o3[0] + d[0] * t - P[0], o3[1] + d[1] * t - P[1], o3[2] + d[2] * t - P[2]; s = X * D[0] + Y * D[1] + Z * D[2]
                if s < 0 or s > L: continue
                r = math.sqrt(max(X * X + Y * Y + Z * Z - s * s, 0.)); u = s / L; nn = wrap3(nv, X * .33 + .5, Y * .33 - tim * 5.1 * D[1] * 6, Z * .33 - tim * 5.1 * D[2] * 6) - .5
                rad = (wid + wg * s) * (.185 + .42 * (1 - math.exp(-s * .50)) + .062 * s) * (1 + nn * .75 * min(1., s * .5)); f = max(0., 1 - r / rad)
                if f <= 0: continue
                tm = (1.55 - .62 * u) * min(1., f * 2.6) * (1 - u ** 3); k = inten * min(1., f * 2.2) * h * (1 - u) ** .45
                a, bb, c = flame_rgb(tm); r_ += a * k; g_ += bb * k; b_ += c * k
            out[py, px, 0] += r_ * front[py, px]; out[py, px, 1] += g_ * front[py, px]; out[py, px, 2] += b_ * front[py, px]


_view = {}
def to_display(rgb, look='AgX', exposure=0.):
    import PyOpenColorIO as ocio, bpy
    if look not in _view:
        cfg = ocio.Config.CreateFromFile(os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'colormanagement', 'config.ocio')); t = ocio.DisplayViewTransform(src='Linear Rec.709', display=[d for d in cfg.getDisplays() if 'sRGB' in d][0], view=look); lk = None
        g = ocio.GroupTransform(); 
        v = ocio.LegacyViewingPipeline(); t.setLooksBypass(False); v.setDisplayViewTransform(t)
        if look == 'AgX': v.setLooksOverrideEnabled(True); v.setLooksOverride('AgX - Medium High Contrast')
        _view[look] = v.getProcessor(cfg, cfg.getCurrentContext()).getDefaultCPUProcessor()
    a = np.ascontiguousarray(np.clip(rgb * 2. ** exposure, 0, 6e4), np.float32).copy(); _view[look].applyRGB(a); return np.clip(a, 0, 1)
