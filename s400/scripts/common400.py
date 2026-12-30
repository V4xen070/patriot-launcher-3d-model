"""Общее для машин С-400: библиотека форм от С-300, зеркальная сборка бортов, колёса."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../s300/scripts'))
from lib import *
import lib
from cab import face, cham, shrink, headlight, turn, lamp, flute
from wheels import Surf, slab


def both(parts, fn):
    """Повторяет fn для левого и правого борта: правый получается зеркалом через ось машины."""
    for s in (1, -1):
        for p in parts: p.xf = M.Diagonal((1, s, 1, 1))
        fn(s)
    for p in parts: p.xf = M.Identity(4)


def ring(p, prof, n, zone):
    """Тело вращения вокруг оси Y с точным числом граней (без упрощения)."""
    bm = bmesh.new(); G = [[bm.verts.new((r * math.sin(2 * math.pi * i / n), a, r * math.cos(2 * math.pi * i / n))) for i in range(n)] if r > 1e-6 else [bm.verts.new((0, a, 0))] for a, r in prof]
    for P, Q in zip(G, G[1:]):
        for i in range(n): f = list(dict.fromkeys([P[i % len(P)], P[(i + 1) % n % len(P)], Q[(i + 1) % n % len(Q)], Q[i % len(Q)]])); len(f) > 2 and bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update(); q = max(bm.faces, key=lambda f: f.calc_center_median().length)
    if q.normal.dot(q.calc_center_median()) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    p._take(bm, zone, False)


def block(p, sf, s, Q, h, inset=.88):
    """Шашка протектора по контуру Q = [(длина по профилю со знаком стороны, угол)], высота h."""
    bm = bmesh.new(); c = [sum(q[i] for q in Q) / len(Q) for i in (0, 1)]
    def P(l, a, e): q, n = sf.at(abs(l)); g = 1 if l >= 0 else -1; q = q + n * e; return bm.verts.new((q.y * math.sin(a), s * g * q.x, q.y * math.cos(a)))
    lo = [P(l, a, -.005) for l, a in Q]; hi = [P(c[0] + (l - c[0]) * inset, c[1] + (a - c[1]) * inset, h) for l, a in Q]; n = len(Q)
    bm.faces.new(hi); [bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i])) for i in range(n)]
    bm.normal_update(); f = bm.faces[:][0]; q, nn = sf.at(abs(c[0])); d = V((nn.y * math.sin(c[1]), s * nn.x * (1 if c[0] >= 0 else -1), nn.y * math.cos(c[1])))
    if f.normal.dot(d) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    p._take(bm, 'rubber', False)


def dome(p, R, k, y, n, r, h, zone='steel', phase=.5, seg=5):
    """n гаек на окружности k, лицом по +Y."""
    for i in range(n):
        t = 2 * math.pi * (i + phase) / n; u = V((math.cos(t), 0, math.sin(t))) * k; bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r * .75, depth=h)
        bm.transform(M.Translation(u + V((0, y + h / 2, 0))) @ M.Rotation(-math.pi / 2, 4, 'X')); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y < -.5], context='FACES'); p._take(bm, zone, False)


def wheel(name, R, W, rr, N, hub, spare=False, seg=36, mat='M_wheel'):
    """Колесо с направленным рисунком: средний ромб, косая шашка, плечевая с заходом на боковину; hub рисует диск."""
    w = W / 2; k = R - rr; da = 2 * math.pi / N; p = Part(name, mat); up = (R - .675) + .675
    half = [(0, R - .030), (w * .52, R - .040), (w * .90, R - .088), (w, R - .16), (w * .99, rr + k * .34), (w * .86, rr + k * .09), (w * .74, rr - .010)]
    ring(p, [(-y, r) for y, r in reversed(half)] + half[1:], seg, 'rubber')
    sf = Surf([(0, R - .029), (w * .30, R - .032), (w * .55, R - .042), (w * .75, R - .060), (w * .90, R - .088), (w * .985, R - .125), (w, R - .17), (w * .99, rr + k * .34)]); u = w / .275
    for j in range(N):
        a = j * da; block(p, sf, 1, [(-.047 * u, a - .10 * da), (0, a - .40 * da), (.047 * u, a - .10 * da), (.047 * u, a + .30 * da), (0, a + .02 * da), (-.047 * u, a + .30 * da)], .030)
        for s in (1, -1):
            b = a + .33 * da
            block(p, sf, s, [(.060 * u, b - .28 * da), (.148 * u, b + .06 * da), (.148 * u, b + .62 * da), (.060 * u, b + .30 * da)], .031)
            c = b + .62 * da; q = [(.160 * u, c - .52 * da), (.250 * u, c - .24 * da), (.250 * u, c + .22 * da), (.160 * u, c + .02 * da)]; block(p, sf, s, q, .030, .92)
            block(p, sf, s, [(.254 * u, c - .20 * da), (.345 * u, c - .14 * da), (.345 * u, c + .12 * da), (.254 * u, c + .18 * da)], .016, .86)
    if not lib.LITE:                                                                                          # боковина: кольца и штрихи только в рельеф
        for r, y in ((rr + .03, .87), (rr + k * .22, .945), (rr + k * .36, .995)):
            for s in (1, -1): p.rev([(-.008, r - .006), (.0035, r - .004), (.0035, r + .004), (-.008, r + .006)], (0, s * w * y, 0), (0, s, 0), n=60, zone='rubber', hi=True)
        for j in range(120):
            t = 2 * math.pi * j / 120; q0, q1 = V((w * .925, rr + k * .17)), V((w * .990, rr + k * .33)); [p.pipe([(q0.y * math.sin(t), s * (q0.x + .001), q0.y * math.cos(t)), (q1.y * math.sin(t), s * (q1.x + .002), q1.y * math.cos(t))], .0022, n=4, zone='rubber', hi=True) for s in (1, -1)]
    hub(p, W, rr, spare); return p


def hub_baz(p, W, rr, spare):
    """Диск БАЗ: разъёмный обод, глубокая чаша, десять гаек, ступица и трубка подкачки. Запаска: пустой обод."""
    y = W / 2 * .74; Zp = 'paint'
    if spare:
        ring(p, [(y, rr - .012), (y + .020, rr + .012), (y + .024, rr - .014), (y - .01, rr - .030), (-.10, rr - .045), (-.13, rr - .075), (-.13, .12), (-.10, 0)], 28, Zp); ring(p, [(-y, rr - .012), (-y - .012, rr), (-.13, rr - .06), (-.12, 0)], 18, Zp); return
    ring(p, [(y, rr - .012), (y + .020, rr + .012), (y + .024, rr - .014), (y + .002, rr - .032), (.115, rr - .045), (.100, rr - .075), (.104, .175), (.125, .150), (.150, .118), (.162, .112), (.166, .045), (.196, .038), (.200, 0)], 28, Zp)
    ring(p, [(-y, rr - .012), (-y - .012, rr), (-.12, rr - .05), (-.15, .15), (-.20, .12), (-.20, 0)], 18, 'dark')
    dome(p, 0, .200, .100, 10, .016, .030, 'steel', .5); dome(p, 0, .088, .160, 8, .011, .016, 'steel', .2)
    p.pipe([(0, .196, 0), (.02, .205, -.05), (.02, .195, -.17), (.02, .175, -.235)], .013, n=6, zone='dark'); p.box((.02, .172, -.243), (.05, .035, .036), bev=.004, zone='dark')
    for i in range(12): t = 2 * math.pi * (i + .5) / 12; p.bolt((math.sin(t) * (rr - .012), y + .018, math.cos(t) * (rr - .012)), (0, 1, 0), r=.007, h=.006, zone='steel')


def grate(p, m, x0, x1, y0, y1, nx, ny, r=.0066, zone='paint', z=.02):
    """Решётка перед фарами или радиатором."""
    for i in range(nx): u = x0 + (x1 - x0) * i / max(1, nx - 1); p.pipe([m @ V((u, y0, z)), m @ V((u, y1, z))], r, n=5, zone=zone)
    for i in range(ny): v = y0 + (y1 - y0) * i / max(1, ny - 1); p.pipe([m @ V((x0, v, z)), m @ V((x1, v, z))], r, n=5, zone=zone)


def strip(p, path, y0, y1, t=.02, zone='paint'):
    """Крыло-полоса: ломаная path (x, z) толщиной t между y0 и y1."""
    n = len(path); out = []
    for i in range(n):
        a, b, c = V(path[max(i - 1, 0)]), V(path[i]), V(path[min(i + 1, n - 1)]); d = ((b - a).normalized() if i else V((0, 0))) + ((c - b).normalized() if i < n - 1 else V((0, 0))); d.normalize(); e = V((-d.y, d.x)); k = t / max(.5, abs(e.dot(V((-(c - b).y, (c - b).x)).normalized()))) if 0 < i < n - 1 else t; out.append(tuple(b + e * k))
    p.prism(list(path) + out[::-1], 'y', y0, y1, bev=0, zone=zone)


def cap(p, c, r, d=(0, 0, 1), h=.05, zone='paint', n=16):
    """Горловина бака с крышкой."""
    p.rev([(-.01, r * 1.25), (.012, r * 1.25), (.014, r), (h, r), (h + .012, r * .82), (h + .014, 0)], c, d, n=n, zone=zone)


def oval(p, m, w, h, t=.008, zone='paint'):
    p.prism(rrect(-w / 2, -h / 2, w / 2, h / 2, min(w, h) * .3), 'z', -.004, t, bev=.003, zone=zone, xf=m)
