"""Спрайт-листы 8×8 для ParticleEmitter Roblox (Flipbook Grid8x8): python sprites.py [smoke fire dust]  ->  anim/roblox/<имя>_8x8_1024.png
Каждый лист: своя маленькая симуляция теми же уравнениями, что и пуск. Кадр 128×128, поля 5 точек, прозрачный фон, цвет не домножен на альфу."""
import sys
from compose import *
import smoke_sim as SS
import scene
OUT = os.path.join(ANIM, 'roblox'); os.makedirs(OUT, exist_ok=True); N, C, PAD, SSA = 64, 128, 5, 3
# имя: область, шаг сетки, секунд на весь лист, ширина кадра в метрах, центр по высоте
SET = {'smoke': dict(lo=(-8, -8, 0), hi=(8, 8, 17), dx=.22, T=3.4, w=12.5, z=7.5), 'fire': dict(lo=(-6, -6, 0), hi=(6, 6, 13), dx=.16, T=.70, w=8.8, z=6.), 'dust': dict(lo=(-10, -10, 0), hi=(10, 10, 9), dx=.22, T=3.6, w=16.5, z=4.6)}


def jets(name, t):
    P = lambda x, y, z: np.array((x, y, z), float); e = lambda a, b: max(0., min(1., t / .02)) * max(0., 1 - max(0., t - a) / b)
    ring = lambda n, r, z, R, Q, **a: [dict(P=P(r * math.cos(2.1 + 2.4 * i), r * math.sin(2.1 + 2.4 * i), z + .45 * r * math.sin(5. * i + 1)), R=R * (.8 + .4 * (i * .618 % 1)), flat=1., Q=Q / n, **a) for i in range(n)]      # несколько очагов, иначе клуб улетает в одну сторону
    if name == 'smoke': k = e(.16, .22); return ring(7, 1.1, 7., .85, 52. * k, dens=1., temp=.3 * k, kick=5. * k) if k > 0 else []
    if name == 'fire': k = e(.10, .22); return ring(6, .7, 5.6, .7, 92. * k, dens=.7, temp=1.6 * k ** .3, kick=9. * k) if k > 0 else []
    k = e(.10, .20); return ring(7, 1.3, .8, .9, 78. * k, dens=.05, temp=0., kick=15. * k) if k > 0 else []


def sim(name):
    q = SET[name]; dx = q['dx']; s = SS.Sim(q['lo'], q['hi'], dx); wind = (.0, .0, 0.); d = os.path.join(CACHE, 'sim_spr_' + name); os.makedirs(d, exist_ok=True); par = dict(conf=.32 / dx * .25, buoy=11. if name != 'dust' else 5., heavy=1.6, turb=26., winddrag=0., cool=9.5 if name != 'fire' else 3.4, ksm=.42 if name != 'fire' else 2.6, kdu=.35, dust=9. if name == 'dust' else 0.)
    json.dump(dict(lo=[float(a) for a in s.o], n=s.n, dx=dx, fps=N / q['T'], frames=N, can=1), open(os.path.join(d, 'meta.json'), 'w')); z = SS.zstd.ZstdCompressor(level=1); enc = lambda a: np.clip(np.sqrt(np.clip(a / 2., 0, 1)) * 255 + .5, 0, 255).astype(np.uint8); dt = q['T'] / N; t = 0.
    for f in range(N):
        s.period = .16 + .34 * min(1., t / .8); ns = max(1, int(np.ceil(dt / (.0045 if t < .4 else .012 if t < 1. else .03))))
        for _ in range(ns): t += dt / ns; s.step(dt / ns, jets(name, t), wind, dict(par, turb=par['turb'] * (.15 + .85 * math.exp(-max(0, t - .3) / .5))))
        open(os.path.join(d, f'f_{f:04d}.zst'), 'wb').write(np.array(s.age, F).tobytes() + z.compress(enc(s.sm).tobytes() + enc(s.du).tobytes() + enc(s.T).tobytes() + np.stack([np.clip(a * 200, -32000, 32000).astype(np.int16) for a in s.hd]).tobytes()))
    print(name, 'сетка', s.n, 'дым до', round(float(s.sm.max()), 2), flush=True)


class Puff(Vol):
    def fire_levels(v, T, t): return [0.] * 4


def centre(v, q, name):
    """Камера держит облако в середине кадра: в игре подъём задаёт сам эмиттер. У пыли высота постоянная, она лежит на земле."""
    m = v.M4[..., 0] + v.M4[..., 1]; w = [m.sum(tuple(b for b in range(3) if b != a)) for a in range(3)]; c = [float((np.arange(len(k)) * k).sum() / max(k.sum(), 1e-6)) * v.dx + v.lo[a] for a, k in enumerate(w)]
    return c[0], c[1], q['z'] if name == 'dust' else c[2]


def sheet(name):
    q = SET[name]; v = Puff('spr_' + name); W = (C - 2 * PAD) * SSA; cz = q['z']; A = np.zeros((8 * C, 8 * C, 4), np.uint8); far = np.full((W, W), 1e6, F)
    y, x = np.mgrid[-1:1:W * 1j, -1:1:W * 1j]; rr = np.hypot(x, y); win = np.clip((1 - rr) / .30, 0, 1) if name != 'dust' else np.clip((1 - np.hypot(x, y * .8)) / .34, 0, 1); win = win * win * (3 - 2 * win)      # круглая мягкая граница: край частицы нигде не режется прямой линией
    for f in range(N):
        t = (f + 1) / N * q['T']; v.load(f, t); cx, cy, cz = centre(v, q, name); scene.CAMS['spr'] = dict(loc=(cx + 38, cy - 48, cz + 9.), tgt=(cx, cy, cz), lens=math.dist((38, -48, 9.), (0, 0, 0)) * 36 / q['w'], shift=0.); L = cam_rays('spr', W, W); old = min(1., t / 2.); par = np.array((KS, KD, EMI, AMP * (1 - .3 * old), .115, .39, GLOW, *GCOL, RELIEF * (1 - .5 * old), .5, *dust_rgb(9.)), F); o = np.zeros((W, W, 4), F); o[..., 3] = 1
        march(*L, W, W, far, v.M4, v.H10, *v.w, v.occ, v.lo, v.dx, v.bs, v.nv, par, v.sunc, np.array(TO_SUN, F), v.smky, v.gndc, np.zeros(1, F), 5, o, np.ones((W, W), np.uint8))
        a = 1 - o[..., 3]; c = o[..., :3]; e = 1 / 2.4
        if name == 'fire': a = np.maximum(a, np.clip(c.max(2) * .9, 0, 1))
        k = win * (1 if f < N - 14 else ((N - 1 - f) / 13.) ** 1.2) * min(1., (f + 1) / 2); u = c / np.maximum(a, 1e-3)[..., None]; g = grade(u[None][0].astype(np.float32), exposure=.4, bloom=0.); pm = np.dstack((g * (a * k)[..., None], a * k)); pm = cv2.resize(pm.astype(np.float32), (C - 2 * PAD, C - 2 * PAD), interpolation=cv2.INTER_AREA); al = pm[..., 3:]; rgb = pm[..., :3] / np.maximum(al, 1e-4)
        Y, X = f // 8 * C + PAD, f % 8 * C + PAD; A[Y:Y + C - 2 * PAD, X:X + C - 2 * PAD] = (np.dstack((np.where(al > .003, rgb, .5), al)) * 255 + .5).clip(0, 255).astype(np.uint8)
    p = os.path.join(OUT, f'{name}_8x8_1024.png'); cv2.imwrite(p, A[..., [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(p, os.path.getsize(p) // 1024, 'КБ', flush=True)


if __name__ == '__main__':
    for n in sys.argv[1:] or SET: sim(n); sheet(n)
