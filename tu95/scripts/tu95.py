"""Ту-95МС. Только внешний вид. Оси: X вперёд, Y влево, Z вверх, метры, земля на нуле.
Размеры общеизвестные (размах 50,04, длина 49,13 со штангой, высота 13,3, винт 5,6); остальное по памяти о машине,
пока нет фотографий пользователя (см. docs/TU95_REFERENCES.md)."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from geo import (Part, Patch, arr, unit, trans, rot, about, grid, loft, flat, hull, box, prism, revolve, tube, smooth_path, mirror)

ZF = 3.75                                    # ось фюзеляжа
NSEG = 48                                    # граней по кругу фюзеляжа
NOSE_WELL = (11.2, 14.8, 22.5)               # ниша передней стойки: x0, x1, полуугол от низа
BAY = (-4.6, 3.4, 30.0)                      # бомбоотсек

# ---------------------------------------------------------------- фюзеляж
FUS = np.array([                             # x, полуширина, вверх, вниз, сдвиг оси
    (-22.50, .30, .34, .30, .40), (-22.30, .55, .62, .50, .40), (-21.90, .70, .80, .62, .40), (-21.00, .80, .92, .72, .40),
    (-19.50, .92, .98, .84, .36), (-17.00, 1.10, 1.10, 1.06, .26), (-14.00, 1.32, 1.30, 1.30, .12), (-11.00, 1.43, 1.43, 1.43, .02),
    (-8.00, 1.45, 1.45, 1.45, 0), (0.0, 1.45, 1.45, 1.45, 0), (10.0, 1.45, 1.45, 1.45, 0), (17.00, 1.45, 1.45, 1.45, 0),
    (18.50, 1.44, 1.52, 1.45, -.02), (19.50, 1.41, 1.53, 1.43, -.07), (20.30, 1.36, 1.40, 1.40, -.12), (21.00, 1.28, 1.04, 1.34, -.20),
    (21.50, 1.17, .94, 1.23, -.24), (22.10, .95, .79, .99, -.27), (22.60, .66, .56, .66, -.29), (22.88, .38, .33, .36, -.30), (23.00, .04, .04, .04, -.30)])
_fi = [PchipInterpolator(FUS[:, 0], FUS[:, i]) for i in range(1, 5)]


def fus_sec(x):
    return [float(f(x)) for f in _fi]


def fpt(x, th, k=1.0, off=0.0):
    """Точка на фюзеляже: x, угол от верха (градусы, 90 = левый борт). k сжимает к оси, off добавляет наружу."""
    w, rt, rb, zc = fus_sec(x); a = math.radians(th); c = math.cos(a)
    y = (w + off) * math.sin(a) * k; z = ZF + zc + ((rt if c > 0 else rb) + off) * c * k
    return arr(x, y, z)


def fus_xs():
    key = list(FUS[:, 0]) + [NOSE_WELL[0], NOSE_WELL[1], BAY[0], BAY[1], 19.0, 20.65, 22.35]
    key = sorted(set(round(float(k), 3) for k in key)); out = []
    for a, b in zip(key[:-1], key[1:]):
        m = max(1, int(math.ceil((b - a) / 1.15)))
        out += list(np.linspace(a, b, m, endpoint=False))
    return out + [key[-1]]


def fuselage(p):
    xs = fus_xs(); th = np.linspace(0, 360, NSEG + 1)
    rings = np.array([[fpt(x, t) for t in th] for x in xs])

    def holes(c):
        w = np.abs(c[:, 1]); below = c[:, 2] < ZF
        ang = np.degrees(np.arctan2(w, ZF - c[:, 2]))
        m = np.zeros(len(c), bool)
        for x0, x1, half in (NOSE_WELL, BAY):
            m |= (c[:, 0] > x0) & (c[:, 0] < x1) & below & (ang < half)
        return m
    p.add(loft(rings, 'paint', 'fus', chunk=11.5, skip=holes))
    # торцы: острие носа и хвост под пушками
    for x, s in ((xs[0], -1), (xs[-1], 1)):
        v = np.array([fpt(x, t) for t in th[:-1]]); c = v.mean(0); v = np.concatenate([[c], v]); n = len(v) - 1
        f = np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])
        if np.cross(v[f[0, 1]] - v[0], v[f[0, 2]] - v[0])[0] * s < 0: f = f[:, ::-1]
        p.add(Patch(v, np.tile((s, 0, 0.), (len(v), 1)), np.stack([v[:, 1], v[:, 2]], 1), f, 'paint', 'plain', .6))
    for x0, x1, half in (NOSE_WELL, BAY):
        well(p, x0, x1, half)


def hole_xs(x0, x1):
    return [x for x in fus_xs() if x0 - 1e-3 <= x <= x1 + 1e-3]


def well(p, x0, x1, half):
    """Стенки и потолок ниши, видны при открытых створках."""
    xs = hole_xs(x0, x1); n = int(round(half * 2 / (360 / NSEG))); th = np.linspace(180 - half, 180 + half, n + 1); K = .45
    top = np.array([[fpt(x, t, K) for t in th] for x in xs])
    def pr(P): d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))]); return np.stack([np.tile(np.linspace(0, 2, P.shape[1]), (P.shape[0], 1)), np.repeat(d[:, None], P.shape[1], 1)], 2)
    p.add(grid(top, pr(top), False, lambda c: np.tile((0, 0, -1.), (len(c), 1)), 'bay', 'bay', .6))
    for t, s in ((th[0], -1), (th[-1], 1)):                                   # боковые стенки смотрят внутрь ниши
        P = np.array([[fpt(x, t), fpt(x, t, K)] for x in xs])
        p.add(grid(P, pr(P), False, lambda c, s=s: np.tile((0, s, 0.), (len(c), 1)), 'bay', 'bay', .5))
    for x, s in ((x0, 1), (x1, -1)):
        P = np.array([[fpt(x, t), fpt(x, t, K)] for t in th])
        p.add(grid(P, pr(P), False, lambda c, s=s: np.tile((s, 0, 0.), (len(c), 1)), 'bay', 'bay', .5))


def door(name, atlas, x0, x1, a0, a1, hinge):
    """Створка по форме фюзеляжа от угла a0 до a1, петля на угле hinge."""
    xm = (x0 + x1) / 2
    q = Part(name, atlas, 'Fuselage', fpt(xm, hinge))
    xs = [x0 + .02] + [x for x in hole_xs(x0, x1)[1:-1]] + [x1 - .02]
    n = max(2, int(round(abs(a1 - a0) / (360 / NSEG)))); th = np.linspace(a0, a1, n + 1)
    for off, s, zone in ((.012, 1, 'paint'), (-.035, -1, 'bay')):
        P = np.array([[fpt(x, t, 1, off) for t in th] for x in xs])
        uv = np.stack([np.tile((th - a0) * math.pi / 180 * 1.45, (len(xs), 1)), np.repeat(np.array(xs)[:, None], len(th), 1)], 2)
        q.add(grid(P, uv, False, lambda c, s=s: s * unit(c - arr(0, 0, ZF) * 1 - np.stack([c[:, 0], 0 * c[:, 0], 0 * c[:, 0]], 1)), zone, 'door' if s > 0 else 'bay'))
    for t in (a0, a1):                                                        # кромки
        P = np.array([[fpt(x, t, 1, .012), fpt(x, t, 1, -.035)] for x in xs])
        s = 1 if t == max(a0, a1) else -1
        uv = np.stack([np.tile((0, .05), (len(xs), 1)), np.repeat(np.array(xs)[:, None], 2, 1)], 2)
        q.add(grid(P, uv, False, lambda c, t=t, s=s: np.tile((0, s * math.cos(math.radians(t)), -s * math.sin(math.radians(t))), (len(c), 1)), 'paint', 'plain'))
    return q


# ---------------------------------------------------------------- несущие поверхности
def airfoil_t(x, t):
    x = np.clip(x, 0, 1)
    return 5 * t * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1030 * x ** 4)


class Surf:
    """Крыло, киль или стабилизатор: таблица (s, x передней кромки, хорда, толщина)."""
    def __init__(self, table, base, e_span, e_norm, camber=0.0):
        self.T = np.array(table, float); self.base = base; self.es = arr(*e_span); self.en = arr(*e_norm); self.camber = camber

    def le(self, s): return np.interp(s, self.T[:, 0], self.T[:, 1])
    def ch(self, s): return np.interp(s, self.T[:, 0], self.T[:, 2])
    def th(self, s): return np.interp(s, self.T[:, 0], self.T[:, 3])

    def pt(self, s, xf, side, k=1.0, off=0.0):
        s = np.asarray(s, float); xf = np.asarray(xf, float)
        c = self.ch(s); h = (self.camber * 4 * xf * (1 - xf) + side * airfoil_t(xf, self.th(s)) * k) * c + side * off
        x = self.le(s) - xf * c
        return (x[..., None] * arr(1, 0, 0) + s[..., None] * self.es + (self.base(s) + h)[..., None] * self.en)

    def spans(self, a, b, step=1.6):
        key = [a] + [s for s in self.T[:, 0] if a < s < b] + [b]; out = []
        for u, v in zip(key[:-1], key[1:]):
            out += list(np.linspace(u, v, max(1, int(math.ceil((v - u) / step))), endpoint=False))
        return np.array(out + [b])

    def panel(self, a, b, x0, x1, kind, zone='paint', n=16, step=1.6, chunk=9.0, caps=(True, True)):
        """Кусок от s=a до s=b между долями хорды x0 и x1. x0>0 это рулевая поверхность с круглым носком."""
        ss = self.spans(a, b, step)
        u = (1 - np.cos(np.linspace(0, math.pi, n))) / 2 if x0 == 0 else np.linspace(0, 1, n) ** 1.4
        xf = x0 + (x1 - x0) * u
        k = np.ones(n)
        if x0 > 0: k = np.clip(np.sqrt(np.clip((xf - x0) / .05, 0, 1)) * .75 + .25, 0, 1)
        out = []
        chunks = []; i = 0
        while i < len(ss) - 1:
            j = i + 1
            while j < len(ss) - 1 and ss[j + 1] - ss[i] <= chunk: j += 1
            chunks.append(ss[i:j + 1]); i = j
        for side in (1, -1):
            for sub in chunks:
                S, X = np.meshgrid(sub, xf, indexing='ij')
                P = self.pt(S, X, side, k[None, :])
                uv = np.stack([S, X * self.ch(S)], 2)
                if side < 0: uv = uv * arr(-1, 1)
                nn = self.en * side
                out.append(grid(P, uv, False, lambda c, nn=nn: np.tile(nn, (len(c), 1)), zone, kind + ('_up' if side > 0 else '_lo')))
        # закрывающие стенки: задняя (если крыло обрезано) и передняя (нос рулевой поверхности)
        for frac, sgn, kk in ((x1, -1, 1.0), (x0, 1, float(k[0]))):
            if (sgn < 0 and x1 >= .999) or (sgn > 0 and x0 <= 0): continue
            P = np.stack([self.pt(ss, np.full(len(ss), frac), 1, kk), self.pt(ss, np.full(len(ss), frac), -1, kk)], 1)
            uv = np.stack([np.repeat(ss[:, None], 2, 1), np.stack([np.zeros(len(ss)), np.linalg.norm(P[:, 0] - P[:, 1], axis=1)], 1)], 2)
            out.append(grid(P, uv, False, lambda c, s=sgn: np.tile((s, 0, 0.), (len(c), 1)), zone, 'gap'))
        for s, sgn, use in ((a, -1, caps[0]), (b, 1, caps[1])):
            if not use: continue
            P = np.stack([self.pt(np.full(n, s), xf, 1, k), self.pt(np.full(n, s), xf, -1, k)], 0)
            uv = np.stack([np.tile(xf * self.ch(s), (2, 1)), np.stack([self.pt(np.full(n, s), xf, q, k) @ self.en for q in (1, -1)])], 2)
            out.append(grid(P, uv, False, lambda c, v=self.es * sgn: np.tile(v, (len(c), 1)), zone, 'plain'))
        return out

    def cut(self, a, b, x0, x1=1.0, kind='ctl', **kw):
        """Рулевая поверхность и её ось шарнира: (лоскуты, точка, направление)."""
        pa = self.pt(a, x0 + .012, 0); pb = self.pt(b, x0 + .012, 0)
        return self.panel(a, b, x0, x1, kind, **kw), (pa + pb) / 2, unit(pb - pa)


def wing_z(s): return ZF + .10 - np.asarray(s, float) * math.tan(math.radians(1.8))


WING = Surf([(0.0, 8.00, 10.20, .125), (1.45, 6.90, 9.60, .125), (6.30, 3.10, 7.45, .118), (12.40, -1.65, 5.55, .108), (23.80, -10.29, 3.02, .100),
             (24.60, -10.98, 2.78, .095), (24.92, -11.55, 2.20, .085), (25.02, -12.25, 1.35, .070)], wing_z, (0, 1, 0), (0, 0, 1), camber=.012)
STAB = Surf([(.40, -14.30, 5.45, .095), (7.25, -19.75, 2.20, .085), (7.55, -20.25, 1.60, .070)], lambda s: np.full(np.shape(s), ZF + .38), (0, 1, 0), (0, 0, 1))
FIN = Surf([(4.60, -12.55, 9.25, .095), (5.40, -13.40, 8.20, .095), (12.60, -19.55, 3.45, .080), (13.05, -20.05, 3.00, .075), (13.30, -20.80, 1.90, .060)],
           lambda s: np.zeros(np.shape(s)), (0, 0, 1), (0, 1, 0))
FLAP_X = .74
FLAPS = {'FlapIn': (1.62, 5.45), 'FlapOut': (7.15, 16.25), 'Aileron': (16.55, 23.75)}
FENCES = (8.9, 14.7, 19.6)
ENG = {1: 6.30, 2: 12.40}                    # внутренняя и внешняя гондолы


def wing(p):
    cuts = [FLAPS['FlapIn'], FLAPS['FlapOut'], FLAPS['Aileron']]
    marks = [1.15] + [v for c in cuts for v in (c[0] - .03, c[1] + .03)] + [25.02]
    for i, (a, b) in enumerate(zip(marks[:-1], marks[1:])):
        cutout = i % 2 == 1
        p.add(WING.panel(a, b, 0.0, FLAP_X - .004 if cutout else 1.0, 'wing', n=18, caps=(not cutout and i > 0, not cutout)))
    for s in FENCES:                                                          # аэродинамические гребни
        xf = np.array((0, .02, .10, .25, .45, .65, .85, .97)); base = WING.pt(np.full(len(xf), s), xf, 1)
        low = WING.pt(s, .03, -1)
        poly = [(float(low[0]), float(low[2]) + .02)] + [(float(q[0]), float(q[2]) - .02) for q in base]
        h = (.10, .19, .24, .24, .23, .22, .19, .05)
        poly += [(float(q[0]) + (.10 if j == 0 else 0), float(q[2]) + h[j]) for j, q in reversed(list(enumerate(base)))]
        p.add(prism(poly, (0, s, 0), (1, 0, 0), (0, 0, 1), .035, 'paint', 'plain', .7))


# ---------------------------------------------------------------- двигатели
def engine_pos(k):
    y = ENG[k]; z = float(wing_z(y)) - .12; le = float(WING.le(y))
    return y, z, le


NAC = {1: [(5.85, .66, .66, 0), (5.76, .72, .72, 0), (5.10, .775, .80, -.01), (4.00, .80, .86, -.04), (2.60, .80, .90, -.09), (.80, .80, .93, -.15),
           (-1.00, .81, .93, -.24), (-3.00, .82, .93, -.42), (-4.50, .81, .88, -.50), (-6.00, .68, .70, -.46), (-7.40, .43, .43, -.36), (-8.50, .05, .05, -.27)],
       2: [(1.15, .66, .66, 0), (1.06, .72, .72, 0), (.40, .775, .80, -.01), (-.70, .80, .84, -.03), (-2.00, .78, .83, -.08), (-3.30, .72, .75, -.14),
           (-4.60, .59, .61, -.20), (-5.80, .38, .39, -.23), (-6.90, .05, .05, -.23)]}
PROP_X = {1: (7.00, 6.30), 2: (2.30, 1.60)}


def nacelle(p, k):
    y, z, le = engine_pos(k); T = np.array(NAC[k], float)[::-1]
    fs = [PchipInterpolator(T[:, 0], T[:, i]) for i in (1, 2, 3)]
    xs = []
    for a, b in zip(T[:-1, 0], T[1:, 0]):
        xs += list(np.linspace(a, b, max(1, int(math.ceil((b - a) / .75))), endpoint=False))
    xs.append(T[-1, 0]); th = np.linspace(0, math.tau, 33)
    rings = np.array([[(x, y + float(fs[0](x)) * math.sin(t), z + float(fs[2](x)) + float(fs[1](x)) * math.cos(t)) for t in th] for x in xs])
    p.add(loft(rings, 'paint', f'nac{k}', chunk=7.5))
    v = rings[0][:-1]; c = v.mean(0); v = np.concatenate([[c], v]); m = len(v) - 1                 # задний торец
    f = np.array([(0, 1 + (i + 1) % m, 1 + i) for i in range(m)])
    if np.cross(v[f[0, 1]] - v[0], v[f[0, 2]] - v[0])[0] > 0: f = f[:, ::-1]
    p.add(Patch(v, np.tile((-1, 0, 0.), (len(v), 1)), np.stack([v[:, 1], v[:, 2]], 1), f, 'paint', 'plain'))
    xl = T[-1, 0]                                                             # кольцевой воздухозаборник
    p.add(revolve([(-.30, .44), (-.30, .585)], (xl, y, z), (1, 0, 0), 32, 'soot', 'plain'))
    p.add(revolve([(-.30, .585), (-.06, .605), (.03, .635), (.0, .662)], (xl, y, z), (1, 0, 0), 32, 'metal', 'plain', sharp=70))
    for s in (1, -1):                                                         # выхлопные патрубки
        ex = le - 2.05; ax = unit(arr(-1, .13 * s, -.06)); o = arr(ex + .55, y + s * .66, z - .42)
        p.add(revolve([(0, .19), (.35, .27), (1.05, .25), (1.07, .225)], o, ax, 20, 'exhaust', 'plain', squash=(.85, 1.0)))
        p.add(revolve([(1.07, .225), (.60, .19), (.60, 0)], o, ax, 20, 'soot', 'plain', squash=(.85, 1.0)))
    # маслорадиатор: ковш под гондолой
    px = le + .9 if k == 1 else le + .8
    p.add(hull([(px + .55, y - .26, z - .72), (px + .55, y + .26, z - .72), (px + .55, y - .22, z - 1.08), (px + .55, y + .22, z - 1.08),
                (px - .3, y - .34, z - .65), (px - .3, y + .34, z - .65), (px - .2, y - .28, z - 1.14), (px - .2, y + .28, z - 1.14),
                (px - 1.5, y - .2, z - .75), (px - 1.5, y + .2, z - .75)], 'paint', 'plain'))
    p.add(box((px + .56, y, z - .90), (.03, .40, .28), zone='soot'))


BLADE = np.array([  # радиус, хорда, толщина, угол к плоскости винта
    (.52, .22, .22, 60), (.74, .24, .18, 57), (.92, .38, .095, 53), (1.22, .50, .068, 46), (1.62, .545, .052, 38),
    (2.02, .545, .042, 32), (2.40, .505, .033, 27), (2.62, .455, .027, 25), (2.73, .35, .020, 24), (2.80, .14, .010, 23)])


def blade(center, phi, d, m=14):
    """Лопасть: phi угол в плоскости винта, d направление вращения (+1 передний ряд, -1 задний)."""
    rho = arr(0, math.cos(phi), math.sin(phi)); tang = arr(0, -math.sin(phi), math.cos(phi)) * d; ex = arr(1, 0, 0)
    t = np.linspace(0, math.tau, m + 1); rings = []; uv = []
    for r, c, th, beta in BLADE:
        b = math.radians(beta); cd = math.cos(b) * tang + math.sin(b) * ex; nd = unit(np.cross(rho, cd))
        u = np.cos(t) * c / 2; v = np.sin(t) * th / 2 * (1 + .25 * np.cos(t))
        rings.append(center + rho * r + cd * u[:, None] + nd * v[:, None])
        uv.append(np.stack([(t / math.tau - .5) * 2 * c, np.full(m + 1, r)], 1))
    rings = np.array(rings); uv = np.array(uv); cen = rings[:, :-1].mean(1)

    def outward(q):
        i = np.argmin(((q[:, None] - cen[None]) ** 2).sum(2), 1); return q - cen[i]
    g = grid(rings, uv, True, outward, 'blade', 'blade', 1.2)
    v = rings[-1][:-1]; v = np.concatenate([[v.mean(0)], v]); n = len(v) - 1
    f = np.array([(0, 1 + i, 1 + (i + 1) % n) for i in range(n)])
    if np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]).sum(0) @ rho < 0: f = f[:, ::-1]
    tip = Patch(v, np.tile(rho, (len(v), 1)), np.stack([(v - center) @ ex, np.linalg.norm((v - center)[:, 1:], axis=1)], 1), f, 'blade', 'blade')
    cuff = revolve([(.45, .17), (.62, .165), (.80, .125)], center, rho, 12, 'spinner', 'plain')
    return [g, tip] + cuff


def prop(p, front, k):
    y, z, _ = engine_pos(k); x = PROP_X[k][0 if front else 1]; o = arr(x, y, z)
    if front:
        p.add(revolve([(-.29, 0), (-.29, .55), (-.25, .595), (.28, .60), (.46, .555), (.68, .455), (.90, .31), (1.06, .165), (1.14, .06), (1.16, 0)], o, (1, 0, 0), 32, 'spinner', 'spinner', sharp=55))
        p.add(revolve([(.30, .606), (.36, .592)], o, (1, 0, 0), 32, 'dark', 'plain'))
    else:
        p.add(revolve([(-.37, 0), (-.37, .555), (-.32, .598), (.30, .598), (.33, .56), (.33, 0)], o, (1, 0, 0), 32, 'spinner', 'spinner', sharp=55))
    for i in range(4):
        p.add(blade(o, math.radians(90 * i + (56 if front else 12)), 1 if front else -1))


# ---------------------------------------------------------------- шасси
TYRE = {'main': (.75, .50), 'nose': (.57, .34)}


def wheel(p, c, kind):
    R, W = TYRE[kind]; h = W / 2; rr = R * .50
    prof = [(-h * .62, rr), (-h * .90, rr * 1.10), (-h, R * .70), (-h * .98, R * .86), (-h * .80, R * .955), (-h * .40, R), (h * .40, R), (h * .80, R * .955), (h * .98, R * .86), (h, R * .70), (h * .90, rr * 1.10), (h * .62, rr)]
    p.add(revolve(prof, c, (0, 1, 0), 36, 'rubber', 'tyre', sharp=60))
    for s in (1, -1):
        a = arr(0, s, 0)
        p.add(revolve([(h * .62, rr), (h * .70, rr * .92), (h * .42, rr * .80), (h * .40, rr * .50), (h * .72, rr * .42), (h * .74, rr * .20), (h * .95, rr * .16), (h * .97, 0)], c, a, 28, 'hub', 'hub'))
        for i in range(10):
            t = math.tau * i / 10
            p.add(revolve([(0, .030), (.035, .026), (.036, 0)], c + a * h * .41 + arr(math.cos(t), 0, math.sin(t)) * rr * .66, a, 6, 'metal', 'plain'))


NOSE_PIV = arr(13.95, 0, 3.02); NOSE_AX = arr(14.0, 0, .57)
MAIN_PIV = {s: arr(-.55, s * ENG[1], 2.95) for s in (1, -1)}
MAIN_BOGIE = {s: arr(-.80, s * ENG[1], .75) for s in (1, -1)}
AXLE_DX = .84; WHEEL_DY = .46; NOSE_DY = .34


def nose_gear(p):
    ax = NOSE_AX; top = NOSE_PIV
    p.add(tube([top, ax + arr(-.02, 0, .72)], .145, 14, 'gear', 'strut'))
    p.add(tube([ax + arr(-.02, 0, .76), ax + arr(0, 0, .06)], .085, 14, 'chrome', 'plain'))
    p.add(tube([ax + arr(-.02, 0, .80), ax + arr(-.02, 0, .68)], .175, 14, 'gear', 'strut'))
    p.add(box(ax + arr(0, 0, .02), (.24, .24, .24), .04, zone='gear'))
    p.add(tube([ax + arr(0, -.52, 0), ax + arr(0, .52, 0)], .065, 12, 'metal'))
    for dz, x in ((.70, .16), (.16, .14)):
        p.add(box(ax + arr(.22, 0, dz + (-.13 if dz > .5 else .13)), (.07, .20, .40), .015, rot('Y', 38 if dz > .5 else -38), 'gear'))
    p.add(tube([arr(15.45, 0, 2.72), ax + arr(.08, 0, 1.08)], .065, 10, 'gear'))
    p.add(tube([arr(15.45, -.28, 2.72), arr(15.45, .28, 2.72)], .05, 8, 'metal'))
    for s in (1, -1):
        p.add(tube([top + arr(0, s * .42, -.05), ax + arr(0, s * .12, 1.05)], .042, 8, 'gear'))
        p.add(tube(smooth_path([top + arr(-.12, s * .08, -.25), ax + arr(-.20, s * .10, 1.1), ax + arr(-.18, s * .13, .6), ax + arr(-.04, s * .20, .06)], 5), .016, 6, 'dark', 'plain', False))
    p.add(box(ax + arr(.20, 0, .98), (.10, .34, .16), .02, zone='dark'))                  # фара на стойке
    p.add(revolve([(0, .075), (.03, .07), (.031, 0)], ax + arr(.255, -.09, .98), (1, 0, 0), 12, 'lamp'))
    p.add(revolve([(0, .075), (.03, .07), (.031, 0)], ax + arr(.255, .09, .98), (1, 0, 0), 12, 'lamp'))


def main_gear(p, s):
    top = MAIN_PIV[s]; bg = MAIN_BOGIE[s]
    p.add(tube([top, bg + arr(.015, 0, .90)], .205, 16, 'gear', 'strut'))
    p.add(tube([bg + arr(.015, 0, .95), bg + arr(0, 0, .16)], .125, 16, 'chrome'))
    p.add(tube([bg + arr(.015, 0, 1.02), bg + arr(.015, 0, .86)], .245, 16, 'gear', 'strut'))
    p.add(tube([bg + arr(0, 0, .45), bg + arr(0, 0, .02)], .165, 14, 'gear', 'strut'))
    p.add(box(bg + arr(-.32, 0, .70), (.09, .30, .55), .02, rot('Y', -40), 'gear'))
    p.add(box(bg + arr(-.32, 0, .34), (.09, .30, .55), .02, rot('Y', 40), 'gear'))
    p.add(tube([arr(1.35, s * ENG[1], 2.85), bg + arr(.12, 0, 1.15)], .095, 12, 'gear', 'strut'))
    for q in (-1, 1):
        p.add(tube([top + arr(0, q * .55, -.05), bg + arr(0, q * .17, 1.05)], .055, 10, 'gear'))
        p.add(tube(smooth_path([top + arr(-.20, q * .10, -.20), bg + arr(-.28, q * .14, 1.4), bg + arr(-.27, q * .17, .8), bg + arr(-.14, q * .22, .18)], 5), .020, 6, 'dark', 'plain', False))
    yo = s * (ENG[1] + .80)                                                   # щиток на стойке
    p.add(prism([(-1.15, 1.75), (-.05, 1.75), (.10, 2.80), (-1.30, 2.80)], (0, yo, 0), (1, 0, 0), (0, 0, 1), .045, 'paint', 'plain'))
    for z in (2.05, 2.55):
        p.add(tube([arr(-.6, s * ENG[1], z), arr(-.6, yo, z)], .04, 8, 'gear'))


def bogie(p, s):
    bg = MAIN_BOGIE[s]
    p.add(tube([bg + arr(-AXLE_DX - .12, 0, 0), bg + arr(AXLE_DX + .12, 0, 0)], .14, 14, 'gear', 'strut'))
    p.add(box(bg + arr(0, 0, .04), (.34, .30, .30), .05, zone='gear'))
    for dx in (-AXLE_DX, AXLE_DX):
        p.add(tube([bg + arr(dx, -.74, 0), bg + arr(dx, .74, 0)], .085, 14, 'metal'))
        p.add(box(bg + arr(dx, 0, 0), (.24, .34, .26), .05, zone='gear'))
        for q in (-1, 1):
            p.add(tube([bg + arr(dx, q * .17, -.15), bg + arr(dx * .15, q * .17, -.15)], .028, 6, 'dark', 'plain', False))


def pod_door(name, s, q):
    """Створка снизу гондолы шасси: q = +1 наружная, -1 внутренняя сторона."""
    y, z, _ = engine_pos(1); T = np.array(NAC[1], float)[::-1]
    fs = [PchipInterpolator(T[:, 0], T[:, i]) for i in (1, 2, 3)]
    xs = np.linspace(-4.6, -1.55, 8); th = np.linspace(180, 180 - q * 38, 6)

    def pt(x, t, off):
        a = math.radians(t)
        return (x, s * y + s * 0 + (float(fs[0](x)) + off) * math.sin(a), z + float(fs[2](x)) + (float(fs[1](x)) + off) * math.cos(a))
    P = np.array([[pt(x, t, .018) for t in th] for x in xs])
    uv = np.stack([np.tile((th - 180) * q * math.pi / 180 * .9, (len(xs), 1)), np.repeat(xs[:, None], len(th), 1)], 2)
    hinge = arr(*pt(-3.0, th[-1], .018))
    d = Part(name, 'gear', f'Nacelle_{"L" if s > 0 else "R"}1', hinge)
    d.add(grid(P, uv, False, lambda c, zc=z - .4: unit(c - np.stack([c[:, 0], np.full(len(c), s * y), np.full(len(c), zc)], 1)), 'paint', 'door'))
    return d


# ---------------------------------------------------------------- оперение, корма, мелочь фюзеляжа
def tail(fin, stab):
    fin.add(FIN.panel(4.60, 5.90, 0, 1.0, 'fin', caps=(False, False)))
    fin.add(FIN.panel(5.90, 12.62, 0, .676, 'fin', caps=(False, False)))
    fin.add(FIN.panel(12.62, 13.30, 0, 1.0, 'fin', caps=(False, True)))
    fin.add(prism([(-7.8, 5.14), (-14.9, 4.85), (-14.8, 6.45), (-13.4, 6.05), (-11.6, 5.55)], (0, 0, 0), (1, 0, 0), (0, 0, 1), .13, 'paint', 'plain'))
    fin.add(revolve([(-1.0, 0), (-.8, .075), (-.2, .13), (.5, .11), (.95, .05), (1.05, 0)], (-21.55, 0, 13.25), (1, 0, 0), 14, 'radome', 'plain', squash=(.8, .8)))
    stab.add(STAB.panel(.40, 1.15, 0, 1.0, 'stab', caps=(False, False)))
    stab.add(STAB.panel(1.15, 7.22, 0, .676, 'stab', caps=(False, False)))
    stab.add(STAB.panel(7.22, 7.55, 0, 1.0, 'stab', caps=(False, True)))


def details(p):
    """Всё, что торчит из фюзеляжа и не движется."""
    # штанга дозаправки
    base = arr(21.55, 0, ZF + .62)
    p.add(revolve([(-1.35, 0), (-1.0, .14), (-.2, .23), (.5, .19), (.95, .10)], base, unit(arr(1, 0, .22)), 18, 'paint', 'plain'))
    p.add(tube(smooth_path([base + arr(.55, 0, .14), arr(22.75, 0, ZF + .98), arr(23.9, 0, ZF + 1.10), arr(25.25, 0, ZF + 1.22)], 5), .082, 12, 'metal'))
    p.add(revolve([(0, .082), (.06, .115), (.28, .11), (.34, .06), (.40, .035), (.41, 0)], (25.22, 0, ZF + 1.217), unit(arr(1, 0, .09)), 14, 'dark'))
    p.add(tube([arr(22.35, 0, ZF + .32), arr(22.9, 0, ZF + .98)], .035, 8, 'metal'))
    # боковые обтекатели носовой части
    for s in (1, -1):
        p.add(revolve([(-1.35, 0), (-1.1, .10), (-.4, .19), (.5, .19), (1.05, .11), (1.3, 0)], (18.6, s * 1.40, ZF - .16), (1, 0, 0), 14, 'radome', 'plain', squash=(1.0, .8)))
        p.add(revolve([(-.9, 0), (-.7, .10), (0, .20), (.55, .17), (.85, .07), (.9, 0)], (-20.15, s * 1.14, ZF + .10), (1, 0, 0), 14, 'radome', 'plain'))
        p.add(box((-20.2, s * .90, ZF + .12), (.75, .34, .07), .02, zone='paint'))
    # антенна РЛС под носом и антенны-ножи
    p.add(revolve([(0, .62), (.14, .52), (.23, .30), (.26, 0)], (19.25, 0, ZF - 1.44), (0, 0, -1), 24, 'radome', 'plain', squash=(1.0, 1.6)))
    for x, up, h, c in ((16.2, 1, .55, .55), (9.4, 1, .38, .50), (-5.6, 1, .42, .60), (16.6, -1, .34, .45), (8.6, -1, .50, .55), (-9.8, -1, .36, .50), (-15.0, -1, .30, .40)):
        z = fpt(x, 0 if up > 0 else 180)[2] - up * .04
        p.add(prism([(x - c / 2, z), (x + c / 2, z), (x - c * .05, z + up * h), (x - c * .45, z + up * h)], (0, 0, 0), (1, 0, 0), (0, 0, 1), .04, 'dark', 'plain'))
    for x, up in ((1.8, 1), (-7.4, -1)):                                       # проблесковые маяки
        z = fpt(x, 0 if up > 0 else 180)[2]
        p.add(revolve([(0, .15), (.04, .14), (.07, .09)], (x, 0, z - up * .01), (0, 0, up), 14, 'metal'))
        p.add(revolve([(.07, .09), (.15, .07), (.19, 0)], (x, 0, z - up * .01), (0, 0, up), 14, 'beacon'))
    # обтекатель астрокорректора и блистеры
    p.add(revolve([(0, .34), (.10, .30), (.17, .18), (.20, 0)], (13.2, 0, ZF + 1.43), (0, 0, 1), 18, 'glass', 'plain'))
    p.add(revolve([(-1.2, 0), (-.8, .16), (0, .24), (.7, .17), (1.1, 0)], (6.6, 0, ZF + 1.42), (1, 0, 0), 14, 'radome', 'plain', squash=(.55, 1.3)))
    for s in (1, -1):
        c = fpt(-18.6, s * 100) + arr(0, -s * .05, 0)
        p.add(revolve([(0, .36), (.12, .32), (.22, .18), (.25, 0)], c, (0, s, 0), 18, 'glass', 'plain'))
    # дворники и поручень у входного люка
    for s in (1, -1):
        p.add(tube([fpt(21.02, s * 14, 1, .02), fpt(20.62, s * 22, 1, .025)], .012, 5, 'dark', 'plain', False))
    # РЛС прицеливания пушек и установка
    p.add(revolve([(-.55, .16), (-.30, .38), (.05, .44), (.35, .34), (.52, .14), (.55, 0)], (-22.1, 0, ZF + 1.08), (-1, 0, 0), 22, 'radome', 'plain'))
    p.add(box((-21.75, 0, ZF + .90), (.9, .30, .45), .08, zone='paint'))


def turret():
    t = Part('TailTurret', 'gear', 'Fuselage', (-22.5, 0, ZF + .32))
    t.add(revolve([(-.12, .34), (.12, .42), (.40, .37), (.58, .24), (.64, 0)], (-22.45, 0, ZF + .32), (-1, 0, 0), 24, 'paint', 'plain', squash=(1.15, .9)))
    g = Part('TailGuns', 'gear', 'TailTurret', (-22.75, 0, ZF + .22))
    for s in (1, -1):
        g.add(box((-22.93, s * .21, ZF + .20), (.34, .20, .17), .04, zone='dark'))
        for dy in (.155, .265):
            g.add(revolve([(0, .045), (.20, .045), (.21, .030), (.50, .028), (.51, .040), (.58, .040), (.581, .016), (.45, .016)], (-22.92, s * dy, ZF + .20), (-1, 0, 0), 10, 'dark', 'plain'))
    return t, g


# ---------------------------------------------------------------- сборка
INFO = {}                                    # оси подвижных деталей для аниматора


def build():
    INFO.clear(); P = []

    def add(q):
        P.append(q); return q
    fus = add(Part('Fuselage', 'fuselage', None, (0, 0, ZF)))
    fuselage(fus); details(fus)

    wl = add(Part('Wing_L', 'wing', 'Fuselage', (0, 1.4, ZF))); wing(wl)
    wr = add(Part('Wing_R', 'wing', 'Fuselage', (0, -1.4, ZF))); wr.add(mirror(wl.patches))
    for key, (a, b) in FLAPS.items():
        patches, pt, ax = WING.cut(a, b, FLAP_X, n=8, step=2.4)
        l = add(Part(f'{key}_L', 'wing', 'Wing_L', pt)); l.add(patches)
        m = arr(1, -1, 1)
        r = add(Part(f'{key}_R', 'wing', 'Wing_R', pt * m)); r.add(mirror(patches))
        lim = (0, 35) if 'Flap' in key else (-25, 25)
        INFO[l.name] = (pt, ax, lim); INFO[r.name] = (pt * m, ax * arr(-1, 1, -1), lim)

    fin = add(Part('Fin', 'tail', 'Fuselage', (-17, 0, 5.0))); sl = add(Part('Stab_L', 'tail', 'Fuselage', (-17, .6, ZF + .38)))
    tail(fin, sl)
    sr = add(Part('Stab_R', 'tail', 'Fuselage', (-17, -.6, ZF + .38))); sr.add(mirror(sl.patches))
    patches, pt, ax = FIN.cut(5.93, 12.59, .68, n=8, step=1.7)
    add(Part('Rudder', 'tail', 'Fin', pt)).add(patches); INFO['Rudder'] = (pt, ax, (-25, 25))
    patches, pt, ax = STAB.cut(1.18, 7.19, .68, n=8, step=2.0)
    add(Part('Elevator_L', 'tail', 'Stab_L', pt)).add(patches); add(Part('Elevator_R', 'tail', 'Stab_R', pt * arr(1, -1, 1))).add(mirror(patches))
    INFO['Elevator_L'] = (pt, ax, (-25, 20)); INFO['Elevator_R'] = (pt * arr(1, -1, 1), ax * arr(-1, 1, -1), (-25, 20))

    nacs = {}
    for k in (1, 2):
        y, z, _ = engine_pos(k)
        l = add(Part(f'Nacelle_L{k}', 'engines', 'Wing_L', (0, y, z))); nacelle(l, k)
        r = add(Part(f'Nacelle_R{k}', 'engines', 'Wing_R', (0, -y, z))); r.add(mirror(l.patches)); nacs[k] = (y, z)
    srcF = srcR = None
    for side, sn in ((1, 'L'), (-1, 'R')):
        for k in (1, 2):
            for front, tag in ((True, 'F'), (False, 'A')):
                y, z, _ = engine_pos(k); x = PROP_X[k][0 if front else 1]
                q = add(Part(f'Prop{tag}_{sn}{k}', 'engines', f'Nacelle_{sn}{k}', (x, side * y, z)))
                src = srcF if front else srcR
                if src is None:
                    prop(q, front, k)
                    if front: srcF = q
                    else: srcR = q
                else:
                    q.of = src.name; q.matrix = trans(*(q.pivot - src.pivot))
                INFO[q.name] = (q.pivot, arr(1, 0, 0), ('вращение', 'по часовой' if front else 'против'))

    # шасси
    ng = add(Part('Gear_Nose', 'gear', 'Fuselage', NOSE_PIV)); nose_gear(ng); INFO['Gear_Nose'] = (NOSE_PIV, arr(0, 1, 0), (0, 92))
    first = {}
    def wheels(name, parent, c, kind):
        q = add(Part(name, 'gear', parent, c))
        if kind not in first: wheel(q, c, kind); first[kind] = q
        else: q.of = first[kind].name; q.matrix = trans(*(c - first[kind].pivot))
        INFO[name] = (c, arr(0, 1, 0), ('вращение', ''))
    for s, sn in ((1, 'L'), (-1, 'R')):
        wheels(f'Wheel_Nose_{sn}', 'Gear_Nose', NOSE_AX + arr(0, s * NOSE_DY, 0), 'nose')
    for s, sn in ((1, 'L'), (-1, 'R')):
        mg = add(Part(f'Gear_Main_{sn}', 'gear', f'Nacelle_{sn}1', MAIN_PIV[s])); main_gear(mg, s); INFO[mg.name] = (MAIN_PIV[s], arr(0, 1, 0), (0, 95))
        bg = add(Part(f'Bogie_{sn}', 'gear', mg.name, MAIN_BOGIE[s])); bogie(bg, s); INFO[bg.name] = (MAIN_BOGIE[s], arr(0, 1, 0), (-95, 0))
        for i, (dx, q) in enumerate(((AXLE_DX, 1), (AXLE_DX, -1), (-AXLE_DX, 1), (-AXLE_DX, -1))):
            wheels(f'Wheel_{sn}{i + 1}', bg.name, MAIN_BOGIE[s] + arr(dx, q * WHEEL_DY, 0), 'main')
        for q, qn in ((1, 'Out'), (-1, 'In')):
            d = add(pod_door(f'Door_Main_{sn}_{qn}', s, q * s)); INFO[d.name] = (d.pivot, arr(1, 0, 0), (0, 90 * q * s))

    # створки
    for name, x0, x1, a0, a1, hinge, well_ in (('Door_Nose_L', *NOSE_WELL[:2], 157.5, 180, 157.5, 0), ('Door_Nose_R', *NOSE_WELL[:2], 180, 202.5, 202.5, 0),
                                               ('Door_Bay_L', *BAY[:2], 150, 180, 150, 1), ('Door_Bay_R', *BAY[:2], 180, 210, 210, 1)):
        d = add(door(name, 'gear' if 'Nose' in name else 'fuselage', x0, x1, a0, a1, hinge))
        INFO[name] = (d.pivot, arr(1, 0, 0), (0, 95) if name.endswith('L') else (0, -95))
    t, g = turret(); add(t); add(g)
    INFO['TailTurret'] = (t.pivot, arr(0, 0, 1), (-35, 35)); INFO['TailGuns'] = (g.pivot, arr(0, 1, 0), (-25, 25))
    order = []                                                                  # родители раньше детей
    names = {q.name: q for q in P}
    def visit(q):
        if q in order: return
        if q.parent: visit(names[q.parent])
        order.append(q)
    for q in P: visit(q)
    return order


# ---------------------------------------------------------------- позы
def _r(part, axis, deg):
    return about(part.pivot, rot(axis, deg))


def pose(parts, name='parked'):
    """Матрица мира для каждой детали (движение относительно исходного положения)."""
    D = {}
    local = {}
    if name == 'parked':
        local = {'Door_Nose_L': ('X', -88), 'Door_Nose_R': ('X', 88)}
    elif name == 'flight':
        local = {'Gear_Nose': ('Y', 90), 'Gear_Main_L': ('Y', 95), 'Gear_Main_R': ('Y', 95), 'Bogie_L': ('Y', -95), 'Bogie_R': ('Y', -95)}
    elif name == 'strike':
        local = {'Gear_Nose': ('Y', 90), 'Gear_Main_L': ('Y', 95), 'Gear_Main_R': ('Y', 95), 'Bogie_L': ('Y', -95), 'Bogie_R': ('Y', -95),
                 'Door_Bay_L': ('X', -95), 'Door_Bay_R': ('X', 95)}
    for q in parts:
        m = _r(q, *local[q.name]) if q.name in local else np.eye(4)
        D[q.name] = (D[q.parent] if q.parent else np.eye(4)) @ m
    return D
