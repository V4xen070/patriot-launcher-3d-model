"""Ходовая БМП-1: опорные катки, ведущее и направляющее колёса, поддерживающие ролики, балансиры и гусеница из звеньев."""
import bisect, numpy as np
from b1dim import *

RW = .30                                                    # опорный каток
IN, OUT, STEP = .028, .035, .14                             # от линии пальцев внутрь до беговой дорожки, наружу до земли; шаг звена
HW = OUT + IN + RW
AX = (1.78, 1.06, .34, -.38, -1.10, -1.82)                  # опорные катки по X
NT = 13; SP = (2.62, .615, NT * STEP / math.tau)             # ведущее колесо: место и радиус по пальцам
ID = (-2.66, .60, .262)                                     # направляющее колесо
RO = ((1.42, .745), (-.02, .735), (-1.46, .725)); RR = .095  # поддерживающие ролики


def belt():
    """Линия пальцев: ломаная (x, z); низ идёт вперёд, верх назад."""
    C = [((AX[5], HW), RW + IN), ((AX[0], HW), RW + IN), (SP[:2], SP[2])] + [(r, RR + IN) for r in RO] + [(ID[:2], ID[2] + IN)]; n = len(C); T = []
    for i in range(n):
        (a, r1), (b, r2) = C[i], C[(i + 1) % n]; D = V(b) - V(a); L = D.length; d = D / L; k = (r1 - r2) / L; q = V((d.y, -d.x)); m = d * k + q * math.sqrt(1 - k * k); T.append((V(a) + m * r1, V(b) + m * r2, m))
    P = []
    for i in range(n):
        p, q, m = T[i]; L = (q - p).length; top = 2 <= i < 6; N = max(2, int(L / .02))
        for j in range(N): t = j / N; e = p.lerp(q, t); P.append((e.x, e.y - (.012 if top else 0) * math.sin(math.pi * t) ** 2))       # лёгкий провис верхней ветви
        c, r = C[(i + 1) % n]; m2 = T[(i + 1) % n][2]; a0, a1 = math.atan2(m.y, m.x), math.atan2(m2.y, m2.x); a1 += math.tau if a1 < a0 - 1e-9 else 0; N = max(1, int((a1 - a0) * r / .012)); P += [(c[0] + r * math.cos(a0 + (a1 - a0) * j / N), c[1] + r * math.sin(a0 + (a1 - a0) * j / N)) for j in range(N)]
    return P


class Belt:
    def __init__(s):
        s.P = [V(p) for p in belt()]; s.S = [0.]
        for a, b in zip(s.P, s.P[1:] + s.P[:1]): s.S.append(s.S[-1] + (b - a).length)
        s.L = s.S[-1]; s.N = round(s.L / STEP); s.pitch = s.L / s.N

    def at(s, d):
        d %= s.L; i = min(bisect.bisect_right(s.S, d) - 1, len(s.P) - 1); a, b = s.P[i], s.P[(i + 1) % len(s.P)]; return a.lerp(b, (d - s.S[i]) / max(1e-9, s.S[i + 1] - s.S[i]))

    def frames(s, side, shift=0.):
        """Матрицы звеньев: X вдоль хода, Y поперёк, Z наружу."""
        o = []
        for i in range(s.N):
            a, b = s.at(i * s.pitch + shift), s.at((i + 1) * s.pitch + shift); t = (b - a).normalized(); n = V((t.y, -t.x)); o.append(M(((t.x, 0, n.x, a.x), (0, -1, 0, side * TY), (t.y, 0, n.y, a.y), (0, 0, 0, 1))))
        return o


def link():
    """Звено мелкозвенчатой гусеницы: два пальца с втулками, плита, грунтозацеп, два гребня."""
    p = Part('Link', 'M_run'); H = lambda pts, zone='track': p.hull(pts, bev=0, zone=zone); w = TW / 2
    H([(x, y, z) for x, z in ((.022, -.014), (.118, -.014), (.028, .016), (.112, .016)) for y in (-w + .012, w - .012)])                    # плита
    H([(x, y, z) for x, z in ((.045, .014), (.095, .014), (.058, .035), (.082, .035)) for y in (-w + .02, w - .02)])                      # грунтозацеп
    for s in (1, -1):
        H([(x, s * y, z) for x, y, z in ((.035, .082, -.012), (.105, .082, -.012), (.035, .108, -.012), (.105, .108, -.012), (.055, .088, -.062), (.085, .088, -.062), (.055, .100, -.062), (.085, .100, -.062))])   # гребень
        for x0, x1 in ((.0, .030), (.110, .140)):
            H([(x, s * y, z) for x in (x0, x1) for y in (.102, w) for z in (-.015, .015)])                                   # щёки у пальца
    H([(x, y, z) for x in (.0, .030) for y in (-.062, .062) for z in (-.015, .015)])
    p.cyl((.0, -w - .006, 0), (.0, w + .006, 0), .0125, n=6, zone='steel')                                                                   # палец
    return p


def road():
    p = Part('RoadWheel', 'M_run'); n = 32
    ring(p, [(-.062, .256), (-.070, .268), (-.070, .290), (-.056, RW), (.056, RW), (.070, .290), (.070, .268), (.062, .256)], n, 'rubber')
    ring(p, [(.062, .256), (.052, .246), (.026, .226), (.022, .165), (.052, .112), (.066, .098), (.070, .075), (.092, .066), (.100, .040), (.102, 0)], n, 'paint')      # выпуклый штампованный диск
    ring(p, [(-.062, .256), (-.030, .220), (-.045, .120), (-.075, .085), (-.075, 0)], 16, 'dark')
    for i in range(10): t = math.tau * i / 10; coin(p, (.168 * math.cos(t), .0235, .168 * math.sin(t)), (0, 1, 0), .013, .011, .012, 6)
    for i in range(6): t = math.tau * i / 6; p.bolt((.052 * math.cos(t), .099, .052 * math.sin(t)), (0, 1, 0), r=.008, h=.008)
    return p


def sprocket():
    p = Part('Sprocket', 'M_run'); R = SP[2]
    ring(p, [(-.10, 0), (-.10, .19), (.10, .19), (.10, .15), (.075, .13), (.080, .085), (.125, .075), (.135, .05), (.135, 0)], 26, 'paint')
    for y in (-.118, .118):
        P = []
        for i in range(NT):
            for a, r in ((-.32, R - .032), (-.14, R + .030), (.14, R + .030), (.32, R - .032)): t = math.tau * (i + a) / NT; P.append((r * math.cos(t), r * math.sin(t)))
        p.prism(P, 'y', y - .014, y + .014, bev=0, zone='track', holes=[circle(0, 0, .17, 20)])
    for i in range(8): t = math.tau * i / 8; coin(p, (.155 * math.cos(t), .10, .155 * math.sin(t)), (0, 1, 0), .016, .013, .015, 6)
    return p


def idler():
    p = Part('Idler', 'M_run'); n = 28; r = ID[2]
    for s in (1, -1): ring(p, [(s * .030, r - .075), (s * .030, r - .004), (s * .040, r), (s * .070, r), (s * .074, r - .012), (s * .060, r - .040), (s * .030, r - .080), (s * .040, .095), (s * .085, .075), (s * .095, .045), (s * .095, 0)], n, 'paint' if s > 0 else 'dark')
    ring(p, [(-.030, r - .075), (.030, r - .075)], 16, 'dark')
    for i in range(6): t = math.tau * i / 6; coin(p, (.135 * math.cos(t), .040, .135 * math.sin(t)), (0, 1, 0), .034, .030, .006, 8, 'inner')
    return p


def roller():
    p = Part('Roller', 'M_run')
    ring(p, [(-.075, .070), (-.075, RR - .01), (-.062, RR), (.062, RR), (.075, RR - .01), (.075, .070)], 16, 'rubber')
    ring(p, [(.075, .070), (.050, .058), (.058, .035), (.080, .028), (.080, 0)], 14, 'paint'); ring(p, [(-.075, .070), (-.075, 0)], 14, 'dark')
    return p


def under():
    """Неподвижное под корпусом: балансиры, оси, амортизаторы, кронштейны, картер бортовой передачи."""
    p = Part('Gear', 'M_gear', 'Hull')
    for s in (1, -1):
        for i, x in enumerate(AX):
            a, b = V((x + .33, s * (YT + .04), .52)), V((x, s * (YT + .04), HW)); d = (b - a).normalized(); n = V((-d.z, 0, d.x))
            p.hull([q + n * h + V((0, s * y, 0)) for q, r in ((a, .065), (b, .048)) for h in (-r, r) for y in (-.028, .030)], bev=.008)
            p.cyl(a - V((0, s * .05, 0)), a + V((0, s * .05, 0)), .080, n=14, bev=.006); p.cyl(b - V((0, s * .03, 0)), V((x, s * (TY - .06), HW)), .050, n=12)
            if i in (0, 5): e = V((x + (-.22 if i == 0 else .26), s * (YT + .07), .80)); c = b + V((0, s * .02, .02)); q = c.lerp(e, .55); p.cyl(c, q, .026, n=8, zone='steel'); p.cyl(q - (e - c) * .05, e, .042, n=10)
        for x, z in RO: p.cyl((x, s * YT, z), (x, s * (TY - .05), z), .030, n=8); p.box((x, s * (YT + .02), z - .03), (.12, .05, .12), bev=.006)
        x, z, _ = ID; p.cyl((x, s * YT, z), (x, s * (TY - .02), z), .055, n=12); p.hull([(x + a, s * y, z + b) for a, b in ((-.08, -.08), (.08, .08), (-.08, .08), (.36, -.06), (.36, .06)) for y in (YT - .01, YT + .05)], bev=.008)
        x, z, _ = SP; p.cyl((x, s * (YT - .02), z), (x, s * (TY - .11), z), .17, n=20, bev=.010)


KINDS = [('RoadWheel', i) for i in range(6)] + [('Sprocket', 0), ('Idler', 0)] + [('Roller', i) for i in range(3)]
nm = lambda k, s: f'{k[0]}_{"L" if s > 0 else "R"}' + (str(k[1] + 1) if k[0] in ('RoadWheel', 'Roller') else '')


def wheel_r(k):
    """Радиус качения относительно линии пальцев."""
    return {'RoadWheel': RW + IN, 'Idler': ID[2] + IN, 'Sprocket': SP[2], 'Roller': RR + IN}[k[0]]


def wheel_m(k, s, d=0.):
    """Место колеса k на борту s; d это пройденный путь гусеницы (вперёд плюс)."""
    n, i = k; x, z = (AX[i], HW) if n == 'RoadWheel' else SP[:2] if n == 'Sprocket' else ID[:2] if n == 'Idler' else RO[i]
    return M.Translation((x, s * TY, z)) @ M.Rotation(0 if s > 0 else math.pi, 4, 'Z') @ M.Rotation((d / wheel_r(k) + .4 * i) * s, 4, 'Y')


def track(src, name, s, shift=0.):
    """Гусеница одного борта одной сеткой из звена src."""
    B = Belt(); me = src.data; me.calc_loop_triangles(); nv, nl, npo = len(me.vertices), len(me.loops), len(me.polygons); v = np.empty(nv * 3, 'f4'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); li = np.empty(nl, 'i4'); me.loops.foreach_get('vertex_index', li); ls = np.empty(npo, 'i4'); me.polygons.foreach_get('loop_start', ls); lt = np.empty(npo, 'i4'); me.polygons.foreach_get('loop_total', lt); cn = np.empty(nl * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    F = B.frames(s, shift); vv, nn = [], []
    for m in F: m = np.array(m); vv.append(v * (B.pitch / STEP, 1, 1) @ m[:3, :3].T + m[:3, 3]); nn.append(cn @ m[:3, :3].T)
    q = bpy.data.meshes.new(name); K = len(F); q.vertices.add(nv * K); q.vertices.foreach_set('co', np.concatenate(vv).astype('f4').ravel()); q.loops.add(nl * K); q.loops.foreach_set('vertex_index', np.concatenate([li + i * nv for i in range(K)])); q.polygons.add(npo * K); q.polygons.foreach_set('loop_start', np.concatenate([ls + i * nl for i in range(K)])); q.polygons.foreach_set('loop_total', np.tile(lt, K))
    if me.uv_layers: u = np.empty(nl * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', u); q.uv_layers.new(name='UVMap').data.foreach_set('uv', np.tile(u, K))
    if 'zone' in me.attributes: z = np.empty(npo, 'i4'); me.attributes['zone'].data.foreach_get('value', z); q.attributes.new('zone', 'INT', 'FACE').data.foreach_set('value', np.tile(z, K))
    q.update(); q.validate(); q.polygons.foreach_set('use_smooth', np.ones(npo * K, bool)); q.normals_split_custom_set(np.concatenate(nn)); [q.materials.append(x) for x in me.materials]; return bpy.data.objects.new(name, q)


def place(o):
    """Копии колёс по местам и две гусеницы из одного звена."""
    for base, n in (('RoadWheel', 6), ('Sprocket', 1), ('Idler', 1), ('Roller', 3)):
        copies(o, base, {nm((base, i), s): ('Hull', wheel_m((base, i), s)) for i in range(n) for s in (1, -1)})
    C = bpy.data.collections['Model']
    for q in ('', '_hi'):
        src = o.pop('Link' + q, None)
        if src is None: continue
        for s in (1, -1):
            n = 'Track_' + ('L' if s > 0 else 'R') + q; x = track(src, n, s); C.objects.link(x); o[n] = x
        bpy.data.objects.remove(src)


def build():
    f = lib.FINE; lib.FINE = 1.6; road(); sprocket(); idler(); roller(); lib.FINE = 1.; link(); under(); lib.FINE = f
