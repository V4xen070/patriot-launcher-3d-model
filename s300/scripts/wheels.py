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


def wheel_maz(name='Wheel'):
    R, W, rr = .75, .60, .335
    p = Part(name, 'M_wheel'); tyre(p, R, W, rr); lugs_maz(p, R, W)
    h = Part(name.replace('Wheel', 'Hub'), 'M_wheel', name); a, d = (0, 0, 0), (0, 1, 0)
    h.rev([(.262, rr + .012), (.274, rr + .006), (.274, rr - .012), (.235, rr - .024), (.215, .300), (.12, .292), (.10, .280), (.085, .252), (.085, .185), (.12, .178), (.205, .170), (.222, .160), (.226, .110), (.250, .102), (.262, .085), (.264, 0)], a, d, n=40)
    h.rev([(-.262, rr + .012), (-.274, rr + .004), (-.268, rr - .016), (-.12, .30), (-.10, 0)], a, d, n=32)
    for i in range(16):
        t = 2 * math.pi * i / 16; c, s = math.cos(t), math.sin(t); h.cyl((.222 * c, .083, .222 * s), (.222 * c, .115, .222 * s), .017, n=6, zone='steel')
        t += math.pi / 16; c, s = math.cos(t), math.sin(t); h.bolt((.318 * c, .222, .318 * s), (0, 1, 0), r=.012, h=.012)
    for i in range(8):
        t = 2 * math.pi * (i + .5) / 8; c, s = math.cos(t), math.sin(t); h.bolt((.138 * c, .224, .138 * s), (0, 1, 0), r=.012, h=.012)
    for i in range(3):                                                # трёхлучевая крышка ступицы
        t = 2 * math.pi * i / 3 + math.pi / 2; h.box((.045 * math.cos(t), .266, .045 * math.sin(t)), (.075, .018, .026), bev=.005, rot=M.Rotation(-t, 3, 'Y'))
    h.pipe([(.16, .225, .02), (.24, .20, .04), (.30, .262, .05)], .009, n=6, zone='steel', smooth=1)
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
