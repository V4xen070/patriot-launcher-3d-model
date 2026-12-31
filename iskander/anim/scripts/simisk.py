"""Дым и огонь горячего старта. CAR=m|k python simisk.py <имя> <dx> <кадров> <ракета 1 или 2>   (SLOW, SHOTS, PAR те же, что у sim300)
М по кадрам Сары-Шагана: 0,04 с огонь под кормой шириной 5 м, пыль расходится в стороны на 6,6 м к 0,10 с, 11 м к 0,25, 15 м к 0,41; выше борта поднимается к 0,4 с.
К по ролику Р-500: струя бьёт из-под контейнера, облако 7 м к 0,3 с, 10 м к 0,6, 14 м к 1,2, высота 4-5,5 м; с 1,36 с факел выходит из среза и накрывает контейнер белым дымом."""
from kisk import *
import sim300 as S


def solids(s):
    x, y, z = np.meshgrid(*[s.o[i] + (np.arange(s.n[i]) + .5) * s.dx for i in range(3)], indexing='ij', sparse=True); B = lambda *a: np.clip(.5 + np.maximum(np.maximum(np.maximum(a[0] - x, x - a[1]), np.maximum(a[2] - y, y - a[3])), np.maximum(a[4] - z, z - a[5])) / s.dx, 0, 1)
    m = B(X0 - 10.0, X0 + 2.7, -1.3, 1.3, .6, 1.5) * B(X0 - 10.0, X0 - .8, -1.45, 1.45, 1.0, 2.7) * B(X0 - .8, X0 + 2.7, -1.5, 1.5, .8, 3.0) * B(X0 - 10.0, X0 - 1., -1.3, -.1, 1.0, 3.2)
    if not MM: c = TUBES[1]; m = m * np.where((z > 2.6) & (z < 3.3), np.clip(.5 + (np.hypot(x - c[0], y - c[1]) - 2.7) / s.dx, 0, 1), 1.); m = m * np.where((z < Z_TOP) & (z > 1.9), np.clip(.5 + (np.hypot(x - c[0], y - c[1]) - .33) / s.dx, 0, 1), 1.)
    s.solid[:] = m


def ground(g, q, a, w, k=1., hot=.13, up=0.):
    """Струя упёрлась в землю: низкое быстрое кольцо во все стороны."""
    J = [dict(P=g + (0, 0, .7), R=1.2 + 1.8 * w, flat=.38, Q=1500. * k * a, dens=1.15, temp=1.3 * max(.0, 1 - q / hot / 2.2), kick=26. * k * a)]
    for i in range(8): an = i * .785 + .30; rr = 1.4 + 4.6 * w * (.8 + .4 * math.sin(i * 2.4)); J.append(dict(P=g + (math.cos(an) * rr, math.sin(an) * rr, .9 + .4 * math.sin(i * 1.7) + up * w), R=.7 + (.9 + .5 * up) * w, flat=.8 + .3 * up, Q=125. * k * a, dens=1.05, temp=.8 * max(0., 1 - q / hot / 1.5), kick=17. * k * a, dust=1 if i % 2 else 0))
    return J


def jets(c, t):
    J = []; g = np.array((*TUBES[c], 0.)); n, d = tail(c, t), axis(t); v = float(speed300(t)); r = min(1., t / .025)
    if t <= 0: return J
    if MM:
        h = float(n[2]); L = 1.6 + 9. * min(1., max(0., t - .12) / .5); J.append(dict(P=n - d * .15, D=-d, L=L, r0=.36, r1=.42 + .10 * L, V=(210. - v) * r, turb=48., dens=.95, temp=1.25, expand=30. + 14. * min(1., h / 12.)))
        a = min(1., t / .03) * max(0., 1 - max(0., h - 5.) / 24.) ** 1.3
        if a > 0: J += ground(g, t, a, min(1., t / .20), .85)
        return J
    if t < T_TAIL + .03:                            # ракета ещё в контейнере: струя выходит снизу
        a = min(1., t / .03) * (1 - .45 * min(1., max(0., t - .5) / .6)); J.append(dict(P=np.array((g[0], g[1], 1.35)), D=np.array((0., 0, -1.)), L=1.1, r0=.30, r1=.62, V=150. * a, turb=40., dens=1., temp=1.6 * (1 - .55 * min(1., t / .9)), expand=5. * a)); J += ground(g, t, a * math.exp(-max(0., t - .08) / .26), .72 * min(1., t / .30), .22, .42, .9)      # к 0,6 с облако уже тормозит: 7 м, 10 м, 14 м
        if t > .10: J.append(dict(P=mouth(c, .15), D=np.array((0., 0, 1.)), L=.6, r0=.24, r1=.30, V=6., turb=2., dens=.10, temp=0., expand=0.))
    else:
        q = t - T_TAIL; r = min(1., q / .05); J.append(dict(P=n - d * .1, D=-d, L=2. + 6. * min(1., q / .25), r0=.24, r1=.34 + .9 * r, V=(170. - v) * r, turb=46., dens=.95, temp=1.6, expand=30.)); a = r * .55 * max(0., 1 - max(0., float(n[2]) - 14.) / 16.)
        if a > 0: J += [dict(P=mouth(c, -.4) + (.0, .0, 0.), R=.9, flat=1.2, Q=60. * a, dens=1., temp=.3 * max(0., 1 - q / .3), kick=7. * a)] + ground(g, 1., a, 1., .5)
    return J


S.solids, S.jets = solids, jets; os.environ.setdefault('PAR', '{"cool": 11.0, "dust": 4.6}' if MM else '{"cool": 12.0, "dust": 1.6}')
if __name__ == '__main__': S.main()
