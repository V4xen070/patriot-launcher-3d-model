"""Крыло, предкрылки, закрылки, интерцепторы, киль, стабилизатор, переднее оперение."""
from bbody import *
HP = V((H.HINGE[0] + OX, H.HINGE[1], H.HINGE[2] + OZ))                          # шарнир левого крыла
SLAT = (3.0, 17.55); FLAP = (4.6, 15.05); SPOIL = (8.3, 14.55); KS = .20
xf = lambda y: np.interp(y, [4.6, 15.05], [-1.45, -.02])                          # граница закрылка
xb = lambda y: np.interp(y, [2.5, 17.4], [-.85, .90])                             # задняя линия рамки
def thick(u): return 5 * (.2969 * np.sqrt(u) - .126 * u - .3516 * u ** 2 + .2843 * u ** 3 - .1036 * u ** 4) + .012 * u
def zs(y, u, tc, up): m = .012 * 4 * u * (1 - u); return m + thick(u) * tc if up else m - thick(u) * tc


def prof(le, c, tc, a, b, n, z0=0., blunt=0.):
    """Сечение профиля между долями хорды a (спереди) и b (сзади): верх сзади вперёд, носок, низ вперёд-назад."""
    k = (1 - np.cos(np.linspace(0, np.pi, n))) / 2; u = a + (b - a) * (k if a < 1e-6 else (k * .4 + np.linspace(0, 1, n) * .6)); U = np.stack([le - u[::-1] * c, zs(0, u[::-1], tc, True) * c + z0], 1); L = np.stack([le - u * c, zs(0, u, tc, False) * c + z0], 1)
    if a < 1e-6: return np.concatenate([U, L[1:]])
    zt, zb = U[-1, 1], L[0, 1]; m = (zt + zb) / 2; h = (zt - zb) / 2; x0 = le - a * c; nose = np.array([(x0 + blunt * math.cos(q), m + h * math.sin(q)) for q in (math.pi / 4, 0, -math.pi / 4)]); return np.concatenate([U, nose, L])


def loft(part, R, zone, side=1, caps=(1, 1), hi=False, xf_=None, zf=None):
    """Замкнутая оболочка по сечениям R[i][j] = (x, y, z) модели."""
    bm = bmesh.new(); lay = bm.faces.layers.int.new('zone'); G = [[bm.verts.new((p[0], p[1] * side, p[2])) for p in r] for r in R]; n = len(G[0])
    for i in range(len(G) - 1):
        for j in range(n):
            f = [G[i][j], G[i][(j + 1) % n], G[i + 1][(j + 1) % n], G[i + 1][j]]; co = {tuple(round(x, 5) for x in v.co) for v in f}
            if len(co) < 3: continue
            try: bm.faces.new(f)[lay] = Z[zf(i, j) if zf else zone]
            except ValueError: pass
    for k, r in ((0, G[0]), (1, G[-1])):
        if caps[k]: bm.faces.new(r)[lay] = Z[zone]
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); part._take(bm, None, hi, xf_)


def _w(y): le = float(H.W_LE(y)); c = le - float(H.W_TE(y)); return le, c, float(H.W_TC(y))
def ys_(a, b, h): return list(np.linspace(a, b, max(2, int(round((b - a) / h)) + 1)))
def P3(q, y): return [(x + HP.x, y + HP.y, z + HP.z) for x, z in q]                 # координаты крыла при стреловидности 0 -> модель


# ---------- механизация крыла: семь предкрылков, шесть секций закрылка на семи рельсах, четыре интерцептора ----------
AF, AS = math.atan((-.02 + 1.45) / 10.45), math.atan(1.75 / 14.9)                 # наклон линии закрылка и линии навески интерцепторов
RAIL = [FLAP[0] + .16] + [FLAP[0] + (FLAP[1] - FLAP[0]) * i / 6 for i in range(1, 6)] + [FLAP[1] - .16]
SEG = lambda a, b, n: [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]
SLATS, FLAPS, SPOILS = SEG(*SLAT, 7), SEG(*FLAP, 6), SEG(*SPOIL, 4)


class Sec:
    """Сечение крыла на размахе y: высоты верха и низа, ниша закрылка."""
    def __init__(s, y): s.y = y; s.le, s.c, s.tc = _w(y); s.te = s.le - s.c; s.xf, s.xb = float(xf(y)), float(xb(y)); s.D = float(np.interp(y, FLAP, [.42, .27])); s.h = s.up(s.xf) - s.lo(s.xf); s.xl = s.xf + .80 * s.D
    def up(s, x): return float(zs(0, np.clip((s.le - x) / s.c, 0, 1), s.tc, True) * s.c)
    def lo(s, x): return float(zs(0, np.clip((s.le - x) / s.c, 0, 1), s.tc, False) * s.c)
    def nose(s, k, up, g=0.):
        """Носок закрылка, спрятанный под крылом: k от 0 у щели до 1 на самом носке; g отступ наружу."""
        x = s.xf + s.D * k; zm = s.lo(s.xf + .55 * s.D) + .40 * s.h; q = math.sqrt(max(0., 1 - k * k))
        if up: return x + g * k, zm + (s.up(s.xf) - .020 - zm) * q ** .8 + g * (1 - .5 * k)
        r = max(0., (k - .55) / .45); return x + g * k, s.lo(x) + (zm - s.lo(x)) * (1 - math.sqrt(max(0., 1 - r * r))) - (g if k > .56 else 0)
    def u(s, u, up): x = s.le - u * s.c; return x, (s.up(x) if up else s.lo(x))


def hinge():
    """Ось навески интерцепторов в координатах крыла: точка и направление."""
    A, B = [V((s.xb, s.y, s.up(s.xb) - .012)) for s in map(Sec, SPOIL)]; return A, (B - A).normalized()


def _front(q):
    """Верх от рамки вперёд, скруглённый носок под предкрылком, низ назад до щели закрылка."""
    k = KS; up = [q.u(u, True) for u in np.linspace((q.le - q.xb) / q.c, k + .004, 6)[1:]]; x, z = q.u(k, True); A = [(x + .012, z - .020)]; xn, zn = q.u(k * .47, True)[0], (q.u(k * .47, True)[1] + q.u(k * .47, False)[1]) / 2; zt, zb = A[0][1], q.u(k * .66, False)[1]
    for a in (72, 48, 24, 0, -30, -60): r = math.radians(a); A.append((x + (xn - x) * math.cos(r) ** .9 if a >= 0 else q.u(k * .66, False)[0] + (xn - q.u(k * .66, False)[0]) * math.cos(r), zn + (zt - zn) * math.sin(r) if a >= 0 else zn + (zn - zb - .004) * math.sin(r)))
    return up, A, [q.u(u, False) for u in np.linspace(k * .66, (q.le - q.xl) / q.c, 9)]


def _sect(y, kind):
    """Замкнутое сечение крыла: 'plain' целое, 'flap' с нишей закрылка, 'spoil' ещё и с карманом под интерцептором."""
    q = Sec(y); up, no, lo = _front(q); X2 = [q.xf + (q.xb - q.xf) * k for k in (.33, .70)]; hi = (q.xb, q.up(q.xb))
    if kind == 'plain': return [(q.te, q.up(q.te)), (q.xf, q.up(q.xf))] + [(x, q.up(x)) for x in X2] + [hi, hi] + up + no + lo + [(q.xf, q.lo(q.xf)), (q.xf - .02, q.lo(q.xf - .02))] + [(q.te, q.lo(q.te))] * 3
    cove = [(q.xl + .012, q.lo(q.xl + .012) + .010), q.nose(1., False, .030), q.nose(.86, True, .024), q.nose(.52, True, .014), q.nose(.20, True, .008)]; lip = [(q.xf, q.up(q.xf) - .012), (q.xf, q.up(q.xf))]
    lo[-1] = (q.xl + .010, q.lo(q.xl + .010))
    if kind == 'flap': return lip + [(x, q.up(x)) for x in X2] + [hi, hi] + up + no + lo + cove
    d = lambda k: .009 + .062 * k ** .9 * min(1., q.h / .2); return [lip[0], (q.xf, q.up(q.xf) - .008)] + [(x, q.up(x) - d(k)) for x, k in zip(X2, (.33, .70))] + [(q.xb + .010, q.up(q.xb) - d(1.)), hi] + up + no + lo + cove


def _strip(p, P, w, h, zone, out=None):
    """Узкая рейка по ломаной P: точки верхней кромки, w полуширина вдоль размаха, h высота."""
    bm = bmesh.new(); G = [[bm.verts.new((x + d.x, y + d.y + a, z + d.z)) for a, d in ((-w, V((0, 0, 0))), (w, V((0, 0, 0))), (w, n * -h), (-w, n * -h))] for (x, y, z), n in P]
    for i in range(len(G) - 1):
        for j in range(4): bm.faces.new((G[i][j], G[i][(j + 1) % 4], G[i + 1][(j + 1) % 4], G[i + 1][j]))
    for r in (G[0], G[-1]): bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); p._take(bm, zone, False)


def wick(p, c, d, L=.16):
    """Разрядник статики: тонкий штырёк у задней кромки."""
    c, d = V(c), V(d).normalized(); p.pipe([c - d * .02, c + d * L], .0055, n=3, zone='black')


def wing(sg, s):
    w = Part('Wing_' + s, 'M_wing', 'Body_C', (HP.x, HP.y * sg, HP.z)); R, K = [], []; at = lambda x, y, z: V((HP.x + x, (HP.y + y) * sg, HP.z + z))
    def add(y, kind): R.append(P3(_sect(y, kind), y)); K.append(kind)
    def tip(y): q = prof(*_w(y), 0, 1., 14); return q
    n = len(_sect(5., 'plain')); body = []
    for y in ys_(SLAT[0], FLAP[0], .8): add(y, 'plain')
    for a, b, k in ((FLAP[0], SPOIL[0], 'flap'), (SPOIL[0], SPOIL[1], 'spoil'), (SPOIL[1], FLAP[1], 'flap')): [add(y, k) for y in ys_(a, b, .8)]
    for y in ys_(FLAP[1], SLAT[1], .8): add(y, 'plain')
    nu, nn = 11, 7; zn = lambda i, j: 'cove' if (K[i] != 'plain' or K[i + 1] != 'plain') and (j >= n - 6 or (K[i] == K[i + 1] == 'spoil' and 1 <= j <= 4)) else 'metal' if nu <= j < nu + 6 else 'skin'
    loft(w, R, 'skin', sg, zf=zn)
    # корень и законцовка: целый профиль с носком, стык внутри предкрылка закрыт нервюрой
    for ys in ([-1.2, .8, 2.2, SLAT[0]], [SLAT[1], 17.75, 17.95, 18.15, 18.3, 18.45, 18.6, 18.72, 18.82, 18.90, 18.96, 19.0]): loft(w, [P3(tip(y), y) for y in ys], 'skin', sg)
    # ---- предкрылки: по два рельса на секцию, прорези под них в носке крыла
    sl = Part('Slats_' + s, 'M_wing', 'Wing_' + s, (HP.x + 2.0, (HP.y + 17.0) * sg, HP.z))
    for a, b in SLATS:
        R = []
        for y in (a + .010, (a + b) / 2, b - .010):
            q = Sec(y); k = KS; c = 1 - np.cos(np.linspace(0, np.pi / 2, 10)); U = [q.u(k * v, True) for v in c[::-1]]; L = [q.u(k * .53 * v, False) for v in np.linspace(0, 1, 8)[1:] ** 1.6]; e, t = L[-1], U[0]; xm, zm = q.u(k * .26, True)[0], (q.u(k * .26, True)[1] + q.u(k * .26, False)[1]) / 2
            I = [(e[0] + .012, e[1] + .014), (q.u(k * .30, False)[0], q.u(k * .30, False)[1] + .030), (xm, zm), (q.u(k * .36, True)[0], q.u(k * .36, True)[1] - .030), (q.u(k * .66, True)[0], q.u(k * .66, True)[1] - .015), (t[0] + .004, t[1] - .006)]; R.append(P3(U + L + I, y)); nn_ = len(U) + len(L)
        loft(sl, R, 'skin', sg, zf=lambda i, j: 'cove' if j >= nn_ - 1 and j < nn_ + 5 else 'skin')
        for y in (a + (b - a) * .22, a + (b - a) * .78):
            q = Sec(y); T = [(q.u(KS * v, True)[0], zr) for v, zr in ((.34, .035), (.55, .046), (.85, .030), (1.3, -.004))]; T = [(x, q.u(KS * .5, True)[1] * .45 + z) for x, z in T]; sl.hull([at(x, y + e, z + d) for (x, z), d in zip((T[0], T[1], T[2], T[3]), (0, .012, .006, 0)) for e in (-.020, .020)] + [at(x, y + e, z - .055) for x, z in T for e in (-.020, .020)], bev=0, zone='rail')
            x0, z0_ = q.u(KS * .40, True)[0], q.u(KS * .5, True)[1] * .45 + .02; w.hull([at(x0 + d, y + e, z0_ + z) for d, e, z in ((.004, -.036, -.055), (.004, .036, -.055), (.004, -.036, .042), (.004, .036, .042), (-.03, -.036, .060), (-.03, .036, .060), (-.03, -.036, -.07), (-.03, .036, -.07))], bev=0, zone='black')
    # ---- закрылки: шесть секций, носок уходит в нишу, светлые направляющие на носке
    fl = Part('Flaps_' + s, 'M_wing', 'Wing_' + s, (HP.x + float(xf(9.8)), (HP.y + 9.8) * sg, HP.z)); KN = (.20, .42, .62, .80, .93, 1.)
    for i, (a, b) in enumerate(FLAPS):
        R = []
        for y in (a + (.02 if i == 0 else .006), a + (b - a) / 3, a + (b - a) * 2 / 3, b - (.02 if i == 5 else .006)):
            q = Sec(y); U = [(x, q.up(x)) for x in np.linspace(q.te + .004, q.xf - .035, 5)] + [(q.xf - .008, q.up(q.xf) - .016)]; R.append(P3(U + [q.nose(k, True) for k in KN] + [q.nose(k, False) for k in KN[-2::-1] if k > .5] + [(x, q.lo(x)) for x in np.linspace(q.xf + .50 * q.D, q.te + .004, 5)], y))
        loft(fl, R, 'skin', sg, zf=lambda i, j: 'cove' if 5 <= j < 16 else 'skin')
    for y in RAIL:
        for d in (-.055, .055):
            q = Sec(y + d); P = []
            for k in (.02, .2, .42, .62, .80, .93, 1.): x, z = q.nose(k, True, .007); P.append(((HP.x + x, (HP.y + y + d) * sg, HP.z + z), V((.9 * k ** 3, 0, 1 - .75 * k ** 3)).normalized()))
            _strip(fl, P, .017, .022, 'rail')
        q = Sec(y); x0, z0_ = q.xf + .30 * q.D, q.lo(q.xf); w.hull([at(x, y + e, z) for e in (-.028, .028) for x, z in ((q.xf + 1.2 * q.D, z0_ + .06), (q.xf + 1.2 * q.D, z0_ + .015), (q.xf - .03, z0_ + .070), (q.xf - .03, z0_ + .030), (x0, z0_ + .012))], bev=0, zone='rail')
        x1, x2 = q.xf + .36 * q.D, q.xf - .16; fl.hull([at(x, y + e, z) for e in (-.040, .040) for x, z in ((x1, q.lo(x1) + .01), (x1 - .02, q.lo(x1) - .014), (x2, q.lo(x2) - .006), (x2, q.lo(x2) + .01))], bev=0, zone='skin')
    # ---- интерцепторы: клиновые панели, снизу рёбра и рычаги; в кармане крыла узлы навески
    q0 = hinge()[0].lerp(hinge()[0] + hinge()[1] * (SPOIL[1] - SPOIL[0]), .5); sp = Part('Spoilers_' + s, 'M_wing', 'Wing_' + s, tuple(HP * 1 + V((q0.x, q0.y, q0.z)) if sg > 0 else V((HP.x + q0.x, -(HP.y + q0.y), HP.z + q0.z))))
    for a, b in SPOILS:
        R = []; a, b = a + .010, b - .010; dn = lambda q, k: .004 + .030 * k
        for y in (a, (a + b) / 2, b): q = Sec(y); XS = [q.xf + .006 + (q.xb - .030 - q.xf) * k for k in (0, .35, .70, 1.)]; R.append(P3([(x, q.up(x) + .0015) for x in XS] + [(q.xb - .018, q.up(q.xb) - .012)] + [(x, q.up(x) - dn(q, k)) for x, k in zip([q.xb - .046] + XS[2::-1], (1., .7, .35, 0))], y))
        loft(sp, R, 'skin', sg, zf=lambda i, j: 'primer' if j >= 4 else 'skin'); q = Sec((a + b) / 2)
        for y in np.linspace(a + .06, b - .06, 6):                                # рёбра изнанки
            q = Sec(y); sp.hull([at(q.xf + (q.xb - q.xf) * k, y + e, q.up(q.xf + (q.xb - q.xf) * k) - z * min(1., q.h / .2)) for e in (-.007, .007) for k, z in ((.10, .006), (.10, .012), (.55, .018), (.55, .038), (.88, .026), (.88, .054))], bev=0, zone='primer')
        for y in (a + (b - a) * .27, a + (b - a) * .73):                          # рычаг панели и вилка в кармане
            q = Sec(y); X_ = lambda k: q.xf + (q.xb - q.xf) * k; sp.hull([at(X_(k), y + e, q.up(X_(k)) - z) for e in (-.020, .020) for k, z in ((.97, .012), (.97, .060), (.80, .064), (.62, .020))], bev=0, zone='rail')
            for e in (-.036, .036): w.hull([at(X_(k), y + e + f, q.up(X_(k)) - z) for f in (-.006, .006) for k, z in ((1.0, .012), (.99, .072), (.70, .058), (.93, .018))], bev=0, zone='steel')
    le, c, tc = _w(18.0); w.hull([(HP.x + le - q, (HP.y + 18.35 + r) * sg, HP.z + z) for q, r, z in ((.34, .02, -.03), (.34, .02, .03), (.62, .30, -.02), (.62, .30, .02), (.75, .28, 0), (.38, -.05, 0))], bev=0, zone='lamp_r' if sg > 0 else 'lamp_g')
    for y in (15.6, 16.2, 16.8, 17.4, 18.0): q = Sec(y); wick(w, at(q.te, y, q.up(q.te)), (-1, 0, -.12))


def _f(z): le = float(H.F_LE(z)); return le, float(H.F_TE(z)) - le, float(H.F_TC(z))


def tail():
    b = PARTS['Body_R']; RU = (2.98, 6.12); ub = .70; n = 13
    def side(z, a, u1): le, c, tc = _f(z); return prof(-le, c, tc, a, u1, n), le, c, tc
    def fin_(z, cut):
        """Сечение киля; в зоне руля сзади вогнутая ниша, в которой прячется носок руля."""
        q, le, c, tc = side(z, 0, ub if cut else 1.); h = thick(ub) * tc * c; x = -le - (ub if cut else 1.) * c; e = [(x + .012, -h + .012), (x + .62 * h, -h * .78), (x + h * 1.18 + .02, 0), (x + .62 * h, h * .78), (x + .012, h - .012)] if cut else [(x, 0)] * 5; m = q[:, 1] * 0; return [(p[0] + OX, p[1], z + OZ) for p in np.concatenate([q, np.array(e)])]
    def rud(z):
        le, c, tc = _f(z); u = np.linspace(ub + .006, 1., 7); h = float(thick(ub + .006)) * tc * c; x = -le - (ub + .006) * c; U = [(-le - k * c, zs(0, k, tc, True) * c) for k in u[::-1]]; L = [(-le - k * c, zs(0, k, tc, False) * c) for k in u]; N = [(x + h * math.cos(math.radians(a)), h * math.sin(math.radians(a))) for a in (62, 38, 13, -13, -38, -62)]; return [(p[0] + OX, p[1], z + OZ) for p in U + N + L]
    zs_ = [(z, 0) for z in (.7, 1.3, 1.9, 2.3, 2.62, RU[0])] + [(z, 1) for z in ys_(RU[0], RU[1], .55)] + [(z, 0) for z in (RU[1], 6.22, 6.34, 6.46, 6.56, 6.64, 6.70, 6.74)]; Q = [fin_(z, c) for z, c in zs_]; m = len(Q[0]); loft(b, Q, 'skin', zf=lambda i, j: 'cove' if zs_[i][1] and zs_[i + 1][1] and j >= m - 6 else 'skin')
    r = Part('Rudder', 'M_tail', 'Body_R', W3((-(H.F_LE(4.55) + (H.F_TE(4.55) - H.F_LE(4.55)) * ub), 0, 4.55))); loft(r, [rud(z) for z in ys_(RU[0] + .018, RU[1] - .018, .5)], 'skin', zf=lambda i, j: 'cove' if 7 <= j < 12 else 'skin')
    le, c, tc = _f(6.60); b.hull([W3((-le - c + x, y, z)) for x, y, z in ((.02, -.022, 6.50), (.02, .022, 6.50), (.03, -.018, 6.66), (.03, .018, 6.66), (-.07, -.012, 6.53), (-.07, .012, 6.53), (-.06, 0, 6.64))], bev=0, zone='lamp_w')      # хвостовой огонь на законцовке
    b.rev([(-x, q) for x, q in ((36.7, 0), (36.95, .10), (37.6, .20), (38.6, .30), (39.8, .36), (40.9, .36), (41.7, .29), (42.4, .17), (42.8, .07), (42.95, 0))][::-1], W3((0, 0, H.S_Z)), (1, 0, 0), n=26, zone='skin')
    # обтекатели станции помех по бокам хвоста и снизу
    for s in (1, -1): _egg(b, W3((-38.25, .80 * s, .12)), (.95, .24, .40), 'skin', 16)
    _egg(b, W3((-39.6, 0, -.70)), (.62, .26, .17), 'skin', 12); b.bb(W3((-37.35, -.05, -1.12)), W3((-37.05, .05, -.8)), zone='skin', bev=.01)
    for sg, s in ((1, 'L'), (-1, 'R')):                                          # цельноповоротный стабилизатор: плоская корневая нервюра и ось
        t = Part('Stab_' + s, 'M_tail', 'Body_R', W3((-40.35, .45 * sg, H.S_Z))); R = []
        for y in [.30] + ys_(.6, 6.3, .72) + [6.48, 6.64, 6.78, 6.89, 6.97, 7.02, 7.04]: le, c, tc = float(H.S_LE(y)), float(H.S_TE(y) - H.S_LE(y)), float(H.S_TC(y)); q = prof(-le, c, tc, 0, 1., 15); R.append([(x + OX, y, z * .92 + H.S_Z + OZ) for x, z in q])
        loft(t, R, 'skin', sg); t.cyl(W3((-40.35, .16 * sg, H.S_Z)), W3((-40.35, .34 * sg, H.S_Z)), .13, n=14, zone='steel')


def _egg(p, c, r, zone, n, hi=False):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=n if lib.LITE else n * 2, v_segments=max(6, n // 2) if lib.LITE else n, radius=1); bm.transform(M.Rotation(math.pi / 2, 4, 'Y')); p._take(bm, zone, hi, M.Translation(c) @ M.Diagonal((*r, 1)))


def canards():
    """Носовые рули: стреловидные, с острой законцовкой, на круглых основаниях с зазором у борта."""
    b = PARTS['Body_F']
    for sg in (1, -1):
        R = []
        for k in (0, .2, .4, .6, .78, .90, .97, 1.): y, z = .70 + .88 * k, -.09 - .45 * k; r = max(0., k - .9) / .1; le = 4.05 + 1.22 * k + .10 * r * r; c = .98 - .76 * k - .14 * r * r; q = prof(-le, c, .075 - .03 * k, 0, 1., 11); R.append([(x + OX, y + dz * .45, z + dz * .9 + OZ) for x, dz in q])
        loft(b, R, 'skin', sg); d = V((0, .89 * sg, -.455)).normalized(); c = V(W3((-4.62, .70 * sg, -.09))); b.rev([(-.05, .20), (.030, .195), (.040, .17), (.042, 0)], c, d, n=20, zone='skin')
