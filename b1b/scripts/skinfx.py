"""Живая обшивка B-1B: ряды крепежа, лёгкая волна листов, пятна подкраски, потёки, сколы до металла, разная степень блеска. Работает с Look и Sheet из texb1.py."""
import math, numpy as np, numba as nb


@nb.njit(parallel=True, fastmath=True, cache=True)
def along(a, b, L, sd, seg, lim):
    """Расстояние до ближайшей линии, положение вдоль неё и её номер."""
    n = len(a); out = np.full(n, 9., np.float32); al = np.zeros(n, np.float32); ix = np.full(n, -1, np.int32)
    for i in nb.prange(n):
        for k in range(len(seg)):
            s = seg[k]
            if s[4] != 0 and s[4] != sd[i]: continue
            if a[i] < min(s[0], s[2]) - lim or a[i] > max(s[0], s[2]) + lim: continue
            y0, y1, y = s[1] * L[i], s[3] * L[i], b[i] * L[i]
            if y < min(y0, y1) - lim or y > max(y0, y1) + lim: continue
            dx, dy = s[2] - s[0], y1 - y0; q = max(1e-12, dx * dx + dy * dy); u = min(1., max(0., ((a[i] - s[0]) * dx + (y - y0) * dy) / q)); d = math.sqrt((a[i] - s[0] - u * dx) ** 2 + (y - y0 - u * dy) ** 2)
            if d < out[i]: out[i] = d; al[i] = u * math.sqrt(q); ix[i] = k
    return out, al, ix


@nb.njit(parallel=True, fastmath=True, cache=True)
def _streak(u, v, L, sd, S):
    n = len(u); out = np.zeros(n, np.float32)
    for i in nb.prange(n):
        r = 0.
        for k in range(len(S)):
            s = S[k]
            if s[5] != 0 and s[5] != sd[i]: continue
            t = (u[i] - s[0]) / s[2]
            if t < 0. or t > 1.: continue
            w = s[3] * (.45 + .9 * t); d = abs((v[i] - s[1]) * L[i]) / w
            if d < 2.2: r = max(r, s[4] * math.exp(-d * d) * min(1., t * 30.) * (1. - t) ** 1.4)
        out[i] = r
    return out


def segs(polys, close, side=0):
    r = []
    for P in polys: P = [tuple(q) for q in P]; P = P + [P[0]] if close else P; r += [(*P[i], *P[i + 1], side) for i in range(len(P) - 1)]
    return r


def age(lk, sh, px, on, lines, hat, seed, noise, S_, aft=1, wave=1., n=70, chip=1., rivet=1.):
    """aft: 1 — поток идёт вдоль +a, 2 — вдоль +b, -1 — вдоль -b (крыло: a размах, b хорда)."""
    P = lk.P; on = on.astype('f4'); r = np.random.default_rng(seed); U, W, LL = (sh.a, sh.b, sh.L) if aft == 1 else (sh.b * (1 if aft == 2 else -1), sh.a, np.ones(len(sh.a)))
    lk.h += .011 * wave * (noise(P, (1.3, 1.9, 1.9), 2, seed) - .5) * on; q = noise(P, (.7, 1.5, 1.5), 3, seed + 3); lk.rg += .24 * (q - .5) * on; f = noise(P, (5.5, 5.5, 5.5), 3, seed + 6); lk.rg += .12 * (f - .5) * on; lk.col *= (1 + .09 * (f - .5) * on)[:, None]
    G = np.array(segs(lines, False) + segs(hat, True), 'f8').reshape(-1, 5); d, al, ix = along(sh.a, sh.b, sh.L, sh.sd, G, .075); near = d < .07
    # крепёж двумя рядами вдоль стыков, у лючков чаще
    big = ix < len(segs(lines, False)); pit = np.where(big, .092, .060); off = np.where(big, .036, .022); k = np.floor(al / pit); dd = np.hypot(d - off, (al / pit - k - .5) * pit); rr = max(.0052, .56 * px); st = min(1., (.0062 / rr) ** 1.2) * rivet; c = np.clip(.5 - (dd - rr) / px, 0, 1) * near * on
    hs = ((k.astype('i8') * 7919 + ix * 104729 + 37) % 101) / 101.; bare = c * (hs > .94) * chip; lk.h -= .0006 * c * st; lk.col *= (1 - .46 * c * st * (hs <= .94))[:, None]; lk.mix(bare * .55, S_(124, 127, 128)); lk.me += (.7 - lk.me) * bare * .5; ring = np.exp(-(np.maximum(dd - rr, 0) / .012) ** 2) * near * on; lk.col *= (1 - .10 * ring * st)[:, None]
    # подкраска: прямоугольники другого оттенка с неровным краем
    e = (f - .5) * .05
    for _ in range(int(n * .45)):
        i = r.integers(len(U)); a, b = sh.a[i], sh.b[i]; w, h = r.uniform(.15, .95), r.uniform(.10, .55); m = np.clip((w / 2 - np.abs(sh.a - a) + e) / .012, 0, 1) * np.clip((h / 2 - np.abs(sh.b - b) * sh.L + e) / .012, 0, 1) * (sh.sd == sh.sd[i]) * on; t = r.choice([-1, 1]) * r.uniform(.06, .16); lk.col *= (1 + t * m)[:, None]; lk.rg += r.uniform(-.09, .09) * m
    # потёки от лючков и стыков по потоку
    H = [q[r.integers(len(q))] for q in hat if len(q)] + [(lambda q: q[r.integers(len(q))])(q) for q in lines]; Q = []
    for a, b in H:
        for _ in range(2): i = r.integers(len(U)); a_, b_ = (a, b) if _ == 0 else (sh.a[i], sh.b[i]); u0, v0 = (a_, b_) if aft == 1 else (b_ * (1 if aft == 2 else -1), a_); Q.append((u0, v0 + r.uniform(-.01, .01), r.uniform(.35, 2.3), r.uniform(.008, .034), r.uniform(.25, .85), 0 if _ == 0 else sh.sd[i]))
    s = _streak(U.astype('f8'), W.astype('f8'), LL.astype('f8'), sh.sd, np.array(Q, 'f8')) * on; s *= .55 + .9 * noise(np.stack([U * 1.5, W * LL * 30., sh.sd * 5.], 1), (1, 1, 1), 2, seed + 9); s = np.clip(s, 0, 1); lk.mix(s * .68, S_(37, 35, 32)); lk.rg -= .16 * s
    # пыль и копоть у стыков, сколы до металла
    g = np.exp(-(d / .030) ** 2) * near * on; lk.mix(g * np.clip(q * 1.9 - .55, 0, 1) * .30, S_(38, 36, 33)); lk.rg += .10 * g; z = noise(P, (46, 46, 46), 2, seed + 12); ch = np.clip((z - .735) / .03, 0, 1) * np.exp(-(d / .020) ** 2) * near * on * (q > .47) * chip; lk.mix(ch * .8, S_(146, 148, 147)); lk.me += (.8 - lk.me) * ch; lk.rg += (.36 - lk.rg) * ch * .7; return d


def bare(lk, m, c, rg=.34, me=.85):
    """Стёртая до металла кромка."""
    lk.mix(m, c); lk.me += (me - lk.me) * m; lk.rg += (rg - lk.rg) * m
