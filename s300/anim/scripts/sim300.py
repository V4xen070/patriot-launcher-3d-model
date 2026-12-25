"""Дым и огонь холодного старта С-300. python sim300.py <имя> <dx> <кадров> <труба>
SHOTS=1:0,2:3.5 : несколько пусков подряд. SLOW=n: первые n кадров писать каждый подшаг (300 к/с) для замедления.
Порядок и размеры облаков по кадрам: у среза светлая дымка, через 0,25 с чёрно-бурый выброс (2 м, через кадр 4 м, потом 5,5 м, шириной 3 м), на 0,955 с зажигание,
через 0,1 с огонь у труб, через 0,16 с белый дым у земли, через 0,5 с облако у земли шириной 22 м."""
import time, json, zstandard as zstd
from k300 import *
from smoke_sim import Sim, F
LO, HI = (-38., -32., 0.), (27., 26., 43.)
# клубы чёрного выброса: угол, вынос вбок, высота, радиус, задержка, расход
PUFFS = ((.6, .25, 1.9, .95, .000, 42.), (3.6, .30, 3.2, 1.10, .020, 52.), (5.2, .35, 5.0, 1.00, .048, 46.), (1.9, .35, 6.2, .90, .070, 34.), (2.7, .60, 4.1, .75, .060, 20.), (.1, .65, 2.7, .70, .045, 18.))


def jets(c, t):
    J = []
    if t <= .02: return J
    m = mouth(c); up = np.array((0., 0, 1.))
    q = t - T_OPEN                                  # крышка: короткая светлая дымка у среза
    if 0 < q < .07: a = 1 - q / .07; J.append(dict(P=m + up * .35, R=.62, flat=.8, Q=16. * a, dens=.22 * a, temp=0., kick=8. * a))
    q = t - T_EJ + .012                             # поршень дошёл до конца, газ вырывается вокруг ракеты
    if 0 < q < .15:
        a = min(1., q / .012) * min(1., (.15 - q) / .09); J.append(dict(P=m - up * .1, D=up, L=2.2, r0=.44, r1=.80, V=38. * a, turb=16., dens=1.7 * min(1., a * 1.5), temp=0., expand=9. * a, dust=1))
    for an, rho, z, R, dl, Q in PUFFS:
        p = q - dl; b = min(1., p / .012) * max(0., 1 - max(0., p - .03) / .06) if p > 0 else 0.
        if b > 0: r = .35 + (R - .35) * min(1., p / .05); J.append(dict(P=m + np.array((math.cos(an) * rho, math.sin(an) * rho, z)), R=r, flat=1.1, Q=Q * b, dens=1.7, temp=0., kick=3.5 * b, dust=1))
    if .10 < q < .55: a = 1 - (q - .10) / .45; J.append(dict(P=m + up * .1, D=up, L=.7, r0=.36, r1=.40, V=3. + 9 * a, turb=2., dens=.05 * a, temp=0., expand=0., dust=1))      # выброс отрывается от среза, за ним почти чистый воздух
    if T_TAIL < t < T_IGN: n, d = tail(c, t), axis(t); J.append(dict(P=n - d * .1, D=-d, L=.9, r0=.17, r1=.22, V=-.75 * float(speed300(t)), turb=2., dens=.07, temp=0., expand=0.))      # тонкая светлая нитка за хвостом
    q = t - T_IGN
    if q > 0:
        n, d = tail(c, t), axis(t); r = min(1., q / .035); v = float(speed300(t)); J.append(dict(P=n - d * .1, D=-d, L=2.5 + 7.5 * min(1., q / .09) * max(0., 1 - max(0., q - .30) / .3), r0=.34, r1=.45 + 1.35 * r, V=(215. - v) * r, turb=44., dens=1., temp=1.6, expand=34.))
        a = min(1., max(0., q - .095) / .05) * max(0., 1 - max(0., q - .24) / .34) ** 1.2      # струя упёрлась в землю и расходится
        if a > 0:
            g = np.array((*TUBES[c], 0.)); w = min(1., (q - .095) / .16); J.append(dict(P=g + (-.2, 0, .9), R=1.5 + 2.4 * w, flat=.36, Q=1450. * a, dens=1., temp=.95 * max(0., 1 - (q - .095) / .20), kick=20. * a))
            for i in range(7): an = i * .8976 + .35; rr = 1.6 + 5.2 * w * (.8 + .4 * math.sin(i * 2.4)); J.append(dict(P=g + (math.cos(an) * rr, math.sin(an) * rr, .9 + .3 * math.sin(i * 1.7)), R=.8 + .9 * w, flat=.7, Q=105. * a, dens=1., temp=.45 * max(0., 1 - (q - .095) / .16), kick=15. * a))
    return J


def solids(s):
    x, y, z = np.meshgrid(*[s.o[i] + (np.arange(s.n[i]) + .5) * s.dx for i in range(3)], indexing='ij', sparse=True); B = lambda *a: np.clip(.5 + np.maximum(np.maximum(np.maximum(a[0] - x, x - a[1]), np.maximum(a[2] - y, y - a[3])), np.maximum(a[4] - z, z - a[5])) / s.dx, 0, 1); m = B(-5.4, 6.3, -1.45, 1.45, .55, 1.6) * B(3.9, 6.3, -1.6, 1.75, .9, 3.0) * B(1.8, 3.9, -1.55, 1.55, .6, 4.1) * B(-6.2, -5.2, -1.1, 1.1, .4, 5.2)
    for c in TUBES.values(): m = m * np.where(z < Z_TOP, np.clip(.5 + (np.hypot(x - c[0], y - c[1]) - .47) / s.dx, 0, 1), 1.)
    s.solid[:] = m


def main():
    name, dx, nf, can = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); s = Sim(LO, HI, dx); solids(s); s.u[:] = WIND[0]; s.v[:] = WIND[1]; out = os.path.join(CACHE, 'sim_' + name); os.makedirs(out, exist_ok=True)
    par = dict(conf=.32 / dx * .25, buoy=11., heavy=.15, turb=60., winddrag=.35, cool=5.2, ksm=.10, kdu=.14, dust=3.2); par.update(json.loads(os.environ.get('PAR', '{}')))
    shots = [(int(q.split(':')[0]), float(q.split(':')[1])) for q in os.environ['SHOTS'].split(',')] if os.environ.get('SHOTS') else [(can, 0.)]; since = lambda x: x - max([a for _, a in shots if a <= x + 1e-9] or [0.]); first = shots[0][0]
    json.dump(dict(lo=[float(a) for a in s.o], n=s.n, dx=dx, fps=FPS, frames=nf, can=first, par=par, shots=shots), open(os.path.join(out, 'meta.json'), 'w')); print('сетка', s.n, round(np.prod(s.n) / 1e6, 1), 'млн', flush=True); C = zstd.ZstdCompressor(level=1, threads=2); t0 = time.time()
    enc = lambda a: np.clip(np.sqrt(np.clip(a / 2., 0, 1)) * 255 + .5, 0, 255).astype(np.uint8); slow = int(os.environ.get('SLOW', 0))
    def save(n): blob = enc(s.sm).tobytes() + enc(s.du).tobytes() + enc(s.T).tobytes(); disp = np.stack([np.clip(a * 200, -32000, 32000).astype(np.int16) for a in s.hd]).tobytes(); open(os.path.join(out, n + '.tmp'), 'wb').write(np.array(s.age, F).tobytes() + C.compress(blob + disp)); os.replace(os.path.join(out, n + '.tmp'), os.path.join(out, n + '.zst'))
    U = lambda x: min(1., max(0., x))
    for f in range(nf):
        T_ = f / FPS; t = since(T_); q = t - T_IGN; s.period = .16 + .34 * U((q - .5) / .5); ns = 5 if -.75 < q < .55 or slow and f <= slow else 3 if q < 1.1 else 2 if q < 2.2 else 1
        if f:
            for i in range(ns):
                TT = T_ - 1 / FPS + (i + 1) / FPS / ns; tt = since(TT); e = tt - T_IGN; early = e < 0; calm = .20 + .80 * math.exp(-max(0., tt - .45) / .25) if early else .10 + .90 * math.exp(-max(0., e - .55) / .40)
                s.step(1 / FPS / ns, sum((jets(c, TT - a) for c, a in shots), []), WIND, dict(par, turb=par['turb'] * calm * (.6 if early else 1), winddrag=par['winddrag'] + (4. * U((tt - .36) / .10) if early else 5. * U((e - 1.0) / 1.2)), ksm=par['ksm'] + .34 * U((e - 1.2) / 1.2), kdu=par['kdu'] + .6 * U((e - .7) / 1.2)))
                if early and tt > .345: s.w *= max(0., 1 - 6.5 / FPS / ns)      # на видео выброс быстро останавливается и висит над срезом
                if slow and f <= slow and ns == 5 and i < 4: save(f'g_{(f - 1) * 5 + i + 1:04d}')
        save(f'f_{f:04d}')
        if f % 10 == 0: print(f, f'{time.time() - t0:.0f}s', 'max', *[round(float(a.max()), 2) for a in (s.sm, s.du, s.T)], 'umax', round(float(max(np.abs(s.u).max(), np.abs(s.v).max(), np.abs(s.w).max()))), flush=True)


if __name__ == '__main__': main()
