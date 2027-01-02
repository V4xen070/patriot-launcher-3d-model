"""Своя геометрия без Blender. Оси: X вперёд, Y влево, Z вверх, метры, земля на нуле.
Patch это один лоскут развёртки: вершины, нормали, плоские координаты (метры), грани, зона окраски, вид поверхности."""
import math
import numpy as np
from scipy.spatial import ConvexHull


def arr(*a):
    return np.array(a, float)


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-12)


class Patch:
    def __init__(self, v, n, p, f, zone='paint', kind='plain', density=1.0, share=None):
        self.v = np.asarray(v, float); self.n = np.asarray(n, float); self.p = np.asarray(p, float)
        self.f = np.asarray(f, np.int64).reshape(-1, 3); self.zone = zone; self.kind = kind
        self.density = density; self.share = share                    # share: лоскут, чью развёртку повторяем

    def moved(self, m, zone=None):
        R = m[:3, :3]; flip = np.linalg.det(R) < 0
        return Patch(self.v @ R.T + m[:3, 3], unit(self.n @ R.T), self.p.copy(),
                     self.f[:, ::-1] if flip else self.f.copy(), zone or self.zone, self.kind, self.density, self.share)

    def mirrored(self):
        """Зеркало по Y: та же развёртка, что у левого борта."""
        m = np.diag([1., -1, 1, 1]); q = self.moved(m); q.share = self.share or self
        return q


def mirror(patches):
    return [q.mirrored() for q in patches]


def trans(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); m = np.eye(4)
    i, j = {'X': (1, 2), 'Y': (2, 0), 'Z': (0, 1)}[axis]
    m[i, i] = c; m[j, j] = c; m[i, j] = -s; m[j, i] = s
    return m


def about(point, m):
    return trans(*point) @ m @ trans(*(-np.asarray(point, float)))


def _tri_normals(v, f):
    return np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])


def grid(P, p, closed=False, out=None, zone='paint', kind='plain', density=1.0):
    """Гладкая сетка P (ряды, точки, 3). closed: первый и последний столбец это один шов.
    out(v) -> направление наружу для каждой вершины (по нему выбирается сторона)."""
    k, n = P.shape[:2]; v = P.reshape(-1, 3)
    i = np.arange(k - 1)[:, None] * n + np.arange(n - 1)[None, :]; i = i.ravel()
    f = np.concatenate([np.stack([i, i + 1, i + n + 1], 1), np.stack([i, i + n + 1, i + n], 1)])
    fn = _tri_normals(v, f)
    if out is not None:
        c = v[f].mean(1)
        if (fn * out(c)).sum() < 0: f = f[:, ::-1]; fn = -fn
    nm = np.zeros_like(v)
    for j in range(3): np.add.at(nm, f[:, j], fn)
    if closed:
        g = nm.reshape(k, n, 3); s = g[:, 0] + g[:, -1]; g[:, 0] = s; g[:, -1] = s
    nm = unit(nm)
    bad = np.linalg.norm(nm, axis=1) < .5
    if bad.any() and out is not None: nm[bad] = unit(out(v[bad]))
    area = np.linalg.norm(fn, axis=1)
    return Patch(v, nm, p.reshape(-1, 2), f[area > 1e-9], zone, kind, density)


def loft(rings, zone='paint', kind='plain', chunk=9.0, density=1.0, skip=None):
    """Труба по кольцам (k, n, 3), кольца замкнуты (первая точка повторяется в конце).
    Режется на куски длиной chunk, чтобы развёртка не была длинной лентой.
    skip(центры граней) -> маска граней, которые вырезаются (проёмы)."""
    k, n = rings.shape[:2]; cen = rings[:, :-1].mean(1)
    seg = np.linalg.norm(np.diff(rings, axis=1), axis=2)
    u = np.concatenate([np.zeros((k, 1)), np.cumsum(seg, 1)], 1); u -= u[:, -1:] / 2
    d = np.linalg.norm(np.diff(rings, axis=0), axis=2).mean(1); vv = np.concatenate([[0], np.cumsum(d)])
    out = []; start = 0
    while start < k - 1:
        end = start + 1
        while end < k - 1 and vv[end + 1] - vv[start] <= chunk: end += 1
        sub = rings[start:end + 1]; c = cen[start:end + 1]
        p = np.stack([u[start:end + 1], np.repeat(vv[start:end + 1, None], n, 1)], 2)

        def outward(q, c=c):
            i = np.argmin(((q[:, None] - c[None]) ** 2).sum(2), 1); return q - c[i]
        g = grid(sub, p, True, outward, zone, kind, density)
        if skip is not None: g.f = g.f[~skip(g.v[g.f].mean(1))]
        out.append(g); start = end
    return out


def ear_clip(poly):
    """Треугольники простого многоугольника (k, 2) против часовой стрелки."""
    idx = list(range(len(poly))); out = []
    def cr(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    guard = 0
    while len(idx) > 3 and guard < 2000:
        guard += 1
        for t in range(len(idx)):
            a, b, c = idx[t - 1], idx[t], idx[(t + 1) % len(idx)]
            if cr(poly[a], poly[b], poly[c]) <= 1e-12: continue
            if any(cr(poly[a], poly[b], poly[q]) >= 0 and cr(poly[b], poly[c], poly[q]) >= 0 and cr(poly[c], poly[a], poly[q]) >= 0
                   for q in idx if q not in (a, b, c)): continue
            out.append((a, b, c)); idx.pop(t); break
        else:
            break
    if len(idx) == 3: out.append(tuple(idx))
    return out


def flat(v, f, zone='paint', kind='plain', density=1.0):
    """Гранёное тело: лоскуты по шести сторонам, каждый спроецирован на свою плоскость."""
    v = np.asarray(v, float); f = np.asarray(f, np.int64)
    fn = unit(_tri_normals(v, f)); a = np.abs(fn) + np.array([3e-6, 2e-6, 1e-6]); ax = np.argmax(a, 1)
    side = ax * 2 + (fn[np.arange(len(f)), ax] < 0)
    res = []
    for s in np.unique(side):
        g = f[side == s]; pts = v[g].reshape(-1, 3); nrm = np.repeat(fn[side == s], 3, 0)
        d = s // 2; i, j = [(1, 2), (2, 0), (0, 1)][d]
        p = np.stack([pts[:, i] * (-1 if s % 2 else 1), pts[:, j]], 1)
        res.append(Patch(pts, nrm, p, np.arange(len(pts)).reshape(-1, 3), zone, kind, density))
    return res


def hull(points, zone='paint', kind='plain', density=1.0):
    pts = np.asarray(points, float); h = ConvexHull(pts); f = h.simplices.copy()
    c = pts[h.vertices].mean(0); fn = _tri_normals(pts, f)
    inw = ((pts[f].mean(1) - c) * fn).sum(1) < 0; f[inw] = f[inw][:, ::-1]
    return flat(pts, f, zone, kind, density)


def box(c, size, bev=0.0, m=None, zone='paint', kind='plain', density=1.0):
    h = np.asarray(size, float) / 2; bev = min(bev, h.min() * .6)
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                s = np.array((sx, sy, sz))
                if bev > 0:
                    for a in range(3):
                        q = s * (h - bev); q[a] = s[a] * h[a]; pts.append(q)
                else:
                    pts.append(s * h)
    pts = np.array(pts)
    if m is not None: pts = pts @ m[:3, :3].T + m[:3, 3]
    return hull(pts + np.asarray(c, float), zone, kind, density)


def prism(poly, origin, e1, e2, t, zone='paint', kind='plain', density=1.0):
    """Плоский многоугольник poly в осях (e1, e2) от origin, выдавленный на толщину t в обе стороны."""
    poly = np.asarray(poly, float); e1 = unit(np.asarray(e1, float)); e2 = unit(np.asarray(e2, float)); e3 = np.cross(e1, e2)
    area = (poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]).sum()
    if area < 0: poly = poly[::-1]
    base = np.asarray(origin, float) + poly[:, :1] * e1 + poly[:, 1:] * e2
    k = len(poly); tri = ear_clip(poly)
    out = []
    for s in (1, -1):
        v = base + e3 * s * t / 2
        f = np.array([q if s > 0 else q[::-1] for q in tri])
        out.append(Patch(v, np.tile(e3 * s, (k, 1)), np.stack([poly[:, 0] * s, poly[:, 1]], 1), f, zone, kind, density))
    top = base + e3 * t / 2; bot = base - e3 * t / 2
    v = []; f = []; p = []; nm = []; run = 0.0
    for i in range(k):
        j = (i + 1) % k; q = [bot[i], bot[j], top[j], top[i]]; L = np.linalg.norm(base[j] - base[i])
        nn = unit(np.cross(q[1] - q[0], q[3] - q[0])); o = len(v)
        v += q; nm += [nn] * 4; p += [(run, 0), (run + L, 0), (run + L, t), (run, t)]; f += [(o, o + 1, o + 2), (o, o + 2, o + 3)]; run += L
    out.append(Patch(v, nm, p, f, zone, kind, density))
    return out


def frame_of(axis):
    a = unit(np.asarray(axis, float))
    r = np.array((0, 0, 1.)) if abs(a[2]) < .9 else np.array((0, 1., 0))
    e1 = unit(np.cross(r, a)); e2 = np.cross(a, e1)
    return a, e1, e2


def revolve(profile, origin, axis, n=24, zone='paint', kind='plain', sharp=35.0, density=1.0, squash=(1.0, 1.0)):
    """Тело вращения. profile: [(вдоль оси, радиус), ...]. Острые переломы дают жёсткое ребро."""
    o = np.asarray(origin, float); a, e1, e2 = frame_of(axis); prof = np.asarray(profile, float)
    runs = [[0]]
    for i in range(1, len(prof) - 1):
        d0 = unit(prof[i] - prof[i - 1]); d1 = unit(prof[i + 1] - prof[i]); runs[-1].append(i)
        if math.degrees(math.acos(max(-1, min(1, float(d0 @ d1))))) > sharp: runs.append([i])
    runs[-1].append(len(prof) - 1)
    th = np.linspace(0, math.tau, n + 1); ring = np.cos(th)[:, None] * e1 * squash[0] + np.sin(th)[:, None] * e2 * squash[1]
    out = []
    # сторона: нормаль профиля (dr, -da) при обходе вдоль профиля; знак общий для всего тела
    seg = np.diff(prof, axis=0); mid = (prof[:-1, 1] + prof[1:, 1]) / 2
    vol = (seg[:, 0] * mid ** 2).sum()
    sgn = 1.0 if vol >= 0 else -1.0
    for r in runs:
        q = prof[r]
        P = o + q[:, 0, None, None] * a + q[:, 1, None, None] * ring[None]
        t = np.gradient(q, axis=0); nprof = unit(np.stack([-t[:, 1], t[:, 0]], 1)) * sgn   # (вдоль, радиально)
        N = nprof[:, 0, None, None] * a + nprof[:, 1, None, None] * unit(ring)[None]

        def outward(c, q=q, nprof=nprof):
            d = c - o; al = d @ a
            rad = d - al[:, None] * a; rr = np.linalg.norm(rad, axis=1)
            mids = (q[:-1] + q[1:]) / 2; nm = (nprof[:-1] + nprof[1:]) / 2
            i = np.argmin((al[:, None] - mids[None, :, 0]) ** 2 + (rr[:, None] - mids[None, :, 1]) ** 2, 1)
            return nm[i, 0, None] * a + nm[i, 1, None] * unit(rad)
        ar = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        radial = np.ptp(q[:, 0]) < .35 * np.ptp(q[:, 1])
        if radial:
            d = P - o; p = np.stack([d @ e1, d @ e2], 2)
        else:
            rm = max(q[:, 1].mean(), 1e-3)
            p = np.stack([np.repeat((th - math.pi)[None] * rm, len(q), 0), np.repeat(ar[:, None], n + 1, 1)], 2)
        g = grid(P, p, True, outward, zone, kind, density)
        g.n = unit(N.reshape(-1, 3))
        out.append(g)
    return out


def tube(path, r, n=8, zone='paint', kind='plain', caps=True, density=1.0):
    path = np.asarray(path, float); k = len(path)
    rr = np.full(k, r, float) if np.isscalar(r) else np.asarray(r, float)
    t = unit(np.gradient(path, axis=0))
    _, e1, e2 = frame_of(t[0]); E1 = [e1]
    for i in range(1, k):
        e = E1[-1] - t[i] * (E1[-1] @ t[i]); E1.append(unit(e))
    E1 = np.array(E1); E2 = np.cross(t, E1)
    th = np.linspace(0, math.tau, n + 1)
    N = E1[:, None] * np.cos(th)[None, :, None] + E2[:, None] * np.sin(th)[None, :, None]
    P = path[:, None] + N * rr[:, None, None]
    ar = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    p = np.stack([np.repeat(ar[:, None], n + 1, 1), np.repeat((th - math.pi)[None] * max(rr.mean(), 1e-3), k, 0)], 2)

    def outward(c):
        i = np.argmin(((c[:, None] - path[None]) ** 2).sum(2), 1)
        d = c - path[i]; return d - t[i] * (d * t[i]).sum(1)[:, None]
    g = grid(P, p, True, outward, zone, kind, density); g.n = unit(N.reshape(-1, 3)); out = [g]
    if caps:
        for end, s in ((0, -1), (k - 1, 1)):
            nn = t[end] * s; c = path[end]
            v = np.concatenate([[c], P[end][:-1]]); m = n
            f = np.array([(0, 1 + i, 1 + (i + 1) % m) for i in range(m)])
            if (_tri_normals(v, f) @ nn).sum() < 0: f = f[:, ::-1]
            d = v - c
            out.append(Patch(v, np.tile(nn, (len(v), 1)), np.stack([d @ E1[end], d @ E2[end]], 1), f, zone, kind, density))
    return out


def smooth_path(pts, steps=6):
    """Сглаженный путь Катмулла-Рома через точки."""
    p = np.asarray(pts, float); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for t in np.linspace(0, 1, steps, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-1]); return np.array(out)


class Part:
    def __init__(self, name, atlas, parent=None, pivot=(0, 0, 0)):
        self.name = name; self.atlas = atlas; self.parent = parent; self.pivot = np.asarray(pivot, float)
        self.patches = []; self.of = None; self.matrix = np.eye(4)

    def add(self, *items):
        for it in items:
            if isinstance(it, Patch): self.patches.append(it)
            else: self.add(*it)
        return self

    def mesh(self):
        """Все лоскуты одной сеткой: v, n, f, номер лоскута на грань."""
        v, n, f, idx = [], [], [], []; o = 0
        for i, p in enumerate(self.patches):
            v.append(p.v); n.append(p.n); f.append(p.f + o); idx.append(np.full(len(p.f), i)); o += len(p.v)
        return np.concatenate(v), np.concatenate(n), np.concatenate(f), np.concatenate(idx)

    def tris(self):
        return sum(len(p.f) for p in self.patches)
