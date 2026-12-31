"""Быстрый просмотр формы без трассировки: z-буфер на numba, солнце с тенями, затенение в углах, контуры граней."""
import numpy as np, math, numba as nb
from PIL import Image


@nb.njit(fastmath=True, cache=True)
def zbuf(P, F, W, H, zb, ib, bb):
    for i in range(len(F)):
        a, b, c = P[F[i, 0]], P[F[i, 1]], P[F[i, 2]]
        if a[2] < .05 or b[2] < .05 or c[2] < .05: continue
        x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(W - 1, int(max(a[0], b[0], c[0])) + 1); y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(H - 1, int(max(a[1], b[1], c[1])) + 1)
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if x1 < x0 or y1 < y0 or abs(d) < 1e-9: continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5; w0 = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / d; w1 = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / d; w2 = 1 - w0 - w1
                if w0 < -1e-6 or w1 < -1e-6 or w2 < -1e-6: continue
                q = w0 / a[2] + w1 / b[2] + w2 / c[2]
                if q > zb[y, x]: zb[y, x] = q; ib[y, x] = i; bb[y, x, 0] = w0 / a[2] / q; bb[y, x, 1] = w1 / b[2] / q


@nb.njit(fastmath=True, cache=True, parallel=True)
def shadow(pw, mask, sm, R, o, k, S):
    H, W = mask.shape; out = np.ones((H, W), np.float32)
    for y in nb.prange(H):
        for x in range(W):
            if not mask[y, x]: continue
            p = pw[y, x]; u = (R[0, 0] * p[0] + R[0, 1] * p[1] + R[0, 2] * p[2] - o[0]) * k; v = (R[1, 0] * p[0] + R[1, 1] * p[1] + R[1, 2] * p[2] - o[1]) * k; d = R[2, 0] * p[0] + R[2, 1] * p[1] + R[2, 2] * p[2]; s = 0.
            for j in range(-1, 2):
                for i in range(-1, 2):
                    a, b = int(u + i), int(v + j)
                    if 0 <= a < S and 0 <= b < S and sm[b, a] < d - .018: s += 1.
            out[y, x] = 1 - s / 9
    return out


@nb.njit(fastmath=True, cache=True, parallel=True)
def ssao(z, n, f):
    H, W = z.shape; out = np.ones((H, W), np.float32)
    for y in nb.prange(H):
        for x in range(W):
            if z[y, x] <= 0: continue
            d = 1 / z[y, x]; oc = 0.; m = 0
            for r in (.03, .09, .20):
                pr = r * f / d
                if pr < 1.5: continue
                for k in range(8):
                    a = k * .7854 + r * 9; xx, yy = int(x + pr * math.cos(a)), int(y + pr * math.sin(a))
                    if 0 <= xx < W and 0 <= yy < H and z[yy, xx] > 0:
                        e = d - 1 / z[yy, xx]; vx, vy = (xx - x) * d / f, (yy - y) * d / f; h = (vx * n[y, x, 0] + vy * n[y, x, 1] - e * n[y, x, 2]) / math.sqrt(vx * vx + vy * vy + e * e + 1e-9); oc += max(0., h - .12) * (1. if e < .5 else .25)
                    m += 1
            out[y, x] = max(.25, 1 - 1.7 * oc / max(m, 1))
    return out


def shade(v, f, n, col, eye, R, foc, W, H, path, ss=2, sun=(-.42, .52, .74), lines=True, ground=True):
    """v вершины, f треугольники, n нормали углов (F,3,3), col цвет граней; R строки: вправо, вниз, вперёд; foc в точках кадра."""
    W, H, foc = W * ss, H * ss, foc * ss
    if ground: k = len(v); v = np.concatenate([v, [[-40, -40, 0], [40, -40, 0], [40, 40, 0], [-40, 40, 0]]]); G = 24; gv = np.array([(x, y, 0.) for y in np.linspace(-30, 30, G) for x in np.linspace(-30, 30, G)]); gf = np.array([t for j in range(G - 1) for i in range(G - 1) for t in ((j * G + i, j * G + i + 1, j * G + G + i + 1), (j * G + i, j * G + G + i + 1, j * G + G + i))]) + len(v); v = np.concatenate([v, gv]); f = np.concatenate([f, gf]); n = np.concatenate([n, np.tile([0, 0, 1.], (len(gf), 3, 1))]); col = np.concatenate([col, np.tile([.42, .40, .36], (len(gf), 1))])
    q = (v - eye) @ R.T; P = np.stack([W / 2 + foc * q[:, 0] / np.maximum(q[:, 2], 1e-6), H / 2 + foc * q[:, 1] / np.maximum(q[:, 2], 1e-6), q[:, 2]], 1); zb = np.zeros((H, W)); ib = np.full((H, W), -1, np.int64); bb = np.zeros((H, W, 2)); zbuf(P, f, W, H, zb, ib, bb); m = ib >= 0; I = ib[m]; b = bb[m]; b = np.concatenate([b, 1 - b.sum(1, keepdims=True)], 1)
    pw = np.zeros((H, W, 3)); pw[m] = np.einsum('ij,ijk->ik', b, v[f[I]]); N = np.zeros((H, W, 3)); t = np.einsum('ij,ijk->ik', b, n[I]); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); vd = pw[m] - eye; t = np.where((t * vd).sum(1, keepdims=True) > 0, -t, t); N[m] = t
    s = np.array(sun, float); s /= np.linalg.norm(s); a = np.cross([0, 0, 1], s); a /= np.linalg.norm(a); B = np.stack([a, np.cross(s, a), -s]); S = 2400; w = v[:len(v) - (G * G if ground else 0)]; w = w[np.abs(w).max(1) < 20]; l = w @ B.T; o = l.min(0) - .05; k = S / (max(np.ptp(l[:, 0]), np.ptp(l[:, 1])) + .1)
    lv = v @ B.T; sp = np.stack([(lv[:, 0] - o[0]) * k, (lv[:, 1] - o[1]) * k, np.ones(len(v))], 1); sm = np.full((S, S), 1e9); depth(sp, lv[:, 2], f, S, sm); sh = shadow(pw, m, sm, B, o, k, S)
    nc = N @ R.T; ao = ssao(zb, np.stack([nc[..., 0], nc[..., 1], -nc[..., 2]], 2), foc); lam = np.clip(N @ s, 0, 1) * sh; sky = .5 + .5 * N[..., 2]; img = np.full((H, W, 3), (.74, .80, .88)); c = col[I]; L = (lam[m][:, None] * np.array([1.9, 1.8, 1.62]) + (.30 + .55 * sky[m][:, None]) * np.array([.82, .90, 1.05]) * ao[m][:, None])
    vdn = vd / np.linalg.norm(vd, axis=1, keepdims=True); h = s - vdn; h /= np.linalg.norm(h, axis=1, keepdims=True); sp_ = np.clip((N[m] * h).sum(1), 0, 1) ** 40 * lam[m] * .16; img[m] = c * L + sp_[:, None]
    if lines:
        d = np.where(zb > 0, 1 / np.maximum(zb, 1e-9), 1e3); e = np.zeros((H, W), bool)
        for ax in (0, 1): dn = 1 - (N * np.roll(N, 1, ax)).sum(2); e |= dn > .12; e |= np.abs(d - np.roll(d, 1, ax)) > .02 * np.minimum(d, np.roll(d, 1, ax)) ** 1.2
        img[e & m] *= .62
    img = np.clip(img, 0, None); img = img / (1 + img * .28); img = np.clip(img, 0, 1) ** (1 / 2.2); im = Image.fromarray((img * 255).astype('u1')); im = im.resize((W // ss, H // ss), Image.LANCZOS); im.save(path, quality=90); return im


@nb.njit(fastmath=True, cache=True)
def depth(P, D, F, S, sm):
    for i in range(len(F)):
        a, b, c = P[F[i, 0]], P[F[i, 1]], P[F[i, 2]]; x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(S - 1, int(max(a[0], b[0], c[0])) + 1); y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(S - 1, int(max(a[1], b[1], c[1])) + 1); d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if x1 < x0 or y1 < y0 or abs(d) < 1e-9: continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5; w0 = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / d; w1 = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / d; w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0: continue
                z = w0 * D[F[i, 0]] + w1 * D[F[i, 1]] + w2 * D[F[i, 2]]
                if z < sm[y, x]: sm[y, x] = z
