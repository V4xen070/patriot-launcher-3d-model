"""Карты B-1B: python texb1.py <атлас> <размер> <папка>. Цвет, шероховатость и рельеф задаются по координатам самолёта (станция от носа, обход сечения), поэтому стыки деталей и развёртки не видны.
Атласы: b1_fore нос, b1_mid центроплан, b1_tail хвост, b1_wing крыло, b1_eng гондолы и сопла. Шасси, створки и ракета: texgear.py."""
import sys, os, math, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../mshorad/scripts'), os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import numpy as np, numba as nb; ARGS = sys.argv[1:]
import tex, lib, b1b, bmsl, surf as F, shape as H, ras; from skinfx import age, bare, segs, along
from tex import bpy, M, V, arrays, to_mesh
from b1b import OX, OZ, HP, Z, ZONES; from PIL import Image, ImageDraw, ImageFont
SET = {'b1_fore': (['Body_F', 'Body_M'] + [f'{d}_Door_{s}' for d in ('Bay1', 'Bay2') for s in 'LR'] + ['NoseDoor_L', 'NoseDoor_R', 'NoseDoor_Aft'], []), 'b1_mid': (['Body_C'] + [f'{d}_{s}' for d in ('Bay3_Door', 'MainDoor', 'LegDoor') for s in 'LR'], ['Nacelle_L', 'Nacelle_R']), 'b1_tail': (['Body_R', 'Rudder', 'Stab_L', 'Stab_R'], ['Body_C']), 'b1_wing': (['Wing_L', 'Wing_R', 'Slats_L', 'Slats_R', 'Flaps_L', 'Flaps_R', 'Spoilers_L', 'Spoilers_R'], []), 'b1_eng': (['Nacelle_L', 'Nacelle_R'] + [f'Nozzle_{s}{i}' for s in 'LR' for i in (1, 2)], ['Body_C'])}
AWAY = {'Rudder': (0, 12, 0), 'Stab_L': (0, 9, 0), 'Stab_R': (0, -9, 0), 'Slats_L': (0, 0, 9), 'Slats_R': (0, 0, 9), 'Flaps_L': (0, 0, -9), 'Flaps_R': (0, 0, -9), 'Spoilers_L': (0, 0, 18), 'Spoilers_R': (0, 0, 18)}      # подвижное затеняется отдельно от соседей
AWAY.update({'Missile_Wing_L': (0, 6, 0), 'Missile_Wing_R': (0, -6, 0), 'Missile_Fin': (0, 0, 9), 'Msl_20': (0, 0, -30)}); SET.update(b1_cm=(['Missile_Body', 'Missile_Wing_L', 'Missile_Wing_R', 'Missile_Fin'], []), b1_msl=(['Msl_20', 'Drum_2'], []))
AWAY.update({k: (0, 0, -14 - 5 * i) for a in ('b1_fore', 'b1_mid') for i, k in enumerate(q for q in SET[a][0] if 'Door' in q)})                     # створки закрыты, но ниша печётся открытой
S_ = lambda *c: (np.array(c) / 255.) ** 2.2; T0 = time.time(); log = lambda *a: print(A, *a, round(time.time() - T0), flush=True)
MAT = dict(skin=(S_(75, 79, 83), .47, .20), radomeb=(S_(64, 66, 62), .62, 0), cover=(S_(208, 176, 104), .55, 0), metal=(S_(198, 200, 199), .27, .92), nozzle=(S_(112, 98, 86), .36, .92), nozzin=(S_(66, 56, 48), .62, .55), bay=(S_(190, 193, 186), .60, 0), white2=(S_(200, 202, 198), .58, 0), ducts=(S_(58, 60, 63), .66, 0), glassb=(S_(24, 25, 27), .06, 0), black=(S_(15, 15, 16), .80, 0), steel=(S_(150, 150, 148), .33, .88), lamp_r=(S_(180, 26, 24), .12, 0), lamp_g=(S_(26, 150, 70), .12, 0), lamp_w=(S_(226, 229, 222), .12, 0),
           cove=(S_(58, 60, 62), .62, .10), rail=(S_(222, 210, 180), .46, 0), primer=(S_(150, 151, 122), .60, 0), missile=(S_(150, 156, 160), .52, .06), mslnose=(S_(44, 46, 48), .60, 0))


@nb.njit(parallel=True, fastmath=True, cache=True)
def _dist(a, b, L, sd, seg, lim):
    """Расстояние до ближайшей линии минус её полуширина, номер линии."""
    n = len(a); out = np.full(n, 9., np.float32); ix = np.full(n, -1, np.int32)
    for i in nb.prange(n):
        for k in range(len(seg)):
            s = seg[k]
            if s[5] != 0 and s[5] != sd[i]: continue
            h = s[4] + lim
            if a[i] < min(s[0], s[2]) - h or a[i] > max(s[0], s[2]) + h: continue
            y0, y1, y = s[1] * L[i], s[3] * L[i], b[i] * L[i]
            if y < min(y0, y1) - h or y > max(y0, y1) + h: continue
            dx, dy = s[2] - s[0], y1 - y0; q = max(1e-12, dx * dx + dy * dy); u = min(1., max(0., ((a[i] - s[0]) * dx + (y - y0) * dy) / q)); d = math.sqrt((a[i] - s[0] - u * dx) ** 2 + (y - y0 - u * dy) ** 2) - s[4]
            if d < out[i]: out[i] = d; ix[i] = k
    return out, ix


@nb.njit(parallel=True, fastmath=True, cache=True)
def _girth(col, y, z, G):
    """Положение t точки на полуобходе: ближайшая точка ломаной сечения."""
    n = len(y); K = G.shape[1]; out = np.zeros(n, np.float32); far = np.zeros(n, np.float32)
    for i in nb.prange(n):
        c = min(max(col[i], 0.), G.shape[0] - 1.001); a = int(c); w = c - a; best = 1e9; bt = 0.; py = G[a, 0, 0] * (1 - w) + G[a + 1, 0, 0] * w; pz = G[a, 0, 1] * (1 - w) + G[a + 1, 0, 1] * w
        for j in range(1, K):
            qy = G[a, j, 0] * (1 - w) + G[a + 1, j, 0] * w; qz = G[a, j, 1] * (1 - w) + G[a + 1, j, 1] * w; dy, dz = qy - py, qz - pz; q = max(1e-14, dy * dy + dz * dz); u = min(1., max(0., ((y[i] - py) * dy + (z[i] - pz) * dz) / q)); d = (y[i] - py - u * dy) ** 2 + (z[i] - pz - u * dz) ** 2
            if d < best: best = d; bt = (j - 1 + u) / (K - 1)
            py, pz = qy, qz
        out[i] = bt; far[i] = math.sqrt(best)
    return out, far


def st(P):
    """Точки модели -> (s, t, удаление от обшивки)."""
    s = np.clip(OX - P[:, 0], 0, H.END); c = np.interp(s, F._S, np.arange(len(F._S))); t, d = _girth(c.astype('f8'), np.abs(P[:, 1]).astype('f8'), (P[:, 2] - OZ).astype('f8'), F.G[..., 1:].astype('f8')); return s, t.astype('f8'), d


@nb.njit(parallel=True, fastmath=True, cache=True)
def _noise(P, seed):
    n = len(P); out = np.zeros(n, np.float32)
    def h(i, j, k): x = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 1274126177) & 0xffffffff; x = ((x ^ (x >> 13)) * 1274126177) & 0xffffffff; return ((x ^ (x >> 16)) & 0xffff) / 65535.
    for q in nb.prange(n):
        x, y, z = P[q]; i, j, k = math.floor(x), math.floor(y), math.floor(z); a, b, c = x - i, y - j, z - k; a, b, c = a * a * (3 - 2 * a), b * b * (3 - 2 * b), c * c * (3 - 2 * c); r = 0.
        for di in (0, 1):
            for dj in (0, 1):
                for dk in (0, 1): r += h(i + di, j + dj, k + dk) * (a if di else 1 - a) * (b if dj else 1 - b) * (c if dk else 1 - c)
        out[q] = r
    return out


def noise(P, f, oct=4, seed=1):
    r = np.zeros(len(P), np.float32); a = 1.; w = 0.
    for o in range(oct): r += a * _noise((P * np.array(f) * 2 ** o).astype('f8'), seed + o); w += a; a *= .55
    return r / w                                                                # 0…1, среднее около 0,5
sm = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))


class Sheet:
    """Рисунок на плоскости (a, b): a в метрах, b умножается на L (длина полуобхода или 1)."""
    def __init__(s, a, b, L, side, px): s.a, s.b, s.L, s.sd, s.px = a.astype('f8'), b.astype('f8'), np.broadcast_to(np.asarray(L, 'f8'), a.shape).astype('f8').copy(), side.astype('f8'), px
    def line(s, polys, w, side=0, close=False):
        seg = [];
        for P in polys: P = [tuple(q) for q in P]; P = P + [P[0]] if close else P; seg += [(*P[i], *P[i + 1], w / 2, side) for i in range(len(P) - 1)]
        d, _ = _dist(s.a, s.b, s.L, s.sd, np.array(seg, 'f8').reshape(-1, 6), .06); return d
    def cov(s, d): return np.clip(.5 - d / s.px, 0, 1)
    def fill(s, P, side=0):
        P = np.array(P, float); m = (s.a > P[:, 0].min() - .1) & (s.a < P[:, 0].max() + .1) & (s.b > P[:, 1].min() - .1) & (s.b < P[:, 1].max() + .1); m &= (s.sd == side) if side else True; I = np.nonzero(m)[0]; r = np.zeros(len(s.a), np.float32)
        if len(I) == 0: return r
        a, b = s.a[I], s.b[I]; c = np.zeros(len(I), bool)
        for (x1, y1), (x2, y2) in zip(P, np.roll(P, 1, 0)): k = (y1 > b) != (y2 > b); c ^= k & (a < (x2 - x1) * (b - y1) / np.where(y2 == y1, 1e-9, y2 - y1) + x1)
        d, _ = _dist(a, b, s.L[I], s.sd[I], np.array([(*P[i], *P[(i + 1) % len(P)], 0, side) for i in range(len(P))], 'f8'), .06); d = np.minimum(d, .06); r[I] = np.clip(.5 - np.where(c, -d, d) / s.px, 0, 1); return r
    def decal(s, im, a, b, w, side, fwd=1, rot=0.):
        """Картинка (альфа) шириной w метров с центром (a, b); fwd: куда по a идёт строка."""
        h = w * im.shape[0] / im.shape[1]; da = (s.a - a) * fwd; db = (s.b - b) * s.L; c, q = math.cos(rot), math.sin(rot); x, y = da * c + db * q, -da * q + db * c; I = np.nonzero((np.abs(x) < w / 2) & (np.abs(y) < h / 2) & ((s.sd == side) | (side == 0)))[0]; r = np.zeros(len(s.a), np.float32); u, v = (x[I] / w + .5) * im.shape[1] - .5, (y[I] / h + .5) * im.shape[0] - .5
        from scipy.ndimage import map_coordinates; r[I] = map_coordinates(im, [v, u], order=1, mode='constant'); return r


def word(t, size=64, bold=True):
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size); b = f.getbbox(t); im = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), t, 255, font=f); return np.asarray(im, np.float32) / 255
def arrow(t):
    im = Image.new('L', (420, 110)); d = ImageDraw.Draw(im); d.polygon([(0, 28), (300, 28), (300, 0), (418, 55), (300, 109), (300, 82), (0, 82)], 255); w = Image.fromarray((word(t, 44) * 255).astype('u1')); im.paste(0, (26, 55 - w.height // 2), w); return np.asarray(im, np.float32) / 255
def block(n, seed=3):
    """Служебная табличка: строки неразборчивого мелкого текста."""
    r = np.random.default_rng(seed); im = Image.new('L', (200, 26 * n)); d = ImageDraw.Draw(im)
    for i in range(n):
        x = 4
        while x < 176: w = int(r.uniform(12, 40)); d.rectangle((x, 26 * i + 6, min(196, x + w), 26 * i + 18), 255); x += w + 8
    return np.asarray(im, np.float32) / 255


# ---------- рисунок частей ----------
class Look:
    def __init__(s, P, N, z, px):
        s.P, s.N, s.z = P, N, z; n = len(P); s.col = np.zeros((n, 3), np.float32); s.rg = np.zeros(n, np.float32); s.me = np.zeros(n, np.float32); s.h = np.zeros(n, np.float32)
        for k, (c, r, m) in MAT.items(): q = z == Z[k]; s.col[q] = c; s.rg[q] = r; s.me[q] = m
        s.paint = np.isin(z, [Z['skin'], Z['radomeb']])
    def mix(s, a, c, m=None): a = (a * (m if m is not None else 1))[:, None]; s.col = s.col * (1 - a) + np.asarray(c, np.float32) * a
    def groove(s, d, depth, px, tone=.62, w=.015):
        """Стык: канавка в рельефе и тёмная линия."""
        k = np.exp(-(np.maximum(d, 0) / w) ** 2) * s.paint; s.h -= depth * .75 * k; c = np.clip(.62 - d / px, 0, 1) * s.paint; s.col *= (1 - min(.62, (1 - tone) * 1.6) * c)[:, None]; e = np.exp(-(np.maximum(d - .035, 0) / .05) ** 2) * s.paint * .05; s.col *= (1 - e)[:, None]; s.rg += .10 * c


def tint(sh, cuts_a, cuts_b, amp, seed):
    """Каждая панель чуть своего тона."""
    i, j = np.searchsorted(cuts_a, sh.a), np.searchsorted(cuts_b, sh.b); r = np.random.default_rng(seed).normal(size=(len(cuts_a) + 1, len(cuts_b) + 1, 3)); return 1 + amp * np.clip(r[i, j, (sh.sd > 0).astype(int)], -2, 2)


FR = [2.9, 4.2, 5.62, 7.05, 8.3, 10.0, 11.75, 13.3, 15.12, 16.9, 18.7, 20.4, 22.1, 23.9, 25.7, 27.5, 29.3, 31.1, 32.8, 34.6, 36.3, 38.0, 39.7, 41.5]
def body(lk, px):
    s, t, d = st(lk.P); L = np.interp(s, F._S, F.LEN); sd = np.where(lk.P[:, 1] >= 0, 1, -1); sh = Sheet(s, t, L, sd, px); on = (d < .03) & lk.paint; y = np.abs(lk.P[:, 1]); TB = [.16, .32, .47, .62, .78, .9]
    lk.col *= tint(sh, FR, TB, .048, 5)[:, None] ** lk.paint[:, None]; lk.rg += (tint(sh, FR, TB, .055, 15) - 1) * lk.paint; lk.me += (tint(sh, FR, TB, .05, 16) - 1) * lk.paint; q = noise(lk.P, (.35, .9, .9), 4, 3); lk.col *= (1 + .16 * (q - .5) * lk.paint)[:, None]; stz = noise(np.stack([s * .22, t * L * 5.5, sd * 3.], 1), (1, 1, 1), 4, 9); lk.col *= (1 + .16 * (stz - .5) * lk.paint)[:, None]; lk.rg += (.16 * (stz - .5) + .10 * (q - .5)) * lk.paint
    rng = np.random.default_rng(8); ring = [[(c, .0 if c > 7 else .1), (c, 1.)] for c in FR]; lon = [[(a, b), (e, b + rng.uniform(-.004, .004))] for a, e in zip(FR[:-1], FR[1:]) for b in TB if rng.random() < .55 and a > 6.9]
    g_ = sh.line(ring + lon, .008); g_ = np.where(on, g_, 9.); lk.groove(g_, .0030, px, .74)
    # лючки
    box = lambda a, b, c, e: [(a, c), (b, c), (b, e), (a, e)]; hat = [box(5.80, 6.70, .012, .078), box(24.48, 25.47, .108, .182), box(10.40, 11.16, 0., .064), box(8.80, 9.35, .45, .52), box(12.2, 12.9, .30, .37), box(17.3, 18.2, .12, .19), box(22.87, 24.04, .36, .46), box(27.9, 28.7, .30, .36), box(34.9, 35.9, .28, .40), box(31.5, 32.4, .16, .24), box(37.2, 38.0, .30, .42), box(14.1, 14.9, .70, .78), box(20.9, 21.6, .06, .12)]
    r2 = np.random.default_rng(21); hat += [box(a, a + r2.uniform(.25, .6), b, b + r2.uniform(.03, .06)) for a, b in zip(r2.uniform(7, 41, 46), r2.uniform(.10, .92, 46))]
    lk.groove(np.where(on, sh.line(hat, .006, close=True), 9.), .0026, px, .70); age(lk, sh, px, on, ring + lon, hat, 200, noise, S_, n=110)
    lt = S_(146, 138, 112); tn = lambda P, w, c, a=1., side=0: lk.mix(sh.cov(np.where(on, sh.line(P, w, side), 9.)) * a, c)
    tn([[(21.3, .505), (19.5, .482), (17.6, .463), (16.68, .478), (15.1, .528), (15.1, .66)], [(18.0, .468), (17.95, .60)]], .024, lt, .8); tn([box(24.48, 25.47, .108, .182) + [(24.48, .108)], box(10.40, 11.16, 0., .064)[1:]], .016, S_(150, 152, 150), .7)
    k = [box(13.52, 15.08, .030, .098), box(13.52, 15.08, .110, .192)]; tn([q + [q[0]] for q in k], .035, S_(22, 23, 25))                      # чёрные рамки верхних люков
    # нос: радиопрозрачный обтекатель, белая разметка для заправщика, приёмник топлива
    lk.mix(sm(s, .66, .60) * on, S_(50, 51, 49), .8); lk.groove(np.where(on, np.abs(s - 1.86) - .006, 9.), .003, px, .6); W = S_(198, 200, 197)
    tn([[(2.14, .34), (1.99, .20), (1.92, .08), (1.91, 0)], [(2.55, .245), (2.36, .24), (2.30, .12), (2.28, 0)], [(2.86, .155), (2.69, .15), (2.65, .07), (2.64, 0)]], .035, W, .92)
    rec = sh.fill(box(3.05, 4.0, -.01, .070)) * on; lk.mix(rec, W, .93); lk.groove(np.where(on, sh.line([box(3.05, 4.0, 0, .070)[1:]], .008), 9.), .003, px, .55); lk.mix(sh.fill([(3.30, 0), (3.36, .030), (3.78, .036), (3.84, 0)]) * on, S_(120, 121, 118)); lk.mix(sh.fill([(3.50, 0), (3.52, .017), (3.74, .020), (3.76, 0)]) * on, S_(34, 34, 36)); tn([[(3.22, .012), (3.22, .055)], [(3.92, .012), (3.92, .052)], [(3.1, .061), (3.95, .061)]], .012, S_(110, 112, 112))
    lk.mix(sh.fill(box(7.30, 7.96, -.01, .085)) * on, S_(118, 121, 122), .75); lk.groove(np.where(on, sh.line([box(7.30, 7.96, 0, .085)[1:]], .006), 9.), .002, px, .7)
    for a, b, c, e, k_ in ((8.66, 8.86, .315, .360, S_(66, 46, 34)), (16.02, 16.55, -.01, .045, S_(112, 100, 78)), (22.45, 22.95, .085, .125, S_(18, 18, 20)), (26.9, 27.8, .215, .240, S_(18, 18, 20)), (26.45, 26.80, .545, .565, S_(20, 20, 22)), (15.9, 16.2, .085, .110, S_(168, 164, 148))): lk.mix(sh.fill(box(a, b, c, e)) * on, k_)
    lk.mix(sh.cov(sh.line([[(35.8, .50), (35.805, .50)]], .13)) * on, S_(12, 12, 13)); rd = S_(150, 40, 34); dk = S_(38, 40, 43)
    # стёкла: янтарный отлив, светлая окантовка
    gl = lk.z == Z['glassb']; amb = sm(noise(lk.P, (1.1, 1.3, 1.3), 2, 31), .30, .85) * .42 * gl; lk.mix(amb, S_(104, 78, 44)); lk.mix(gl * sm(t, .16, .03) * .0, S_(0, 0, 0)); W_ = [b1b.dens(b1b.rnd(q, r, k), .12) for q, r, k in ((b1b.LOB, .1, 3), (b1b.BOK, .06, 2), (b1b.BROW, .05, 2))]; e = sh.line(W_, .035, close=True); lk.mix(sh.cov(np.where(on, e, 9.)), S_(150, 152, 152), .8); e2 = sh.line(W_, .16, close=True); lk.col *= (1 - .14 * sh.cov(np.where(on, e2, 9.)))[:, None]; lk.mix(sh.cov(np.where(gl, sh.line(W_, .05, close=True), 9.)), S_(10, 10, 11), .9)
    # обычные служебные надписи и стрелки, без номеров и эмблем частей
    AR, BL, NS, DG, IN = arrow('RESCUE'), block(6), word('NO STEP'), word('DANGER'), word('INTAKE')
    for side, f in ((-1, -1), (1, 1)):
        D = lambda im, a, b, w, c, al=.85, rot=0.: lk.mix(sh.decal(im, a, b, w, side, f, rot) * on, c, al)
        D(AR, 9.62, .598, .72, rd); D(BL, 8.92, .602, .36, dk, .75); D(arrow(''), 7.72, .84, .46, rd, .9, math.pi / 2)
        for a, b, w, q in ((12.6, .40, .30, 4), (15.6, .42, .24, 5), (19.2, .33, .30, 6), (23.3, .42, .30, 7), (25.0, .21, .26, 8), (28.2, .44, .30, 9), (32.4, .40, .28, 10), (35.4, .44, .34, 11), (38.6, .52, .30, 12), (6.2, .55, .22, 13), (11.4, .75, .3, 14)): D(block(3 + q % 3, q), a, b, w, dk if q % 3 else rd, .65)
        for a, b in ((21.6, .20), (26.2, .28), (30.6, .20)): D(NS, a, b, .42, dk, .7)
        D(DG, 19.9, .60, .5, rd, .8); D(IN, 19.9, .635, .45, rd, .8)
    # днище: белый пунктир вдоль створок отсеков, грязь за стойками, копоть у двигателей
    for a, c, w in b1b.BAYS.values():
        for q in np.arange(a, c - .3, .62): tn([[(q, F.t_y(q, w - .10)), (q + .34, F.t_y(q + .34, w - .10))]], .030, S_(176, 178, 176), .75)
    low = sm(t, .62, .9); lk.mix(low * sm(noise(np.stack([s * .35, y * 4., 0 * s], 1), (1, 1, 1), 5, 40), .48, .80) * .42 * lk.paint, S_(38, 36, 33)); a = sm(s, 24, 34) * low; lk.mix(a * .22 * lk.paint, S_(34, 33, 32)); so = sm(s, 32.6, 34.5) * sm(s, 42, 35) * np.exp(-((lk.P[:, 2] - OZ + .7) / .75) ** 2) * sm(y, .4, 1.1); lk.mix(so * (.35 + .5 * noise(np.stack([s * .3, t * L * 6, sd * 1.], 1), (1, 1, 1), 3, 50)) * lk.paint, S_(58, 46, 40), .8)
    seam = np.exp(-(np.abs(t - F.nrm(20, .5)[0] * 0 - .5) / .5) ** 2) * 0; lk.rg += seam; return s, t


def planar(lk, a, b, side, px): return Sheet(a, b, 1., side, px)


def wing(lk, px, sg):
    X = lk.P[:, 0] - HP.x; Y = lk.P[:, 1] * sg - HP.y; up = np.where(lk.N[:, 2] > 0, 1, -1); sh = planar(lk, Y, X, up, px); on = lk.paint; ff, bb = lambda y: np.interp(y, [2.54, 17.35], [1.46, 1.85]) - .0, lambda y: np.interp(y, [2.54, 17.39], [-.85, .90])
    cy = np.array([2.54, 4.6, 6.7, 8.9, 11.1, 13.3, 15.4, 17.37]); ribs = [[(y, bb(y)), (y, ff(y))] for y in cy[1:-1]]; cho = [[(a, np.interp(.5, [0, 1], [bb(a), ff(a)])), (e, np.interp(.5, [0, 1], [bb(e), ff(e)]))] for a, e in zip(cy[:-1], cy[1:])]
    i = np.searchsorted(cy, Y); mid = X > (bb(Y) + ff(Y)) / 2; r = np.random.default_rng(12 + sg).normal(size=(9, 2, 2)); lk.col *= (1 + .035 * np.clip(r[i, mid.astype(int), (up > 0).astype(int)], -2, 2) * on)[:, None]
    q = noise(lk.P, (.9, .35, .9), 4, 60); st_ = noise(np.stack([X * .3, Y * 5., up * 2.], 1), (1, 1, 1), 4, 61); lk.col *= (1 + (.16 * (q - .5) + .20 * (st_ - .5)) * on)[:, None]; lk.rg += (.14 * (st_ - .5) + .08 * (q - .5)) * on
    lk.groove(np.where(on, sh.line(ribs + cho, .006), 9.), .0022, px, .76); fr = [(2.54, -.85), (2.18, 1.46), (17.35, 1.85), (17.39, .90)]; lk.mix(sh.cov(np.where(on, sh.line([fr], .045, close=True), 9.)), S_(20, 21, 23), .92)
    rng = np.random.default_rng(70); hat = []
    for k in range(26): y, x = rng.uniform(3, 16.5), 0; x = rng.uniform(bb(y) + .15, ff(y) - .45); w, h = rng.uniform(.18, .45), rng.uniform(.12, .30); hat.append([(y, x), (y + w, x), (y + w, x + h), (y, x + h)])
    lk.groove(np.where(on, sh.line(hat, .005, close=True), 9.), .002, px, .74)
    n5 = noise(np.stack([X * 1.2, Y * 1.2, up * 5.], 1), (1, 1, 1), 4, 71); lk.mix(sm(n5, .60, .78) * .16 * on, S_(122, 124, 122)); te = sm(X, -.6, -2.2); lk.mix(te * sm(st_, .45, .75) * .35 * on, S_(48, 48, 48)); le = float(H.W_LE(9)) - X; age(lk, sh, px, on, ribs + cho, hat, 300 + sg, noise, S_, aft=-1, n=60); bare(lk, sm(le, .10, .015) * sm(n5, .30, .62) * .8 * on, S_(150, 152, 151)); mt = lk.z == Z['metal']; br = noise(np.stack([X * 60., Y * 1.6, up * 2.], 1), (1, 1, 1), 3, 78); lk.rg += .22 * (br - .5) * mt; lk.col *= (1 + .22 * (br - .5) * mt)[:, None]; lk.mix(mt * sm(st_, .50, .80) * .35, S_(120, 118, 112)); cv = np.isin(lk.z, [Z['cove'], Z['primer'], Z['rail']]); lk.mix(cv * sm(q, .42, .75) * .42, S_(44, 40, 34)); lk.rg += .2 * (n5 - .5) * cv
    rt = sm(Y, 2.9, 1.9) * (up > 0); lk.mix(rt * sm(noise(np.stack([np.hypot(X, Y) * 7., np.arctan2(X, Y) * 1.2, 0 * X], 1), (1, 1, 1), 4, 77), .35, .7) * .22 * on, S_(126, 118, 104))                # полированный след у шарнира
    for y, w in ((5.6, .4), (9.9, .4), (14.2, .4)): lk.mix(sh.decal(word('NO STEP'), y, -.62 + (y - 5.6) * .1, w, 1, 1) * on * 1., S_(34, 36, 38), .7)


def tail(lk, px):
    s, z, y = OX - lk.P[:, 0], lk.P[:, 2] - OZ, lk.P[:, 1]; fin = (z > .9) & (np.abs(y) < .42) & (s > 34); return fin, Sheet(s, z, 1., np.where(lk.N[:, 1] > 0, 1, -1), px)


def finpaint(lk, px, m, sh):
    on = lk.paint & m; q = noise(lk.P, (.5, .9, .5), 4, 80); st_ = noise(np.stack([sh.a * .3, sh.b * 5., sh.sd * 3.], 1), (1, 1, 1), 4, 81); lk.col *= (1 + (.14 * (q - .5) + .18 * (st_ - .5)) * on)[:, None]; lk.rg += .12 * (st_ - .5) * on
    le = lambda z: float(H.F_LE(z)); te = lambda z: float(H.F_TE(z)); L = [[(le(z) + .02, z), (te(z), z)] for z in (1.95, 3.0, 4.1, 5.1, 6.12)] + [[(le(2.9) + (te(2.9) - le(2.9)) * k, 2.9), (le(6.1) + (te(6.1) - le(6.1)) * k, 6.1)] for k in (.14, .42, .70)]
    lk.groove(np.where(on, sh.line(L, .006), 9.), .0022, px, .72); lk.mix(sm(z_ := sh.b, 6.12, 6.16) * .35 * on, S_(64, 66, 66)); e = np.interp(sh.b, np.linspace(1, 6.7, 40), [le(v) for v in np.linspace(1, 6.7, 40)]); age(lk, sh, px, on, L, [], 400, noise, S_, n=30); bare(lk, sm(sh.a - e, .09, .012) * sm(q, .34, .6) * .8 * on, S_(150, 151, 149))


def stab(lk, px, sg):
    s, y = OX - lk.P[:, 0], np.abs(lk.P[:, 1]); up = np.where(lk.N[:, 2] > 0, 1, -1); sh = Sheet(y, s, 1., up, px); on = lk.paint; le, te = (lambda v: float(H.S_LE(v))), (lambda v: float(H.S_TE(v))); q = noise(lk.P, (.5, .9, .9), 4, 90); st_ = noise(np.stack([s * .3, y * 5., up * 3.], 1), (1, 1, 1), 4, 91); lk.col *= (1.03 + (.14 * (q - .5) + .20 * (st_ - .5)) * on)[:, None]; lk.rg += .12 * (st_ - .5) * on
    at = lambda v, k: (v, le(v) + (te(v) - le(v)) * k); lk.groove(np.where(on, sh.line([[at(v, .04), at(v, .97)] for v in (2.0, 3.4, 4.8, 6.1)] + [[at(.7, k), at(6.5, k)] for k in (.18, .60)], .006), 9.), .0022, px, .74); lk.mix(sh.cov(np.where(on, sh.line([[(.75, 38.55), (1.95, 39.75), (1.95, 41.2), (.75, 41.2)]], .035, close=True), 9.)), S_(20, 21, 23), .9)
    e = np.interp(y, np.linspace(.2, 7, 40), [le(v) for v in np.linspace(.2, 7, 40)]); age(lk, sh, px, on, [[at(v, .04), at(v, .97)] for v in (2.0, 3.4, 4.8, 6.1)] + [[at(.7, k), at(6.5, k)] for k in (.18, .60)], [], 420 + sg, noise, S_, aft=2, n=26); bare(lk, sm(s - e, .10, .015) * .85 * on, S_(158, 154, 140))


def nacelle(lk, px, sg):
    s, y, z = OX - lk.P[:, 0], lk.P[:, 1] * sg, lk.P[:, 2] - OZ; an = np.arctan2(y - 3.7, z + 1.3) / (2 * math.pi) + .5; R_ = 6.6; sh = Sheet(s, an, R_, np.full(len(s), sg), px); on = lk.paint & (s < 32.2); q = noise(lk.P, (.4, .9, .9), 4, 100); st_ = noise(np.stack([s * .25, an * 34., 0 * s + sg], 1), (1, 1, 1), 4, 101)
    lk.col *= (1 + (.14 * (q - .5) + .20 * (st_ - .5)) * on)[:, None]; lk.rg += .14 * (st_ - .5) * on; cs = [22.6, 24.3, 26.0, 27.6, 29.2, 30.7]; lk.col *= (tint(sh, cs, [.25, .5, .75], .03, 7 + sg))[:, None] ** on[:, None]
    lk.groove(np.where(on, sh.line([[(c, .02), (c, .98)] for c in cs] + [[(22.6, b), (31.2, b)] for b in (.08, .27, .50, .73, .92)], .006), 9.), .0026, px, .72); r = np.random.default_rng(31); hat = [(lambda a, b, w, h: [(a, b), (a + w, b), (a + w, b + h), (a, b + h)])(r.uniform(22.8, 30.4), r.uniform(.05, .9), r.uniform(.25, .6), r.uniform(.03, .06)) for _ in range(22)]; lk.groove(np.where(on, sh.line(hat, .005, close=True), 9.), .0022, px, .72); age(lk, sh, px, on, [[(c, .02), (c, .98)] for c in cs] + [[(22.6, b), (31.2, b)] for b in (.08, .27, .50, .73, .92)], hat, 440 + sg, noise, S_, n=60)
    lk.mix(sm(s, 29.6, 32.) * sm(st_, .35, .7) * .5 * on, S_(48, 44, 40)); lk.mix(sm(noise(np.stack([s * .4, an * 26., 0 * s], 1), (1, 1, 1), 5, 104), .56, .80) * sm(z, -1.2, -1.9) * .5 * on, S_(34, 32, 30)); lk.mix(sh.decal(word('NO STEP'), 27., .27, .5, sg, sg) * on, S_(34, 36, 38), .7); f = OX - lk.P[:, 0]; rk = np.maximum(0, y - 2.3) * .55; lk.mix(sm(f - rk, 20.70, 20.60) * lk.paint * .55, S_(118, 121, 123))
    for i, e in enumerate(H.EY):                                                # сопла: 12 лепестков со щелями, побежалость, копоть
        m = np.isin(lk.z, [Z['nozzle'], Z['nozzin']]) & (np.abs(y - e) < .90); th = (np.arctan2(y - e, z - H.EZ) / (2 * math.pi) * 12) % 1; g_ = np.minimum(th, 1 - th) * 2 * math.pi * .62 / 12; k = np.exp(-(g_ / .010) ** 2) * m; lk.h -= .010 * k; lk.col *= (1 - .7 * k)[:, None]; b = noise(np.stack([s * 3., th * 2. + np.floor(np.arctan2(y - e, z - H.EZ) * 2), 0 * s], 1), (1, 1, 1), 4, 110 + i); lk.mix(m * sm(s, 32.5, 33.4) * (.15 + .55 * b), S_(58, 47, 42)); [lk.mix(m * np.exp(-((s - c - .10 * (b - .5)) / w) ** 2) * a_, S_(*k_)) for c, w, a_, k_ in ((32.22, .10, .50, (168, 140, 92)), (32.44, .10, .45, (124, 84, 86)), (32.66, .12, .42, (78, 82, 108)), (32.95, .13, .30, (122, 104, 82)))]; lk.rg += (.34 * (b - .5) + .10 * sm(s, 32.8, 33.6)) * m; lk.me -= .35 * sm(b, .55, .8) * m


def cruise(lk, px, xf=0.):
    """Крылатая ракета по фотографиям: серая, чёрные пояса на стыках, жёлтое кольцо, ромб, метка центра тяжести, ряд крепежа у нижней кромки. Без названий и эмблем."""
    P = lk.P; L2 = bmsl.L2; s = (L2 - P[:, 0]) / (2 * L2); y, z = P[:, 1], P[:, 2]; sd = np.where(y >= 0, 1, -1); zt = np.interp(s, *bmsl.TOP); zb = np.interp(s, *bmsl.LOW); on = lk.z == Z['missile']; lk.paint = on; an = np.arctan2(np.abs(y), z + .02) / math.pi; sh = Sheet(P[:, 0] * -1 + L2, an, .82, sd, px); K = lambda q: q * 2 * L2; hull = on & (np.abs(y) < np.interp(s, *bmsl.WID) + .004)
    q = noise(P, (1.6, 3., 3.), 4, 500); st_ = noise(np.stack([sh.a * .8, an * 24., sd * 2.], 1), (1, 1, 1), 4, 501); lk.col *= (1 + (.10 * (q - .5) + .10 * (st_ - .5)) * on)[:, None]
    ring = [[(K(c), .0), (K(c), 1.)] for c in (.072, .205, .287, .466, .62, .775, .885)]; lon = [[(K(.10), .60), (K(.287), .635)], [(K(.287), .635), (K(.345), .645)], [(K(.36), .66), (K(.93), .66)], [(K(.62), .30), (K(.885), .30)]]; bx = lambda a, b, c, e: [(K(a), c), (K(b), c), (K(b), e), (K(a), e)]; hat = [bx(.225, .270, .10, .24), bx(.38, .43, .36, .47), bx(.49, .545, .10, .22), bx(.655, .72, .42, .54), bx(.80, .845, .40, .50), bx(.31, .335, .82, .96), bx(.15, .19, .80, .95)]
    lk.groove(np.where(hull, sh.line(ring + lon, .0028), 9.), .0008, px, .66, w=.005); lk.groove(np.where(hull, sh.line(hat, .0022, close=True), 9.), .0007, px, .68, w=.004)
    age(lk, sh, px, hull, ring + lon, hat, 510, noise, S_, wave=.12, n=26, chip=.35, rivet=.62)
    tn = lambda c, w, k, a=.95: lk.mix(np.clip(.5 + (w / 2 - np.abs(sh.a - K(c) - .016 * (an - .5))) / px, 0, 1) * a * hull, k); tn(.205, .040, S_(176, 146, 52), .88); tn(.287, .022, S_(24, 25, 27)); tn(.466, .022, S_(24, 25, 27))                                              # жёлтое кольцо и два чёрных пояса
    fz = lambda c, w: sh.decal(c[0], K(c[1]), np.arctan2(.27, c[2] + .02) / math.pi, w, c[3], 1 if c[3] < 0 else -1) * hull; dk = S_(30, 32, 34); dm = Image.new('L', (160, 96)); ImageDraw.Draw(dm).polygon([(80, 2), (158, 48), (80, 94), (2, 48)], 255); dm = np.asarray(dm, np.float32) / 255; cg = Image.new('L', (96, 96)); d = ImageDraw.Draw(cg); d.ellipse((2, 2, 93, 93), outline=255, width=6); d.pieslice((2, 2, 93, 93), 0, 90, 255); d.pieslice((2, 2, 93, 93), 180, 270, 255); cg = np.asarray(cg, np.float32) / 255
    for g in (1, -1): [lk.mix(fz((im, a, b, g), w), dk, al) for im, a, b, w, al in ((dm, .586, .03, .125, .95), (cg, .432, -.01, .046, .95), (block(1, 41), .586, .105, .15, .8), (block(2, 42), .043, .012, .07, .7), (block(4, 43), .245, .02, .11, .65), (block(3, 44), .70, -.03, .12, .65), (block(3, 45), .90, .03, .10, .65), (word('NO STEP'), .815, .07, .12, .75))]
    lk.mix(np.clip(.5 + (.0045 - np.abs(z + .176)) / px, 0, 1) * (s > .352) * (s < .88) * hull * (lk.N[:, 2] > -.75) * .9, S_(22, 23, 24)); lk.mix(sm(np.abs(an * .82 - .575) * -1, -.012, -.004) * (s > .012) * (s < .070) * hull * .8, S_(40, 42, 44)); lk.mix(sm(s, .80, 1.) * sm(st_, .40, .72) * .38 * on, S_(66, 60, 54)); w_ = on & ~hull; bl = noise(P, (22, 22, 22), 3, 520); lk.mix(w_ * sm(bl, .60, .72) * .25, S_(110, 113, 114)); lk.rg += .20 * (bl - .5) * w_; lk.mix(sm(z, -.05, -.22) * sm(q, .45, .72) * .20 * on, S_(74, 72, 68))


# ---------- сборка ----------
def model():
    """Собранная модель: {деталь: (вершины, грани, нормали, зоны, матрица, ось, родитель)}. Хранится в кэше до изменения скриптов."""
    import hashlib, pickle, tempfile; k = hashlib.md5(b''.join(open(os.path.join(HERE, q + '.py'), 'rb').read() for q in ('shape', 'surf', 'bbody', 'bwing', 'bsys', 'bmsl'))).hexdigest()[:12]; p = f'{tempfile.gettempdir()}/b1model_{k}.pkl'
    if not os.path.exists(p):
        lib.PARTS.clear(); lib.LITE = True; b1b.build(); bmsl.flying(); o = lib.finish(); bpy.context.view_layer.update(); D = {n: (*arrays([x])[:4], np.array(x.matrix_world), tuple(lib.PARTS[n].pivot), lib.PARTS[n].parent) for n, x in o.items()}; pickle.dump(D, open(p + f'.{os.getpid()}', 'wb')); os.replace(p + f'.{os.getpid()}', p)
        for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    return pickle.load(open(p, 'rb'))


lib_pivot = lambda D, n: D[n][5]
def join(D, names):
    """Детали одним набором, как у tex.arrays."""
    r = [[], [], [], [], []]; k = 0
    for i, n in enumerate(names): v, f, nn, z = D[n][:4]; r[0].append(v); r[1].append(f + k); r[2].append(nn); r[3].append(z); r[4].append(np.full(len(f), i, 'i4')); k += len(v)
    return [np.concatenate(x) for x in r]


def raster(uv, n, res):
    """Номер треугольника и барицентрические веса в каждой точке карты, край растянут на соседние точки."""
    P = np.concatenate([uv.reshape(-1, 2) * res, np.ones((n * 3, 1))], 1); ib = np.full((res, res), -1, np.int64); bb = np.zeros((res, res, 2)); ras.zbuf(P, np.arange(n * 3).reshape(-1, 3), res, res, np.zeros((res, res)), ib, bb); return ib, bb


def main(A_, RES, OUT):
    global A; A = A_; names, near = SET[A]; tex.A = A; tex.LT = True; tex.RES = RES; os.makedirs(OUT, exist_ok=True); npz = f'{OUT}/{A}.npz'; D0 = D = model(); mw = np.array([D[k][4] for k in names]); lo = join(D, names); nr = [join(D, [k]) for k in near]; log('модель', len(lo[1]))
    v, f, n, z, oi = lo; n = n.astype('f8')
    if A in ('b1_fore', 'b1_mid', 'b1_tail'):                                    # нормали обшивки из самой поверхности: стыки кусков не видны
        c = v[f].reshape(-1, 3).astype('f8'); s, t, d = st(c); q = F.nrm(s, t); q[:, 1] *= np.where(c[:, 1] >= -1e-6, 1, -1); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]; ok = (d < .006) & np.repeat(np.isin(z, [Z['skin'], Z['radomeb'], Z['glassb']]), 3) & ((q * np.repeat(fn, 3, 0)).sum(1) > .80) & (s < H.END - .08) & np.repeat(np.isin(oi, [i for i, k in enumerate(names) if k.startswith('Body') or 'Door' in k]), 3); n = n.reshape(-1, 3); n[ok] = q[ok]; n = n.reshape(-1, 3, 3); log('нормали обшивки', int(ok.sum()))
    if os.path.exists(npz) and np.array_equal(np.load(npz)['f'], f): uv = np.load(npz)['uv']; log('развёртка из файла')
    else: L = to_mesh('low', v, f, n.astype('f4'), z, oi); uv = unwrap(L, RES); bpy.data.objects.remove(L); log('развёртка')
    np.savez_compressed(npz, v=v, f=f, n=n.astype('f4'), z=z, o=oi, uv=uv, names=np.array(names), mw=mw); uv = uv.reshape(-1, 3, 2).astype('f8')
    ao = occlusion(v, f, n, z, oi, uv, nr, names, RES); log('затенение'); ib, bb = raster(uv, len(f), RES); m = ib >= 0; I = ib[m]; w = np.concatenate([bb[m], 1 - bb[m].sum(1, keepdims=True)], 1); P = np.einsum('ij,ijk->ik', w, v[f[I]].astype('f8')); N = np.einsum('ij,ijk->ik', w, n[I]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    e1, e2 = v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]; u1, u2 = (uv[:, 1] - uv[:, 0]) * RES, (uv[:, 2] - uv[:, 0]) * RES; D = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]; D = np.where(np.abs(D) < 1e-9, 1e-9, D); Pu = (e1 * u2[:, 1:2] - e2 * u1[:, 1:2]) / D[:, None]; Pv = (e2 * u1[:, 0:1] - e1 * u2[:, 0:1]) / D[:, None]; mu, mv = np.linalg.norm(Pu, axis=1)[I], np.linalg.norm(Pv, axis=1)[I]; px = float(np.median(np.sqrt(mu * mv))); log('точка карты, мм', round(px * 1000, 1), 'заполнение', round(m.mean(), 2))
    lk = Look(P, N, z[I], px); part = np.array(names)[oi[I]]
    def on(sel, fn, *a):
        q = np.nonzero(sel)[0]
        if len(q) == 0: return
        k = Look.__new__(Look); k.P, k.N, k.z = P[q], N[q], lk.z[q]; k.col, k.rg, k.me, k.h, k.paint = lk.col[q], lk.rg[q], lk.me[q], lk.h[q], lk.paint[q]; fn(k, *a); lk.col[q], lk.rg[q], lk.me[q], lk.h[q] = k.col, k.rg, k.me, k.h
    if A == 'b1_tail':
        def fin(k, px): m_, sh = tail(k, px); finpaint(k, px, m_ | (k.P[:, 2] - OZ > 1.4), sh)
        fz = (P[:, 2] - OZ > .75) & (np.abs(P[:, 1]) < .45) & (P[:, 0] < OX - 34.5); d_ = st(P)[2]; bd = part == 'Body_R'; on(bd & ~(fz & (d_ > .02)), body, px); on(bd & fz & (d_ > .02) | (part == 'Rudder'), fin, px); [on(part == 'Stab_' + s, stab, px, sg) for sg, s in ((1, 'L'), (-1, 'R'))]
    elif A == 'b1_wing': [on(np.char.endswith(part, '_' + s), wing, px, sg) for sg, s in ((1, 'L'), (-1, 'R'))]
    elif A == 'b1_eng': [on(P[:, 1] * sg > 0, nacelle, px, sg) for sg in (1, -1)]
    elif A == 'b1_cm': on(np.ones(len(P), bool), cruise, px)
    elif A == 'b1_msl':
        P -= np.array(lib_pivot(D0, 'Msl_20')) * (part == 'Msl_20')[:, None]; on(part == 'Msl_20', cruise, px); dr = part == 'Drum_2'; gm = noise(P, (3, 3, 3), 4, 530); lk.mix(dr * sm(gm, .45, .75) * .30, S_(70, 64, 54)); lk.rg += .25 * (gm - .5) * dr
    else: on(np.ones(len(P), bool), body, px)
    a = ao[m]; dirt = sm(a, .85, .30); lk.mix(dirt * .62 * ~np.isin(lk.z, [Z['glassb']]), S_(30, 29, 28)); lk.col *= (.62 + .38 * a)[:, None]; fl = noise(P, (9, 9, 9), 3, 120); lk.col *= (1 + .07 * (fl - .5))[:, None]; lk.rg += .08 * (fl - .5)
    h = np.zeros((RES, RES), np.float32); h[m] = lk.h; tri = np.where(m, ib, -9)
    def grad(ax):
        a_, b_ = np.roll(h, -1, ax), np.roll(h, 1, ax); ka, kb = np.roll(m, -1, ax), np.roll(m, 1, ax); r = np.where(ka & kb, (a_ - b_) / 2, np.where(ka, a_ - h, np.where(kb, h - b_, 0))); return r[m]
    nx, ny = -grad(1) / np.maximum(mu, 1e-6), -grad(0) / np.maximum(mv, 1e-6); lim = 1.2; nx, ny = np.clip(nx, -lim, lim), np.clip(ny, -lim, lim); q = 1 / np.sqrt(nx * nx + ny * ny + 1); nt = np.stack([nx * q, ny * q, q], 1)
    c = np.zeros((RES, RES, 3), np.float32); c[m] = np.clip(lk.col, 0, 1) ** (1 / 2.2); orm = np.zeros((RES, RES, 3), np.float32); orm[m] = np.stack([.35 + .65 * a, np.clip(lk.rg, .05, .97), np.clip(lk.me, 0, 1)], 1); nm = np.zeros((RES, RES, 3), np.float32); nm[m] = nt * .5 + .5; save(A, OUT, m, c, orm, nm); log('готово')


def save(A, OUT, m, c, orm, nm, pad=8):
    """Край каждого острова растягивается наружу, фон не попадает в уменьшенные копии."""
    from scipy.ndimage import distance_transform_edt; d, (i, j) = distance_transform_edt(~m, return_indices=True); bg = {'color': S_(74, 79, 85) ** (1 / 2.2), 'orm': (1, .56, 0), 'normal': (.5, .5, 1)}
    for k, x in (('color', c), ('orm', orm), ('normal', nm)): y = x[i, j]; y[d > 24] = bg[k]; y = y + (np.random.default_rng(1).random(y.shape) - .5) / 255 if k == 'normal' else y; Image.fromarray((np.clip(y[::-1], 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{A}_{k}.png')


def unwrap(ob, res):
    """Развёртка: общие правила s300, но низ самолёта почти не уменьшается, а нутро отсеков и сопел меньше."""
    def weigh(o):
        me = o.data; n = len(me.loops); uv = np.empty(n * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2); fc = np.arange(n).reshape(-1, 3); lab = tex.islands(fc, uv.reshape(-1, 2)) if False else islands(me, uv); z = np.empty(len(me.polygons), 'i4'); me.attributes['zone'].data.foreach_get('value', z); nz = np.empty(len(me.polygons) * 3, 'f4'); me.polygons.foreach_get('normal', nz); nz = nz.reshape(-1, 3)[:, 2]; ar = np.empty(len(me.polygons), 'f4'); me.polygons.foreach_get('area', ar); k = np.where(np.isin(z, [Z[q] for q in ('bay', 'white2', 'ducts', 'black', 'nozzin', 'cover')]), .45, np.where(nz < -.35, .80, 1.)); k = np.where(z == Z['glassb'], 1.6, k)
        W = np.bincount(lab, ar * k) / np.maximum(np.bincount(lab, ar), 1e-9); C = np.stack([np.bincount(np.repeat(lab, 3), uv.reshape(-1, 2)[:, i]) / np.maximum(np.bincount(np.repeat(lab, 3)), 1) for i in (0, 1)], 1); uv = (uv - C[lab][:, None]) * W[lab][:, None, None] + C[lab][:, None]; me.uv_layers[0].data.foreach_set('uv', uv.astype('f4').ravel())
    tex.weigh = weigh; return tex.unwrap(ob, res)


def islands(me, uv):
    """Номер острова развёртки у каждой грани: грани сшиты, если общее ребро имеет одинаковые координаты."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; vi = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', vi); vi = vi.reshape(-1, 3); n = len(vi); K = np.concatenate([np.stack([vi, np.round(uv[..., 0] * 1e5), np.round(uv[..., 1] * 1e5)], -1)]).reshape(-1, 3).astype('i8'); _, c = np.unique(K, axis=0, return_inverse=True); c = c.reshape(-1, 3); E = np.concatenate([np.sort(c[:, [a, b]], 1) for a, b in ((0, 1), (1, 2), (2, 0))]); fi = np.tile(np.arange(n), 3); _, e = np.unique(E, axis=0, return_inverse=True); e = e.ravel(); m = e.max() + 1; g = coo_matrix((np.ones(len(e)), (fi, n + e)), shape=(n + m, n + m)); return connected_components(g, directed=False)[1][:n]


def occlusion(v, f, n, z, oi, uv, near, names, res, half=True):
    """Затенение щелей и ниш: печёт Cycles в половинном размере, подвижные детали отодвинуты."""
    v2 = v[f].reshape(-1, 3).copy(); f2 = np.arange(len(f) * 3).reshape(-1, 3); v2 += np.repeat(np.array([AWAY.get(k, (0, 0, 0)) for k in names], 'f4')[oi], 3, 0); L = to_mesh('ao', v2, f2, n.astype('f4'), z, oi, uv.reshape(-1, 2).astype('f4')); mt = bpy.data.materials.new('ao'); mt.use_nodes = True; L.data.materials.append(mt); r = res // 2
    for i, x in enumerate(near): to_mesh(f'n{i}', x[0], x[1], x[2], x[3], x[4])
    im = bpy.data.images.new('ao', r, r, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; t = mt.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; mt.node_tree.nodes.active = t; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; w = sc.world or bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = 1.2; b = sc.render.bake; b.margin = 6; b.margin_type = 'EXTEND'; b.use_selected_to_active = False
    bpy.ops.object.select_all(action='DESELECT'); L.select_set(True); bpy.context.view_layer.objects.active = L; bpy.ops.object.bake(type='AO'); a = np.empty(r * r * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(r, r, 4)[..., 0]; from scipy.ndimage import median_filter, zoom; a = median_filter(a, 3)
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    return np.clip(np.asarray(Image.fromarray(a).resize((res, res), Image.BILINEAR)), 0, 1)


if __name__ == '__main__' and ARGS[0] == 'model': D = model(); T = {n: len(q[1]) for n, q in D.items()}; print('деталей', len(T), 'треугольников', sum(T.values()), 'больше всех', max(T, key=T.get), max(T.values()), round(time.time() - T0), 'с'); print(T)
elif __name__ == '__main__': main(ARGS[0], int(ARGS[1]), ARGS[2])
