"""Сглаживание ступенек на контурах машины в дыму (приём FXAA): только там, где у сцены есть скачок глубины."""
import numpy as np, numba as nb


@nb.njit(parallel=True, fastmath=True, cache=True)
def fxaa(a, mask, out, steps=10):
    """a: кадр float32 0..1, mask: где сглаживать, out: результат."""
    H, W, _ = a.shape; L = np.empty((H, W), np.float32)
    for y in nb.prange(H):
        for x in range(W): L[y, x] = .299 * a[y, x, 0] + .587 * a[y, x, 1] + .114 * a[y, x, 2]; out[y, x, 0] = a[y, x, 0]; out[y, x, 1] = a[y, x, 1]; out[y, x, 2] = a[y, x, 2]
    for y in nb.prange(1, H - 1):
        for x in range(1, W - 1):
            if not mask[y, x]: continue
            m, n, s, w, e = L[y, x], L[y - 1, x], L[y + 1, x], L[y, x - 1], L[y, x + 1]; hi, lo = max(m, n, s, w, e), min(m, n, s, w, e); r = hi - lo
            if r < max(.02, hi * .06): continue
            nw, ne, sw, se = L[y - 1, x - 1], L[y - 1, x + 1], L[y + 1, x - 1], L[y + 1, x + 1]
            sub = min(1., abs((2 * (n + s + w + e) + nw + ne + sw + se) / 12 - m) / r); sub = sub * sub * (3 - 2 * sub); sub = sub * sub * .75
            hz = abs(nw + sw - 2 * w) + 2 * abs(n + s - 2 * m) + abs(ne + se - 2 * e) >= abs(nw + ne - 2 * n) + 2 * abs(w + e - 2 * m) + abs(sw + se - 2 * s)      # граница идёт по горизонтали
            p, q = (n, s) if hz else (w, e); gp, gq = abs(p - m), abs(q - m); d = -1 if gp >= gq else 1; g = max(gp, gq) * .25; av = .5 * (m + (p if gp >= gq else q)); neg = m < av
            D = [0., 0.]; E = [0., 0.]
            for k, t in ((0, -1), (1, 1)):
                i = 0; v = 0.
                while i < steps:
                    i += 1; Y, X = (y, x + t * i) if hz else (y + t * i, x); Y2, X2 = (Y + d, X) if hz else (Y, X + d)
                    if not (0 <= Y < H and 0 <= X < W and 0 <= Y2 < H and 0 <= X2 < W): break
                    v = .5 * (L[Y, X] + L[Y2, X2]) - av
                    if abs(v) >= g: break
                D[k] = i; E[k] = v
            near = 0 if D[0] < D[1] else 1; o = .5 - D[near] / (D[0] + D[1]) if (E[near] < 0) != neg else 0.; o = max(o, sub)
            Y, X = (y + d, x) if hz else (y, x + d)
            for c in range(3): out[y, x, c] = a[y, x, c] * (1 - o) + a[Y, X, c] * o
