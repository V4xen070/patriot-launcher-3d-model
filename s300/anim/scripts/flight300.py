"""Полёт 5В55Р после пуска: дуга и дымный след далеко за областью симуляции. python flight300.py <сим пуска> <камеры> <ширина> <a:b:шаг>
Дуга игровая, форма снята с кадров 1290-1330 ролика: наклон сразу после зажигания и ровный толстый след."""
from comp300 import *
from flight import splat
from smoke_sim import curl_noise
from scipy.ndimage import gaussian_filter
from volume import load_frame
ST = 5; FAR_LO, FAR_HI = np.array((-335., -160., 0.)), np.array((45., 40., 265.)); T_END = 5.2


class Flight300(Vol300):
    def __init__(v, sim, can=1, night=False):
        super().__init__(sim, can, night); m = v.sm0 = v.meta; dx = m['dx'] * ST; n0 = v.n0 = [a // ST for a in m['n']]; v.off = [int(round((m['lo'][i] - FAR_LO[i]) / dx)) for i in (0, 1)]; n = [int((FAR_HI[i] - FAR_LO[i]) / dx) // 2 * 2 for i in range(3)]; v.lo = np.array([m['lo'][i] - v.off[i] * dx for i in (0, 1)] + [0.], F); v.dx = dx; v.meta = dict(m, n=n, lo=v.lo.tolist(), dx=dx, frames=int(T_END * FPS)); v.cn = curl_noise(64, 9)
        v.ax = [np.clip((np.minimum(np.arange(k) + .5, k - np.arange(k) - .5) if i < 2 else k - np.arange(k) - .5) / 8, 0, 1).astype(F) for i, k in enumerate(n)]; f = lambda k: np.clip(np.minimum(np.arange(k) + .5, k - np.arange(k) - .5) * dx / 4., 0, 1); v.fx, v.fy, v.fz = f(n0[0]), f(n0[1]), np.clip((n0[2] - np.arange(n0[2]) - .5) * dx / 5., 0, 1)
        T = np.linspace(T_IGN, T_END, 6000); P = tail(can, T); s = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)))); v.te = np.interp(np.arange(0, s[-1], .55), s, T)

    def fields(v, f, t):
        n, n0, (i0, j0) = v.meta['n'], v.n0, v.off; O = [np.zeros(n, F) for _ in range(3)]; k = min(int(round(t * FPS)), v.sm0['frames'] - 1); q, _, _ = load_frame(v.dir, v.sm0, f'f_{k:04d}')
        late = float(SM((t - 1.5) / 2.6)); keep = 1 + 2.2 * late      # облако у земли в расчёте тает быстрее следа: держим их ровно, иначе след обрывается хвостиком
        for o, a in zip(O, q): o[i0:i0 + n0[0], j0:j0 + n0[1], :n0[2]] = a[:n0[0] * ST, :n0[1] * ST, :n0[2] * ST].reshape(n0[0], ST, n0[1], ST, n0[2], ST).mean((1, 3, 5)) * v.fx[:, None, None] * v.fy[None, :, None] * v.fz[None, None] * keep
        te = v.te[v.te < t - .012]; N = v.cn.shape[0]
        if len(te):
            P = tail(v.can, te); g = t - te; w = v.cn[tuple(np.floor(P[:, c] / 1.6 + 7 * c).astype(int) % N for c in range(3))]; w = np.stack([gaussian_filter(w[:, c], 9.) for c in range(3)], -1); w /= w.std() + 1e-6
            P = P + np.array(WIND) * (g * (.55 + .45 * np.clip(P[:, 2] / 60, 0, 1)))[:, None] + w * (.6 * (1 - np.exp(-g / .7)) + .34 * g)[:, None]; R = 1.35 + 2.2 * (1 - np.exp(-g / .5)) + .62 * g; W = 1.0 * (1.35 / R) ** .95 * np.exp(-g * .08) * (1 - .3 * late) * np.clip((tail(v.can, te)[:, 2] - 33. + 13. * late) / 7., 0, 1)
            r = np.random.default_rng(5); K = len(v.te); e = r.normal(size=(K, 3, 3))[:len(te)]; e /= np.linalg.norm(e, axis=2, keepdims=True); a, z = r.uniform(.55, .95, (K, 3))[:len(te)], r.uniform(.34, .62, (K, 3))[:len(te)]
            splat(O[0], np.concatenate([P] + [P + e[:, i] * (R * a[:, i])[:, None] for i in range(3)]).astype(F), np.concatenate([R] + [R * z[:, i] for i in range(3)]).astype(F), np.concatenate([W] + [W * .95] * 3).astype(F), v.lo, v.dx)
        D = np.zeros([6] + [m // 2 for m in n], F); D[0], D[1] = -WIND[0] * t, -WIND[1] * t; return O, D, np.array((.25, 0.), F)


if __name__ == '__main__':
    sim, cams, W, fr = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3]), [int(a) for a in sys.argv[4].split(':')]; V, G = setup(sim, cams, W, False, Flight300, build(1, T_END + .2)); run(V, G, sim + '_fl', W, fr)
