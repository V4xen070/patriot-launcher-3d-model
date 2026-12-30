"""Сборка кадров: python compose.py <сим> <камера> <ширина> <кадры a:b:шаг> [день|ночь] [canister]"""
import sys, time
import OpenEXR
from volume import *
from smoke_sim import side_flames
from scene import cam_rays, CAMS, TO_SUN, SUN_E, SUN_C
from raster import Raster
import cv2
import launch_anim as LAUNCH
from scipy.ndimage import distance_transform_edt


CAM_EV, CAM_MIX = float(os.environ.get('CAMEV', -.95)), .8
AMP = float(os.environ.get('AMP', 1.6)); EMI, GLOW = float(os.environ.get('EMI', 10.)), float(os.environ.get('GLOW', 12.)); GCOL = [float(a) for a in os.environ.get('GCOL', '.38,.05,1').split(',')]      # цвет свечения (з, с) и насколько оно гасит белый солнечный свет на дыму
RELIEF = float(os.environ.get('RELIEF', 3.)); FULL = bool(os.environ.get('FULL'))      # считать дым в полном разрешении везде
MOUTH = (-2.64, .16, -.16, .16, -2.62, 2.80) if PAC3 else (-2.83, .45, 0., .81, -2.80, 2.95)      # проём контейнера в его осях: плоскость X, полуширина, низ и верх, где кончается нутро
SM = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def dust_rgb(t, second=False):
    """Цвет пыли. У PAC-3 этим же полем рисуется облако от боковых вспышек: на съёмке 782607 оно жёлто-бурое и к +1,2 с сереет."""
    if not PAC3: return .60, .44, .285
    w = float((SM((t - .36) / .06) if second else 1.) * (1 - SM((t - .60) / .65))); return tuple(w * a + (1 - w) * b for a, b in zip((.80, .54, .30), (.68, .56, .42)))


def thin_cloud(O, v, t):
    """PAC-3: облако от боковых вспышек тает за секунду с небольшим, как на съёмке. Пыль у земли и сзади не трогаем."""
    if not PAC3 or t < .55 and not getattr(v, 'second', False): return O
    y, z = [v.lo[i] + (np.arange(v.meta['n'][i]) + .5) * v.dx for i in (1, 2)]; h = SM((z - 3.5) / 3.); R = 1 - SM((y - 3. - 4.2 * max(0., t - .45)) / 3.); k = math.exp(-max(0., t - .55) / .55); q = R * k + (1 - R) * (min(1., t) if getattr(v, 'second', False) else 1.)
    m = 1 - h[None, None] * (1 - q[None, :, None])
    if getattr(v, 'second', False): m = m * (1 + 1.0 * h[None, None] * R[None, :, None])      # у второй ракеты облако в симуляции вышло вдвое реже, выравниваем с первой
    O[1] = np.minimum(O[1] * m, np.maximum(O[1], 1.19)).astype(F); return O


KS, KD = 5., 4.2      # поглощение дыма и пыли, 1/м на единицу плотности


def exr(p):
    return {k: v.pixels for q in OpenEXR.File(p).parts for k, v in q.channels.items()}


def rd(d, n):
    q = exr(os.path.join(d, n + '.exr')); return [v for k, v in q.items() if 'Combined' in k][0][..., :3].astype(np.float32)


NIGHT_SUN, NIGHT_SKY = float(os.environ.get('N_SUN', .21)), float(os.environ.get('N_SKY', .125))      # доля лунного света и ночного неба от дневных, «игровая ночь»: установка читается сверху


class Vol:
    """Данные дыма одного кадра, общие для всех камер."""
    def __init__(v, sim, can=1, night=False):
        v.dir = os.path.join(CACHE, 'sim_' + sim); v.meta = json.load(open(os.path.join(v.dir, 'meta.json'))); v.can, v.night = can, night; v.nv = noise_volume(); v.lo = np.array(v.meta['lo'], F); v.dx = v.meta['dx']; v.f = None
        v.ax = [np.clip((np.minimum(np.arange(n) + .5, n - np.arange(n) - .5) if i < 2 else n - np.arange(n) - .5) * v.dx / 3.5, 0, 1).astype(F) for i, n in enumerate(v.meta['n'])]; v.ax = [q * q * (3 - 2 * q) for q in v.ax]
        k = 1. if not night else NIGHT_SUN; v.sunc = np.array(SUN_C, F) * SUN_E * k * (np.array((.62, .8, 1.15), F) if night else 1); v.skyc = np.array((.34, .50, .80), F) * (1. if not night else NIGHT_SKY); v.smky = v.skyc * np.array((1.3, 1., .80), F); v.gndc = np.array((.55, .42, .29), F) * k * 1.1

    def load(v, f, t):
        if v.f == f: return
        v.f = f; O_, v.D, age = v.fields(f, t); v.sm, v.du, v.T = thin_cloud(O_, v, t); dx = v.dx
        for a in (v.sm, v.du, v.T): fade3(a, *v.ax)
        sig = np.empty_like(v.sm); mix_sig(v.sm, v.du, KS, KD, 1., sig); v.ts = np.zeros_like(sig); sweep(sig, np.array(TO_SUN, F), dx, v.ts)
        hs = [n // 2 for n in sig.shape]; sg = np.empty(hs, F); half(sig, 1., sg); v.sk = np.zeros(hs, F); tmp = np.zeros(hs, F)
        for d, w in (((0, 0, 1), .30), ((.8, 0, .6), .175), ((-.8, 0, .6), .175), ((0, .8, .6), .175), ((0, -.8, .6), .175)): sweep(sg, np.array(d, F), 2 * dx, tmp); v.sk += w * (.62 * np.exp(-.55 * tmp) + .38 * np.exp(-.12 * tmp))
        # свечение от огня внутри дыма: несколько размытий вместо честного многократного рассеяния
        E = np.empty(hs, F); heat(v.T, E); v.hot = float(E.max()); v.glow = np.zeros(hs, F)
        if v.hot > 1e-4:
            for r, w in ((.8, .50), (2., .75), (4.5, .9)):
                q = max(1, int(r / (2 * dx) / 2.2)); e = E if q == 1 else np.ascontiguousarray(cv_resize3(E, q)); g = gaussian_filter(e, r / (2 * dx * q), truncate=2.5); v.glow += w * (g if q == 1 else grow3(g, q, hs))
        w0, w1 = [1 - abs(2 * a / .5 - 1) for a in age]; ww = max(w0 + w1, 1e-3); v.w = (w0 / ww, w1 / ww); v.bs = 8; v.ST = np.empty((2,) + v.D.shape[1:], F); stretch(v.D, dx, v.ST); v.occ = blocks(v.sm, v.du, v.T, v.bs); v.M4 = np.stack((v.sm, v.du, v.T, v.ts), -1).astype(F); v.H10 = np.concatenate((np.moveaxis(v.D, 0, -1), np.moveaxis(v.ST, 0, -1), v.sk[..., None], v.glow[..., None]), -1).astype(F); v.fi = v.fire_levels(v.T, t)

    def noz(v, t): return nozzle(v.can, t).astype(F), AX.astype(F)      # сопло и направление полёта

    def side_flames(v, t):
        """PAC-3: короткие боковые языки у носа."""
        n, ax = v.noz(t); return [(p.astype(F), d.astype(F), l, 55. * k, .62, .10) for p, d, l, k in side_flames(v.can, t)] if PAC3 else []

    def fields(v, f, t): return load_frame(v.dir, v.meta, f)

    def plume(v, t):
        """Факел за соплом: точка, ось, длина, сила, толщина."""
        if t <= T_TAIL - .01 or getattr(v, 'burnt', lambda t: False)(t): return []
        n, ax = v.noz(t); return [(n, -ax, max(1.2, float(min(13., np.dot(n - can_point(v.can, COVER_X), AX) + 1.0))), 14., *PLUME)]

    SOOT = 0.      # насколько факел перекрывает фон: без этого красная кромка на синем небе розовеет
    CAPS, OLD = 'Cover_P', .8      # детали крышки, которых не видно до пуска; с какой секунды дым считается старым

    def fire_points(v): c = v.can; return [('f0', can_point(c, REAR_X + 1.6, REAR_Z)), ('f1', can_point(c, COVER_X - 1.)), ('f2', can_point(c, COVER_X - 7.)), ('f3', can_point(c, COVER_X - 18.))]

    def fire_levels(v, T, t):
        """Сила света факела в опорных точках проходов."""
        X = lambda c, r: (np.clip(T[tuple(slice(max(0, int((c[i] - r - v.lo[i]) / v.dx)), max(1, int((c[i] + r - v.lo[i]) / v.dx))) for i in range(3))] - .15, 0, None) ** 1.5).sum() * v.dx ** 3
        c = v.can; L = [X(can_point(c, REAR_X + 1.6, REAR_Z), 3.) * .55, X(can_point(c, COVER_X - 1.), 3.2) * .55, 0., 0.]
        if t > T_TAIL:
            d = float(np.dot(nozzle(c, t) - can_point(c, COVER_X), AX)); p = 26.
            for i, q in ((1, 1.), (2, 7.), (3, 18.)): L[i] += p * math.exp(-((d - 3 - q) / (3.5 if i < 2 else 6.5)) ** 2)
        k = 1 + .10 * math.sin(t * 173) + .07 * math.sin(t * 311 + 1); return [a * k * .30 for a in L]


def cv_resize3(E, q):
    n = [m // q for m in E.shape]; return E[:n[0] * q, :n[1] * q, :n[2] * q].reshape(n[0], q, n[1], q, n[2], q).mean((1, 3, 5))


@nb.njit(parallel=True, **fm)
def _grow(g, q, out):
    for i in nb.prange(out.shape[0]):
        for j in range(out.shape[1]):
            for k in range(out.shape[2]): out[i, j, k] = tri(g, (i + .5) / q - .5, (j + .5) / q - .5, (k + .5) / q - .5)


def grow3(g, q, hs): o = np.empty(hs, F); _grow(g, float(q), o); return o


class Shot:
    """Камера: неподвижные проходы, глубина, подвижные детали."""
    def __init__(s, vol, cam, W, objs=None):
        s.prev = False
        s.v, s.W, s.H, s.cam = vol, W, W * 9 // 16, cam; s.sub = 16; d = os.path.join(CACHE, 'plates', f'{cam}_{W}_c{getattr(vol, "tag", vol.can)}'); s.sky, s.sun = rd(d, 'sky'), rd(d, 'sun'); s.fire = [rd(d, f'f{i}') if os.path.exists(os.path.join(d, f'f{i}.exr')) else None for i in range(5)]
        q = exr(os.path.join(d, 'sky.exr')); s.pos = np.stack([q[f'ViewLayer.Position.{a}'] for a in 'XYZ'], -1).astype(np.float32)
        s.no_decal()
        s.o, s.b0, s.b1, s.b2 = cam_rays(cam, W, s.H); s.dist = np.linalg.norm(s.pos - s.o, axis=2).astype(np.float32); s.dist[np.abs(s.pos).sum(2) < 1e-6] = 1e6
        c = CAMS[cam]; f = c['lens'] / 36.; r = s.b1 * W; u = -s.b2 * W; b = -(s.b0 + r * .5 - u * (.5 * s.H / W + c['shift'])) / f; s.R = Raster(vol.can, W, s.H, s.o, (r, u, b), f, c['shift'], vol.meta['frames'] / FPS + .1, objs)
        s.zl = -((s.pos - s.o) @ b).astype(np.float32); s.zl[s.dist > 9e5] = 1e6; s.closed = [rd(d, n) if os.path.exists(os.path.join(d, n + '.exr')) else None for n in ('sky0', 'sun0')]; s.closed = [None if c is None else np.where((s.closed[0].sum(2) > 0)[..., None], c, m) for c, m in zip(s.closed, (s.sky, s.sun))]
        if vol.night: s.sky, s.sun, s.closed = s.moon(s.sky, 0), s.moon(s.sun, 1), [None if c is None else s.moon(c, i) for i, c in enumerate(s.closed)]
        if vol.night: st = s.stars(); s.sky = s.sky + st; s.closed = [None if c is None else c + st * (i == 0) for i, c in enumerate(s.closed)]
        ld_ = np.log(s.dist); k = np.ones((3, 3), np.uint8); s.edge = (cv2.dilate(ld_, k) - cv2.erode(ld_, k)) > .04; s.half_setup(); s.mouth(); s.roi() if os.environ.get('ROI') else None; s.P = (s.pos - vol.lo) / vol.dx - .5; s.ins = np.all((s.P > 0) & (s.P < np.array(vol.meta['n']) - 1), axis=2)

    def after(s, a, gap):
        """Второй пуск подряд через gap секунд после пуска a: первый контейнер уже открыт, его обломки ещё летят или лежат."""
        s.prev = True; k = cv2.dilate(a.m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0; q = a.closed
        d = [np.where(np.abs(o - c).max(2, keepdims=True) > 1e-3, o - c, 0) for o, c in zip((a.sky, a.sun), q)]; s.closed = [np.maximum(c + e, 0) for c, e in zip(s.closed, d)]; s.sky, s.sun = [np.maximum(c + e, 0) for c, e in zip((s.sky, s.sun), d)]
        s.fire = [None if p is None or r is None else np.where(k[..., None], np.minimum(p, r), p) for p, r in zip(s.fire, a.fire)]; s.dfull = np.where(a.m, a.dopen, s.dfull); s.dopen = np.where(a.m, a.dopen, s.dopen); s.dist = s.dfull.copy(); s.hd = s.dist[1::2, 1::2].copy(); s.mk = None
        s.R.I += [dict(o, ago=gap) for o in a.R.I if o['kind'] != 'missile']; s.R.G = {**a.R.G, **s.R.G}; s.R.room()

    def moon(s, p, sun):
        """Ночь: те же проходы света, линейно пересчитанные в лунный свет и ночное небо. Проходы огня остаются дневными."""
        k = np.array((.50, .74, 1.10) if sun else (.52, .68, 1.), np.float32) * (NIGHT_SUN if sun else NIGHT_SKY); return p * (.65 + .35 / np.array(SUN_C, np.float32) if sun else 1.) * k

    def stars(s):
        """Звёзды только там, где видно небо."""
        r = np.random.default_rng(7); im = np.zeros((s.H, s.W, 3), np.float32); n = 900; x, y = r.integers(2, s.W - 2, n), r.integers(2, s.H - 2, n); b = .10 * (r.random(n) ** -.55 - .9); c = np.array((1., .93, .84)) * (1 - (q := r.random((n, 1)))) + np.array((.80, .90, 1.)) * q
        im[y, x] = np.minimum(b, 1.6)[:, None] * c * 5; im = cv2.GaussianBlur(im, (0, 0), .75 * s.W / 1920); sky = cv2.erode((np.abs(s.pos).sum(2) < 1e-6).astype(np.uint8), np.ones((5, 5), np.uint8)); return im * sky[..., None] * np.linspace(1, .25, s.H, dtype=np.float32)[:, None, None]

    def local(s, p): return (p - np.array(CANS[s.v.can], np.float32)) @ LAUNCH.CANR.astype(np.float32)

    def no_decal(s):
        """Метка с передней крышки не должна висеть в пустом проёме: берём соседние пиксели."""
        if PAC3: return      # у PAC-3 надписи в самой текстуре, отдельных меток нет
        L = s.local(s.pos); bad = ((L[..., 0] > -2.92) & (L[..., 0] < -2.80) & (np.abs(L[..., 1]) < .40) & (L[..., 2] > .06) & (L[..., 2] < .74)).astype(np.uint8)
        if not bad.any(): return
        bad = cv2.dilate(bad, np.ones((5, 5), np.uint8)) > 0; i, j = distance_transform_edt(bad, return_distances=False, return_indices=True); s.sky, s.sun, s.pos = s.sky[i, j], s.sun[i, j], s.pos[i, j]; s.fire = [None if p is None else p[i, j] for p in s.fire]

    def mouth(s):
        """Пиксели, где видно нутро пустого контейнера: солнца там нет, поэтому дым считаем только до проёма."""
        y, x = np.mgrid[:s.H, :s.W] + .5; D = s.b0 + x[..., None] * s.b1 + y[..., None] * s.b2; D = (D / np.linalg.norm(D, axis=2, keepdims=True)).astype(np.float32); R = LAUNCH.CANR.astype(np.float32); o = s.local(s.o); d = D @ R; t = (MOUTH[0] - o[0]) / np.where(np.abs(d[..., 0]) < 1e-6, 1e-6, d[..., 0]); q = o + d * t[..., None]; X = s.local(s.pos)[..., 0]
        m = (t > 0) & (t < s.dist) & (np.abs(q[..., 1]) < MOUTH[1]) & (q[..., 2] > MOUTH[2]) & (q[..., 2] < MOUTH[3]) & (X > MOUTH[4]) & (X < MOUTH[5]); s.dfull, s.dopen, s.mk, s.m = s.dist, np.where(m, t, s.dist).astype(np.float32), None, m

    def roi(s):
        """ROI=1: пересчитать только проём контейнера в уже готовых кадрах."""
        s.r = cv2.dilate(s.m.astype(np.uint8), np.ones((7, 7), np.uint8)); w = cv2.dilate(s.r, np.ones((9, 9), np.uint8)); s.one = w; s.need = s.need & w; s.hone = w[1::2, 1::2].copy()

    def open_mouth(s, t):
        """Пока в трубе догорает огонь, она видна вся; к 1,2 с остаётся тёмный проём."""
        k = min(1., max(0., (t - .95) / .25))
        if k != s.mk and s.m.any(): s.mk = k; s.dist = s.dfull * (1 - k) + s.dopen * k; s.hd = s.dist[1::2, 1::2].copy()

    def half_setup(s):
        """Дым мягкий: считаем его в половинном разрешении, а у контуров деталей в полном."""
        s.one = np.ones((s.H, s.W), np.uint8); s.hd = s.dist[1::2, 1::2].copy(); l = np.log(s.hd); k = np.ones((3, 3), np.uint8); e = ((cv2.dilate(l, k) - cv2.erode(l, k)) > .06).astype(np.uint8); s.need = cv2.resize(e, (s.W, s.H), interpolation=cv2.INTER_NEAREST) | cv2.dilate(s.edge.astype(np.uint8), k); s.hone = np.ones(s.hd.shape, np.uint8)

    def smoke(s, tail, out):
        if FULL: march(s.o, s.b0, s.b1, s.b2, s.W, s.H, s.dist, *tail, out, s.one); return
        h = np.zeros((s.H // 2, s.W // 2, 4), F); march(s.o, s.b0, s.b1 * 2, s.b2 * 2, s.W // 2, s.H // 2, s.hd, *tail, h, s.hone); out[:] = cv2.resize(h, (s.W, s.H), interpolation=cv2.INTER_LINEAR); march(s.o, s.b0, s.b1, s.b2, s.W, s.H, s.dist, *tail, out, s.need)

    def frame(s, f, t, dt=1 / FPS):
        s.open_mouth(t); v = s.v; v.load(f, t); dx = v.dx; dist, sky, sun = s.dist, s.sky, s.sun; closed = t < T_OPEN and s.closed[0] is not None
        if closed: sky, sun = s.closed
        Ts = samp(v.ts, s.P); Ts = .78 * np.exp(-.9 * Ts) + .22 * np.exp(-.12 * Ts); Sk = samp(v.sk, (s.P - .5) / 2); Ts = np.where(s.ins, Ts, 1); Sk = np.where(s.ins, Sk, 1)
        base = sky * (.62 + .38 * Sk)[..., None] + sun * Ts[..., None]
        lit = 0.
        for a, p in zip(v.fi, s.fire):
            if p is not None and a > .002:
                if v.SOOT: lit = lit + p * np.array((1., .70, .40), F) * a      # гасится дымом ниже
                else: base = base + p * np.array((1., .70, .40), F) * a
        old = max(min(1., max(0., t - v.OLD) / 1.8), 1 - t / .3 if s.prev else 0.)      # старый дым мягче свежего
        out = np.zeros((s.H, s.W, 4), F); par = np.array((KS, KD, EMI, AMP * (1 - .30 * old), .115, .39, GLOW, *GCOL, RELIEF * (1 - .62 * old), float(os.environ.get('STEP') or 0) or .55 + (.10 if s.cam == 'close' else .40) * min(1., max(0., (t - 3.75) / .35)), *dust_rgb(t, getattr(v, 'second', False))), F)
        L = [s.o, s.b0, s.b1, s.b2, s.W, s.H]; tail = [v.M4, v.H10, *v.w, v.occ, v.lo, dx, v.bs, v.nv, par, v.sunc, np.array(TO_SUN, F), v.smky, v.gndc, np.zeros(1, F), int(t * 3000)]
        s.smoke(tail, out); out[s.edge] = cv2.GaussianBlur(out, (3, 3), .8)[s.edge]      # сглаживание силуэтов машины в дыму
        fl = np.zeros_like(out); FL = v.plume(t); has = bool(FL)
        FL += v.side_flames(t)
        SEE = getattr(v, 'SEE', .45)      # какая доля факела видна сквозь плотный дым
        def C(d, o_, ff):
            for p_, d_, l_, i_, w_, g_ in FL: cone(*L, d, p_, d_, l_, i_, w_, g_, v.nv, t, np.clip(SEE + (1 - SEE) * o_[..., 3], 0, 1), ff)
        if FL: C(dist, out, fl)
        if v.SOOT: base = base + lit * np.minimum(1.5 * out[..., 3:], 1.) ** 1.5      # свет огня до машины идёт через тот же дым
        if v.SOOT and FL: base = base * np.exp(-v.SOOT * fl[..., :1] * np.array((.6, 1.1, 1.9), F)); out[..., :3] *= np.exp(-.35 * v.SOOT * fl[..., :1] * np.array((.6, 1.1, 1.9), F))
        rgb = base * out[..., 3:] + out[..., :3] + fl[..., :3]
        # подвижные детали: отдельный проход до их глубины, затем смешивание по покрытию
        fp = np.array([p for _, p in v.fire_points()] + [v.noz(t)[0] - v.noz(t)[1] * 1.2]); fc = np.array([np.array((1., .62, .28)) * a * 16 for a in v.fi] + [np.array((1., .66, .34)) * (8. if has else 0.)]) * (.4 if PAC3 else 1.)
        s.R.near = .5 * dt; hide = {'missile'} | {a['mesh'] for a in s.R.I if a['mesh'].startswith(v.CAPS)} if closed else (); mc, cov, md = s.R.render(t, s.zl, np.array(TO_SUN), v.sunc, v.skyc * .9, v.skyc * 1.1 + v.gndc * .2, v.gndc * .9, fp, fc, v.ts, v.sk, v.lo, dx, s.sub, hide)
        if cov.max() > 0:
            d2 = np.where(cov > 0, md, 0).astype(F); o2 = np.zeros_like(out); f2 = np.zeros_like(out); march(*L, d2, *tail, o2, (cov > 0).astype(np.uint8))
            if FL: C(d2, o2, f2)
            c = cov[..., None]; rgb = np.where(c > 0, mc * o2[..., 3:] + c * (o2[..., :3] + f2[..., :3]) + (1 - c) * rgb, rgb)
        return rgb


@nb.njit(parallel=True, **fm)
def samp(f, P):
    o = np.empty(P.shape[:2], np.float32)
    for i in nb.prange(P.shape[0]):
        for j in range(P.shape[1]): o[i, j] = tri(f, P[i, j, 0], P[i, j, 1], P[i, j, 2])
    return o


def grade(rgb, exposure=0., bloom=.10):
    h, w = rgb.shape[:2]; b = np.clip(rgb - 1.6, 0, 14); q = np.zeros((h // 4, w // 4, 3), np.float32); b = cv2.resize(b.astype(np.float32), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    for r, k in ((w / 240, .5), (w / 70, .32), (w / 22, .18)): c = cv2.resize(b, (w // 16, h // 16), interpolation=cv2.INTER_AREA) if r > 20 else b; c = cv2.GaussianBlur(c, (0, 0), r / (w / c.shape[1])); q += k * (cv2.resize(c, (w // 4, h // 4), interpolation=cv2.INTER_CUBIC) if r > 20 else c)
    q = cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR)
    x = rgb + bloom * q; a = to_display(x, exposure=exposure)
    # поканальная кривая плёночного вида: пересвет огня идёт через оранжевый и жёлтый, как у камеры на видео
    y = np.clip(x * 2. ** (exposure + CAM_EV), 0, 1e4); y = y * (2.51 * y + .03) / (y * (2.43 * y + .59) + .14); y = np.clip(y, 0, 1); y = np.where(y <= .0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - .055)
    return np.clip(CAM_MIX * y + (1 - CAM_MIX) * a, 0, 1)


if __name__ == '__main__':
    # python compose.py <сим> <камеры через запятую> <ширина> <a:b:шаг> [slow]
    sim, cams, W, fr = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3]), [int(a) for a in sys.argv[4].split(':')]; slow = 'slow' in sys.argv[5:]; EX = float(os.environ.get('EXPO', -.7 if os.environ.get('NIGHT') else .4))
    NIGHT = bool(os.environ.get('NIGHT')); V = Vol(sim, json.load(open(os.path.join(CACHE, 'sim_' + sim, 'meta.json')))['can'], night=NIGHT); S = [Shot(V, c, W) for c in cams]
    PAIR = V.meta.get('shots', [])[1:]      # второй пуск в той же симуляции
    if PAIR:
        c2, T2 = PAIR[0]; c1 = V.can; V.can = c2; S2 = [Shot(V, c, W) for c in cams]; V.can = c1
        for a, b in zip(S2, S): a.after(b, T2)
    for f in range(*fr):
        t0 = time.time(); nm, t, dt = (f'f_{f // 5:04d}' if f % 5 == 0 else f'g_{f:04d}', f / 300., 1 / 300.) if slow else (f'f_{f:04d}', f / FPS, 1 / FPS); T = []
        q = os.path.join(V.dir, nm + '.zst')
        while not os.path.exists(q) or time.time() - os.path.getmtime(q) < 2:      # симуляция ещё идёт
            if os.path.exists(os.path.join(V.dir, f'f_{V.meta["frames"] - 1:04d}.zst')) and not os.path.exists(q): sys.exit('нет кадра ' + nm)
            time.sleep(2)
        for s in S:
            out = os.path.join(CACHE, 'out', f'{sim}_{s.cam}_{W}' + ('_slow' if slow else '') + ('_n' if NIGHT else '')); os.makedirs(out, exist_ok=True); p = os.path.join(out, f'{f:04d}.png')
            ROI = bool(os.environ.get('ROI'))
            if os.path.exists(p) and not os.environ.get('FORCE') and not ROI: continue
            if os.environ.get('QUEUE'):      # несколько процессов разбирают одни и те же кадры
                try: os.close(os.open(os.path.join(out, f'.{f:04d}.{os.environ["QUEUE"]}'), os.O_CREAT | os.O_EXCL))
                except FileExistsError: continue
            if PAIR: two = t >= T2 - 1e-6; V.can = c2 if two else c1; V.second = two; fr_ = S2[cams.index(s.cam)].frame(nm, t - T2, dt) if two else s.frame(nm, t, dt)
            else: fr_ = s.frame(nm, t, dt)
            im = grade(fr_, exposure=EX)
            if ROI: old = cv2.imread(p)[..., ::-1] / 255.; k = cv2.GaussianBlur(s.r.astype(np.float32), (0, 0), 1.)[..., None]; im = old * (1 - k) + im * k
            cv2.imwrite(p, (im[..., ::-1] * 255 + np.random.default_rng(f).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); T.append(f'{time.time() - t0:.1f}')
        print(f, ' '.join(T), flush=True)
