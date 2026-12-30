"""Сборка кадров пуска С-300. python comp300.py <сим> <камеры> <ширина> <a:b:шаг> [slow]. CAN=3: тот же дым, но из трубы 3. Общий сборщик Patriot, свои трубы, факел и цвета."""
import time
from scene300 import *
import compose as K
from compose import Vol, Shot, grade, SM, F, NIGHT_SUN, json, cv2, np, math, os, sys
from debris300 import build, RT
from plates300 import FIRE
K.T_OPEN, K.T_TAIL, K.AX = T_OPEN, T_IGN, np.array((0., 0, 1))
TAN, DARK = (.56, .455, .315), (.040, .033, .029)      # пыль у земли и выброс из трубы: на видео он чёрно-бурый


def colours(t, second=False):
    """Цвет пыли у земли, цвет выброса из трубы (со временем сереет) и высота, с которой он начинается."""
    k = float(SM((t - .55) / 1.6)); return (*TAN, *[a * (1 - k) + b * k for a, b in zip(DARK, (.21, .20, .195))], 3.0, 1.2)


K.dust_rgb = colours


class Vol300(Vol):
    CAPS, OLD, SOOT = ('Cap_Piece', 'Chip'), 1.7, .55
    LIVE = True      # ждать кадры, которые симуляция ещё пишет

    def __init__(v, sim, can=1, night=False): super().__init__(sim, can, night); v.gndc = np.array((.42, .38, .20), F) * (1. if not night else NIGHT_SUN) * 1.1

    def noz(v, t): return tail(v.can, t).astype(F), axis(t).astype(F)

    def side_flames(v, t): return []

    def plume(v, t):
        q = t - T_IGN
        if q <= 0: return []
        n, ax = v.noz(t); r = min(1., q / .045); return [(n, -ax, 2. + 15. * r, 13. * min(1., q / .02), 1.35, .10)]

    def fire_points(v): return FIRE(v.can)

    def fire_levels(v, T, t):
        """Сила света факела в опорных точках: по расстоянию от середины факела до точки."""
        q = t - T_IGN; hot = float(np.clip(T - .2, 0, None).sum()) * v.dx ** 3; z = [2.6, 9., 19., 34.]
        if q <= 0: return [0.] * 5
        n, ax = v.noz(t); h = float((n - ax * 4.5)[2]) - Z_TOP; p = 60. * min(1., q / .03); L = [p * math.exp(-((h - a) / w) ** 2) for a, w in zip(z, (4.5, 6., 8., 14.))]; low = T[..., :int(5 / v.dx)]; L.append(float(np.clip(low - .2, 0, None).sum()) * v.dx ** 3 * .55)
        if h > 34: L[3] = p * 34 ** 2 / h ** 2
        k = 1 + .10 * math.sin(t * 173) + .07 * math.sin(t * 311 + 1); return [min(a, 60.) * k * .30 for a in L]


_BUILT = {}
def built(c, dur):
    """Осколки трубы c. Считаются один раз, каждому плану своя копия списка."""
    k = c, round(6.5 if dur > 6.3 else dur, 3)
    if k not in _BUILT: _BUILT[k] = build(*k)
    return [dict(o) for o in _BUILT[k]]


class Shot300(Shot):
    def __init__(s, vol, cam, W, objs=None, prev=()):
        """prev: [(труба, сколько секунд назад)] уже выпущенные ракеты, их осколки ещё летят или лежат."""
        dur = vol.meta['frames'] / FPS - getattr(vol, 't0', 0.) + .1; super().__init__(vol, cam, W, objs or built(vol.can, min(dur, 6.5)))
        for c, ago in prev: s.R.I += [dict(o, ago=ago) for o in built(c, 6.5) if o['kind'] != 'missile']
        s.R.G.update({n: [s.R.geo[f'{n}:{k}'] for k in 'PCTNUm'] for n in {a['mesh'] for a in s.R.I}}); s.R.room()

    def no_decal(s): pass

    def mouth(s): s.dfull, s.dopen, s.mk, s.m = s.dist, s.dist, None, np.zeros(s.dist.shape, bool)      # внутри трубы дыма нет, отдельно считать нечего


def setup(sim, cams, W, night=False, cls=Vol300, objs=None, can=None):
    """Возвращает объём и список (момент пуска, труба, метка проходов, камеры). can: показать пуск из другой трубы, сдвинув готовый дым."""
    V = cls(sim, 1, night); shots = V.meta.get('shots') or [(V.meta['can'], 0.)]; out = []
    if can and len(shots) == 1:
        d = np.array((*(np.array(TUBES[can]) - np.array(TUBES[shots[0][0]])), 0.), F); V.lo = V.lo + d; shots = [(can, 0.)]
    for i, (c, a) in enumerate(shots): V.can, V.t0, V.tag = c, a, ''.join(str(q) for q, _ in shots[:i + 1]); out.append((a, c, V.tag, [Shot300(V, m, W, objs, [(p, a - b) for p, b in shots[:i]]) for m in cams]))
    return V, out


def run(V, G, name, W, fr, slow=False, night=False, post=None):
    EX = float(os.environ.get('EXPO', -.7 if night else .4))
    for f in range(*fr):
        t0 = time.time(); nm, t, dt = (f'f_{f // 5:04d}' if f % 5 == 0 else f'g_{f:04d}', f / 300., 1 / 300.) if slow else (f'f_{f:04d}', f / FPS, 1 / FPS); T = []; a, c, _, S = [g for g in G if g[0] <= t + 1e-6][-1]; V.can = c; q = os.path.join(V.dir, nm + '.zst')
        while V.LIVE and not os.path.exists(q) and nm[0] == 'f' and f < V.meta['frames']: time.sleep(2)      # симуляция ещё идёт
        for s in S:
            out = os.path.join(CACHE, 'out', f'{name}_{s.cam}_{W}' + ('_slow' if slow else '') + ('_n' if night else '')); os.makedirs(out, exist_ok=True); p = os.path.join(out, f'{f:04d}.png')
            if os.path.exists(p) and not os.environ.get('FORCE'): continue
            if os.environ.get('QUEUE'):      # несколько процессов разбирают одни и те же кадры
                try: os.close(os.open(os.path.join(out, f'.{f:04d}.{os.environ["QUEUE"]}'), os.O_CREAT | os.O_EXCL))
                except FileExistsError: continue
            im = grade(s.frame(nm, t - a, dt), exposure=EX); im = im if post is None else post(s, im, t); cv2.imwrite(p, (im[..., ::-1] * 255 + np.random.default_rng(f).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); T.append(f'{time.time() - t0:.1f}')
        if T: print(f, ' '.join(T), flush=True)


def main():
    sim, cams, W, fr = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3]), [int(a) for a in sys.argv[4].split(':')]; slow, NIGHT, CAN = 'slow' in sys.argv[5:], bool(os.environ.get('NIGHT')), int(os.environ.get('CAN', 0))
    V, G = setup(sim, cams, W, NIGHT, can=CAN or None); run(V, G, sim + (f'c{CAN}' if CAN else ''), W, fr, slow, NIGHT)


if __name__ == '__main__': main()

