"""Свет, факел и цвета дыма «Искандера» по кадрам роликов. М: пыль бежево-серая, у огня персиковая, дым над ней светло-серый. К: дым белый, у земли чуть кремовый."""
from sceneisk import *
import debrisisk, comp300 as C, compose as K
C.TAN = (.285, .235, .188) if MM else (.50, .445, .37)
TC = K.thin_cloud
def thin(O, v, t):
    """Дым у земли смешан с пылью и того же цвета; чистый белый дым начинается выше."""
    a, b, T = TC(O, v, t); z = v.lo[2] + (np.arange(a.shape[2]) + .5) * v.dx; k = ((.92 if MM else .75) * (1 - C.SM((z - 13.) / 16.))).astype(C.F); return a * (1 - k), b + a * k, T
K.thin_cloud = thin; K.RELIEF = float(os.environ.get('RELIEF', 3.5)); K.GCOL = [.60, .27, .9] if MM else [.48, .14, 1.]; K.EMI = float(os.environ.get('EMI', 1.3 if MM else 7.)); CN = K.cone; NV = {}
def cone(*a):
    """Край факела на роликах ровный: шум на нём втрое слабее, чем у С-300."""
    q = NV.setdefault(id(a[13]), (.5 + (a[13] - .5) * .3).astype(C.F)); a = list(a); a[13] = q
    if 'SEE' in os.environ: a[15] = (a[15] * C.SM((a[15] - .10) / .5)).astype(C.F)      # вблизи густая пыль закрывает огонь целиком
    return CN(*a)
K.cone = cone
def colours(t, second=False): return (*C.TAN, *[a * (1.12 if MM else 1.) for a in C.TAN], 2., 9.)      # выше пыль чуть светлее


class VolI(C.Vol300):
    CAPS, OLD, SOOT, SEE = ('Нет',), 1.3, .55, .12 if MM else .3

    def __init__(v, *a, **k): super().__init__(*a, **k); v.smky = v.smky * (.62 if MM else .8); v.gndc = v.gndc * .7

    def noz(v, t): return tail(v.can, t).astype(C.F), axis(t).astype(C.F)

    def plume(v, t):
        """Факел: у М бьёт в землю с первых кадров, потом тянется за ракетой на 9-10 м. У К сначала виден под контейнером, с выходом хвоста идёт за ракетой."""
        if t <= 0: return []
        n, ax = v.noz(t); r = min(1., t / .025); f = 1 + .05 * math.sin(t * 190) + .04 * math.sin(t * 331 + 1)
        v.SEE = (.02 + .33 * float(C.SM((t - .42) / .25))) if MM else .25 * max(0., 1 - t / .15) + .03 if t < T_TAIL else .3      # пока сопло внутри пыли, факел сквозь неё не виден
        if 'SEE' in os.environ: v.SEE = float(os.environ['SEE'])      # вблизи факел виден только там, где дым и правда редкий
        if MM: h = float(n[2]); return [(n, -ax, min(1.2 + 11. * min(1., max(0., t - .02) / .55), max(h - 4.4 * min(1., t / .35), 1.6)) * f, float(os.environ.get('FL', 40)) * r, 1.45, .080)]
        if t < T_TAIL: return [(np.array((*TUBES[v.can], 1.72), C.F), np.array((0, 0, -1.), C.F), 1.7 * f, 13. * r * max(.25, 1 - .75 * t / .9), .95, .22)]
        q = t - T_TAIL; return [(n, -ax, (1.2 + 7.5 * min(1., q / .28)) * f, 14. * min(1., q / .04), .95, .085)]

    def fire_points(v): return FIRE(v.can)

    def fire_levels(v, T, t):
        hot = 0.; q = t
        if q <= 0: return [0.] * 5
        n, ax = v.noz(t); base = Z_TOP if not MM else 0.; low = T[..., :int(5 / v.dx)]; L = [0.] * 4; k = 1 + .10 * math.sin(t * 173) + .07 * math.sin(t * 311 + 1)
        if MM or t > T_TAIL:
            h = float((n - ax * 3.5)[2]); p = 60. * min(1., (t if MM else t - T_TAIL) / .03); L = [p * math.exp(-((h - base - a) / w) ** 2) for a, w in zip((2.6, 9., 19., 34.), (4.5, 6., 8., 14.))]
            if h - base > 34: L[3] = p * 34 ** 2 / (h - base) ** 2
        g = float(np.clip(low - .2, 0, None).sum()) * v.dx ** 3 * .55 + (34. * min(1., t / .02) * math.exp(-t / .5) if not MM else 40. * min(1., t / .02) * math.exp(-t / .25)); return [min(a, 60.) * k * .30 for a in L + [g]]


def FIRE(c): return [('f0', mouth(c, 2.6)), ('f1', mouth(c, 9.)), ('f2', mouth(c, 19.)), ('f3', mouth(c, 34.)), ('f4', np.array((TUBES[c][0] - 1.2, TUBES[c][1], .9)))]


if not MM: import raster; raster.Raster.RIM = (Z_TOP - .06, T_NOSE - .03, T_TAIL + .02)
C.Vol300 = VolI; K.dust_rgb = C.colours = colours; S0 = C.setup
def setup(sim, cams, W, night=False, cls=None, objs=None, can=None): return S0(sim, cams, W, night, cls if cls not in (None, C.Vol300) else VolI, objs, can)
C.setup = setup
