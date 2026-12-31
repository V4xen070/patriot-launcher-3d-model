"""Корпус B-1B: обшивка с настоящими вырезами под стёкла, створки шасси и бомбоотсеков. Обшивка режется по контурам в развёртке поверхности, поэтому створки в закрытом виде лежат вровень с ней."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import bpy, bmesh, math, numpy as np, lib, shape as H, surf as F
from mathutils import Vector as V, Matrix as M; from mathutils.geometry import delaunay_2d_cdt
from lib import Part, PARTS, Z, ZONES
for z in ('skin', 'radomeb', 'cover', 'metal', 'nozzle', 'nozzin', 'bay', 'white2', 'ducts', 'cockpit', 'glassb', 'frame', 'lamp_g', 'missile', 'mslnose', 'black', 'tire', 'oleo', 'cove', 'rail', 'primer'):
    if z not in Z: Z[z] = len(ZONES); ZONES.append(z)
OX, OZ = 24.0, -H.GROUND; T0 = M.Translation((OX, 0, OZ))                       # начало координат модели: на земле под шарнирами крыла
W3 = lambda p: V((p[0] + OX, p[1], p[2] + OZ))
# ---------- контуры вырезов в (s, t), левая половина ----------
LOB = [(4.43, .018), (4.47, .165), (4.92, .25), (5.5, .312), (5.68, .318), (5.745, .28), (5.785, .2), (5.77, .128), (5.6, .018)]
BOK = [(5.85, .312), (5.905, .25), (5.955, .178), (6.05, .160), (6.55, .196), (6.70, .230), (6.765, .285), (6.70, .328), (6.56, .354), (6.3, .347), (5.93, .325)]
BROW = [(5.95, .092), (5.94, .117), (6.38, .158), (6.42, .112), (6.34, .084)]
DOOR = {}                                                                     # имя: (s0, s1, y0, y1)
BAYS = {'Bay1': (10.45, 14.95, 1.12), 'Bay2': (15.25, 19.75, 1.12), 'Bay3': (28.45, 32.75, 1.02)}
NOSEBAY = (4.35, 6.9, 8.35, .42); MAINBAY = (22.35, 27.75, .05, 1.10); LEGBAY = (23.9, 27.2, 1.10, 1.95)
SLOT = [(25.9, .40, -.14), (27, .46, -.18), (28.5, .42, -.22), (30, .28, -.27), (31.2, .06, -.3)]                    # щель над гондолой, куда уходит крыло: s, верх, низ
CUT_F, CUT_M, CUT_R = 10.0, 20.4, 33.4


def dens(P, h, closed=True):
    """Добавляет точки на рёбра, чтобы контур шёл по кривизне корпуса."""
    out = []; n = len(P)
    for i in range(n if closed else n - 1):
        a, b = np.array(P[i], float), np.array(P[(i + 1) % n], float); L = np.linalg.norm(F.X(*a) - F.X(*b)); k = max(1, int(round(L / h))); out += [tuple(a + (b - a) * j / k) for j in range(k)]
    return out if closed else out + [tuple(P[-1])]


def rnd(P, r=.18, k=3):
    """Скругляет углы контура в (s,t); r в метрах."""
    out = []; n = len(P)
    for i in range(n):
        a, b, c = (np.array(P[j % n], float) for j in (i - 1, i, i + 1)); la, lc = np.linalg.norm(F.X(*a) - F.X(*b)), np.linalg.norm(F.X(*c) - F.X(*b)); ua, uc = min(.45, r / la), min(.45, r / lc); p, q = b + (a - b) * ua, b + (c - b) * uc
        for j in range(k + 1): t = j / k; out.append(tuple(p * (1 - t) ** 2 + 2 * b * t * (1 - t) + q * t * t))
    return out


def belly(s0, s1, y0, y1, h=.3):
    """Контур прямоугольника на днище: y0 ближе к оси."""
    k = max(2, int((s1 - s0) / h)); S = np.linspace(s0, s1, k + 1); f = lambda s, y: 1. if y < 1e-6 else F.t_y(s, y); m = max(1, int((y1 - y0) / .3)); Y = np.linspace(y0, y1, m + 1)
    return [(s, f(s, y0)) for s in S] + [(s1, f(s1, y)) for y in Y[1:]] + [(s, f(s, y1)) for s in S[::-1][1:]] + [(s0, f(s0, y)) for y in Y[::-1][1:-1]]


def slot(h=.35):
    a = np.array(SLOT); s = np.linspace(a[0, 0], a[-1, 0], int((a[-1, 0] - a[0, 0]) / h) + 1); u, l = np.interp(s, a[:, 0], a[:, 1]), np.interp(s, a[:, 0], a[:, 2]); up = [(x, F.t_z(x, z)) for x, z in zip(s, u)]; lo = [(x, F.t_z(x, z)) for x, z in zip(s, l)]
    return up + [(s[-1], (up[-1][1] + lo[-1][1]) / 2)] + lo[::-1] + [(s[0], (up[0][1] + lo[0][1]) / 2)]


def inside(p, L):
    c = False; n = len(L)
    for i in range(n):
        (x1, y1), (x2, y2) = L[i], L[i - 1]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: c = not c
    return c


def tris(fine=False):
    """Левая половина обшивки: точки (s,t), треугольники и имя контура, в который попал треугольник."""
    k = .62 if fine else 1.
    st = np.unique(np.round(np.concatenate([[0, .02, .06, .14, .27, .45, .68, .95, 1.25, 1.55], np.arange(1.85, 4.2, .34 * k), np.arange(4.2, 7.0, .2 * k), np.arange(7.0, 14, .5 * k), np.arange(14, 20.4, .42 * k), np.arange(20.4, 27, .36 * k), np.arange(27, 34, .26 * k), np.arange(34, 41.5, .5 * k), [41.5, 42, 42.4, 42.8, 43.1, 43.3, 43.45, 43.55, 43.6, H.END], [CUT_F, CUT_M, CUT_R]]), 4)); st = st[np.concatenate([[True], np.diff(st) > .012])]
    for c in (CUT_F, CUT_M, CUT_R, 1.85): st = st[(np.abs(st - c) > .1) | (np.abs(st - c) < 1e-6)]
    L = {'lob': dens(rnd(LOB, .1), .16 * k), 'bok': dens(rnd(BOK, .06, 2), .16 * k), 'brow': dens(rnd(BROW, .05, 2), .2 * k), 'noseF': belly(NOSEBAY[0], NOSEBAY[1], 0, NOSEBAY[3]), 'noseR': belly(NOSEBAY[1], NOSEBAY[2], 0, NOSEBAY[3]), 'main': belly(*MAINBAY), 'leg': belly(*LEGBAY), 'slot': slot()}
    for b, (a, c, w) in BAYS.items(): L[b] = belly(a, c, 0, w)
    q = lambda s, t: (s, t * float(F.length(s))); pts, edges, tag = [], [], []
    def loop(P, closed=True):
        i0 = len(pts); pts.extend(P); n = len(P); edges.extend((i0 + i, i0 + (i + 1) % n) for i in range(n if closed else n - 1)); tag.extend([1] * n)
    for P in L.values(): loop(P)
    used0 = [p[0] for P in L.values() for p in P if p[1] > 1 - 1e-9]                                # точки днища на оси уже стоят
    ax = [s for s in st if all(abs(s - u) > .1 for u in used0)]
    loop([(s, 0.) for s in st], False); loop([(s, 1.) for s in sorted(ax + used0)], False)
    n = (30 if not fine else 46); R = _ridges([x for x in st if 12.5 < x < 33.35])
    for r in R: loop(r, False)
    for c in (0, 1.85, CUT_F, CUT_M, CUT_R, H.END): loop([(c, t) for t in _ts(c, n)], False)
    con = np.array([q(*p) for p in pts]); E = np.array(edges); A, B = con[E[:, 0]], con[E[:, 1]]; D = B - A; DD = np.maximum((D * D).sum(1), 1e-12)
    for s in st:
        if min(abs(s - c) for c in (0, 1.85, CUT_F, CUT_M, CUT_R, H.END)) < 1e-6: continue
        T = _ts(s, n if s > 1.2 else max(8, int(n * .6))); dt = np.gradient(T) * float(F.length(s))
        for t, d in zip(T[1:-1], dt[1:-1]):
            p = np.array(q(s, t)); u = np.clip(((p - A) * D).sum(1) / DD, 0, 1); r = np.sqrt((((A + D * u[:, None]) - p) ** 2).sum(1).min())
            if r > min(.42 * d, .12): pts.append((s, t)); tag.append(0)
    co, ed, fs, *_ = delaunay_2d_cdt([V(q(*p)) for p in pts], edges, [], 0, 1e-6)
    P = np.array([(c[0], c[1]) for c in co]); ST = np.stack([P[:, 0], np.clip(P[:, 1] / np.maximum(F.length(P[:, 0]), 1e-6), 0, 1)], 1); Lq = {k: [q(*p) for p in v] for k, v in L.items()}; BB = {k: (min(p[0] for p in v), max(p[0] for p in v), min(p[1] for p in v), max(p[1] for p in v)) for k, v in Lq.items()}; out = []; lab = []
    for f in fs:
        c = P[list(f)].mean(0); a, b, d = P[f[0]], P[f[1]], P[f[2]]; ar = abs((b[0]-a[0])*(d[1]-a[1]) - (b[1]-a[1])*(d[0]-a[0]))
        if ar < 1e-7 or c[1] > float(F.length(c[0])) - 1e-6 and ST[list(f), 1].min() > 1 - 1e-6: continue
        out.append(list(f)); lab.append(next((k for k, v in Lq.items() if BB[k][0] <= c[0] <= BB[k][1] and BB[k][2] <= c[1] <= BB[k][3] and inside(c, v)), ''))
    return ST, np.array(out), np.array(lab)


def _ridges(S):
    """Линии вдоль кромки наплыва, где нормаль сечения смотрит вверх-вбок, вбок и вниз-вбок: рёбра сетки ложатся вдоль перегиба, а не поперёк."""
    out = [[], [], []]; t = np.linspace(0, 1, F.NT)
    for s in S:
        c = F._col(s); n = F.nrm(np.full(F.NT, s), t); a = np.degrees(np.arctan2(n[:, 2], n[:, 1])); a = np.convolve(np.pad(a, 3, 'edge'), np.ones(7) / 7, 'valid'); i = int(np.argmax(c[:, 1])); L = float(F.length(s)); q = []
        for lv in (50, 0, -50):
            j = i
            while 0 < j < F.NT - 1 and (a[j] - lv) * (1 if lv > 0 else -1) < 0 and lv: j += -1 if lv > 0 else 1
            q.append(t[j])
        if (q[2] - q[0]) * L > .75: continue
        for o, v in zip(out, q): o.append((s, v))
    return [o for o in out if len(o) > 3]


def _ts(s, n):
    """Точки обхода гуще там, где сечение круче изгибается (кромка наплыва, хребет)."""
    t = np.linspace(0, 1, F.NT); c = F._col(s)[:, 1:]; d = np.gradient(c, axis=0); h = np.unwrap(np.arctan2(d[:, 1], d[:, 0])); l = float(F.length(s)); k = np.abs(np.gradient(h)); k = np.convolve(k, np.ones(9) / 9, 'same'); w = l / (F.NT - 1) + .28 * k; w[:2] = w[2]; w[-2:] = w[-3]; cu = np.concatenate([[0], np.cumsum((w[1:] + w[:-1]) / 2)]); return np.interp(np.linspace(0, cu[-1], n), cu, t)


_C = {}
def half(fine): return _C.setdefault(fine, tris(fine))


def patch(part, sel, zone, hi=False, side=(1, -1), off=0., thick=0., inner='bay', fine=False):
    """Кусок обшивки в деталь: sel(метка, центр (s,t)) выбирает треугольники, zone(метка, центр) даёт зону. thick: толщина створки внутрь."""
    ST, FS, LB = half(fine); C = ST[FS].mean(1); m = np.array([sel(l, c) for l, c in zip(LB, C)]); f = FS[m]; u, inv = np.unique(f, return_inverse=True); inv = inv.reshape(-1, 3); P = F.X(ST[u, 0], ST[u, 1]); N = F.nrm(ST[u, 0], ST[u, 1]); P = P + N * off; zz = [zone(l, c) for l, c in zip(LB[m], C[m])]
    bm = bmesh.new(); lay = bm.faces.layers.int.new('zone')
    for sg in side:
        vs = [bm.verts.new(W3((p[0], p[1] * sg if p[1] > 1e-5 else 0, p[2]))) for p in P]
        for t, z in zip(inv, zz): a = [vs[i] for i in (t if sg > 0 else t[::-1])]; bm.faces.new(a)[lay] = Z[z]
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4); bmesh.ops.dissolve_degenerate(bm, dist=2e-3, edges=bm.edges[:]); bm.normal_update(); bm.faces.ensure_lookup_table()
    # знак: первая грань должна смотреть наружу
    f0 = max(bm.faces, key=lambda f: f.calc_area()); c = f0.calc_center_median(); i = int(np.argmin(np.linalg.norm(P * (1, 1 if c.y >= 0 else -1, 1) + (OX, 0, OZ) - np.array(c), axis=1))); n = N[i] * (1, 1 if c.y >= 0 else -1, 1)
    if f0.normal.dot(V(n)) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    if thick:
        fs = bm.faces[:]; r = bmesh.ops.duplicate(bm, geom=fs + list({e for f in fs for e in f.edges}) + list({v for f in fs for v in f.verts})); nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]; nf = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]; bm.normal_update(); mp = r['vert_map']; be = [e for e in {e for f in fs for e in f.edges} if len(e.link_faces) == 1]; mvs = {v: v.normal.copy() for v in nv}
        for v in nv: v.co -= mvs[v] * thick
        bmesh.ops.reverse_faces(bm, faces=nf)
        for f in nf: f[lay] = Z[inner]
        for e in be: a, b = e.verts; q = bm.faces.new((a, b, mp[b], mp[a])); q[lay] = Z['skin']
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    part._take(bm, None, hi)


def boxin(part, s0, s1, y0, y1, ztop, zone='bay', side=(1,), ribs=0, zb=None, taper=0.):
    """Открытый снизу отсек: стенки начинаются у кромки выреза, крышка на высоте ztop."""
    P = belly(s0, s1, y0, y1)
    for sg in side:
        bm = bmesh.new(); lo = [F.X(*p) * (1, sg, 1) for p in P]; a = [bm.verts.new(W3(p)) for p in lo]; b = [bm.verts.new(W3((p[0] + (-taper if p[0] > -(s0 + .01) else 0), p[1], ztop))) for p in lo]; n = len(a)
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(b); bm.normal_update(); c = V((0, 0, 0)); [setattr(c, 'x', c.x + v.co.x / n) or setattr(c, 'y', c.y + v.co.y / n) for v in b]; f = bm.faces[:][-1]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update(); bm.faces.ensure_lookup_table(); f = max(bm.faces, key=lambda f: f.calc_center_median().z)
        if f.normal.z > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts[:], edges=bm.edges[:]); part._take(bm, zone, False)
