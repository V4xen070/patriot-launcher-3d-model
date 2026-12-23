"""Сборка кадров: python compose.py <сим> <камера> <ширина> <кадры a:b:шаг> [день|ночь] [canister]"""
import sys, time
import OpenEXR
from volume import *
from scene import cam_rays, CAMS, TO_SUN, SUN_E, SUN_C
from raster import Raster
import cv2


KS, KD = 5., 4.2      # поглощение дыма и пыли, 1/м на единицу плотности


def exr(p):
    return {k: v.pixels for q in OpenEXR.File(p).parts for k, v in q.channels.items()}


def rd(d, n):
    q = exr(os.path.join(d, n + '.exr')); return [v for k, v in q.items() if 'Combined' in k][0][..., :3].astype(np.float32)


class Shot:
    def __init__(s, sim, cam, W, can=1, night=False):
        s.dir = os.path.join(CACHE, 'sim_' + sim); s.meta = json.load(open(os.path.join(s.dir, 'meta.json'))); s.W, s.H, s.can, s.cam, s.night = W, W * 9 // 16, can, cam, night
        d = os.path.join(CACHE, 'plates', f'{cam}_{W}_c{can}'); s.sky, s.sun = rd(d, 'sky'), rd(d, 'sun'); s.fire = [rd(d, f'f{i}') if os.path.exists(os.path.join(d, f'f{i}.exr')) else None for i in range(4)]
        q = exr(os.path.join(d, 'sky.exr')); s.pos = np.stack([q[f'ViewLayer.Position.{a}'] for a in 'XYZ'], -1).astype(np.float32)
        s.o, s.b0, s.b1, s.b2 = cam_rays(cam, W, s.H); s.dist = np.linalg.norm(s.pos - s.o, axis=2).astype(np.float32); s.dist[np.abs(s.pos).sum(2) < 1e-6] = 1e6
        c = CAMS[cam]; f = c['lens'] / 36.; r = s.b1 * W; u = -s.b2 * W; b = -(s.b0 + r * .5 - u * (.5 * s.H / W + c['shift'])) / f; s.R = Raster(can, W, s.H, s.o, (r, u, b), f, c['shift'], s.meta['frames'] / FPS + .1)
        s.zl = -((s.pos - s.o) @ b).astype(np.float32); s.zl[s.dist > 9e5] = 1e6; s.closed = [rd(d, n) if os.path.exists(os.path.join(d, n + '.exr')) else None for n in ('sky0', 'sun0')]
        s.nv = noise_volume(); s.lo = np.array(s.meta['lo'], F); s.dx = s.meta['dx']
        k = 1. if not night else .004; s.sunc = np.array(SUN_C, F) * SUN_E * k * (np.array((.62, .8, 1.15), F) if night else 1); s.skyc = np.array((.34, .50, .80), F) * (1. if not night else .008); s.smky = s.skyc * np.array((1.3, 1., .80), F); s.gndc = np.array((.55, .42, .29), F) * k * 1.1

    def frame(s, f):
        (sm, du, T), D, age = load_frame(s.dir, s.meta, f); dx = s.dx; ks, kd = KS, KD; sig = ks * sm + kd * du; t = f / FPS
        ts = np.zeros_like(sm); sweep(sig, np.array(TO_SUN, F), dx, ts)
        sk = np.zeros_like(sm); tmp = np.zeros_like(sm)
        for v, w in (((0, 0, 1), .30), ((.8, 0, .6), .175), ((-.8, 0, .6), .175), ((0, .8, .6), .175), ((0, -.8, .6), .175)): sweep(sig, np.array(v, F), dx, tmp); sk += w * (.62 * np.exp(-.55 * tmp) + .38 * np.exp(-.12 * tmp))
        # свечение от огня внутри дыма: несколько размытий вместо честного многократного рассеяния
        q = 2; n = [m // q * q for m in sm.shape]; E = np.clip(T - .12, 0, None)[:n[0], :n[1], :n[2]] ** 1.6; E = E.reshape(n[0] // q, q, n[1] // q, q, n[2] // q, q).mean((1, 3, 5)); g = np.zeros_like(E); cd = dx * q
        for r, w in ((.8, .50), (2., .75), (4.5, .9)): g += w * gaussian_filter(E, r / cd, truncate=2.5)
        glow = np.repeat(np.repeat(np.repeat(g, q, 0), q, 1), q, 2); glow = np.pad(glow, [(0, a - b) for a, b in zip(sm.shape, glow.shape)], mode='edge'); glow = np.ascontiguousarray(gaussian_filter(glow, .8), F)
        w0, w1 = [1 - abs(2 * a / .5 - 1) for a in age]; ww = max(w0 + w1, 1e-3); bs = 8; ST = np.empty((2,) + D.shape[1:], F); stretch(D, dx, ST); occ = blocks(sm, du, T, bs)
        dist, sky, sun = s.dist, s.sky, s.sun; closed = t < T_NOSE and s.closed[0] is not None
        if closed: sky, sun = s.closed
        P = (s.pos - s.lo) / dx - .5; Ts = np.exp(-.9 * samp(ts, P)); Sk = samp(sk, P)
        ins = np.all((P > 0) & (P < np.array(sm.shape) - 1), axis=2); Ts = np.where(ins, Ts, 1); Sk = np.where(ins, Sk, 1)
        base = sky * (.35 + .65 * Sk)[..., None] + sun * Ts[..., None]; fi = s.fire_levels(T, t)
        for a, p in zip(fi, s.fire):
            if p is not None and a > 0: base = base + p * np.array((1., .70, .40), F) * a
        out = np.zeros((s.H, s.W, 4), F); par = np.array((ks, kd, 11., float(os.environ.get('AMP', 1.25)), .115, .39, 20.), F)
        march(s.o, s.b0, s.b1, s.b2, s.W, s.H, dist, sm, du, T, D, ST, w0 / ww, w1 / ww, ts, sk, glow, occ, s.lo, dx, bs, s.nv, par, s.sunc, np.array(TO_SUN, F), s.skyc, s.gndc, np.zeros(1, F), f, out)
        L = [s.o, s.b0, s.b1, s.b2, s.W, s.H]; tail = [sm, du, T, D, ST, w0 / ww, w1 / ww, ts, sk, glow, occ, s.lo, dx, bs, s.nv, par, s.sunc, np.array(TO_SUN, F), s.smky, s.gndc, np.zeros(1, F), f]
        fl = np.zeros_like(out); has = t > T_TAIL - .01
        if has:     # факел за соплом
            n = nozzle(s.can, t).astype(F); Lf = max(1.2, float(min(11., np.dot(n - can_point(s.can, COVER_X), AX) + 1.0))); C = lambda d, o_, ff: cone(*L, d, n, (-AX).astype(F), Lf, 14., s.nv, t, np.clip(.45 + .55 * o_[..., 3], 0, 1), ff); C(dist, out, fl)
        rgb = base * out[..., 3:] + out[..., :3] + fl[..., :3]
        # подвижные детали: отдельный проход до их глубины, затем смешивание по покрытию
        fp = np.array([p for _, p in s.fire_points()] + [nozzle(s.can, t) - AX * 1.2]); fc = np.array([np.array((1., .70, .40)) * a * 45 for a in fi] + [np.array((1., .72, .45)) * (18. if has else 0.)])
        hide = ('petal', 'missile') if closed else (); mc, cov, md = s.R.render(t, s.zl, np.array(TO_SUN), s.sunc, s.skyc * .9, s.skyc * 1.1 + s.gndc * .2, s.gndc * .9, fp, fc, ts, sk, s.lo, dx, 16, hide)
        if cov.max() > 0:
            d2 = np.where(cov > 0, md, 0).astype(F); o2 = np.zeros_like(out); f2 = np.zeros_like(out); march(*L, d2, *tail, o2)
            if has: C(d2, o2, f2)
            c = cov[..., None]; rgb = np.where(c > 0, mc * o2[..., 3:] + c * (o2[..., :3] + f2[..., :3]) + (1 - c) * rgb, rgb)
        return rgb, out

    def fire_points(s): c = s.can; return [('f0', can_point(c, REAR_X + 1.6, .486)), ('f1', can_point(c, COVER_X - 1.)), ('f2', can_point(c, COVER_X - 7.)), ('f3', can_point(c, COVER_X - 18.))]

    def fire_levels(s, T, t):
        """Сила света факела в опорных точках проходов."""
        E = np.clip(T - .15, 0, None) ** 1.5; X = lambda c, r: E[tuple(slice(max(0, int((c[i] - r - s.lo[i]) / s.dx)), max(1, int((c[i] + r - s.lo[i]) / s.dx))) for i in range(3))].sum() * s.dx ** 3
        c = s.can; L = [X(can_point(c, REAR_X + 1.6, .486), 3.) * .55, X(can_point(c, COVER_X - 1.), 3.2) * .55, 0., 0.]
        if t > T_TAIL:
            d = float(np.dot(nozzle(c, t) - can_point(c, COVER_X), AX)); p = 26.
            for i, q in ((1, 1.), (2, 7.), (3, 18.)): L[i] += p * math.exp(-((d - 3 - q) / (3.5 if i < 2 else 6.5)) ** 2)
        k = 1 + .10 * math.sin(t * 173) + .07 * math.sin(t * 311 + 1); return [a * k * .30 for a in L]


@nb.njit(parallel=True, **fm)
def samp(f, P):
    o = np.empty(P.shape[:2], np.float32)
    for i in nb.prange(P.shape[0]):
        for j in range(P.shape[1]): o[i, j] = tri(f, P[i, j, 0], P[i, j, 1], P[i, j, 2])
    return o


def grade(rgb, exposure=0., bloom=.10):
    h, w = rgb.shape[:2]; b = np.clip(rgb - 1.6, 0, 14); q = np.zeros_like(rgb)
    for r, k in ((w / 240, .5), (w / 70, .32), (w / 22, .18)): q += k * cv2.GaussianBlur(b, (0, 0), r)
    return to_display(rgb + bloom * q, exposure=exposure)


if __name__ == '__main__':
    sim, cam, W, fr = sys.argv[1], sys.argv[2], int(sys.argv[3]), [int(a) for a in sys.argv[4].split(':')]; s = Shot(sim, cam, W); out = os.path.join(CACHE, 'out', f'{sim}_{cam}'); os.makedirs(out, exist_ok=True)
    for f in range(*fr):
        t = time.time(); rgb, _ = s.frame(f); im = grade(rgb, exposure=float(os.environ.get('EXPO', 0))); cv2.imwrite(os.path.join(out, f'{f:04d}.png'), (im[..., ::-1] * 255 + .5).astype(np.uint8)); print(f, f'{time.time() - t:.1f}s', flush=True)
