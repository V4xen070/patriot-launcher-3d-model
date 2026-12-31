"""ADATS: ходовая «Брэдли». Катки, звёздочка, ленивец, ролики, балансиры и гусеница из звеньев по контуру."""
from bhull import *

AX = (0., -.690, -1.490, -2.480, -3.200, -3.900); RW, HW, TY = .305, .385, 1.222               # опорные катки: места, радиус, высота оси; середина гусеницы
SP = (.770, .775, .2705); ID = (-4.500, .665, .275); RO = ((-.360, .905), (-1.980, .885), (-3.560, .865)); RR = .100        # звёздочка (шаговый радиус), ленивец, ролики
IN, OUT, STEP = .035, .045, .1524                                              # от линии пальцев внутрь до беговой дорожки и наружу до подушки; шаг звена


def belt():
    """Линия пальцев: плотная ломаная (x, z) против часовой стрелки, если смотреть слева с носом вправо: низ вперёд, верх назад."""
    C = [((AX[5], HW), RW + IN), ((AX[0], HW), RW + IN), (SP[:2], SP[2])] + [(r, RR + IN) for r in RO] + [(ID[:2], ID[2] + IN)]; n = len(C); T = []
    for i in range(n):
        (a, r1), (b, r2) = C[i], C[(i + 1) % n]; D = V(b) - V(a); L = D.length; d = D / L; k = (r1 - r2) / L; q = V((d.y, -d.x)); m = d * k + q * math.sqrt(1 - k * k); T.append((V(a) + m * r1, V(b) + m * r2, m))
    P = []
    for i in range(n):
        p, q, m = T[i]; L = (q - p).length; top = 2 <= i < 6; N = max(2, int(L / .02))
        for j in range(N): t = j / N; e = p.lerp(q, t); P.append((e.x, e.y - (.016 if top else 0) * math.sin(math.pi * t) ** 2))
        c, r = C[(i + 1) % n]; m2 = T[(i + 1) % n][2]; a0, a1 = math.atan2(m.y, m.x), math.atan2(m2.y, m2.x); a1 += 2 * math.pi if a1 < a0 - 1e-9 else 0; N = max(1, int((a1 - a0) * r / .012)); P += [(c[0] + r * math.cos(a0 + (a1 - a0) * j / N), c[1] + r * math.sin(a0 + (a1 - a0) * j / N)) for j in range(N)]
    return P


class Belt:
    def __init__(s):
        s.P = [V(p) for p in belt()]; s.S = [0.]
        for a, b in zip(s.P, s.P[1:] + s.P[:1]): s.S.append(s.S[-1] + (b - a).length)
        s.L = s.S[-1]; s.N = round(s.L / STEP); s.pitch = s.L / s.N
    def at(s, d):
        import bisect
        d %= s.L; i = min(bisect.bisect_right(s.S, d) - 1, len(s.P) - 1); a, b = s.P[i], s.P[(i + 1) % len(s.P)]; return a.lerp(b, (d - s.S[i]) / max(1e-9, s.S[i + 1] - s.S[i]))
    def frames(s, side, shift=0.):
        """Матрицы звеньев: ось X звена вдоль хода, Y поперёк, Z наружу."""
        o = []
        for i in range(s.N): a, b = s.at(i * s.pitch + shift), s.at((i + 1) * s.pitch + shift); t = (b - a).normalized(); n = V((t.y, -t.x)); o.append(M(((t.x, 0, n.x, a.x), (0, 1, 0, side * TY), (t.y, 0, n.y, a.y), (0, 0, 0, 1))) @ M.Diagonal((1, 1 if t.x * n.y > 0 or True else 1, 1, 1)))
        return o


def link():
    """Звено: палец с втулками, резиновая подушка трапецией, раскосы с окнами, средний гребень."""
    p = Part('Link', 'M_gear'); L = STEP; w = .2665; R = 'rust'; H = lambda pts, zone=R, bev=0: p.hull(pts, bev=bev, zone=zone)
    def bar(a, b, wa, z0, z1, zone=R):
        """Планка от a до b (u, w) шириной wa вдоль хода."""
        a, b = V(a), V(b); H([(q.x + s * wa / 2, q.y, z) for q in (a, b) for s in (1, -1) for z in (z0, z1)], zone)
    for y0, y1, r in ((-w, -.196, .0215), (-.166, -.060, .0215), (.060, .166, .0215), (.196, w, .0215)): ring8(p, y0, y1, r, 0., 6, R)                    # втулки на пальце
    ring8(p, -w - .006, w + .006, .0125, 0., 5, 'steel')
    for y0, y1 in ((-.194, -.168), (-.058, .058), (.168, .194)): ring8(p, y0, y1, .0205, L, 5, R)      # ответные втулки
    H([(.020, s * .178, z) for s in (1, -1) for z in (-.024, .012)] + [(.136, s * .088, z) for s in (1, -1) for z in (-.024, .012)])                              # основание подушки
    H([(.024, s * .170, .010) for s in (1, -1)] + [(.128, s * .086, .010) for s in (1, -1)] + [(.032, s * .158, OUT) for s in (1, -1)] + [(.122, s * .080, OUT) for s in (1, -1)], 'rubber')            # подушка
    for s in (1, -1):
        bar((.022, s * .185), (.138, s * .236), .026, -.022, .014); H([(u, s * y, z) for u in (.012, .142) for y in (.236, .262) for z in (-.018, .012)])     # раскос и боковина
    H([(.014, s * .200, z) for s in (1, -1) for z in (.004, .030)] + [(.028, s * .200, z) for s in (1, -1) for z in (.004, .022)])                  # грунтозацеп
    H([(.034, s * .024, -.022) for s in (1, -1)] + [(.112, s * .024, -.022) for s in (1, -1)] + [(.052, s * .012, -.092) for s in (1, -1)] + [(.094, s * .012, -.092) for s in (1, -1)])                       # гребень
    return p


def ring8(p, y0, y1, r, u, n, zone):
    bm = bmesh.new(); A, B = [[bm.verts.new((u + r * math.cos(2 * math.pi * (i + .5) / n), y, r * math.sin(2 * math.pi * (i + .5) / n))) for i in range(n)] for y in (y0, y1)]; [bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i])) for i in range(n)]; bm.faces.new(A[::-1]); bm.faces.new(B); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); p._take(bm, zone, False)


def road():
    p = Part('RoadWheel', 'M_gear'); n = 36; ring(p, [(.036, .238), (.036, .300), (.041, .305), (.145, .305), (.150, .300), (.150, .259)], n, 'rubber')
    ring(p, [(.150, .259), (.146, .251), (.120, .244), (.088, .222), (.068, .180), (.060, .118), (.060, .100), (.102, .096), (.110, .088), (.110, .064), (.148, .058), (.156, .048), (.156, 0)], n, 'paint')
    ring(p, [(-.036, .300), (-.036, .238)], n, 'rubber'); ring(p, [(-.150, .259), (-.150, .300), (-.145, .305), (-.041, .305), (-.036, .300)], n, 'rubber'); ring(p, [(-.120, 0), (-.120, .09), (-.075, .13), (-.085, .225), (-.146, .251), (-.150, .259)], 24, 'dark'); ring(p, [(-.036, .238), (.036, .238)], 20, 'dark')
    dome(p, 0, .0755, .108, 10, .0100, .015, 'paint', .5, 6); dome(p, 0, .140, .060, 10, .0125, .016, 'paint', .3, 6); [p.bolt((.034 * math.cos(t), .156, .034 * math.sin(t)), (0, 1, 0), r=.006, h=.005) for t in [math.pi * i / 3 for i in range(6)]]
    if not lib.LITE: p.rev([(-.004, .252), (.0025, .254), (.0025, .258), (-.004, .260)], (0, .150, 0), (0, 1, 0), n=60, zone='rubber', hi=True); p.rev([(-.006, .205), (.0025, .207), (.0025, .213), (-.006, .215)], (0, .0815, 0), (0, 1, 0), n=60, hi=True)
    p.box((.0, .152, .020), (.012, .010, .012), bev=0, zone='steel'); return p


def sprocket():
    p = Part('Sprocket', 'M_gear'); N = 11; ring(p, [(-.21, 0), (-.21, .205), (.21, .205), (.21, .150), (.17, .140), (.17, .100), (.205, .092), (.215, .080), (.215, 0)], 28, 'paint')
    for y in (-.135, .135):
        P = []
        for i in range(N):
            for a, r in ((-.36, .246), (-.17, .262), (-.09, .302), (.09, .302), (.17, .262), (.36, .246)): t = 2 * math.pi * (i + a) / N; P.append((r * math.cos(t), r * math.sin(t)))
        bm = bmesh.new(); A, B = [[bm.verts.new((u, y + d, w)) for u, w in P] for d in (-.021, .021)]; C, D = [[bm.verts.new((.19 * math.cos(2 * math.pi * i / 22), y + d, .19 * math.sin(2 * math.pi * i / 22))) for i in range(22)] for d in (-.021, .021)]; m = len(P)
        [bm.faces.new((A[i], A[(i + 1) % m], B[(i + 1) % m], B[i])) for i in range(m)]
        for O, I in ((A, C), (B, D)):
            for k in range(N):
                o = [O[(6 * k + j) % m] for j in range(7)]; i0, i1, i2 = I[(2 * k - 1) % 22], I[2 * k], I[(2 * k + 1) % 22]; bm.faces.new((i0, i1, o[2], o[1], o[0])); bm.faces.new((i1, i2, o[6 - 0] if 0 else o[5], o[4], o[3], o[2])); bm.faces.new((i2, o[6], o[5]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); p._take(bm, 'rust', False)
    dome(p, 0, .222, .156, 11, .012, .012, 'paint', .5, 6); dome(p, 0, .175, .118, 8, .010, .010, 'paint', .5, 6) if 0 else None; return p


def idler():
    p = Part('Idler', 'M_gear'); n = 32
    for s in (1, -1): ring(p, [(s * .036, .150), (s * .036, .270), (s * .042, .275), (s * .140, .275), (s * .146, .270), (s * .146, .232), (s * .110, .222), (s * .085, .200), (s * .072, .110), (s * .110, .100), (s * .118, .088), (s * .118, .060), (s * .150, .050), (s * .150, 0)], n, 'paint' if s > 0 else 'dark')
    ring(p, [(-.036, .150), (.036, .150)], 16, 'dark')
    for i in range(6): t = math.pi * i / 3; p.prism(rrect(-.034, .128, .034, .192, .022), 'z', 0, .003, bev=0, zone='inner', hi=True, xf=M(((math.cos(t), math.sin(t), 0, 0), (0, .15, 1, .0555), (-math.sin(t), math.cos(t), 0, 0), (0, 0, 0, 1))))
    dome(p, 0, .115, .075, 10, .010, .013, 'paint', .5, 6); return p


def under():
    """Неподвижное: балансиры, амортизаторы, опоры роликов и ленивца."""
    p = Part('Gear', 'M_gear', 'Hull')
    for s in (1, -1):
        for i, x in enumerate(AX):
            a, b = V((x + .36, s * .985, .575)), V((x, s * .985, HW)); d = (b - a).normalized(); n = V((-d.z, 0, d.x)); p.hull([q + n * h + V((0, s * y, 0)) for q, r in ((a, .075), (b, .052)) for h in (-r, r) for y in (-.030, .035)], bev=.010); p.cyl(a - V((0, s * .06, 0)), a + V((0, s * .055, 0)), .092, n=16, bev=.008); p.cyl(b - V((0, s * .035, 0)), b + V((0, s * .10, 0)), .055, n=12)
            if i in (0, 1, 2, 5): e = V((x - .10 if i < 5 else x + .12, s * .990, .885)); c = b + V((0, s * .010, .03)); m_ = c.lerp(e, .52); p.cyl(c, m_, .026, n=9, zone='steel'); p.cyl(m_ - (e - c) * .03, e, .043, n=11); p.cyl(e - V((0, s * .06, 0)), e + V((0, s * .035, 0)), .040, n=10)
            p.box((x + .02, s * .955, .90), (.10, .06, .10), bev=.008) if i in (3, 4) else None
        for x, z in RO:
            for a, b in ((.040, .148), (-.148, -.040)): p.rev([(0, .085), (.0, RR), (b - a, RR), (b - a, .085), (b - a - .012, .050), (b - a - .012, 0)] if 0 else [(0, 0), (0, RR), (b - a, RR), (b - a, .070), (b - a - .015, .050), (b - a - .015, 0)], (x, s * (TY + a) if s > 0 else -(TY + a), z), (0, s, 0), n=20)
            p.cyl((x, s * .93, z), (x, s * (TY + .10), z), .034, n=10); p.box((x, s * .950, z - .025), (.13, .05, .13), bev=.010)
        x, z, _ = ID; p.cyl((x, s * .90, z), (x, s * (TY + .05), z), .055, n=12); p.hull([(x + a, s * y, z + b) for a, b in ((-.07, -.07), (.07, .07), (-.07, .07), (.42, -.10), (.42, .06)) for y in (.925, .985)], bev=.010); p.cyl((x + .05, s * 1.0, z + .0), (x + .62, s * 1.0, z - .09), .045, n=12)
        x, z, _ = SP; p.cyl((x, s * .94, z), (x, s * (TY - .19), z), .215, n=24, bev=.010)


def wheel_r(k):
    """Радиус качения относительно линии пальцев; у звёздочки такой, чтобы зуб приходился ровно на звено."""
    return RW + IN if k[0] == 'RoadWheel' else ID[2] + IN if k[0] == 'Idler' else 11 * pitch() / (2 * math.pi)


def pitch(q=[]):
    if not q: q.append(Belt().pitch)
    return q[0]


def wheel_m(k, s, d=0.):
    """Место колеса k = ('RoadWheel', i) | ('Sprocket', 0) | ('Idler', 0), s борт, d пройденный путь гусеницы в метрах (вперёд плюс)."""
    n, i = k; x, z = (AX[i], HW) if n == 'RoadWheel' else SP[:2] if n == 'Sprocket' else ID[:2]; return M.Translation((x, s * TY, z)) @ M.Rotation(0 if s > 0 else math.pi, 4, 'Z') @ M.Rotation((d / wheel_r(k) + .4 * i + (0 if s > 0 else .2)) * s, 4, 'Y')


KINDS = [('RoadWheel', i) for i in range(6)] + [('Sprocket', 0), ('Idler', 0)]
nm = lambda k, s: f'{k[0]}_{"L" if s > 0 else "R"}' + (str(k[1] + 1) if k[0] == 'RoadWheel' else '')


def track(src, name, s, shift=0.):
    """Гусеница одной сеткой из звена src (объект с готовой развёрткой или без неё)."""
    import numpy as np
    B = Belt(); me = src.data; me.calc_loop_triangles(); nv, nl, npo = len(me.vertices), len(me.loops), len(me.polygons); v = np.empty(nv * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); li = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', li); ls = np.empty(npo, 'i4'); me.polygons.foreach_get('loop_start', ls); lt = np.empty(npo, 'i4'); me.polygons.foreach_get('loop_total', lt); cn = np.empty(nl * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    F = B.frames(s, shift); vv, nn = [], []
    for m in F: m = np.array(m); vv.append(v * (B.pitch / STEP, 1, 1) @ m[:3, :3].T + m[:3, 3]); nn.append(cn @ m[:3, :3].T)
    q = bpy.data.meshes.new(name); K = len(F); q.vertices.add(nv * K); q.vertices.foreach_set('co', np.concatenate(vv).astype('f4').ravel()); q.loops.add(nl * K); q.loops.foreach_set('vertex_index', np.concatenate([li + i * nv for i in range(K)])); q.polygons.add(npo * K); q.polygons.foreach_set('loop_start', np.concatenate([ls + i * nl for i in range(K)])); q.polygons.foreach_set('loop_total', np.tile(lt, K))
    if me.uv_layers: u = np.empty(nl * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', u); q.uv_layers.new(name='UVMap').data.foreach_set('uv', np.tile(u, K))
    if 'zone' in me.attributes: z = np.empty(npo, 'i4'); me.attributes['zone'].data.foreach_get('value', z); q.attributes.new('zone', 'INT', 'FACE').data.foreach_set('value', np.tile(z, K))
    q.update(); q.validate(); q.polygons.foreach_set('use_smooth', np.ones(npo * K, bool)); q.normals_split_custom_set(np.concatenate(nn)); [q.materials.append(x) for x in me.materials]; return bpy.data.objects.new(name, q)


def place(o):
    """Копии колёс и гусеницы."""
    C = bpy.data.collections['Model']
    for k in KINDS:
        for s in (1, -1):
            for q in ('', '_hi'):
                if k[0] + q in o: x = o[k[0] + q].copy(); x.name = nm(k, s) + q; C.objects.link(x); x.parent = None; x.matrix_basis = wheel_m(k, s); o[x.name] = x
    for s in (1, -1):
        n = 'Track_' + ('L' if s > 0 else 'R'); x = track(o['Link'], n, s); C.objects.link(x); o[n] = x
    for b in ('RoadWheel', 'Sprocket', 'Idler', 'Link'):
        for q in (b, b + '_hi'):
            if q in o: bpy.data.objects.remove(o.pop(q))


SHOTS = {'wl': ((1.6, 5.6, 1.1), (-1.0, 1.2, .6), 44), 'wr': ((-6.9, 3.6, 1.0), (-4.3, 1.1, .7), 44), 'wf': ((3.2, 2.7, .9), (.6, 1.0, .6), 44)}
def parts():
    f = lib.FINE; lib.FINE = 2.4; road(); sprocket(); idler(); link(); under(); lib.FINE = f
def build(): parts()
