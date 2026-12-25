"""Колёса: МАЗ-543 (1500x600) и КрАЗ/полуприцеп (1300x530). Протектор вылеплен, а не нарисован."""
from lib import *


def tyre(p, R, W, rr, n=60):
    w = W / 2; k = (R - rr)
    pr = [(-w * .74, rr - .012), (-w * .80, rr + .01), (-w * .86, rr + .03), (-w * .97, rr + k * .30), (-w, rr + k * .52), (-w * .985, rr + k * .70), (-w * .93, R - .075), (-w * .86, R - .050), (-w * .45, R - .036), (0, R - .032)]
    pr += [(-a, r) for a, r in reversed(pr[:-1])]
    p.rev(pr, (0, 0, 0), (0, 1, 0), n=n, zone='rubber')
    for a in (rr + .045, rr + k * .40, rr + k * .47):                    # кольца на боковине
        for s in (1, -1):
            y = w * (.90 if a < rr + .1 else .985); p.rev([(-.006, a - .008), (.003, a - .006), (.003, a + .006), (-.006, a + .008)], (0, s * y, 0), (0, s, 0), n=n, zone='rubber', hi=True)


def lugs_maz(p, R, W, n=26):
    """Крупная ёлка: длинные косые грунтозацепы с заходом на плечо."""
    w = W / 2
    for i in range(n):
        for s in (1, -1):
            a = 2 * math.pi * (i + (.5 if s > 0 else 0)) / n; q = 2 * math.pi / n
            _lug(p, R, [(s * .02, a + q * .02), (s * .02, a + q * .40), (s * w * .52, a - q * .12 + q * .40), (s * w * .52, a - q * .12 - q * .04)], .034)
            _lug(p, R, [(s * w * .56, a - q * .16), (s * w * .56, a + q * .30), (s * w * .93, a + q * .16), (s * w * .93, a - q * .34)], .042, shoulder=s * w)


def lugs_kraz(p, R, W, n=22):
    w = W / 2
    for i in range(n):
        for s in (1, -1):
            a = 2 * math.pi * (i + (.5 if s > 0 else 0)) / n; q = 2 * math.pi / n
            _lug(p, R, [(-s * .015, a + q * .26), (-s * .015, a + q * .62), (s * w * .60, a + q * .24), (s * w * .60, a - q * .18)], .036)
            _lug(p, R, [(s * w * .64, a - q * .22), (s * w * .64, a + q * .26), (s * w * .95, a + q * .20), (s * w * .95, a - q * .30)], .046, shoulder=s * w)


def _lug(p, R, quad, h, shoulder=None):
    """Блок протектора: четыре угла (y, угол) на окружности."""
    def P(y, a, r): return (r * math.sin(a), y, r * math.cos(a))
    w = abs(shoulder) if shoulder else 1; crown = lambda y: R - .022 * (abs(y) / .3) ** 2
    bm = bmesh.new(); c = sum(q[0] for q in quad) / 4, sum(q[1] for q in quad) / 4
    lo = [bm.verts.new(P(y, a, crown(y) - h - .006)) for y, a in quad]
    hi = [bm.verts.new(P(c[0] + (y - c[0]) * .90, c[1] + (a - c[1]) * .90, crown(y))) for y, a in quad]
    if shoulder:                                                      # плечевой блок спускается на боковину
        dn = [bm.verts.new(P(shoulder * 1.0, a, R - .135)) for y, a in quad[2:]]
        up = [bm.verts.new(P(shoulder * 1.035, c[1] + (a - c[1]) * .9, R - .055)) for y, a in quad[2:]]
        bm.faces.new((hi[2], up[0], up[1], hi[3])); bm.faces.new((up[0], dn[0], dn[1], up[1])); bm.faces.new((hi[2], lo[2], dn[0], up[0])); bm.faces.new((hi[3], up[1], dn[1], lo[3]))
        E = [(0, 1), (1, 2), (3, 0)]
    else: E = [(0, 1), (1, 2), (2, 3), (3, 0)]
    bm.faces.new(hi)
    for i, j in E: bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if sum(f.normal.dot(f.calc_center_median() - V((0, c[0] * .6, 0))) for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    p._take(bm, 'rubber', False)


class Surf:
    """Поверхность шины как функция длины профиля: блоки протектора ложатся и на беговую дорожку, и на плечо, и на боковину."""
    def __init__(s, half):
        s.P = [V(q) for q in half]; s.L = [0]
        for p, q in zip(s.P, s.P[1:]): s.L.append(s.L[-1] + (q - p).length)
        s.T = [((s.P[min(i + 1, len(s.P) - 1)] - p).normalized() + (p - s.P[max(i - 1, 0)]).normalized()).normalized() for i, p in enumerate(s.P)]
    def at(s, l):
        l = max(0, min(l, s.L[-1])); i = next(k for k in range(1, len(s.L)) if l <= s.L[k] + 1e-9); f = (l - s.L[i - 1]) / (s.L[i] - s.L[i - 1]); p = s.P[i - 1].lerp(s.P[i], f); t = s.T[i - 1].lerp(s.T[i], f).normalized(); return p, V((-t.y, t.x)) if -t.y * p.x + t.x * p.y > 0 else V((t.y, -t.x))


def slab(p, sf, s, L, A, W, h, inset=.007, seg=1):
    """Шашка вдоль ребра: L = (начало, конец) по профилю, A = углы оси шашки на концах, W = полуширины (рад), h = высоты."""
    bm = bmesh.new(); G = []
    def pt(l, a, e): q, n = sf.at(l); q = q + n * e; return bm.verts.new((q.y * math.sin(a), s * q.x, q.y * math.cos(a)))
    for i in range(seg + 1):
        f = i / seg; l = L[0] + (L[1] - L[0]) * f; a = A[0] + (A[1] - A[0]) * f; w = W[0] + (W[1] - W[0]) * f; hh = h[0] + (h[1] - h[0]) * f; r = sf.at(l)[0].y; lt = l + inset * (1 - 2 * f); wt = w - inset / r
        G.append((pt(l, a - w, -.006), pt(lt, a - wt, hh), pt(lt, a + wt, hh), pt(l, a + w, -.006)))
    for P, Q in zip(G, G[1:]): [bm.faces.new((P[k], P[k + 1], Q[k + 1], Q[k])) for k in range(3)]
    bm.faces.new(G[0][::-1]); bm.faces.new(G[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.faces.ensure_lookup_table(); f = bm.faces[1]; c = f.calc_center_median(); q, n = sf.at(sum(L) / 2); o = V((n.y * c.x, s * n.x * .7, n.y * c.z))
    if f.normal.dot(V((c.x, 0, c.z)).normalized() * n.y + V((0, s * n.x, 0))) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    p._take(bm, 'rubber', False)


def wheel_maz(name='Wheel'):
    """ВИ-203 на диске МАЗ-543: форма по крупному снимку 5П85С."""
    R, W, rr = .75, .62, .365; w = W / 2; k = R - rr; N = 22; da = 2 * math.pi / N
    prof = [(0, R - .032), (w * .30, R - .035), (w * .55, R - .046), (w * .75, R - .070), (w * .90, R - .108), (w * .985, R - .155), (w, R - .205)]
    side = [(w * .985, rr + k * .33), (w * .93, rr + k * .20), (w * .84, rr + k * .085), (w * .78, rr + .010), (w * .72, rr - .012)]
    p = Part(name, 'M_wheel'); half = prof + side
    p.rev([(-y, r) for y, r in reversed(half)] + half[1:], (0, 0, 0), (0, 1, 0), n=66, zone='rubber')
    sf = Surf(half); ds = w * .165
    # центр: ромбы
    for i in range(-3, 4):
        for j in range(N):
            y, a = i * ds, (j + (i % 2) / 2) * da; bm = bmesh.new(); lo, hi = [], []
            for yy, aa in ((y - ds, a), (y, a + da / 2), (y + ds, a), (y, a - da / 2)):
                f, g = 1 - .115, 1 - .20; q = lambda f, e: (lambda yq, aq: (lambda r: bm.verts.new((r * math.sin(aq), yq, r * math.cos(aq))))(sf.at(abs(yq))[0].y + e))(y + (yy - y) * f, a + (aa - a) * f); lo.append(q(f, -.008)); hi.append(q(g, .032))
            bm.faces.new(hi); [bm.faces.new((lo[t], lo[(t + 1) % 4], hi[(t + 1) % 4], hi[t])) for t in range(4)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.faces.ensure_lookup_table()
            if bm.faces[0].normal.dot(V((math.sin(a), 0, math.cos(a)))) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            p._take(bm, 'rubber', False)
    # рёбра: две шашки на дорожке, плечевая с заходом за край, отдельная шашка на боковине
    T = lambda l: [t0 + (t1 - t0) * (l - l0) / (l1 - l0) for (l0, t0), (l1, t1) in zip(C, C[1:]) if l0 <= l <= l1 + 1e-9][0]
    C = [(.150, 0), (.205, .34), (.252, .54), (.300, .66), (.360, .72), (.450, .74)]
    for s in (1, -1):
        for j in range(N):
            a0 = (j + .5 + (.5 if s < 0 else 0)) * da
            for (l0, l1), (w0, w1), (h0, h1), g in (((.156, .206), (.24, .27), (.031, .032), 1), ((.211, .262), (.27, .28), (.032, .032), 1), ((.267, .338), (.28, .27), (.032, .026), 2), ((.348, .402), (.235, .225), (.015, .011), 1)):
                slab(p, sf, s, (l0, l1), (a0 + T(l0) * da, a0 + T(l1) * da), (w0 * da, w1 * da), (h0, h1), .006, g)
    # боковина: кольца и радиальные штрихи только в рельеф
    for a, y in ((rr + .024, .815), (rr + k * .155, .895), (rr + k * .36, .990), (rr + k * .385, .992)):
        for s in (1, -1): p.rev([(-.008, a - .006), (.0035, a - .004), (.0035, a + .004), (-.008, a + .006)], (0, s * w * y, 0), (0, s, 0), n=66, zone='rubber', hi=True)
    for j in range(96):
        t = 2 * math.pi * j / 96; q0, q1 = V((w * .905, rr + k * .165)), V((w * .982, rr + k * .325)); [p.pipe([(q0.y * math.sin(t), s * (q0.x + .001), q0.y * math.cos(t)), (q1.y * math.sin(t), s * (q1.x + .002), q1.y * math.cos(t))], .0030, n=4, zone='rubber', hi=True) for s in (1, -1)]
    # диск: разъёмный обод с рисками, глубокая чаша, 20 гаек, широкий барабан редуктора
    h = Part(name.replace('Wheel', 'Hub'), 'M_wheel', name); a, d, D = (0, 0, 0), (0, 1, 0), 'dark'
    h.rev([(.200, rr - .004), (.236, rr + .012), (.246, rr + .006), (.248, rr - .010), (.240, rr - .020), (.232, rr - .026), (.236, rr - .033), (.232, rr - .046), (.214, rr - .056), (.150, rr - .062), (.128, .292), (.122, .284), (.120, .240), (.128, .228), (.150, .222), (.156, .212), (.222, .207), (.236, .198), (.240, .186), (.240, .150), (.246, .146), (.247, .128), (.242, .124), (.242, .102), (.256, .096), (.258, .050), (.258, 0)], a, d, n=48, zone=D)
    h.rev([(-.200, rr - .004), (-.238, rr + .008), (-.236, rr - .018), (-.12, .322), (-.10, .20), (-.13, .14), (-.13, 0)], a, d, n=32, zone=D)
    for i in range(12): t = 2 * math.pi * (i + .3) / 12; u = V((math.sin(t), 0, math.cos(t))); h.pipe([u * (rr + .006) + V((0, .2475, 0)), u * (rr - .018) + V((0, .243, 0))], .0035, n=4, zone=D, hi=True)
    for i in range(20):                                                 # гайки на шпильках
        t = 2 * math.pi * (i + .5) / 20; u = V((math.cos(t), 0, math.sin(t))) * .266; h.cyl(u + V((0, .116, 0)), u + V((0, .146, 0)), .0165, n=6, zone='steel'); h.cyl(u + V((0, .144, 0)), u + V((0, .160, 0)), .009, n=6, zone='steel')
    for i in range(16): t = 2 * math.pi * i / 16; u = V((math.cos(t), 0, math.sin(t))) * .222; h.bolt(u + V((0, .150, 0)), (0, 1, 0), r=.010, h=.010, zone='steel')
    for i in range(12): t = 2 * math.pi * i / 12; u = V((math.cos(t), 0, math.sin(t))) * .168; h.bolt(u + V((0, .240, 0)), (0, 1, 0), r=.0085, h=.007, zone=D)
    # центральный узел подкачки: крышка с болтами, штуцер, кран, шланг к ободу
    for i in range(6): t = 2 * math.pi * i / 6 + .3; u = V((math.cos(t), 0, math.sin(t))) * .076; h.cyl(u + V((0, .255, 0)), u + V((0, .267, 0)), .010, n=6, zone='steel')
    h.rev([(.256, .046), (.262, .046), (.268, .040), (.268, .026), (.286, .024), (.290, .018), (.292, 0)], a, d, n=18, zone=D, out=True); h.cyl((0, .290, 0), (0, .300, 0), .011, n=8, zone='red')
    h.pipe([(.012, .280, .010), (.055, .282, .048), (.110, .268, .096), (.142, .256, .124), (.170, .200, .149), (.196, .158, .172)], .0062, n=6, zone='rubber', smooth=1); h.cyl((.048, .282, .042), (.068, .279, .060), .011, n=8, zone='brass'); h.box((.200, .150, .175), (.030, .030, .030), bev=.005, zone='steel', rot=M.Rotation(-.72, 3, 'Y')); h.cyl((.200, .165, .175), (.200, .185, .175), .008, n=6, zone='red')
    return p


def wheel_kraz(name='Wheel'):
    R, W, rr = .64, .50, .275
    p = Part(name, 'M_wheel'); tyre(p, R, W, rr, n=54); lugs_kraz(p, R, W)
    h = Part(name.replace('Wheel', 'Hub'), 'M_wheel', name); a, d = (0, 0, 0), (0, 1, 0)
    h.rev([(.215, rr + .012), (.228, rr + .006), (.228, rr - .010), (.195, rr - .022), (.17, .245), (.06, .238), (.045, .225), (.03, .20), (.03, .140), (.05, .128), (.15, .118), (.17, .105), (.176, .07), (.19, .062), (.192, 0)], a, d, n=36)
    h.rev([(-.215, rr + .012), (-.228, rr + .004), (-.22, rr - .014), (-.08, .24), (-.06, 0)], a, d, n=28)
    for i in range(10):
        t = 2 * math.pi * i / 10; c, s = math.cos(t), math.sin(t); h.cyl((.17 * c, .028, .17 * s), (.17 * c, .062, .17 * s), .018, n=6, zone='steel')
    for i in range(8):
        t = 2 * math.pi * (i + .5) / 8; c, s = math.cos(t), math.sin(t); h.bolt((.092 * c, .170, .092 * s), (0, 1, 0), r=.010, h=.010)
    return p


def wheel_lite(name='Wheel'):
    """Лёгкое колесо одной деталью: протектор вылеплен крупными шашками, чаша диска глубокая, гайки и риски в карте нормалей."""
    R, W, rr = .75, .62, .365; w = W / 2; k = R - rr; N = 22; da = 2 * math.pi / N; p = Part(name, 'M_wheel'); n = 44
    half = [(0, R - .033), (w * .55, R - .046), (w * .90, R - .108), (w, R - .195), (w * .985, rr + k * .33), (w * .84, rr + k * .085), (w * .72, rr - .012)]
    def ring(prof, n, zone):
        bm = bmesh.new(); G = [[bm.verts.new((r * math.sin(2 * math.pi * i / n), a, r * math.cos(2 * math.pi * i / n))) for i in range(n)] if r > 1e-6 else [bm.verts.new((0, a, 0))] for a, r in prof]
        for P, Q in zip(G, G[1:]):
            for i in range(n): f = list(dict.fromkeys([P[i % len(P)], P[(i + 1) % n % len(P)], Q[(i + 1) % n % len(Q)], Q[i % len(Q)]])); len(f) > 2 and bm.faces.new(f)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update(); q = max(bm.faces, key=lambda f: f.calc_center_median().length); c = q.calc_center_median()
        if q.normal.dot(c) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        p._take(bm, zone, False)
    ring([(-y, r) for y, r in reversed(half)] + half[1:], n, 'rubber'); sf = Surf([(0, R - .032), (w * .30, R - .035), (w * .55, R - .046), (w * .75, R - .070), (w * .90, R - .108), (w * .985, R - .155), (w, R - .205), (w * .985, rr + k * .33)]); ds = w * .165
    for i in range(-2, 3, 1):                                                                                 # центр: ромбы
        for j in range(N):
            y, a = i * ds, (j + (i % 2) / 2) * da; bm = bmesh.new(); lo, hi = [], []
            for yy, aa in ((y - ds, a), (y, a + da / 2), (y + ds, a), (y, a - da / 2)):
                q = lambda f, e: (lambda yq, aq: (lambda r: bm.verts.new((r * math.sin(aq), yq, r * math.cos(aq))))(sf.at(abs(yq))[0].y + e))(y + (yy - y) * f, a + (aa - a) * f); lo.append(q(.90, -.004)); hi.append(q(.78, .031))
            bm.faces.new(hi); [bm.faces.new((lo[t], lo[(t + 1) % 4], hi[(t + 1) % 4], hi[t])) for t in range(4)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.faces.ensure_lookup_table()
            if bm.faces[0].normal.dot(V((math.sin(a), 0, math.cos(a)))) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            p._take(bm, 'rubber', False)
    T = lambda l: [t0 + (t1 - t0) * (l - l0) / (l1 - l0) for (l0, t0), (l1, t1) in zip(C, C[1:]) if l0 <= l <= l1 + 1e-9][0]
    C = [(.150, 0), (.205, .34), (.252, .54), (.300, .66), (.360, .72), (.450, .74)]
    for s in (1, -1):
        for j in range(N):
            a0 = (j + .5 + (.5 if s < 0 else 0)) * da
            for (l0, l1), (w0, w1), (h0, h1), g in (((.156, .206), (.24, .27), (.031, .032), 1), ((.211, .262), (.27, .28), (.032, .032), 1), ((.267, .338), (.28, .27), (.032, .026), 2)):
                slab(p, sf, s, (l0, l1), (a0 + T(l0) * da, a0 + T(l1) * da), (w0 * da, w1 * da), (h0, h1), .006, g)
    for q in (.200,): ring([(q, rr - .010), (.246, rr + .006), (.240, rr - .020), (.232, rr - .046), (.150, rr - .062), (.124, .290), (.122, .236), (.156, .212), (.236, .200), (.246, .146), (.242, .102), (.257, .092), (.260, .046), (.284, .026), (.291, 0)], 26, 'dark')
    ring([(-.205, rr - .010), (-.236, rr), (-.11, .30), (-.13, 0)], 18, 'dark')
    for i in range(20): t = 2 * math.pi * (i + .5) / 20; u = V((math.cos(t), 0, math.sin(t))) * .266; bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=.0165, radius2=.012, depth=.034); bm.transform(M.Translation(u + V((0, .137, 0))) @ M.Rotation(-math.pi / 2, 4, 'X')); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y < -.5], context='FACES'); p._take(bm, 'steel', False)
    return p
