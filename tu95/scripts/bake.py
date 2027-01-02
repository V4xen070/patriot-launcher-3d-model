"""Развёртка и текстуры: bake.py <папка> [--size 2048]
На каждый атлас: color, normal, orm (затенение, шероховатость, металл) в .jpg и uv.npz с развёрткой деталей."""
import argparse, math, os, sys, time
import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter1d, distance_transform_edt, zoom
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import native, tu95
from geo import unit, arr

ATLASES = ('fuselage', 'wing', 'tail', 'engines', 'gear')
PAD = 4
#            цвет 0-255          шерох.  металл
MAT = {'paint': ((149, 155, 160), .50, .0), 'belly': ((172, 174, 172), .52, 0), 'radome': ((168, 172, 170), .58, 0), 'dark': ((46, 48, 52), .55, .1),
       'metal': ((140, 143, 148), .40, .85), 'soot': ((24, 22, 20), .80, 0), 'exhaust': ((92, 76, 62), .55, .7), 'spinner': ((104, 110, 116), .42, .35),
       'blade': ((92, 95, 98), .40, .55), 'rubber': ((36, 35, 34), .86, 0), 'hub': ((142, 147, 150), .45, .5), 'gear': ((150, 154, 156), .45, .15),
       'chrome': ((196, 198, 202), .18, 1), 'glass': ((26, 38, 50), .06, .2), 'bay': ((82, 100, 90), .60, 0), 'lamp': ((214, 214, 198), .10, .3),
       'beacon': ((150, 26, 22), .15, 0), 'le': ((146, 150, 156), .34, .8)}


# ---------------------------------------------------------------- развёртка
def oriented(p):
    w, h = np.ptp(p, axis=0)
    return p if w >= h else np.stack([p[:, 1], -p[:, 0]], 1)


def skyline(sizes, S):
    """sizes [(w, h)] в точках, уже по убыванию высоты. Возвращает позиции или None, если не влезло."""
    sky = np.zeros(S, np.int32); pos = []
    for w, h in sizes:
        if w > S: return None
        m = maximum_filter1d(sky, w, origin=-((w - 1) // 2) - (0 if w % 2 else 0), mode='nearest')
        m = m[:S - w + 1]
        x = int(np.argmin(m)); y = int(sky[x:x + w].max())
        m_ok = y
        if m_ok + h > S: return None
        sky[x:x + w] = y + h; pos.append((x, y))
    return pos


def pack(patches, S):
    P = [oriented(q.p) for q in patches]; lo = [p.min(0) for p in P]; ext = [np.ptp(p, axis=0) * q.density for p, q in zip(P, patches)]
    area = sum(max(a, .03) * max(b, .03) for a, b in ext)
    a, b = 0.0, math.sqrt(S * S / area) * 1.3; best = None
    for _ in range(11):
        s = (a + b) / 2
        sizes = [(max(2, int(math.ceil(e[0] * s))) + PAD * 2, max(2, int(math.ceil(e[1] * s))) + PAD * 2) for e in ext]
        order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
        pos = skyline([sizes[i] for i in order], S)
        if pos is None: b = s
        else: a = s; best = (s, order, pos)
    s, order, pos = best
    uv = [None] * len(patches); ppm = np.zeros(len(patches))
    for i, (x, y) in zip(order, pos):
        k = s * patches[i].density
        uv[i] = ((P[i] - lo[i]) * k + (x + PAD, y + PAD)) / S; ppm[i] = k
    return uv, ppm, s


# ---------------------------------------------------------------- шум и линии
def vnoise(P, freq, seed=0):
    q = P * np.asarray(freq, np.float32); i = np.floor(q).astype(np.int64); f = (q - i).astype(np.float32); f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[:, 0] + dx) * 73856093) ^ ((i[:, 1] + dy) * 19349663) ^ ((i[:, 2] + dz) * 83492791) ^ (seed * 2654435761)
                h = ((h * 2246822519) >> 13) & 0xffff
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * (h.astype(np.float32) / 65535)
    return out


def line_dist(a, b, segs, lim=.09):
    """Расстояние до ближайшей линии, положение вдоль неё и смещение с номером."""
    n = len(a); d = np.full(n, 9., np.float32); al = np.zeros(n, np.float32); ix = np.full(n, -1, np.int32)
    if not len(segs) or not n: return d, al, ix
    o = np.argsort(a, kind='stable'); sa = a[o]
    for k, (a0, b0, a1, b1) in enumerate(segs):
        i0 = np.searchsorted(sa, min(a0, a1) - lim); i1 = np.searchsorted(sa, max(a0, a1) + lim)
        j = o[i0:i1]; bb = b[j]; j = j[(bb > min(b0, b1) - lim) & (bb < max(b0, b1) + lim)]
        if not len(j): continue
        dx, dy = a1 - a0, b1 - b0; L = max(dx * dx + dy * dy, 1e-9)
        t = np.clip(((a[j] - a0) * dx + (b[j] - b0) * dy) / L, 0, 1)
        q = np.hypot(a[j] - a0 - t * dx, b[j] - b0 - t * dy)
        m = q < d[j]; j = j[m]; d[j] = q[m]; al[j] = t[m] * math.sqrt(L); ix[j] = k
    return d, al, ix


def rect(a0, a1, b0, b1):
    return [(a0, b0, a1, b0), (a1, b0, a1, b1), (a1, b1, a0, b1), (a0, b1, a0, b0)]


def inpoly(a, b, poly):
    ins = np.zeros(len(a), bool); d = np.full(len(a), 9., np.float32)
    n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        c = (y0 > b) != (y1 > b)
        ins[c] ^= a[c] < (x1 - x0) * (b[c] - y0) / (y1 - y0 + 1e-12) + x0
        dx, dy = x1 - x0, y1 - y0; t = np.clip(((a - x0) * dx + (b - y0) * dy) / (dx * dx + dy * dy + 1e-12), 0, 1)
        d = np.minimum(d, np.hypot(a - x0 - t * dx, b - y0 - t * dy))
    return ins, d


class Look:
    """Свойства точек одного атласа."""
    def __init__(self, n, P, ppm):
        self.col = np.zeros((n, 3), np.float32); self.rg = np.zeros(n, np.float32); self.me = np.zeros(n, np.float32); self.h = np.zeros(n, np.float32)
        self.P = P; self.px = (1 / ppm).astype(np.float32)

    def mat(self, i, name):
        c, r, m = MAT[name]; self.col[i] = np.array(c, np.float32) / 255; self.rg[i] = r; self.me[i] = m

    def mix(self, i, m, color, rg=None, me=None):
        """Смешать точки i с цветом по маске m."""
        m = m[:, None] if np.ndim(m) else m
        self.col[i] = self.col[i] * (1 - m) + np.array(color, np.float32) / 255 * m
        mm = m[:, 0] if np.ndim(m) else m
        if rg is not None: self.rg[i] += (rg - self.rg[i]) * mm
        if me is not None: self.me[i] += (me - self.me[i]) * mm


def seams(lk, i, a, b, segs, rivets=True, depth=.0022, seed=1, dirt=1.0):
    """Швы листов: канавка, тень в шве, два ряда клёпки, грязь вдоль."""
    d, al, ix = line_dist(a, b, segs)
    px = lk.px[i]
    w = np.maximum(.007, px * .62)
    g = np.exp(-(d / w) ** 2)
    lk.h[i] -= depth * g
    lk.col[i] *= (1 - .18 * g * np.clip(.012 / w, .45, 1))[:, None]
    n = vnoise(lk.P[i], (2.2, 2.2, 2.2), seed)
    grime = np.exp(-(d / .05) ** 2) * np.clip(n * 2.2 - .8, 0, 1) * dirt
    lk.col[i] *= (1 - .13 * grime)[:, None]; lk.rg[i] += .08 * grime
    if rivets:
        pitch, off = .075, .032
        dd = np.hypot(d - off, ((al / pitch) % 1 - .5) * pitch)
        rr = np.maximum(.008, px * .7)
        c = np.clip(1.4 - dd / rr, 0, 1) * (ix >= 0)
        lk.h[i] += .0011 * c
        lk.col[i] *= (1 - .11 * c)[:, None]
    return d


def panel_tone(lk, i, a, b, sa, sb, seed, amp=.034):
    """Соседние листы чуть разного тона и блеска."""
    ka = np.searchsorted(sa, a); kb = np.searchsorted(sb, b)
    h = (((ka * 7919) ^ (kb * 104729) ^ seed * 31) % 97).astype(np.float32) / 96
    lk.col[i] *= (1 + (h - .5) * amp * 2)[:, None]; lk.rg[i] += (h - .5) * .10
    # заплатки свежей краски
    odd = (((ka * 31 + kb * 17 + seed) % 23) == 0).astype(np.float32)
    lk.col[i] *= (1 - .09 * odd)[:, None]


def glaze(lk, i, a, b, poly, frame=.045):
    """Стекло в рамке."""
    ins, d = inpoly(a, b, poly)
    j = i[ins]
    lk.mat(j, 'glass')
    lk.col[j] *= (1 + .5 * np.clip((lk.P[j, 2] - tu95.ZF - .6) * .6, 0, 1))[:, None]
    fr = (d < frame)
    k = i[fr]
    lk.mix(k, 1.0, (96, 100, 104), .5, .3)
    lk.h[k] += .006 * np.clip(1 - (d[fr] / frame) ** 4, 0, 1)
    seal = (d >= frame) & (d < frame + .02)
    lk.col[i[seal]] *= .55


def circle_poly(cx, cy, r, n=16):
    return [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, math.tau, n, endpoint=False)]


# ---------------------------------------------------------------- виды поверхностей
R0 = 1.45


def fus_coords(P):
    th = np.arctan2(P[:, 1], P[:, 2] - tu95.ZF)
    return P[:, 0], th * R0


def paint_fus(lk, i):
    P = lk.P[i]; x, q = fus_coords(P); th = np.degrees(q / R0); at = np.abs(th)
    paintmask = np.ones(len(i), bool)
    belly = np.clip((at - 104) / 5, 0, 1); lk.mix(i, belly, MAT['belly'][0])
    rad = i[x > 21.18]; lk.mat(rad, 'radome')
    xs = [-20.6, -19.0, -17.4, -15.6, -13.8, -12.0, -10.2, -8.6, -6.8, -4.6, -2.9, -1.1, .8, 2.3, 3.4, 5.2, 7.0, 8.8, 10.4, 11.2, 12.9, 14.8, 16.2, 17.7, 18.9, 21.18]
    angs = [-150, -118, -96, -64, -32, 0, 32, 64, 96, 118, 150]
    segs = [(v, -math.pi * R0, v, math.pi * R0) for v in xs]
    segs += [(-20.6, math.radians(t) * R0, 19.0, math.radians(t) * R0) for t in angs]
    panel_tone(lk, i, x, q, np.array(xs), np.radians(np.array(angs)) * R0, 3)
    hatches = [(17.15, 17.95, -11, 11), (14.9, 15.55, 66, 92), (9.2, 9.75, 100, 122), (-9.4, -8.9, -118, -96), (-13.2, -12.4, 104, 128), (-16.4, -15.9, -60, -38),
               (2.4, 3.2, -8, 8), (-3.9, -2.9, -9, 9), (7.4, 8.2, 142, 160), (7.4, 8.2, -160, -142), (-7.6, -6.4, 148, 172), (-20.3, -19.4, 162, 180), (-20.3, -19.4, -180, -162)]
    for x0, x1, t0, t1 in hatches:
        segs += rect(x0, x1, math.radians(t0) * R0, math.radians(t1) * R0)
    seams(lk, i, x, q, segs, seed=5)
    # остекление кабины, иллюминаторы, кабина стрелка
    D = math.radians(1) * R0
    for s in (1, -1):
        for x0, x1, t0, t1, slant in ((20.52, 21.05, 2.5, 22, .02), (20.47, 21.00, 25.5, 45, .04), (19.86, 20.38, 35, 60, .06), (19.20, 19.72, 40, 60, .03)):
            glaze(lk, i, x, q, [(x0, s * t0 * D), (x1, s * t0 * D), (x1 - slant * 3, s * t1 * D), (x0 - slant, s * t1 * D)])
        for cx, t, r in ((19.75, 82, .17), (18.55, 82, .17), (12.4, 72, .19), (-11.4, 74, .19), (-16.9, 92, .17), (6.2, 58, .12)):
            glaze(lk, i, x, q, circle_poly(cx, s * t * D, r), .035)
        for x0, x1, t0, t1 in ((-21.72, -21.10, 52, 90), (-22.14, -21.82, 58, 96), (-21.65, -21.15, 20, 46)):
            glaze(lk, i, x, q, [(x0, s * t0 * D), (x1, s * t0 * D), (x1, s * t1 * D), (x0, s * t1 * D)], .04)
        glaze(lk, i, x, q, [(19.25, s * 2 * D), (19.85, s * 2 * D), (19.8, s * 13 * D), (19.3, s * 13 * D)], .035)
    # антибликовая полоса перед стеклом
    ag = (x > 21.07) & (x < 21.75) & (at < 30 - (x - 21.07) * 20)
    lk.mix(i[ag], .85, (50, 54, 58), .75, 0)
    # потёки по бокам вниз и вдоль брюха назад
    side = np.clip((at - 55) / 40, 0, 1) * np.clip((170 - at) / 20, 0, 1)
    n1 = vnoise(P, (7.0, .5, .7), 11); n2 = vnoise(P, (.8, .8, .8), 12)
    st = np.clip(n1 * 3 - 1.9, 0, 1) * np.clip(n2 * 2.5 - .9, 0, 1) * side
    lk.mix(i, st * .28, (74, 70, 62), .62)
    low = np.clip((at - 140) / 30, 0, 1)
    n3 = vnoise(P, (.35, 6.0, 6.0), 13); n4 = vnoise(P, (1.4, 2.0, 2.0), 14)
    st = np.clip(n3 * 2.6 - 1.35, 0, 1) * low * np.clip(1.4 - n4, 0, 1)
    lk.mix(i, st * .34, (70, 64, 54), .40)
    # пыль на брюхе у ниш, грязь под крылом
    oil = np.exp(-((x + 6.0) / 3.5) ** 2) * low * vnoise(P, (1.2, 2.5, 2.5), 15)
    lk.mix(i, np.clip(oil * .55, 0, 1), (62, 56, 46), .38)


def lift_paint(lk, i, surf, kind, upper):
    P = lk.P[i]
    s = np.abs(lk.pm[i, 0]); cd = np.abs(lk.pm[i, 1])
    c = surf.ch(s); xf = cd / np.maximum(c, .1)
    if not upper: lk.mat(i, 'belly')
    smin, smax = surf.T[0, 0], surf.T[-1, 0]
    ribs = {'wing': [1.5, 2.9, 4.4, 5.5, 7.1, 8.2, 10.1, 11.5, 13.3, 15.6, 16.5, 18.2, 20.6, 22.4, 23.8],
            'stab': [1.2, 2.4, 3.7, 5.0, 6.2, 7.2], 'fin': [5.9, 7.2, 8.5, 9.8, 11.2, 12.6], 'ctl': [2.9, 5.6, 8.5, 11.4, 14.2, 18.9, 21.3]}[kind]
    spars = {'wing': [.075, .17, .33, .50, .645, FX], 'stab': [.08, .25, .46, .676], 'fin': [.08, .27, .48, .676], 'ctl': [.87]}[kind]
    segs = []
    st = [smin] + [v for v in surf.T[:, 0] if smin < v < smax] + [smax]
    for f in spars:
        for a, b in zip(st[:-1], st[1:]):
            segs.append((a, f * float(surf.ch(a)), b, f * float(surf.ch(b))))
    for r in ribs:
        segs.append((r, 0, r, float(surf.ch(r))))
    nb = np.searchsorted(spars, xf)
    panel_tone(lk, i, s, nb.astype(np.float32), np.array(ribs), np.arange(len(spars)) + .5, 7 if upper else 8)
    if kind == 'wing':
        if upper:                                                  # интерцепторы и крышки баков
            for a in (8.0, 10.2, 12.9):
                segs += rect(a - .1, a + 1.7, .55 * float(surf.ch(a)), .66 * float(surf.ch(a)))
            for a in (3.4, 5.0, 9.6, 14.4, 17.2, 19.9, 21.7):
                cc = float(surf.ch(a)); ins, d = inpoly(s, cd, circle_poly(a, .40 * cc, .13, 12))
                lk.h[i] -= .002 * np.exp(-(d / .01) ** 2); lk.col[i] *= (1 - .3 * np.exp(-(d / .014) ** 2))[:, None]
        else:
            for a in (2.2, 3.7, 8.4, 9.9, 11.3, 14.0, 16.0, 18.4, 20.4, 22.2):
                cc = float(surf.ch(a))
                for fr in (.28, .52):
                    ins, d = inpoly(s, cd, circle_poly(a, fr * cc, .19, 12))
                    ring = np.exp(-(d / .012) ** 2); lk.h[i] -= .002 * ring; lk.col[i] *= (1 - .32 * ring)[:, None]
    seams(lk, i, s, cd, segs, seed=21 if upper else 22)
    if kind in ('wing', 'stab', 'fin'):                            # противообледенитель по передней кромке
        le = np.clip((.062 - xf) / .008, 0, 1) * (s > (1.7 if kind == 'wing' else smin + .2))
        lk.mix(i, le, MAT['le'][0], MAT['le'][1], MAT['le'][2])
        lk.col[i] *= (1 - .18 * le * np.clip(vnoise(P, (9, 9, 9), 4) * 2 - 1, 0, 1))[:, None]
    # потёки по потоку (назад)
    n1 = vnoise(np.stack([P[:, 0] * .35, P[:, 1] * 7, P[:, 2] * 7], 1), (1, 1, 1), 31); n2 = vnoise(P, (.6, .6, .6), 32)
    st_ = np.clip(n1 * 3 - 1.8, 0, 1) * np.clip(n2 * 2.4 - .8, 0, 1) * np.clip(xf * 2, 0, 1)
    lk.mix(i, st_ * (.22 if upper else .34), (76, 70, 60), .55)
    if kind == 'wing' and upper:                                   # дорожки техников у корня и гондол
        walk = np.exp(-((s - 2.2) / .6) ** 2) + np.exp(-((s - 6.3) / 1.0) ** 2)
        lk.mix(i, np.clip(walk * (vnoise(P, (3, 3, 3), 33)) * .45, 0, .4), (96, 92, 84), .7)


FX = .738


def nac_paint(lk, i, k):
    P = lk.P[i]; y, z, le = tu95.engine_pos(k)
    x = P[:, 0]; th = np.arctan2(P[:, 1] - y, P[:, 2] - z); q = th * .8
    lk.mix(i, np.clip((np.abs(np.degrees(th)) - 112) / 8, 0, 1), MAT['belly'][0])
    xl = tu95.NAC[k][0][0]; end = tu95.NAC[k][-1][0]
    xs = [end + .5, xl - .55, xl - 1.55, xl - 2.7, xl - 3.9] + ([-2.8, -4.7, -6.4] if k == 1 else [-4.2, -5.6])
    xs = sorted(xs)
    segs = [(v, -math.pi * .8, v, math.pi * .8) for v in xs]
    segs += [(end + .5, math.radians(t) * .8, xl - .55, math.radians(t) * .8) for t in (0, 55, -55, 112, -112, 165, -165)]
    for s in (1, -1):
        segs += rect(xl - 1.45, xl - .68, s * math.radians(62) * .8, s * math.radians(105) * .8)
        segs += rect(xl - 2.55, xl - 1.75, s * math.radians(15) * .8, s * math.radians(48) * .8)
    panel_tone(lk, i, x, q, np.array(xs), np.radians([-165, -112, -55, 0, 55, 112, 165]) * .8, 9 + k)
    seams(lk, i, x, q, segs, seed=40 + k, dirt=1.4)
    lip = np.clip((x - (xl - .30)) / .03, 0, 1); lk.mix(i, lip, MAT['le'][0], MAT['le'][1], MAT['le'][2])
    n = vnoise(P, (1.6, 5, 5), 41)
    lk.mix(i, np.clip(n * 2.6 - 1.5, 0, 1) * .25 * np.clip((xl - x) / 2, 0, 1), (80, 72, 60), .55)


def soot(lk, i):
    """Копоть за выхлопными патрубками: на гондолах и крыле."""
    P = lk.P[i]; total = np.zeros(len(i), np.float32)
    for k in (1, 2):
        y, z, le = tu95.engine_pos(k); ex = le - 2.55; ez = z - .45
        for sy in (1, -1):
            for s in (1, -1):
                ey = sy * y + s * .80
                dx = ex - P[:, 0]
                w = .24 + .075 * np.clip(dx, 0, None)
                d = np.hypot(P[:, 1] - (ey + sy * 0 + s * .03 * np.clip(dx, 0, 12)), (P[:, 2] - ez) * .55)
                v = np.exp(-(d / w) ** 2) * np.clip((dx + .15) / .4, 0, 1) * np.exp(-np.clip(dx, 0, None) / 4.8)
                total = np.maximum(total, v.astype(np.float32))
    if not total.any(): return
    streak = .45 + 1.1 * vnoise(np.stack([P[:, 0] * .45, P[:, 1] * 9, P[:, 2] * 5], 1), (1, 1, 1), 51)
    m = np.clip(total * streak * 1.05, 0, .93)
    lk.mix(i, m, (36, 31, 27), .68, 0)


def blade_paint(lk, i):
    P = lk.P[i]; r = lk.pm[i, 1]; back = np.clip(-lk.N[i, 0] * 6 + .2, 0, 1)
    lk.mix(i, back, (34, 35, 38), .68, .05)
    tip = np.clip((r - 2.56) / .02, 0, 1)
    lk.mix(i, tip, (206, 170, 44), .52, 0)
    boot = np.clip((1.05 - r) / .05, 0, 1)
    lk.mix(i, boot * .85, (38, 38, 40), .7, 0)
    n = vnoise(P, (18, 18, 18), 61)
    lk.mix(i, np.clip(n * 3 - 2.1, 0, 1) * np.clip((r - 1.8), 0, 1) * (1 - tip) * .5, (170, 172, 176), .3, .9)


def spinner_paint(lk, i, part):
    P = lk.P[i]; ox = part.pivot[0]; y, z = part.pivot[1], part.pivot[2]
    dx = P[:, 0] - ox; th = np.arctan2(P[:, 1] - y, P[:, 2] - z)
    segs = [(v, -2.0, v, 2.0) for v in (-.24, .24, .60)]
    segs += [(-.24, t * .6, .24, t * .6) for t in np.linspace(-math.pi, math.pi, 9)]
    seams(lk, i, dx, th * .6, segs, seed=62, dirt=.8)
    lk.mix(i, np.clip((dx - .92) / .02, 0, 1) * .8, (64, 68, 72), .4, .3)


def generic(lk, i, part, patches_zone):
    P = lk.P[i]
    n = vnoise(P, (3, 3, 3), 71)
    if patches_zone in ('gear', 'hub'):
        lk.mix(i, np.clip(n * 2.5 - 1.35, 0, 1) * .40, (68, 60, 48), .70, 0)
    if patches_zone == 'paint':
        lk.col[i] *= (1 + .05 * (n - .5))[:, None]


def tyre_paint(lk, i, part):
    P = lk.P[i]; c = part.pivot; R = .75 if part.name.startswith('Wheel_L') or part.name.startswith('Wheel_R') else .57
    a = (P[:, 1] - c[1]) / (R * .333 if R > .7 else .17)          # поперёк беговой дорожки
    rr = np.hypot(P[:, 0] - c[0], P[:, 2] - c[2])
    tread = np.clip((rr - R * .93) / (R * .03), 0, 1)
    gr = sum(np.exp(-((a - v) / .055) ** 2) for v in (-.42, 0, .42))
    lk.h[i] -= .010 * gr * tread; lk.col[i] *= (1 - .45 * gr * tread)[:, None]
    ring = np.exp(-((rr - R * .74) / .012) ** 2) + np.exp(-((rr - R * .60) / .010) ** 2)
    lk.h[i] += .004 * ring; lk.col[i] *= (1 + .35 * ring)[:, None]
    dust = vnoise(P, (6, 6, 6), 72)
    lk.mix(i, np.clip(dust * 2.2 - .8, 0, 1) * (.20 + .18 * tread), (100, 90, 74), .92)


def bay_paint(lk, i):
    P = lk.P[i]; x = P[:, 0]
    rib = np.exp(-((((x / .62) % 1) - .5) * .62 / .035) ** 2)
    stri = np.exp(-((((P[:, 1] / .42) % 1) - .5) * .42 / .022) ** 2)
    lk.h[i] += .014 * rib + .007 * stri; lk.col[i] *= (1 + .16 * rib + .08 * stri)[:, None]
    for yy, col in ((.55, (150, 52, 40)), (-.35, (176, 148, 60)), (.15, (40, 42, 46))):
        pipe = np.exp(-((P[:, 1] - yy - .03 * np.sin(x * 2.1)) / .022) ** 2)
        lk.mix(i, pipe * .8, col, .45, .2); lk.h[i] += .012 * pipe
    n = vnoise(P, (2.5, 2.5, 2.5), 73); lk.col[i] *= (.75 + .4 * n)[:, None]


def door_paint(lk, i, part):
    P = lk.P[i]
    lo = lk.pm[i, 0]; x = lk.pm[i, 1]
    x0, x1 = x.min(), x.max(); a0, a1 = lo.min(), lo.max()
    if part.atlas == 'fuselage' or part.name.startswith('Door_Nose'):
        lk.mix(i, np.ones(len(i)), MAT['belly'][0])
    segs = rect(x0 + .07, x1 - .07, a0 + .07, a1 - .07) + [(v, a0, v, a1) for v in np.arange(x0 + 1.3, x1 - .5, 1.3)]
    seams(lk, i, x, lo, segs, seed=74, dirt=1.6)
    n3 = vnoise(P, (.4, 6.0, 6.0), 13)
    lk.mix(i, np.clip(n3 * 2.4 - 1.2, 0, 1) * .25, (72, 66, 56), .45)


# ---------------------------------------------------------------- сборка атласа
def bake_atlas(name, parts, S, outdir, allparts):
    t0 = time.time()
    srcs = [q for q in parts if not q.of and q.atlas == name]
    charts = []; owner = []
    for q in srcs:
        for p in q.patches:
            if p.share is None: charts.append(p); owner.append(q)
    uv, ppm, scale = pack(charts, S)
    where = {id(p): k for k, p in enumerate(charts)}
    part_uv = {}
    for q in srcs:
        out = []
        for p in q.patches:
            k = where[id(p.share if p.share is not None else p)]
            out.append(uv[k])
        part_uv[q.name] = np.concatenate(out)

    def texels(res, eps):
        tris = []; vp = []; vn = []; vm = []; ch = []
        for k, p in enumerate(charts):
            f = p.f
            if not len(f): continue
            t = np.zeros((len(f), 3, 4)); t[..., :2] = uv[k][f] * res; t[..., 3] = 1
            tris.append(t); vp.append(p.v[f]); vn.append(p.n[f]); vm.append(p.p[f]); ch.append(np.full(len(f), k))
        tris = np.concatenate(tris); vp = np.concatenate(vp); vn = np.concatenate(vn); vm = np.concatenate(vm); ch = np.concatenate(ch)
        ids, bary, _ = native.raster(tris, res, res, eps)
        m = ids >= 0; f = ids[m]; b = bary[m]
        P = np.einsum('ij,ijk->ik', b, vp[f]).astype(np.float32); N = unit(np.einsum('ij,ijk->ik', b, vn[f])).astype(np.float32)
        pm = np.einsum('ij,ijk->ik', b, vm[f]).astype(np.float32)
        return m, P, N, pm, ch[f]

    m, P, N, pm, ch = texels(S, float(PAD) - .5)
    n = len(P)
    lk = Look(n, P, ppm[ch]); lk.pm = pm; lk.N = N
    zones = np.array([p.zone for p in charts])[ch]; kinds = np.array([p.kind for p in charts])[ch]
    for z in np.unique(zones):
        lk.mat(np.where(zones == z)[0], z)
    base_noise = vnoise(P, (.45, .45, .45), 2) - .5; fine = vnoise(P, (9, 9, 9), 3) - .5
    keys = np.array([f'{owner[k].name}|{charts[k].kind}' for k in range(len(charts))])[ch]
    for key in np.unique(keys):
        pname, kind = key.split('|'); i = np.where(keys == key)[0]
        part = next(q for q in srcs if q.name == pname)
        if kind == 'fus': paint_fus(lk, i)
        elif kind.startswith(('wing', 'stab', 'fin', 'ctl')):
            base, side = kind.split('_')
            surf = tu95.WING if part.atlas == 'wing' else (tu95.FIN if part.name in ('Fin', 'Rudder') else tu95.STAB)
            lift_paint(lk, i, surf, base, side == 'up')
        elif kind in ('nac1', 'nac2'): nac_paint(lk, i, int(kind[3]))
        elif kind == 'blade': blade_paint(lk, i)
        elif kind == 'spinner': spinner_paint(lk, i, part)
        elif kind == 'tyre': tyre_paint(lk, i, part)
        elif kind == 'bay': bay_paint(lk, i)
        elif kind == 'door': door_paint(lk, i, part)
        else:
            for z in np.unique(zones[i]): generic(lk, i[zones[i] == z], part, z)
    # копоть на крыле и гондолах
    if name in ('wing', 'engines'):
        sel = np.where(np.isin(zones, ('paint', 'belly', 'le')) & (np.char.startswith(kinds.astype(str), ('nac')) | np.char.startswith(kinds.astype(str), ('wing')) | np.char.startswith(kinds.astype(str), ('ctl'))))[0]
        soot(lk, sel)
    # общая неровность краски и выгоревший верх
    painted = np.isin(zones, ('paint', 'radome', 'gear', 'spinner', 'hub', 'bay')) & (lk.me < .6)
    lk.col *= (1 + (.075 * base_noise + .030 * fine) * painted)[:, None]
    lk.rg += (.16 * base_noise + .08 * fine) * painted
    sun = np.clip((N[:, 2] - .55) / .45, 0, 1) * painted * (zones == 'paint')
    lk.col += (.018 * sun * (vnoise(P, (1.1, 1.1, 1.1), 8)))[:, None]
    t1 = time.time()
    # затенение
    ra = 1024 if S >= 2048 else S
    m2, P2, N2, _, ch2 = texels(ra, 1.6)
    ao_small = occlusion(name, allparts, P2, N2, np.array([owner[k].name for k in range(len(charts))])[ch2])
    img = np.ones((ra, ra), np.float32); img[m2] = ao_small
    idx = distance_transform_edt(~m2, return_distances=False, return_indices=True); img = img[tuple(idx)]
    if ra != S: img = zoom(img, S / ra, order=1)
    ao = np.clip(img[m] * 1.06, 0, 1).astype(np.float32)
    ao = .25 + .75 * ao
    lk.col *= (.60 + .40 * ao)[:, None]
    # нормали из высоты
    H = np.zeros((S, S), np.float32); C = np.full((S, S), -1, np.int32); H[m] = lk.h; C[m] = ch
    PX = np.ones((S, S), np.float32); PX[m] = lk.px

    def diff(axis):
        fw = np.roll(H, -1, axis) - H; bw = H - np.roll(H, 1, axis)
        okf = np.roll(C, -1, axis) == C; okb = np.roll(C, 1, axis) == C
        return (fw * okf + bw * okb) / np.maximum(okf.astype(np.float32) + okb, 1)
    gx = diff(1) / PX; gy = diff(0) / PX
    nm = np.stack([-gx, gy, np.ones_like(gx)], 2); nm /= np.linalg.norm(nm, axis=2, keepdims=True)
    full = distance_transform_edt(~m, return_distances=False, return_indices=True)

    def image(values):
        out = np.zeros((S, S, values.shape[1]), np.float32); out[m] = values
        return (np.clip(out[tuple(full)], 0, 1) * 255 + .5).astype(np.uint8)
    col = Image.fromarray(image(lk.col))
    orm = Image.fromarray(image(np.stack([ao, np.clip(lk.rg, .04, 1), np.clip(lk.me, 0, 1)], 1)))
    nor = (np.clip(nm[tuple(full)] * .5 + .5, 0, 1) * 255 + .5).astype(np.uint8)
    nor = Image.fromarray(nor)
    for key, im, qual in (('color', col, 92), ('normal', nor, 93), ('orm', orm, 91)):
        im.save(os.path.join(outdir, f'{name}_{key}.jpg'), quality=qual, subsampling=0)
    R, G, B = orm.split()
    for res, k in (('2K', 1), ('1K', 2)):
        d = os.path.join(outdir, 'roblox', res); os.makedirs(d, exist_ok=True)
        for key, im in (('Color', col), ('Normal', nor), ('Roughness', G), ('Metalness', B)):
            (im if k == 1 else im.resize((im.width // 2, im.height // 2), Image.BOX)).save(os.path.join(d, f'{name}_{key}.jpg'), quality=92, subsampling=0)
    print(f'{name}: лоскутов {len(charts)}, {scale:.0f} точек/м, краска {t1 - t0:.0f} с, всего {time.time() - t0:.0f} с')
    return part_uv


def occlusion(name, parts, P, N, owners):
    """Доля неба над точкой. Винты считаются сами по себе, чтобы не печатать тени на гондолы; створки не затеняют ниши."""
    by = {q.name: q for q in parts}

    def tris(sel):
        out = []
        for q in parts:
            if not sel(q): continue
            src = by[q.of] if q.of else q
            v, _, f, _ = src.mesh(); v = v @ q.matrix[:3, :3].T + q.matrix[:3, 3]; out.append(v[f])
        return np.concatenate(out)
    out = np.ones(len(P), np.float32)
    is_prop = np.array([o.startswith('Prop') for o in owners])
    rest = tris(lambda q: not q.name.startswith(('Prop', 'Door_')))
    j = np.where(~is_prop)[0]
    if len(j): out[j] = native.ao(rest, P[j], N[j], 28, 3.0)
    for o in np.unique(owners[is_prop]):
        j = np.where(owners == o)[0]
        out[j] = native.ao(tris(lambda q: q.name == o), P[j], N[j], 28, 1.5)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--size', type=int, default=2048); ap.add_argument('--only')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    parts = tu95.build(); by = {q.name: q for q in parts}
    path = os.path.join(a.out, 'uv.npz')
    UV = dict(np.load(path)) if a.only and os.path.exists(path) else {}
    for name in (a.only.split(',') if a.only else ATLASES):
        UV.update(bake_atlas(name, parts, a.size, a.out, parts))
    for q in parts:
        if q.of and q.of in UV: UV[q.name] = UV[q.of]
    np.savez_compressed(path, **UV)


if __name__ == '__main__':
    main()
