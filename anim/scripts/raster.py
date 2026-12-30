"""Растеризатор движущихся деталей: подкадры (размытие движения + сглаживание), текстуры, солнце, небо, свет факела."""
import math, numpy as np, numba as nb
from PIL import Image
from common import *
from smoke_sim import tri, fm
import launch_anim as LA
F = np.float32


def _tex(n):
    if PAC3 and n == 'cover':      # крышки PAC-3 целые и носят текстуру самого блока
        q = lambda k: np.asarray(Image.open(os.path.join(ROOT, 'textures', f'canister_pac3_{k}.jpg')).convert('RGB').resize((2048, 2048), Image.LANCZOS), F)[::-1] / 255.; b = q('Color'); return np.ascontiguousarray(np.dstack((np.where(b <= .04045, b / 12.92, ((b + .055) / 1.055) ** 2.4), q('Roughness')[..., :1], q('Metalness')[..., :1])).astype(F))
    b = np.asarray(Image.open(os.path.join(TEX, n + '_BaseColor.png')).convert('RGB'), F)[::-1] / 255.; o = np.asarray(Image.open(os.path.join(TEX, n + '_ORM.png')).convert('RGB').resize((b.shape[1], b.shape[0])), F)[::-1] / 255.
    return np.ascontiguousarray(np.dstack((np.where(b <= .04045, b / 12.92, ((b + .055) / 1.055) ** 2.4), o[..., 1:])).astype(F))


@nb.njit(parallel=True, **fm)
def draw(nt, tp, tn, tu, tm, o3, r3, u3, b3, fx, shy, W, H, Y0, Y1, X0, X1, tex0, tex1, tex2, limit, zb, idb, bc, jx, jy):
    """Растеризация одного подкадра полосами. Записывает глубину, номер треугольника и барицентрические координаты."""
    nb_ = 16; P = np.empty((nt, 3, 3), np.float32)
    for i in nb.prange(nt):
        for c in range(3):
            x, y, z = tp[i, c, 0] - o3[0], tp[i, c, 1] - o3[1], tp[i, c, 2] - o3[2]; d = -(x * b3[0] + y * b3[1] + z * b3[2]); P[i, c, 2] = d
            if d > .05: P[i, c, 0] = (fx * (x * r3[0] + y * r3[1] + z * r3[2]) / d + .5) * W - .5 + jx; P[i, c, 1] = (.5 * H / W + shy - fx * (x * u3[0] + y * u3[1] + z * u3[2]) / d) * W - .5 + jy
    for q in nb.prange(nb_):
        ya, yb = Y0 + (Y1 - Y0) * q // nb_, Y0 + (Y1 - Y0) * (q + 1) // nb_
        for i in range(nt):
            if P[i, 0, 2] <= .05 or P[i, 1, 2] <= .05 or P[i, 2, 2] <= .05: continue
            x0, y0, x1, y1, x2, y2 = P[i, 0, 0], P[i, 0, 1], P[i, 1, 0], P[i, 1, 1], P[i, 2, 0], P[i, 2, 1]
            a, b = max(ya, int(math.ceil(min(y0, y1, y2)))), min(yb - 1, int(math.floor(max(y0, y1, y2)))); c, d = max(X0, int(math.ceil(min(x0, x1, x2)))), min(X1 - 1, int(math.floor(max(x0, x1, x2))))
            if a > b or c > d: continue
            ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(ar) < 1e-9: continue
            for y in range(a, b + 1):
                for x in range(c, d + 1):
                    w1 = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / ar; w2 = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / ar; w0 = 1 - w1 - w2
                    if w0 < 0 or w1 < 0 or w2 < 0: continue
                    iz = w0 / P[i, 0, 2] + w1 / P[i, 1, 2] + w2 / P[i, 2, 2]; z = 1 / iz
                    if z < zb[y, x] and z < limit[y, x] + .03: zb[y, x] = z; idb[y, x] = i; bc[y, x, 0] = w1 / P[i, 1, 2] * z; bc[y, x, 1] = w2 / P[i, 2, 2] * z


@nb.njit(inline='always', **fm)
def smp(t, u, v):
    h, w = t.shape[0], t.shape[1]; x, y = (u - math.floor(u)) * w - .5, (v - math.floor(v)) * h - .5; i, j = int(math.floor(x)), int(math.floor(y)); a, b = x - i, y - j; r = np.empty(5, np.float32)
    for c in range(5): r[c] = (t[j % h, i % w, c] * (1 - a) + t[j % h, (i + 1) % w, c] * a) * (1 - b) + (t[(j + 1) % h, i % w, c] * (1 - a) + t[(j + 1) % h, (i + 1) % w, c] * a) * b
    return r


@nb.njit(parallel=True, **fm)
def shade(tp, tn, tu, tm, o3, Y0, Y1, X0, X1, tex0, tex1, tex2, zb, idb, bc, sund, sunc, skyc, hor, gnd, fp, fc, ts, sk, lo, dx, acc, cov, dep):
    for y in nb.prange(Y0, Y1):
        for x in range(X0, X1):
            i = idb[y, x]
            if i < 0: continue
            w1, w2 = bc[y, x]; w0 = 1 - w1 - w2; p = tp[i, 0] * w0 + tp[i, 1] * w1 + tp[i, 2] * w2; n = tn[i, 0] * w0 + tn[i, 1] * w1 + tn[i, 2] * w2; n = n / (math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) + 1e-9); u = tu[i, 0] * w0 + tu[i, 1] * w1 + tu[i, 2] * w2
            t = tex0 if tm[i] == 0 else tex1 if tm[i] == 1 else tex2; m = smp(t, u[0], u[1]); rough, met = max(m[3], .12), m[4]
            v = o3 - p; dist = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2); v = v / dist
            nv = n[0] * v[0] + n[1] * v[1] + n[2] * v[2]
            if nv < 0: n = -n; nv = -nv
            X, Y, Z = (p[0] - lo[0]) / dx - .5, (p[1] - lo[1]) / dx - .5, (p[2] - lo[2]) / dx - .5; ins = 0 < X < ts.shape[0] - 1 and 0 < Y < ts.shape[1] - 1 and Z < ts.shape[2] - 1
            Ts = math.exp(-.9 * tri(ts, X, Y, Z)) if ins else 1.; Sk = tri(sk, (X - .5) / 2, (Y - .5) / 2, (Z - .5) / 2) if ins else 1.
            f0 = .04; fr = (1 - max(nv, 0.)) ** 5; r = 2 * nv * n - v; up = r[2]
            q = min(1., max(0., up * (3. - 2 * rough) + .5)); kk = up if up > 0 else 0.
            nl = n[0] * sund[0] + n[1] * sund[1] + n[2] * sund[2]; h = v + sund; h = h / math.sqrt(h[0] ** 2 + h[1] ** 2 + h[2] ** 2); nh = max(0., n[0] * h[0] + n[1] * h[1] + n[2] * h[2]); al = rough * rough; dg = al * al / (3.14159 * ((nh * nh) * (al * al - 1) + 1) ** 2)
            spv = dg * .25 / max(.35, al + .3) * max(nl, 0.)
            hu = .5 + .5 * n[2]
            for c in range(3):
                F0 = f0 * (1 - met) + m[c] * met; Fr = F0 + (1 - F0) * fr * (1 - rough) ** 1.5
                E = (sunc[c] * max(nl, 0.) * Ts * .3183 + (skyc[c] * hu + gnd[c] * (1 - hu)) * (.6 + .4 * Sk)); env = ((skyc[c] * kk + hor[c] * (1 - kk)) * q + gnd[c] * (1 - q)) * (.6 + .4 * Sk)
                L = m[c] * (1 - met) * E + Fr * env + F0 * sunc[c] * spv * Ts
                for l in range(fp.shape[0]):
                    if fc[l, 0] <= 0: continue
                    d = fp[l] - p; d2 = d[0] ** 2 + d[1] ** 2 + d[2] ** 2 + .6; cs = (d[0] * n[0] + d[1] * n[1] + d[2] * n[2]) / math.sqrt(d2)
                    L += m[c] * fc[l, c] / d2 * max(0., cs * .85 + .15)
                acc[y, x, c] += L
            cov[y, x] += 1; dep[y, x] += dist


class Raster:
    RIM = None      # (высота среза, нос вышел, хвост вышел): всё, что ниже среза, ещё внутри контейнера и не рисуется

    def __init__(s, can, W, H, cam_o, basis, f, shy, dur=6., objs=None):
        """basis: оси камеры (вправо, вверх, назад); f: фокусное/ширина кадра."""
        s.geo = dict(np.load(os.path.join(CACHE, 'geo.npz'))); s.I = objs or LA.build(can, dur, s.geo); s.W, s.H, s.o, s.b, s.f, s.shy = W, H, cam_o.astype(F), [np.ascontiguousarray(a, F) for a in basis], f, shy; s.tex = [_tex(n) for n in ('missile', 'cover', 'rock')]
        s.G = {n: [s.geo[f'{n}:{k}'] for k in 'PCTNUm'] for n in {a['mesh'] for a in s.I}}; s.room(); s.near = float(os.environ.get('SHUTTER', .5)) / FPS

    def room(s): n = sum(len(s.G[a['mesh']][2]) for a in s.I); s.tp, s.tn, s.tu, s.tm = np.empty((n, 3, 3), F), np.empty((n, 3, 3), F), np.empty((n, 3, 2), F), np.empty(n, np.int32)

    def assemble(s, t, hide=()):
        k = 0
        for a in s.I:
            ta = t + a.get('ago', 0.)      # второй пуск подряд: обломки первого живут по своим часам
            if ta < a['born'] or ((a['mesh'] in hide or a['kind'] in hide) and 'ago' not in a): continue
            P, C, T, N, U, m = s.G[a['mesh']]; p, R, c = LA.at(a, ta)
            if a['kind'] == 'missile' and np.linalg.norm(p - s.o) > 400: continue
            if s.RIM and a['kind'] == 'missile' and ta < s.RIM[1]: continue
            q = P + (C - P) * c if c > 0 else P; q = (q * a['scale']) @ R.T.astype(F) + p;
            if s.RIM and a['kind'] == 'missile' and ta < s.RIM[2]: q[:, 2] = np.maximum(q[:, 2], s.RIM[0])
            n = len(T); s.tp[k:k + n] = q[T]
            if c > .02: e = s.tp[k:k + n]; nn = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12; s.tn[k:k + n] = nn[:, None]
            else: s.tn[k:k + n] = N @ R.T.astype(F)
            s.tu[k:k + n] = U; s.tm[k:k + n] = m; k += n
        return k

    def render(s, t, zlimit, sund, sunc, skyc, hor, gnd, fp, fc, ts, sk, lo, dx, sub=12, hide=()):
        """zlimit: глубина неподвижной сцены вдоль оси камеры. Возвращает цвет (умноженный на покрытие), покрытие, расстояние."""
        W, H = s.W, s.H; acc, cov, dep = np.zeros((H, W, 3), F), np.zeros((H, W), F), np.zeros((H, W), F); zb, idb, bc = np.empty((H, W), F), np.empty((H, W), np.int32), np.zeros((H, W, 2), F); g = np.random.default_rng(int(t * 1e4) + 1)
        A = lambda v: np.ascontiguousarray(v, F)
        for q in range(sub):
            tt = t + ((q + g.random()) / sub - .5) * s.near; n = s.assemble(max(tt, 0.), hide)
            if not n: continue
            zb[:] = 1e9; idb[:] = -1; draw(n, s.tp, s.tn, s.tu, s.tm, s.o, *s.b, s.f, s.shy, W, H, 0, H, 0, W, *s.tex, zlimit, zb, idb, bc, ((q * .618) % 1) - .5, ((q + .5) / sub) - .5)
            shade(s.tp, s.tn, s.tu, s.tm, s.o, 0, H, 0, W, *s.tex, zb, idb, bc, A(sund), A(sunc), A(skyc), A(hor), A(gnd), A(fp), A(fc), ts, sk, A(lo), dx, acc, cov, dep)
        return acc / sub, cov / sub, dep / np.maximum(cov, 1)
