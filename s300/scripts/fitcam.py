"""Подбор камеры к фотографии по осям колёс и дискам. Известно: оси 2200+3300+2200 мм, колея 2375 мм, шины диаметром 1,5 м."""
import numpy as np, math
HY, RR = 1.44, .355            # наружная плоскость ступицы и радиус закраины обода
AX = (3.85, 1.65, -1.65, -3.85)


def rot(a):
    x, y, z = a; cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])


def cam(p):
    """p = азимут, высота, крен, цель xyz, расстояние, log f. Матрица мир->камера (x вправо, y вниз, z вперёд)."""
    az, el, ro, tx, ty, tz, ld, lf = p; d = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]); e = np.array([tx, ty, tz]) + d * math.exp(ld)
    f = -d; r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); c, s = math.cos(ro), math.sin(ro); return e, np.stack([c * r + s * u, -(c * u - s * r), f]), math.exp(lf)


def proj(p, X, W, H):
    e, R, f = cam(p); q = (np.asarray(X, float) - e) @ R.T; return np.stack([W / 2 + f * W * q[:, 0] / q[:, 2], H / 2 + f * W * q[:, 1] / q[:, 2]], 1)


def fit(pts, W, H, p0, w=None):
    X = np.array([a for a, _ in pts], float); Y = np.array([b for _, b in pts], float); w = np.ones(len(pts)) if w is None else np.array(w); p = np.array(p0, float); lam = 1e-2
    prior = np.array([0, 0, 40., 0, 0, 0, 0, 0]) * W / 1600
    def res(p): return np.concatenate([((proj(p, X, W, H) - Y) * w[:, None]).ravel(), prior * p, [6 * (p[7] - math.log(1.2)) * W / 1600]])
    r = res(p)
    for _ in range(400):
        J = np.stack([(res(p + h) - r) / 1e-5 for h in np.eye(8) * 1e-5], 1); A = J.T @ J; s = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -J.T @ r); q = p + s
        try: r2 = res(q)
        except Exception: r2 = r * 9
        if np.isfinite(r2).all() and r2 @ r2 < r @ r: p, r, lam = q, r2, lam * .5
        else: lam = min(lam * 3, 1e6)
    e = np.linalg.norm(proj(p, X, W, H) - Y, axis=1); return p, e


def wheels(side, c, rim):
    P = []
    for x, a in zip(AX, c):
        if a: P.append(((x, side * HY, .75), a))
    for x, a in zip(AX, rim):
        if a: P += [((x, side * HY, .75 + RR), a[:2]), ((x, side * HY, .75 - RR), a[2:])]
    return P


PH = {
    'k03': (1600, 982, wheels(-1, [(768, 808), (543, 795), (306, 772), (189, 766)], [(768, 748, 768, 876), (545, 743, 545, 866), (306, 728, 306, 823), (189, 724, 189, 812)]) + [((3.85, 1.19, 0), (1130, 916))], (-.75, .06, 0, 1.0, 0, 1.4, 2.9, .2)),
    'w262': (500, 294, wheels(1, [(217, 254), (294, 250.5), (387, 249.5), (439, 248.5)], [(217, 238, 217, 271), (294, 236, 294, 266), (387, 237, 387, 262.5), (439, 236.5, 439, 260.5)]) + [((3.85, -1.19, 0), (125, 285))], (.75, .06, 0, 1.0, 0, 1.4, 2.9, .2)),
    'gy': (768, 451, wheels(1, [(243, 350), (352, 348), (523, 343), None], [(243, 325, 243, 376), (352, 325, 352, 372), None, None]) + [((3.85, -1.19, 0), (128, 379))], (1.0, .04, 0, 1.0, 0, 1.4, 3.0, .3)),
    'sn2': (700, 489, wheels(1, [(319, 405.7), (439, 392), (568, 381.7), (630, 374)], [(319, 375, 319, 437.7), (439, 370, 439, 421.7), (568, 364, 568, 398), (630, 358, 630, 391.7)]), (.75, .06, 0, 1.0, 0, 1.4, 2.9, .2)),
}
if __name__ == '__main__':
    for k, (W, H, P, p0) in PH.items():
        if P: p, e = fit(P, W, H, p0); print(k, 'ошибка пикс. средняя %.1f макс %.1f' % (e.mean(), e.max()), 'камера', np.round(cam(p)[0], 2), 'f %.2f' % math.exp(p[7]), 'крен %.1f' % math.degrees(p[2]), list(np.round(p, 4)))
