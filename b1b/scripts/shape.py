"""Наружная форма B-1B: гладкие поверхности корпуса, крыла, хвоста и гондол.
Система: x вперёд, y влево, z вверх, метры; нос в нуле, s = -x. Земля на z = -3.49 при выпущенном шасси.
Форма подобрана по фотографиям и видео DVIDS / Викисклада, см. docs/B1B_REFERENCES.md."""
import numpy as np
from scipy.interpolate import PchipInterpolator as PC
GROUND = -3.49; HINGE = np.array([-23.6, 2.87, .22])
def tab(*p): p = np.array(p, float); f = PC(p[:, 0], p[:, 1], extrapolate=False); lo, hi = p[0], p[-1]; return lambda s: np.where(s <= lo[0], lo[1], np.where(s >= hi[0], hi[1], np.nan_to_num(f(np.clip(s, lo[0], hi[0])))))
END = 43.62
ZT = tab((0, .02), (.05, .06), (.12, .1), (.3, .2), (.65, .355), (1.43, .66), (1.85, .8), (3, 1.07), (3.78, 1.245), (4.35, 1.40), (4.82, 1.63), (5.3, 1.86), (5.7, 2.04), (6.15, 2.2), (6.9, 2.335), (7.6, 2.4), (8.8, 2.44), (10.2, 2.45), (11.6, 2.42), (12.8, 2.35), (14, 2.24), (15.4, 2.08), (16.5, 1.98), (17.6, 1.915), (19.3, 1.885), (21.3, 1.91), (23.4, 1.97), (25.5, 2.05), (27.7, 2.15), (30, 2.25), (32.5, 2.33), (34.5, 2.36), (36.5, 2.24), (38.5, 1.88), (40, 1.42), (41.3, .92), (42.2, .6), (43, .42), (43.35, .31), (43.55, .2), (END, .08))
ZB = tab((0, -.02), (.05, -.05), (.12, -.085), (.3, -.17), (.66, -.30), (1.13, -.41), (1.55, -.47), (2.2, -.505), (3.15, -.54), (4.5, -.55), (6, -.55), (8, -.52), (10, -.48), (12, -.45), (14, -.43), (20, -.42), (26, -.44), (28.5, -.55), (31, -.78), (34, -.9), (37, -.87), (39.5, -.75), (41.5, -.55), (42.7, -.38), (43.3, -.24), (43.55, -.13), (END, -.02))
A = tab((0, .02), (.05, .05), (.12, .09), (.3, .185), (.65, .33), (1.13, .47), (1.55, .575), (1.85, .64), (2.85, .8), (3.7, .905), (4.5, .99), (6, 1.12), (7.5, 1.23), (9, 1.3), (11, 1.33), (14, 1.33), (17, 1.3), (20, 1.3), (24, 1.42), (27, 1.72), (28.3, 1.84), (29.6, 1.78), (31.4, 1.57), (33, 1.36), (34.7, 1.17), (37.2, .93), (39.3, .75), (41, .58), (42.2, .44), (43, .34), (43.35, .26), (43.55, .16), (END, .05))
ZC = tab((0, 0), (1.85, .16), (4, .5), (6, .85), (9, 1.05), (12, 1.0), (14, .9), (17, .7), (20, .6), (28, .55), (32, .6), (36, .6), (39, .45), (42, .12), (END, .03))
NT = tab((0, 2.), (5, 2.05), (9, 2.15), (14, 2.1), (20, 1.9), (30, 1.8), (36, 1.75), (END, 2.)); NB = tab((0, 2.), (4, 2.1), (8, 2.5), (14, 3.), (28, 3.), (32, 2.4), (38, 2.1), (END, 2.))
GW = tab((8, .7), (10, 1.05), (12, 1.42), (13.2, 1.68), (14.85, 2.05), (16.6, 2.5), (18.15, 3.03), (19.66, 3.68), (21.3, 4.47), (22, 4.8), (22.6, 4.93), (24, 4.92), (25.4, 4.8), (26.5, 4.55), (28, 4.36), (30, 4.25), (31.2, 4.08), (32, 3.75), (32.6, 3.3), (33, 2.8), (33.3, 2.2))
GH = tab((8, .12), (10, .2), (12, .28), (14, .36), (16, .43), (19, .50), (22, .56), (24, .62), (26.5, .69), (28.3, .67), (29.3, .58), (30.3, .46), (31.4, .36), (32.4, .26), (33.3, .15)); GZ = tab((8, -.35), (12, -.2), (16, -.02), (19, .06), (22, .13), (24, .19), (26.5, .26), (28.3, .23), (29.3, .1), (30.3, -.06), (31.4, -.22), (32.4, -.36), (33.3, -.5))
KB = tab((8, .02), (10, .25), (13, .6), (16, .85), (20, 1.0), (24, .9), (26.5, .65), (28.4, .5), (31, .5), (33.3, .05))
def _d(y, z, a, zc, up, dn, nu, nd):
    """Приближённое расстояние до сверхэллипса с разными верхом и низом."""
    def F(y, z): t = z - zc; b = np.where(t > 0, up, dn); n = np.where(t > 0, nu, nd); return (np.abs(y / a) ** n + np.abs(t / b) ** n + 1e-12) ** (1 / n)
    e = 1e-4; f = F(y, z); g = np.hypot((F(y + e, z) - F(y - e, z)) / (2 * e), (F(y, z + e) - F(y, z - e)) / (2 * e)); return (f - 1) / np.maximum(g, 1e-6)
def _g(y, z, w, zc, h):
    def F(y, z): return (np.abs(y / w) ** 3.4 + np.abs((z - zc) / h) ** 2.2 + 1e-12) ** (1 / 2.6)
    e = 1e-4; f = F(y, z); g = np.hypot((F(y + e, z) - F(y - e, z)) / (2 * e), (F(y, z + e) - F(y, z - e)) / (2 * e)); return (f - 1) / np.maximum(g, 1e-6)
def field(s, y, z):
    d = _d(y, z, A(s), ZC(s), ZT(s) - ZC(s), ZC(s) - ZB(s), NT(s), NB(s))
    m = (s > 8) & (s < 33.3)
    if np.any(m):
        g = _g(y, z, GW(s), GZ(s), GH(s)); k = KB(s); h = np.clip(.5 + .5 * (g - d) / k, 0, 1); u = g * (1 - h) + d * h - k * h * (1 - h)
        lo = z < GZ(s); u = np.where(lo, np.minimum(d, g) - .12 * np.maximum(0, 1 - np.abs(d - g) / .3) ** 2 * .3, u); d = np.where(m, u, d)
    return d
_N = 193
def section(s, n=_N):
    """Полусечение корпуса на станции s: от верхней точки до нижней, равномерно по длине дуги."""
    s = np.atleast_1d(s).astype(float); o = np.where((s > 8) & (s < 33.3), np.clip(GZ(s), -.2, .5), (ZT(s) + ZB(s)) / 2); o = np.where(s < 12, (ZT(s) + ZB(s)) / 2 * (1 - np.clip((s - 8) / 4, 0, 1)) + o * np.clip((s - 8) / 4, 0, 1), o); o = np.where(s > 29, o * (1 - np.clip((s - 29) / 4, 0, 1)) + (ZT(s) + ZB(s)) / 2 * np.clip((s - 29) / 4, 0, 1), o)
    th = np.linspace(0, np.pi, 721); c, q = np.cos(th), np.sin(th); S_ = s[:, None]; O = o[:, None]
    lo = np.zeros((len(s), len(th))); hi = np.full_like(lo, 7.)
    rs = np.linspace(0, 6.5, 131)[1:]; first = np.full_like(lo, np.nan)
    for r in rs:                                                     # первое пересечение луча с поверхностью
        out = field(S_, r * q[None], O + r * c[None]) > 0; new = out & np.isnan(first); first[new] = r
    lo = np.nan_to_num(first, nan=6.5) - .05; hi = lo + .05
    for _ in range(18): m = (lo + hi) / 2; out = field(S_, m * q[None], O + m * c[None]) > 0; hi = np.where(out, m, hi); lo = np.where(out, lo, m)
    r = (lo + hi) / 2; Y = r * q; Z = O + r * c; Y[:, 0] = Y[:, -1] = 0
    L = np.concatenate([np.zeros((len(s), 1)), np.cumsum(np.hypot(np.diff(Y, axis=1), np.diff(Z, axis=1)), 1)], 1); t = np.linspace(0, 1, n); R = np.empty((len(s), n, 3))
    for i in range(len(s)): l = L[i] / max(L[i, -1], 1e-9); R[i, :, 0] = -s[i]; R[i, :, 1] = np.interp(t, l, Y[i]); R[i, :, 2] = np.interp(t, l, Z[i])
    return R
def trace(f, cy, cz, n, m=721, rmax=3.2):
    """Замкнутый контур f(y,z)=0 вокруг точки (cy,cz), n точек равномерно по длине, начиная сверху и дальше наружу (+y)."""
    th = np.linspace(0, 2 * np.pi, m); c, q = np.cos(th), np.sin(th); first = np.full(m, np.nan)
    for r in np.linspace(0, rmax, 161)[1:]: new = (f(cy + r * q, cz + r * c) > 0) & np.isnan(first); first[new] = r
    hi = np.nan_to_num(first, nan=rmax); lo = hi - rmax / 160
    for _ in range(18): m_ = (lo + hi) / 2; o = f(cy + m_ * q, cz + m_ * c) > 0; hi = np.where(o, m_, hi); lo = np.where(o, lo, m_)
    Y, Z = cy + lo * q, cz + lo * c; l = np.concatenate([[0], np.cumsum(np.hypot(np.diff(Y), np.diff(Z)))]); t = np.linspace(0, l[-1], n + 1)[:-1]; return np.interp(t, l, Y), np.interp(t, l, Z)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def rbox(y, z, y0, y1, z0, z1, r): qy = np.abs(y - (y0 + y1) / 2) - (y1 - y0) / 2 + r; qz = np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2 + r; return np.hypot(np.maximum(qy, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qy, qz), 0) - r
# гондола: коробка воздухозаборника переходит в два круглых двигателя
EY = (2.84, 4.60); EZ = -1.30; N0, N1 = 20.55, 31.9
N_IN = tab((20.55, 2.28), (23, 2.2), (26, 2.12), (29, 2.1), (31.9, 2.15)); N_OUT = tab((20.55, 4.45), (22.5, 4.62), (25, 5.05), (27.5, 5.36), (29.5, 5.38), (31.9, 5.28))
N_TOP = tab((20.55, -.57), (22, -.5), (24, -.35), (31.9, -.45)); N_BOT = tab((20.55, -1.78), (22, -1.88), (24, -2.05), (26.5, -2.26), (28.5, -2.26), (30.3, -2.12), (31.9, -1.93))
N_R = tab((20.55, .10), (22.5, .2), (25, .45), (28, .7), (31.9, .75)); N_E = tab((20.55, -.3), (23, .05), (25, .40), (27.5, .72), (30, .78), (31.9, .735)); N_B = tab((20.55, 0), (28, 0), (31.2, .16), (31.9, .3))
def nacelle(s, n=56):
    b = float(N_B(s)); r = float(N_E(s))
    def f(y, z):
        q = rbox(y, z, float(N_IN(s)) + b, float(N_OUT(s)) - b, float(N_BOT(s)), float(N_TOP(s)) - b, min(float(N_R(s)), .74)); a = np.minimum(np.hypot(y - EY[0], z - EZ), np.hypot(y - EY[1], z - EZ)) - r; return smin(q, a, .12)
    Y, Z = trace(f, 3.4, -1.25, n); return np.stack([np.full(n, -s), Y, Z], 1)
def foil(c, tc, n=17, camber=.0, te=.004):
    """Профиль крыла: замкнутый контур (x вперёд от передней кромки = 0, z)."""
    u = (1 - np.cos(np.linspace(0, np.pi, n))) / 2; y = 5 * tc * (.2969 * np.sqrt(u) - .126 * u - .3516 * u ** 2 + .2843 * u ** 3 - .1036 * u ** 4) + te * u / 2; m = camber * 4 * u * (1 - u)
    return np.stack([-u * c, (m + y) * c], 1), np.stack([-u * c, (m - y) * c], 1)
# крыло при стреловидности 0 относительно шарнира: размах y → передняя кромка x, хорда, толщина
W_LE = tab((-1.2, 2.30), (2.2, 2.44), (17.5, 2.44), (17.95, 2.36), (18.4, 1.98), (18.75, 1.42), (19.0, .62)); W_TE = tab((-1.2, -2.2), (2.2, -2.75), (5.7, -2.24), (19.0, .10))
W_TC = tab((-1.2, .115), (5, .115), (18.4, .085), (19, .05)); W_Z = lambda y: 0 * y + .02
# киль: высота z → передняя, задняя кромки (s), толщина; стабилизатор: размах y → то же
F_LE = tab((2.0, 35.0), (2.87, 36.32), (3.4, 37.05), (5.9, 40.5), (6.3, 41.0), (6.55, 41.45), (6.68, 42.0), (6.74, 42.6)); F_TE = tab((2.0, 41.75), (2.87, 42.03), (6.2, 42.98), (6.6, 43.05), (6.74, 42.95)); F_TC = tab((2, .105), (6.3, .09), (6.74, .05))
S_Z = 2.62; S_LE = tab((.2, 37.1), (.55, 37.5), (6.3, 42.75), (6.7, 43.2), (6.95, 43.75), (7.05, 44.2)); S_TE = tab((.2, 42.45), (.6, 42.62), (6.9, 44.72), (7.05, 44.62)); S_TC = tab((.2, .10), (6.5, .08), (7.05, .04))
def airfoil_ring(le, c, tc, n):
    a, b = foil(c, tc, n); return np.concatenate([a, b[-1:0:-1]])                 # верх от носка к задней кромке, потом низ обратно
def wing(ys, n=17):
    R = []
    for y in ys: c = float(W_LE(y) - W_TE(y)); q = airfoil_ring(0, c, float(W_TC(y)), n); R.append(np.stack([W_LE(y) + q[:, 0], np.full(len(q), y), q[:, 1] + W_Z(y)], 1))
    return np.array(R)
def place_wing(P, sweep, side=1):
    a = np.radians(sweep); c, d = np.cos(a), np.sin(a); x, y = P[..., 0], P[..., 1]; return np.stack([HINGE[0] + x * c - y * d, side * (HINGE[1] + y * c + x * d), HINGE[2] + P[..., 2]], -1)
def fin(zs, n=13):
    R = []
    for z in zs: c = float(F_TE(z) - F_LE(z)); q = airfoil_ring(0, c, float(F_TC(z)), n); R.append(np.stack([-F_LE(z) + q[:, 0], q[:, 1], np.full(len(q), z)], 1))
    return np.array(R)
def stab(ys, n=13):
    R = []
    for y in ys: c = float(S_TE(y) - S_LE(y)); q = airfoil_ring(0, c, float(S_TC(y)), n); R.append(np.stack([-S_LE(y) + q[:, 0], np.full(len(q), y), S_Z + q[:, 1]], 1))
    return np.array(R)
