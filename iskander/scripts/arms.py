"""Стрелы пусковой «Искандер»: балка, гидроцилиндр, хомуты; ракета версии М и контейнер версии К. Внешний вид по фотографиям, размеры художественные.
Местные оси груза: u вдоль ракеты к носу, h вверх в походном положении; ноль на шарнире стрелы."""
from tel import *
import tel
from boom400 import rv

HM = DZ                                                                   # ось груза над шарниром
DK, LK, RK = .25, 7.30, .285                                              # контейнер К: донце, длина, радиус
LM, RM = 7.25, .46                                                        # ракета М: длина и радиус корпуса
BAND = (DX + 1.06, DX + 3.40)                                             # хомуты ракеты
NOSE = [(0, .004), (.012, .016), (.06, .048), (.13, .082), (.25, .130), (.40, .175), (.56, .213), (.74, .248), (.752, .250), (1.17, .279), (1.80, .322), (2.40, .362), (2.95, .400), (3.18, .418), (3.50, .438), (3.80, .452), (4.05, RM)]


def at(s, u, h=0., y=0.): return V((P.x + u, s * YA + y, P.z + h))


def rod(s, n):
    """Гидроцилиндр: корпус на полу отсека, шток с защитной трубой упирается в проушину стрелы."""
    b, a = V((B.x, s * YA, B.z)), V((A.x, s * YA, A.z)); d = (a - b).normalized(); L = (a - b).length; w = V((0, 1, 0)); q = Part('Cyl_' + n, 'M_arm', 'Hull', b); r = Part('Rod_' + n, 'M_arm', 'Arm_' + n, a)
    q.cyl(b, b + d * (L - .19), .066, n=16, bev=.006); q.cyl(b + d * (L - .25), b + d * (L - .16), .080, n=16, bev=.008); q.cyl(b + d * .10, b + d * .17, .076, n=16, bev=.006); q.cyl(b - w * .088, b + w * .088, .062, n=14, zone='steel'); q.cyl(b - w * .055, b + w * .055, .085, n=16, bev=.008)
    e = d.cross(w); q.pipe([b + d * .22 + e * .07, b + d * .24 + e * .115, b + d * (L - .32) + e * .115, b + d * (L - .28) + e * .07], .012, n=5, zone='steel')
    for t in (.45, .95): q.box(b + d * t + e * .095, (.05, .04, .05), bev=0, zone='steel', rot=d.to_track_quat('X', 'Z').to_matrix())
    r.cyl(a - d * 1.66, a, .043, n=14, zone='chrome'); r.cyl(a - w * .050, a + w * .050, .072, n=16, bev=.008); r.cyl(a - w * .098, a + w * .098, .034, n=10, zone='steel'); r.cyl(a - d * .02 - e * .10, a - d * 1.45 - e * .10, .034, n=10, bev=.004); r.box(a - d * .06 - e * .055, (.09, .06, .12), bev=.008, rot=d.to_track_quat('X', 'Z').to_matrix()); r.box(a - d * 1.42 - e * .055, (.07, .05, .11), bev=.008, rot=d.to_track_quat('X', 'Z').to_matrix())


def beam(s, n, k):
    """Балка стрелы. k: 'm' – под хомуты ракеты, 'k' – короче и выше, под ложементы контейнера."""
    p = Part('Arm_' + n, 'M_arm', 'Hull', at(s, 0)); m = M.Translation(at(s, 0)); X = lambda pts, y0, y1, **e: p.prism(pts, 'y', y0, y1, xf=m, **e); K = k == 'k'; top, U1 = (.33, 4.22) if K else (.235, 4.02); w = .155 if K else .135
    p.cyl(at(s, 0, 0, -.20), at(s, 0, 0, .20), .075, n=18, bev=.006); p.cyl(at(s, 0, 0, -.245), at(s, 0, 0, .245), .045, n=12, zone='steel')
    for y in (-.165, .140): X([(-.085, -.05), (-.05, -.09), (.35, -.085), (1.05, -.035), (1.05, top - .02), (.42, top - .02), (-.05, .085), (-.085, .05)], y, y + .025, bev=.005)
    X([(.16, -.030), (U1 - .55, .0), (U1 - .05, .045), (U1, .09), (U1, top), (.30, top), (.16, .08)], -w, w, bev=.012)
    X([(.60, top - .004), (U1 - .12, top - .004), (U1 - .12, top + .014), (.60, top + .014)], -w - .035, w + .035, bev=.004)                                   # верхняя полка балки
    X([(1.0, -.026), (U1 - .55, -.004), (U1 - .55, .012), (1.0, -.012)], -w - .035, w + .035, bev=0)
    ax, ah = A.x - P.x, A.z - P.z
    for y in (-.085, .060): X([(ax - .62, .0), (ax - .16, ah - .02), (ax - .06, ah - .085), (ax + .06, ah - .085), (ax + .11, ah + .02), (ax + .30, .0)], y, y + .025, bev=.005)
    X([(ax - .50, .0), (ax - .22, ah + .07), (ax - .20, ah + .09), (ax - .44, .0)], -.085, .085, bev=0); X([(ax + .14, ah + .08), (ax + .16, ah + .08), (ax + .28, .0), (ax + .26, .0)], -.085, .085, bev=0)
    for sg in (1, -1):                                                                                                                                          # трубопроводы, кабель, коробки вдоль балки
        y = sg * (w + .022); a = lambda u, h, dy=0.: at(s, u, h, y + sg * dy)
        p.pipe([a(.10, .02), a(.40, .10), a(ax - .2, .10), a(ax + .3, .13), a(U1 - .30, .15)], .012, n=5, zone='steel'); p.pipe([a(.10, .06, .02), a(.42, .15), a(U1 - .6, .18), a(U1 - .35, .19)], .010, n=5, zone='dark')
        for i in range(6): u = .62 + i * (U1 - 1.2) / 5; p.box(a(u, .125), (.05, .035, .085), bev=.004)
        for i in range(int((U1 - .5) / .16)): p.bolt(at(s, .42 + .16 * i, .045, sg * w), (0, sg, 0), r=.009, h=.006)
        for u0 in (.75, 1.65, 3.05): X([(u0, .045), (u0 + .55, .045), (u0 + .55, top - .03), (u0, top - .03)], *sorted((sg * w, sg * (w + .008))), bev=.003)
    if not K:                                                                                                                                                   # ложементы под хомуты и головка с замком
        for u, h0 in ((BAND[0], top), (BAND[1], top)):
            for sg in (1, -1): p.prism([(sg * y, z) for y, z in ((.04, h0 - .02), (.24, h0 - .02), (.27, .33), (.235, .355), (.13, .285), (.04, .262))], 'x', -.055, .055, bev=.006, xf=m @ M.Translation((u, 0, 0)))
            p.box(at(s, u, h0 - .02), (.24, w * 2 + .10, .06), bev=.01)
        for sg in (1, -1):
            X([(U1 - .50, -.10), (U1 - .02, -.10), (U1 + .03, -.04), (U1 + .03, .20), (U1 - .50, .20)], *sorted((sg * w, sg * (w + .075))), bev=.012); p.box(at(s, U1 - .10, .20, sg * (w + .035)), (.13, .13, .11), bev=.012, zone='steel'); p.cyl(at(s, U1 - .42, .06, sg * (w + .07)), at(s, U1 - .42, .06, sg * (w + .13)), .040, n=12, zone='steel'); p.pipe([at(s, U1 - .10, .20, sg * (w + .11)), at(s, U1 - .28, .13, sg * (w + .13)), at(s, U1 - .47, .10, sg * (w + .11))], .014, n=6, zone='steel')
        X([(U1 - .42, -.145), (U1 - .02, -.145), (U1 - .02, .06), (U1 - .42, .01)], -.115, .115, bev=.012); p.box(at(s, U1 + .02, .02), (.06, .19, .13), bev=.01, zone='steel'); [p.bolt(at(s, U1 - .22 + .13 * i, -.145, y), (0, 0, -1), r=.012, h=.010) for i in (-1, 0, 1) for y in (-.085, .085)]
    else:
        for u in (DK + 1.88, DK + 3.53): [p.prism([(sg * y, z) for y, z in ((.03, top - .02), (.21, top - .02), (.285, .53), (.255, .555), (.16, .475), (.03, .435))], 'x', -.05, .05, bev=.006, xf=m @ M.Translation((u, 0, 0))) for sg in (1, -1)]
        X([(U1 - .62, -.055), (U1 - .06, -.02), (U1 + .04, .06), (U1 + .04, top + .06), (U1 - .06, top + .10), (U1 - .55, top + .10), (U1 - .62, top)], -.225, .225, bev=.014)                      # коробчатая головка
        for sg in (1, -1): X([(U1 - .52, .03), (U1 - .10, .05), (U1 - .10, top), (U1 - .52, top)], *sorted((sg * .222, sg * .236)), bev=.004); [p.bolt(at(s, u, h, sg * .236), (0, sg, 0), r=.010) for u in (U1 - .49, U1 - .13) for h in (.08, top - .03)]; p.cyl(at(s, U1 - .30, .20, sg * .23), at(s, U1 - .30, .20, sg * .275), .055, n=14, bev=.005)
        [p.cyl(at(s, U1 + .03, .20, y), at(s, U1 + .10, .20, y), .030, n=8, zone='steel') for y in (-.12, .12)]
    return p


def missile(s, n):
    """Ракета версии М: только наружная форма – оживало, коническая часть, цилиндр, накладной короб, четыре руля, венчик у донца."""
    p = Part('Missile_' + n, 'M_missile', 'Arm_' + n, at(s, DX, HM)); c = (s * YA, P.z + HM); X0 = P.x + DX; N = X0 + LM; T = 'tubegrey'
    pr = [(X0 + .035, 0), (X0 + .035, .300), (X0 - .012, .318), (X0 - .012, .352), (X0 + .050, .372), (X0 + .050, .432), (X0 + .085, RM - .006), (X0 + .10, RM)]; z = ['inner', 'inner', 'dark', 'dark', T, T, T]
    body = [(N - d, r) for d, r in reversed(NOSE)]; rv(p, pr + body, c, z + [T] * len(body), n=30)
    for i in range(16): t = 2 * math.pi * (i + .5) / 16; q = V((X0 + .052, c[0] + .402 * math.cos(t), c[1] + .402 * math.sin(t))); p.bolt(q, (-1, 0, 0), r=.016, h=.030, zone='steel')
    for i in range(8): t = 2 * math.pi * i / 8; R3 = M.Translation((0, *c)) @ M.Rotation(t - math.pi / 2, 4, 'X'); p.prism([(X0 + .06, .335), (X0 + .06, .425), (X0 - .035, .400), (X0 - .055, .375), (X0 - .035, .350)], 'y', -.045, .045, bev=0, zone=T, xf=R3)
    for i in range(4):
        R3 = M.Translation((0, *c)) @ M.Rotation(math.radians(45 + 90 * i) - math.pi / 2, 4, 'X'); Q = [(X0 + .10, .445), (X0 + .13, .715), (X0 + .31, .715), (X0 + .75, .445)]
        p.prism(Q, 'y', -.013, .013, bev=.006, zone=T, xf=R3); p.prism([(X0 + .16, .45), (X0 + .16, .50), (X0 + .52, .50), (X0 + .58, .45)], 'y', -.024, .024, bev=.006, zone=T, xf=R3); p.box(R3 @ V((X0 + .33, 0, .555)), (.13, .034, .07), bev=.004, zone=T, rot=(R3).to_3x3())
    t = math.radians(50); R3 = M.Translation((0, *c)) @ M.Rotation(t, 4, 'X')                                                                     # короб вдоль корпуса между хомутами
    p.prism([(RM - .010, -.075), (RM + .020, -.060), (RM + .020, .060), (RM - .010, .075)], 'x', X0 + 1.16, X0 + 3.26, bev=.005, zone=T, xf=R3)
    for d, w in ((.752, .004), (1.17, .003), (2.62, .003), (3.10, .004), (3.18, .004), (4.35, .003), (LM - 1.42, .003), (LM - .98, .003), (LM - .16, .003)):         # стыки корпуса – только в рельеф
        r = next(r0 + (r1 - r0) * (d - d0) / (d1 - d0) for (d0, r0), (d1, r1) in zip(NOSE + [(LM, RM)], (NOSE + [(LM, RM)])[1:]) if d0 <= d <= d1); p.rev([(N - d - w, r - .003), (N - d, r + .0035), (N - d + w, r - .003)], (0, *c), (1, 0, 0), n=60, zone=T, hi=True)
        if d > .8:
            for i in range(28): t = 2 * math.pi * (i + .5) / 28; p.rev([(-.002, .007), (.003, .006), (.005, 0)], (N - d - .025, c[0] + r * math.cos(t), c[1] + r * math.sin(t)), (0, math.cos(t), math.sin(t)), n=8, zone=T, hi=True)
    [bands(s, n, j, u) for j, u in enumerate(BAND, 1)]


def bands(s, n, j, u):
    """Хомут из верхней и нижней половин. При пуске уходит вместе с ракетой и разлетается в стороны."""
    for k, nm in ((1, 'U'), (-1, 'D')):
        p = Part(f'Band_{n}{j}_{nm}', 'M_arm', 'Missile_' + n, at(s, u, HM)); c = at(s, u, HM); R0, R1 = RM + .003, RM + .040
        arc = [math.radians(2 + 176 * i / 14) for i in range(15)]; poly = [(R1 * math.cos(t), k * R1 * math.sin(t)) for t in arc] + [(R0 * math.cos(t), k * R0 * math.sin(t)) for t in reversed(arc)]
        for a, b, e in ((-.055, -.038, .022), (-.038, .038, 0), (.038, .055, .022)): p.prism([(y * (1 + e / R1 if math.hypot(y, z) > RM + .02 else 1), z * (1 + e / R1 if math.hypot(y, z) > RM + .02 else 1)) for y, z in poly], 'x', a, b, bev=0, xf=M.Translation(c))
        for t in (10, 42, 90, 138, 170):
            R3 = M.Rotation(math.radians(t * k) - math.pi / 2, 3, 'X'); d = R3 @ V((0, 0, 1)); big = t in (10, 170); p.box(c + d * (RM + .055), (.105 if big else .07, .085, .055 if not big else .085), bev=.008, zone='paint', rot=R3); p.cyl(c + d * (RM + .075) - V((.062, 0, 0)), c + d * (RM + .075) + V((.062, 0, 0)), .017, n=8, zone='steel')
        if k > 0: R3 = M.Rotation(math.radians(66) - math.pi / 2, 3, 'X'); d = R3 @ V((0, 0, 1)); p.box(c + d * (RM + .05) - V((.10, 0, 0)), (.11, .035, .05), bev=.006, zone='steel', rot=R3)


def canister(s, n):
    """Транспортно-пусковой контейнер версии К: труба с фланцами, бандажами, круглыми лючками, коробчатым нижним узлом и крышкой."""
    p = Part('Can_' + n, 'M_tube', 'Arm_' + n, at(s, DK, HM)); c = (s * YA, P.z + HM); X0 = P.x + DK; T = 'paint'; R = RK
    fl = [(1.76, .055, .040), (2.00, .055, .040), (2.24, .035, .030), (3.47, .030, .036), (3.60, .040, .036), (4.16, .030, .030), (4.35, .045, .036), (5.18, .030, .030), (5.40, .030, .030), (7.10, .030, .022)]
    pr = [(X0 + .02, 0), (X0 + .02, .215), (X0, .222), (X0, .300), (X0 + .012, .312), (X0 + .10, .312), (X0 + .105, R)]
    for u, w, h in fl: pr += [(X0 + u - w / 2 - .003, R), (X0 + u - w / 2, R + h), (X0 + u + w / 2, R + h), (X0 + u + w / 2 + .003, R)]
    pr += [(X0 + LK - .115, R), (X0 + LK - .110, R + .025), (X0 + LK - .070, R + .025), (X0 + LK - .068, R - .012), (X0 + LK - .50, R - .018), (X0 + LK - .51, 0)]
    rv(p, pr, c, ['red'] + [T] * (len(pr) - 4) + ['inner'] * 2, n=26)
    def rp(t, r=R): t = math.radians(t); return V((0, c[0] + r * math.cos(t), c[1] + r * math.sin(t))), M.Rotation(t - math.pi / 2, 3, 'X'), V((0, math.cos(t), math.sin(t)))
    X = lambda u: V((X0 + u, 0, 0)); out, g = 180, -1                                             # лючки у обоих контейнеров смотрят вправо, как на фотографии
    p.bb((X0 - .006, c[0] - .035, c[1] + .02), (X0 + .06, c[0] + .035, c[1] + .24), bev=.006, zone='paint')
    for u, t in ((6.80, 58), (5.70, 62), (4.80, 60), (3.10, 40), (1.30, 40)):                                                                                     # круглые лючки
        q, R3, d = rp(out + g * t, R - .02); p.rev([(0, .108), (.030, .108), (.036, .100), (.036, .086), (.050, .082), (.056, .070), (.056, 0)], X(u) + q, d, n=18, zone=T); [p.bolt(X(u) + q + d * .036 + R3 @ V((.094 * math.cos(a), .094 * math.sin(a), 0)), d, r=.006, h=.006, zone='steel') for a in [math.pi * i / 6 for i in range(12)]]
    for u in (1.88, 5.29):                                                                                                                                       # бандажи с ручками
        p.rev([(-.075, R + .004), (-.075, R + .020), (.075, R + .020), (.075, R + .004)], X(u) + V((0, *c)), (1, 0, 0), n=26, zone=T)
        for t in (0, 90, 180, 270):
            q, R3, d = rp(out + g * (t + 28), R + .035); p.box(X(u) + q, (.17, .10, .055), bev=.010, zone=T, rot=R3); p.cyl(X(u - .10) + q + d * .02, X(u + .10) + q + d * .02, .016, n=8, zone='steel')
        q, R3, d = rp(out + g * 2, R + .025); p.pipe([X(u - .10) + q, X(u - .10) + q + d * .055, X(u - .06) + q + d * .085, X(u + .06) + q + d * .085, X(u + .10) + q + d * .055, X(u + .10) + q], .013, n=6, zone=T, smooth=1)
    for u in (3.535, 4.255):
        for i in range(12): q, R3, d = rp(15 + 30 * i, R + .022); p.bolt(X(u + .065) + q, (1, 0, 0), r=.011, h=.012, zone='steel'); p.bolt(X(u - .065) + q, (-1, 0, 0), r=.011, h=.012, zone='steel')
    q, R3, d = rp(out + g * 2, R + .02); p.pipe([X(3.44) + q, X(3.44) + q + d * .05, X(3.62) + q + d * .05, X(3.62) + q], .012, n=6, zone=T, smooth=1)
    # нижний узел: коробка вокруг трубы с накладными крышками
    p.prism([(c[0] - .30, c[1] - .30), (c[0] + .30, c[1] - .30), (c[0] + .33, c[1] - .20), (c[0] + .33, c[1] + .16), (c[0] + .22, c[1] + .27), (c[0] - .22, c[1] + .27), (c[0] - .33, c[1] + .16), (c[0] - .33, c[1] - .20)], 'x', X0 + .12, X0 + .56, bev=.012, zone=T)
    for sg in (1, -1):
        y0, y1 = sorted((c[0] + sg * .27, c[0] + sg * .345)); p.bb((X0 + .14, y0, c[1] - .17), (X0 + .54, y1, c[1] + .13), bev=.010, zone=T); p.bb((X0 + .56, *sorted((c[0] + sg * .20, c[0] + sg * .335))[:1], c[1] - .12), (X0 + .95, max(c[0] + sg * .20, c[0] + sg * .335), c[1] + .12), bev=.012, zone=T); y = c[0] + sg * .345
        p.rev([(0, .080), (.014, .078), (.018, .066), (.018, 0)], (X0 + .24, y, c[1] - .02), (0, sg, 0), n=18, zone=T); p.rev([(0, .034), (.03, .030), (.034, 0)], (X0 + .44, y, c[1] + .02), (0, sg, 0), n=12, zone='steel'); [p.bolt((X0 + u, y, c[1] + z), (0, sg, 0), r=.009) for u in (.165, .515) for z in (-.145, .105)]
        p.pipe([(X0 + .36, y, c[1] + .10), (X0 + .36, y + sg * .05, c[1] + .10), (X0 + .52, y + sg * .05, c[1] + .10), (X0 + .52, y, c[1] + .10)], .010, n=6, zone=T, smooth=1)
    p.bb((X0 + .60, c[0] - .13, c[1] + .22), (X0 + .93, c[0] + .13, c[1] + .335), bev=.012, zone=T); p.bb((X0 + .14, c[0] - .17, c[1] + .255), (X0 + .54, c[0] + .17, c[1] + .30), bev=.008, zone=T)
    for sg in (1, -1):                                                                                                                                           # кабельный короб и трубка вдоль нижней стороны
        q, R3, d = rp(-90 + 40 * sg, R + .018); p.box(X(3.95) + q, (5.7, .055, .036), bev=.005, zone=T, rot=R3) if sg > 0 else p.pipe([X(.95) + q, X(2.6) + q, X(4.9) + q, X(6.6) + q], .014, n=6, zone='steel'); [p.box(X(u) + q, (.05, .08, .055), bev=.006, zone=T, rot=R3) for u in (1.35, 2.75, 3.05, 4.75, 5.95, 6.6)]
    q, R3, d = rp(out + g * 118, R + .02); p.box(X(6.15) + q, (.10, .10, .055), bev=.012, zone=T, rot=R3); q, R3, d = rp(out + g * 122, R + .012); p.box(X(4.55) + q, (.13, .12, .045), bev=.010, zone=T, rot=R3)
    H = V((X0 + LK - .085, c[0], c[1] + R + .055)); k = Part(f'Cap_{n}', 'M_tube', 'Can_' + n, H)                                                                   # крышка на петле, замки снизу
    rv(k, [(X0 + LK - .068, 0), (X0 + LK - .066, R - .02), (X0 + LK - .066, R + .034), (X0 + LK - .030, R + .034), (X0 + LK - .018, R + .020), (X0 + LK, R - .06), (X0 + LK + .004, 0)], c, ['inner'] + [T] * 5, n=26)
    for y in (-.09, .09): k.hull([(H.x + a, H.y + y + b, H.z + z) for a, z in ((-.045, -.03), (-.045, .02), (.030, .035), (.075, .0), (.075, -.12)) for b in (-.018, .018)], bev=.004, zone=T); p.box((H.x - .02, H.y + y * .45, H.z - .035), (.11, .035, .075), bev=.006, zone=T)
    p.cyl((H.x, H.y - .125, H.z), (H.x, H.y + .125, H.z), .017, n=8, zone='steel')
    for t in (-90, -30, 210): q, R3, d = rp(t, R + .040); p.box(X(LK - .09) + q, (.085, .06, .045), bev=.006, zone='steel', rot=R3)
    q, R3, d = rp(-90, R + .02); p.pipe([X(LK - .03) + q, X(LK - .02) + q + d * .05, X(LK - .30) + q + d * .05], .010, n=6, zone='dark')
    for i in range(16): t = 2 * math.pi * (i + .5) / 16; k.bolt((X0 + LK - .030, c[0] + (R + .012) * math.cos(t), c[1] + (R + .012) * math.sin(t)), (1, 0, 0), r=.010, h=.008, zone='steel')
    for u in (.99, 2.7, 6.3): p.rev([(u - .005, R - .002), (u, R + .003), (u + .005, R - .002)], V((X0, *c)), (1, 0, 0), n=48, zone=T, hi=True)


def arms(k):
    for s, n in ((1, 'L'), (-1, 'R')): beam(s, n, k); rod(s, n); (missile if k == 'm' else canister)(s, n)


def pose_arms(o, a=(0, 0), slide=(0, 0), cap=(0, 0), gone=()):
    """a – подъём левой и правой стрелы, радианы; slide – сдвиг контейнера вниз в конце подъёма, м; cap – открытие крышки 0…1."""
    for n, x in o.items():
        r = n.replace('_hi', ''); f = r.split('_')[0]
        if f not in ('Arm', 'Cyl', 'Rod', 'Missile', 'Band', 'Can', 'Cap'): continue
        i = 0 if r.split('_')[1][0] == 'L' else 1; s = 1 - 2 * i; Y = M.Translation((0, s * YA, 0)); Ma, Mc, Mr = lift(a[i]); pv = PARTS[r].pivot
        if f == 'Arm': x.matrix_world = Y @ Ma
        elif f == 'Cyl': x.matrix_world = Y @ Mc
        elif f == 'Rod': x.matrix_world = Y @ Mr
        else:
            L = M.Translation(V((-slide[i], 0, 0)) + pv - V((P.x, s * YA, P.z))); x.matrix_world = Y @ Ma @ L
            if f == 'Cap': x.matrix_world = x.matrix_world @ M.Rotation(-math.radians(118) * cap[i], 4, 'Y')
    bpy.context.view_layer.update()
