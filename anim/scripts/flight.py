"""Клип полёта: пуск издалека, дуга, дымный след, перехват-заглушка. Траектория игровая, не расчётная.
python flight.py <сим пуска> <камеры> <ширина> <a:b:шаг>"""
import sys, os, time
from compose import *
import launch_anim as LA
from smoke_sim import curl_noise, WIND
from PIL import Image, ImageDraw, ImageFont

T_HIT = 2.4 if PAC3 else 3.0; CAN = 31 if PAC3 else 1; EL0 = math.radians(35.5); ST = 5       # во сколько раз огрубляется сетка пуска
sm_ = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
_s = np.arange(0, 4000, .25); _ph = EL0 + math.radians(13) * sm_((_s - 40) / 130) - math.radians(20) * sm_((_s - 190) / 190); _p = np.zeros((len(_s), 3)); _p[1:, 1] = -np.cumsum(np.cos(_ph[:-1]) * .25); _p[1:, 2] = np.cumsum(np.sin(_ph[:-1]) * .25)
def path(can, s):
    """Точка носа на пути s метров и направление."""
    o = can_point(can, NOSE_X0); s = np.atleast_1d(np.asarray(s, float)); return o + np.stack([np.interp(s, _s, _p[:, c]) for c in range(3)], -1), (lambda a: np.stack((0 * a, -np.cos(a), np.sin(a)), -1))(np.interp(s, _s, _ph))


@nb.njit(**fm)
def splat(a, P, R, W, lo, dx):
    nx, ny, nz = a.shape
    for q in range(len(P)):
        r = R[q]; c = [(P[q, k] - lo[k]) / dx - .5 for k in range(3)]; e = r / dx
        for i in range(max(0, int(c[0] - e)), min(nx, int(c[0] + e) + 2)):
            for j in range(max(0, int(c[1] - e)), min(ny, int(c[1] + e) + 2)):
                for k in range(max(0, int(c[2] - e)), min(nz, int(c[2] + e) + 2)):
                    d = ((i - c[0]) ** 2 + (j - c[1]) ** 2 + (k - c[2]) ** 2) / (e * e)
                    if d < 1: v = W[q] * (1 - d) ** 1.5; a[i, j, k] = max(a[i, j, k], v)


class Flight(Vol):
    def __init__(v, sim, can=CAN, night=False):
        super().__init__(sim, can, night); m = v.meta; v.sm0 = m; dx = m['dx'] * ST; n0 = [a // ST for a in m['n']]; pad = (8, 296, 250); v.off = pad[:2]; v.n0 = n0
        v.lo = np.array((m['lo'][0] - pad[0] * dx, m['lo'][1] - pad[1] * dx, 0), F); v.dx = dx; v.meta = dict(m, n=[n0[0] + 2 * pad[0], n0[1] + pad[1], n0[2] + pad[2]], lo=v.lo.tolist(), dx=dx, frames=420); v.cn = curl_noise(64, 9)
        v.ax = [np.clip((np.minimum(np.arange(n) + .5, n - np.arange(n) - .5) if i < 2 else n - np.arange(n) - .5) / 3, 0, 1).astype(F) for i, n in enumerate(v.meta['n'])]
        k = np.arange(6 * n0[1]).size; f = lambda n: np.clip((np.minimum(np.arange(n) + .5, n - np.arange(n) - .5)) * dx / 3.5, 0, 1); v.fx, v.fy, v.fz = f(n0[0]), f(n0[1]), np.clip((n0[2] - np.arange(n0[2]) - .5) * dx / 3.5, 0, 1)

    def burnt(v, t): return t >= T_HIT

    def noz(v, t): s = float(travel(t)); p, d = path(v.can, max(0., s)); q, _ = path(v.can, max(0., s - MISSILE_LEN)); a = p[0] - q[0] if s > MISSILE_LEN else d[0]; a = a / np.linalg.norm(a); return (p[0] - a * MISSILE_LEN).astype(F), a.astype(F)

    def fields(v, f, t):
        n = v.meta['n']; O = [np.zeros(n, F) for _ in range(3)]; i0, j0 = v.off; n0 = v.n0; k = min(int(round(t * FPS)), v.sm0['frames'] - 1); (a, b, c), D, age = load_frame(v.dir, v.sm0, f'f_{k:04d}'); late = max(0., 1 - max(0., t - (v.sm0['frames'] - 1) / FPS) / 1.5)
        for o, q in zip(O, (a, b, c)):
            q = q[:n0[0] * ST, :n0[1] * ST, :n0[2] * ST].reshape(n0[0], ST, n0[1], ST, n0[2], ST).mean((1, 3, 5)); o[i0:i0 + n0[0], j0:j0 + n0[1], :n0[2]] = q * v.fx[:, None, None] * v.fy[None, :, None] * v.fz[None, None] * late
        # след: шары дыма вдоль пути, растут и сносятся ветром; начинается там, где кончается область симуляции пуска
        s = np.arange(4., float(travel(min(t, T_HIT))) - MISSILE_LEN - 1.5, .55)
        if len(s):
            P, d = path(v.can, s); te = T0 + np.sqrt(2 * (s + MISSILE_LEN) / ACC); g = np.maximum(t - te, 0); N = v.cn.shape[0]; ix = tuple(np.floor(P[:, c] / 1.6 + 7 * c).astype(int) % N for c in range(3)); w = v.cn[ix]; w = np.stack([gaussian_filter(w[:, c], 9.) for c in range(3)], -1); w /= w.std() + 1e-6
            P = P + np.array(WIND) * g[:, None] * (.55 + .45 * np.clip(P[:, 2:] / 60, 0, 1)) + w * (.55 * (1 - np.exp(-g / .7)) + .30 * g)[:, None]; R = 1.05 + 1.7 * (1 - np.exp(-g / .55)) + .55 * g; W = 1.0 * (1.05 / R) ** 1.05 * np.exp(-g * .10) * np.maximum(sm_((-11.5 - P[:, 1]) / 5.), sm_((P[:, 2] - 15.) / 5.))
            q = np.random.default_rng(5); n_ = int(4000 / .55); e = q.normal(size=(n_, 3, 3))[:len(s)]; e /= np.linalg.norm(e, axis=2, keepdims=True); k = q.uniform(.55, .95, (n_, 3))[:len(s)]; z = q.uniform(.34, .62, (n_, 3))[:len(s)]      # мелкие клубы по краю столба
            P, R, W = np.concatenate([P] + [P + e[:, i] * (R * k[:, i])[:, None] for i in range(3)]), np.concatenate([R] + [R * z[:, i] for i in range(3)]), np.concatenate([W] + [W * .95] * 3); splat(O[0], P.astype(F), R.astype(F), W.astype(F), v.lo, v.dx)
        h = [m // 2 for m in n]; D = np.zeros([6] + h, F); D[0], D[1] = -WIND[0] * t, -WIND[1] * t; return O, D, np.array((.25, 0.), F)      # фаза .25 = полный вес первого набора


def objects(can, sim_dur=6.0):
    I = LA.build(can, 7.0); T = np.arange(int(7.0 * LA.HZ) + 1) / LA.HZ; s = travel(T); p, d = path(can, s); q, _ = path(can, np.maximum(s - MISSILE_LEN, 0)); a = np.where((s > MISSILE_LEN)[:, None], p - q, d); a /= np.linalg.norm(a, axis=1, keepdims=True); m = I[0]; m['P'] = np.where((T < T_HIT)[:, None], p - a * MISSILE_LEN / 2, 1e5).astype(np.float32)
    m['Q'] = np.array([LA.mat_q(np.column_stack((-k, np.cross((0, 0, 1.) - k * k[2], -k) / np.linalg.norm(np.cross((0, 0, 1.) - k * k[2], -k)), ((0, 0, 1.) - k * k[2]) / np.linalg.norm((0, 0, 1.) - k * k[2])))) for k in a]).astype(np.float32); return I


def project(s, P):
    r = np.asarray(P, float) - s.o; f = s.b0 + s.b1 * s.W * .5 + s.b2 * s.H * .5; M = np.column_stack((f, s.b1, s.b2)); a = np.linalg.solve(M, r); return (a[1] / a[0] + s.W / 2, a[2] / a[0] + s.H / 2, a[0]) if a[0] > 0 else None


def overlay(s, im, t, can):
    """Цель и взрыв: честная заглушка, в игре на их месте свои эффекты."""
    hit = path(can, float(travel(T_HIT)))[0][0]; vel = np.array((-4., 95., -22.)); q = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).convert('RGBA'); k = 2; L = Image.new('RGBA', (s.W * k, s.H * k), (0, 0, 0, 0)); d = ImageDraw.Draw(L); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', int(s.W / 1920 * 24 * k)); p = lambda P: (lambda a: (a[0] * k, a[1] * k, a[2]))(project(s, P)); px = lambda P: np.linalg.norm(np.array(p(P)[:2]) - np.array(p(P + np.array((0, 0, 1.)))[:2]))
    u = s.W / 1920 * k
    if t < T_HIT:
        c = hit + vel * (t - T_HIT); a, b = p(c - vel / np.linalg.norm(vel) * 4.), p(c + vel / np.linalg.norm(vel) * 4.); d.line((a[0], a[1], b[0], b[1]), fill=(38, 40, 44, 255), width=max(3, int(px(c) * 1.1))); m = p(c); r = 20 * u; d.ellipse((m[0] - r, m[1] - r, m[0] + r, m[1] + r), outline=(255, 70, 50, 220), width=int(2 * u)); d.text((m[0] + 26 * u, m[1] - 14 * u), 'цель (заглушка)', (255, 255, 255, 235), ft)
    elif t < T_HIT + 1.1:
        z = t - T_HIT; r = 13. * (1 - math.exp(-z / .10)) * px(hit); m = p(hit); al = max(0., 1 - z / 1.1); q_ = Image.new('RGBA', L.size, (0, 0, 0, 0)); e = ImageDraw.Draw(q_)
        for i in range(14, 0, -1): f = i / 14; e.ellipse((m[0] - r * f, m[1] - r * f, m[0] + r * f, m[1] + r * f), fill=(255, int(150 + 100 * (1 - f)), int(40 + 190 * (1 - f) ** 2), int(255 * al * min(1, (1 - f) * 2.2 + .12))))
        L = Image.alpha_composite(L, q_); d = ImageDraw.Draw(L); d.multiline_text((m[0] + 60 * u, m[1] - 14 * u), 'взрыв: заглушка,\nсюда ваш эффект', (255, 255, 255, 235), ft, spacing=6 * u)
    return np.asarray(Image.alpha_composite(q, L.resize((s.W, s.H), Image.LANCZOS)).convert('RGB'), np.float32) / 255


if __name__ == '__main__':
    sim, cams, W, fr = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3]), [int(a) for a in sys.argv[4].split(':')]; V = Flight(sim); ob = objects(CAN); S = [Shot(V, c, W, ob) for c in cams]
    for f in range(*fr):
        t = f / FPS; t0 = time.time()
        for s in S:
            out = os.path.join(CACHE, 'out', f'{sim}_{s.cam}_{W}'); os.makedirs(out, exist_ok=True); p = os.path.join(out, f'{f:04d}.png')
            if os.path.exists(p) and not os.environ.get('FORCE'): continue
            if os.environ.get('QUEUE'):      # несколько процессов разбирают одни и те же кадры
                try: os.close(os.open(os.path.join(out, f'.{f:04d}.{os.environ["QUEUE"]}'), os.O_CREAT | os.O_EXCL))
                except FileExistsError: continue
            im = overlay(s, grade(s.frame(f, t), exposure=.4), t, CAN); cv2.imwrite(p, (im[..., ::-1] * 255 + np.random.default_rng(f).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2])
        print(f, f'{time.time() - t0:.1f}', flush=True)
