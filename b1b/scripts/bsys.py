"""Корпус по кускам, гондолы, шасси, отсеки, барабан с ракетами."""
from bwing import *
from lib import circle, rrect
ALL = (1, -1)
def z0(l, c): return 'glassb' if l in ('lob', 'bok', 'brow') else 'radomeb' if c[0] < 1.85 else 'skin'


def skins():
    f = True; mk = lambda n, m, par, a, b, piv: (Part(n, m, par, W3(piv)), a, b); OPEN = {'noseF', 'noseR', 'main', 'leg', 'slot', 'Bay1', 'Bay2', 'Bay3'}
    for p, a, b in (mk('Body_C', 'M_mid', None, CUT_M, CUT_R, (-24, 0, H.GROUND)), mk('Body_F', 'M_fore', 'Body_C', 0, CUT_F, (-10, 0, 1)), mk('Body_M', 'M_fore', 'Body_C', CUT_F, CUT_M, (-20, 0, 1)), mk('Body_R', 'M_tail', 'Body_C', CUT_R, 99, (-33.4, 0, 1))):
        patch(p, lambda l, c: a <= c[0] < b and l not in OPEN, z0, fine=f)
    D = 'M_doors'
    for b in BAYS:
        a, c, w = BAYS[b]
        for sg, s in ((1, 'L'), (-1, 'R')): q = Part(f'{b}_Door_{s}', D, 'Body_M' if b != 'Bay3' else 'Body_C', W3(tuple(F.X((a + c) / 2, F.t_y((a + c) / 2, w)) * (1, sg, 1)))); patch(q, lambda l, c_: l == b, lambda l, c_: 'skin', side=(sg,), thick=.045, fine=f)
    a, m, e, w = NOSEBAY
    for sg, s in ((1, 'L'), (-1, 'R')):
        q = Part('NoseDoor_' + s, D, 'Body_F', W3(tuple(F.X((a + m) / 2, F.t_y((a + m) / 2, w)) * (1, sg, 1)))); patch(q, lambda l, c: l == 'noseF', lambda l, c: 'skin', side=(sg,), thick=.035, fine=f)
        q = Part('MainDoor_' + s, D, 'Body_C', W3(tuple(F.X(25, F.t_y(25, MAINBAY[2])) * (1, sg, 1)))); patch(q, lambda l, c: l == 'main', lambda l, c: 'skin', side=(sg,), thick=.04, fine=f)
        q = Part('LegDoor_' + s, D, 'Body_C', W3(tuple(F.X(25.6, F.t_y(25.6, LEGBAY[3])) * (1, sg, 1)))); patch(q, lambda l, c: l == 'leg', lambda l, c: 'skin', side=(sg,), thick=.035, fine=f)
    q = Part('NoseDoor_Aft', D, 'Body_F', W3(tuple(F.X(e, 1.)))); patch(q, lambda l, c: l == 'noseR', lambda l, c: 'skin', thick=.035, fine=f)
    # отсеки: белые внутри, рёбра шпангоутов
    B, C, N = PARTS['Body_M'], PARTS['Body_C'], PARTS['Body_F']
    for b, p in (('Bay1', B), ('Bay2', B), ('Bay3', C)):
        a, c, w = BAYS[b]; top = min(float(F.X(x, F.t_y(x, w, False))[2]) for x in np.linspace(a, c, 9)) - .09; mid = min(float(F.X(x, F.t_y(x, .66, False))[2]) for x in np.linspace(a, c, 9)) - .10; full(p, a, c, w, top, 'bay', mid)
        for i in range(5):
            x = -(a + (c - a) * (i + .5) / 5)
            for sg in ALL: p.bb(W3((x - .035, sg * (w - .005), -.38 if b != 'Bay3' else -.42)), W3((x + .035, sg * (w - .075), top - .06)), zone='bay', bev=0)
            p.bb(W3((x - .035, -.60, mid - .07)), W3((x + .035, .60, mid - .005)), zone='bay', bev=0)
    full(N, a := NOSEBAY[0], NOSEBAY[2], NOSEBAY[3], .80, 'white2')
    for sg in ALL:
        mainwell(C, sg); slotin(C, sg)
    pod(); bits()


def full(p, a, c, w, top, zone, mid=None, y1=.62):
    """Отсек во всю ширину: стенки от кромки выреза вверх, потолок посередине выше (mid)."""
    mid = top if mid is None else mid; ce = lambda y: float(np.interp(abs(y), [y1, w], [mid, top])) if w > y1 else top; H_ = [F.X(*q) for q in belly(a, c, 0, w)]; A = [q for q in H_ if abs(q[0] + c) < 1e-3 and q[1] < w - .01]; A.sort(key=lambda q: q[1]); C = sorted([q for q in H_ if abs(q[0] + a) < 1e-3 and q[1] < w - .01], key=lambda q: q[1]); S = sorted([q for q in H_ if q[1] >= w - .01], key=lambda q: q[0])
    L = A[1:] + S + C[1:][::-1]; P = L + [C[0]] + [q * (1, -1, 1) for q in L[::-1]] + [A[0]]; bm = bmesh.new(); lo = [bm.verts.new(W3(q)) for q in P]; up = [bm.verts.new(W3((q[0], q[1], ce(q[1])))) for q in P]; n = len(P)
    for i in range(n): bm.faces.new((lo[i], lo[(i + 1) % n], up[(i + 1) % n], up[i]))
    ys = sorted({round(q[1], 4) for q in P if q[0] < -c + 1e-3}); ys = [y for y in ys] ; e = [[bm.verts.new(W3((-x, y, ce(y)))) for y in ys] for x in (c, a)]
    for j in range(len(ys) - 1): bm.faces.new((e[0][j], e[0][j + 1], e[1][j + 1], e[1][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-3); bm.normal_update(); m = V(W3((-(a + c) / 2, 0, (top + float(A[0][2])) / 2)))
    for f in bm.faces:
        if f.normal.dot(m - f.calc_center_median()) < 0: f.normal_flip()
    p._take(bm, zone, False)


def mainwell(p, sg):
    """Ниша основной стойки: у оси под колёса, снаружи под саму стойку."""
    a, c, y0, y1 = MAINBAY; d, e, _, y2 = LEGBAY; up = lambda y0, y1, a, c: min(float(F.X(x, F.t_y(x, y, False))[2]) for x in np.linspace(a, c, 7) for y in (y0, y1)) - .09; Q = lambda B: [F.X(*q) for q in B]
    P = Q(belly(a, c, y0, y1)); W = [q for q in P if not (q[1] > y1 - .02 and -e < q[0] < -d)]; k = next(i for i in range(len(W)) if W[i - 1][0] < W[i][0] - 1. and W[i][1] > y1 - .02); lo = Q([(e, F.t_y(e, y)) for y in np.linspace(y1, y2, 4)]); hi = Q([(d, F.t_y(d, y)) for y in np.linspace(y2, y1, 4)]); mid = Q([(x, F.t_y(x, y2)) for x in np.linspace(e, d, 12)[1:-1]])
    walls(p, [q * (1, sg, 1) for q in W[:k] + lo + mid + hi + W[k:]], up(y0, y2, a, c), 'white2')


def walls(p, P, top, zone):
    bm = bmesh.new(); a = [bm.verts.new(W3(q)) for q in P]; b = [bm.verts.new(W3((q[0], q[1], top))) for q in P]; n = len(a); cx = V((sum(q[0] for q in P) / n + OX, sum(q[1] for q in P) / n, (top + P[0][2]) / 2 + OZ))
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    t = bm.faces.new(b); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
    if t.normal.z > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[t]); p._take(bm, zone, False)


def slotin(p, sg):
    P = [F.X(*q) for q in slot()]; bm = bmesh.new(); a = [bm.verts.new(W3((q[0], q[1] * sg, q[2]))) for q in P]; b = [bm.verts.new(W3((q[0], (2.7 + .25 * max(0, (-q[0] - 29) / 2.2)) * sg, q[2]))) for q in P]; n = len(a)
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    e = bm.faces.new(b); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
    if e.normal.y * sg < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=[e]); p._take(bm, 'black', False)


# ---------- гондолы ----------
def nacelles():
    f = True; n = 72 if f else 40; st = np.unique(np.concatenate([[H.N0, 20.9, 21.5, 22.4], np.linspace(23.4, H.N1, 14 if f else 9)])); rake = lambda s, y: (y - 2.3) * .55 * max(0, 1 - (s - H.N0) / 3.6)
    for sg, s in ((1, 'L'), (-1, 'R')):
        p = Part('Nacelle_' + s, 'M_eng', 'Body_C', W3((-26, 3.6 * sg, -1.3))); R = []
        for q in st: c = H.nacelle(q, n); R.append([(x + OX - rake(q, y), y, z + OZ) for x, y, z in c])
        loft(p, R, 'skin', sg, caps=(0, 0))
        # передний торец с двумя проёмами, губа тонкая
        o = H.nacelle(H.N0, n); L = [(y, z) for _, y, z in o]; ho = [rrect(2.33, -1.73, 3.325, -.62, .07, 3), rrect(3.405, -1.73, 4.40, -.62, .07, 3)]; bm = lib._poly(L, ho)
        for v in bm.verts: y, z, _ = v.co; v.co = (-H.N0 + OX - rake(H.N0, y), y * sg, z + OZ)
        bm.normal_update()
        if sum(g.normal.x * g.calc_area() for g in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        p._take(bm, 'skin', False)
        for h in ho:
            bm = bmesh.new(); D = [0, .5, 1.6, 2.6]; G_ = [[bm.verts.new((-H.N0 + OX - rake(H.N0, y) * (1 - k / 3) - d, y * sg, z + OZ)) for y, z in h] for k, d in enumerate(D)]; lay = bm.faces.layers.int.new('zone'); m = len(h)
            for i in range(len(D) - 1):
                for j in range(m): bm.faces.new((G_[i][j], G_[i][(j + 1) % m], G_[i + 1][(j + 1) % m], G_[i + 1][j]))[lay] = Z['skin' if i == 0 else 'ducts']
            e = bm.faces.new(G_[-1]); e[lay] = Z['black']; bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
            if e.normal.x < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
            p._take(bm, None, False); yc = (h[0][0] + h[3][0]) / 2; ym = sum(q[0] for q in h) / len(h)
            for k in (-.2, .2): x = -H.N0 + OX - rake(H.N0, ym) - 1.0; p.hull([(x, (ym + k) * sg - .02, -1.71 + OZ), (x, (ym + k) * sg - .02, -.64 + OZ), (x - 1.4, (ym + k + .12) * sg - .02, -1.71 + OZ), (x - 1.4, (ym + k + .12) * sg - .02, -.64 + OZ), (x - 1.4, (ym + k + .12) * sg + .02, -1.71 + OZ), (x - 1.4, (ym + k + .12) * sg + .02, -.64 + OZ), (x, (ym + k) * sg + .02, -1.71 + OZ), (x, (ym + k) * sg + .02, -.64 + OZ)], bev=0, zone='ducts')
        # задний торец и сопла: лепестки, тяги, жаровая труба
        o = R[-1]; bm = bmesh.new(); vs = [bm.verts.new((a, b * sg, c)) for a, b, c in o]; g_ = bm.faces.new(vs); bm.normal_update()
        if g_.normal.x > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); p._take(bm, 'black', False)
        for i, y in enumerate(H.EY):
            c = W3((-H.N1, y * sg, H.EZ)); k = Part(f'Nozzle_{s}{i + 1}', 'M_eng', 'Nacelle_' + s, c); q = 36 if f else 24
            k.rev([(-.15, .70), (.10, .70), (.16, .685), (.52, .665), (.98, .60), (1.28, .548), (1.30, .532), (1.27, .515), (.95, .50), (.55, .44), (.35, .455), (-.4, .53), (-1.3, .53), (-1.3, 0)], c, (-1, 0, 0), n=q, zone=['skin', 'skin', 'nozzle', 'nozzle', 'nozzle', 'nozzle', 'nozzle', 'nozzin', 'nozzin', 'nozzin', 'nozzin', 'nozzin', 'black'])
            for j in range(12):
                a = 2 * math.pi * (j + .5) / 12; u = V((0, math.cos(a), math.sin(a))); w = V((0, -math.sin(a), math.cos(a))); X_ = V((-1, 0, 0))
                k.pipe([c + X_ * .12 + u * .735, c + X_ * .55 + u * .70, c + X_ * 1.0 + u * .62], .020, n=5, zone='nozzle'); k.prism([(.14, -.11), (.14, .11), (.95, .085), (.95, -.085)], 'z', 0, .012, bev=0, zone='nozzle', hi=True, xf=_fr(c, X_, w, u, .672, -.085))
            k.rev([(0, .20), (.18, .15), (.30, 0)], c + V((1.3, 0, 0)), (-1, 0, 0), n=12, zone='nozzin')


def _fr(c, x, y, z, r, slope):
    z2 = (z - x * slope).normalized() if slope else z; x2 = y.cross(z2); x2 = x2 if x2.dot(x) > 0 else -x2; m = M(((*x2, 0), (*x2.cross(y) .cross(x2), 0), (*z2, 0), (0, 0, 0, 1))).transposed(); m.translation = c + z * r; return m


# ---------- шасси ----------
NG = (-7.95, -.10); NW = (-7.83, H.GROUND + .435); MG = (-25.36, 1.86, .05); MW = (-25.36, 2.25, H.GROUND + .585); BF = ((-24.35, 1.16, -.34), (-25.22, 2.02, -1.50)); BA = ((-26.75, 1.47, -.25), (-25.53, 1.99, -1.32))      # подкосы: ось на корпусе, точка на стойке


def wheelset(name, c, par, R, W, y, sg=1, hub='white2', holes=10):
    """Пара колёс на одной оси."""
    p = Part(name, 'M_gear', par, W3(c)); w = W / 2; r = R * .52; n = 40 if not lib.LITE else 26; o = W3(c)
    for q in (1, -1):
        a = o + V((0, q * y, 0)); pr = [(-w * .55, r), (-w * .86, r * 1.10), (-w, R * .80), (-w * .93, R * .92), (-w * .70, R * .985), (-w * .35, R), (w * .35, R), (w * .70, R * .985), (w * .93, R * .92), (w, R * .80), (w * .86, r * 1.10), (w * .55, r)]
        if not lib.LITE: pr = [t for i, t in enumerate(pr) for t in ([t] if i not in (5, 6) else [t])]
        k = lib.FINE; lib.FINE = 3.; p.rev(pr, a, (0, q, 0), n=n, zone='tire', close=True); p.rev([(-w * .55, r), (-w * .2, r * .93), (-w * .2, 0)], a, (0, q, 0), n=n, zone='black', out=False); p.rev([(w * .55, r * 1.0), (w * .60, r * .97), (w * .42, r * .86), (w * .30, r * .50), (w * .52, r * .42), (w * .58, r * .20), (w * .56, 0)], a, (0, q, 0), n=n, zone=hub, out=True); lib.FINE = k
        for i in range(holes): t = 2 * math.pi * i / holes; p.cyl(a + V((math.cos(t) * r * .70, q * w * .30, math.sin(t) * r * .70)), a + V((math.cos(t) * r * .70, q * w * .425, math.sin(t) * r * .70)), .024 if holes < 20 else .020, n=10, zone='black', hi=True)
        if not lib.LITE:
            for g in (-.24, -.08, .08, .24): p.rev([(g * W - .010, R * .996), (g * W - .008, R * 1.0035), (g * W + .008, R * 1.0035), (g * W + .010, R * .996)], a, (0, 1, 0), n=48, zone='black', hi=True)
    p.cyl(o - V((0, y, 0)), o + V((0, y, 0)), .07, n=12, zone='white2')


def gear():
    f = lib.FINE; lib.FINE = 2.2; w = 'white2'
    # передняя стойка
    p = Part('NoseGear', 'M_gear', 'Body_F', W3((NG[0], 0, NG[1]))); a = V(W3((NG[0], 0, NG[1]))); b = V(W3((NW[0], 0, NW[1]))); d = (b - a).normalized(); L = (b - a).length; at = lambda t, y=0., x=0.: a + d * (L * t) + V((x, y, 0))
    p.cyl(at(.16), at(.66), .13, .115, n=18, zone=w, bev=.01); p.cyl(at(.66), at(.71), .15, n=18, zone=w, bev=.012); p.cyl(at(.71), at(.93), .085, n=16, zone='oleo'); p.cyl(at(.90), at(1.02), .11, n=14, zone=w, bev=.01); p.cyl(a - V((0, .40, 0)), a + V((0, .40, 0)), .07, n=12, zone=w)
    for s in ALL:
        p.pipe([at(.02, .33 * s), at(.44, .07 * s)], .055, n=8, zone=w); p.pipe([at(.03, .30 * s, .62), at(.22, .20 * s, .35), at(.50, .06 * s, .06)], .042, n=8, zone=w); p.pipe([at(.03, .30 * s, .62), at(.02, .33 * s)], .036, n=8, zone=w); p.pipe([at(.24, .17 * s), at(.22, .20 * s, .35)], .03, n=6, zone=w)
        c = at(.55, .24 * s, .14); p.rev([(-.09, .03), (-.05, .09), (0, .105), (.025, .10), (.025, 0)], c, (1, 0, 0), n=16, zone=['white2', 'white2', 'white2', 'lamp_w']); p.pipe([c - V((.05, 0, 0)), at(.57)], .022, n=6, zone=w)
    c = at(.62, .16, .16); p.rev([(-.07, .03), (-.04, .07), (0, .08), (.02, .075), (.02, 0)], c, (1, 0, 0), n=14, zone=['white2', 'white2', 'white2', 'lamp_w'])
    p.box(at(.40, 0, .10), (.08, .16, .34), bev=.012, zone=w); p.pipe([at(.72, 0, -.11), at(.80, 0, -.30), at(.93, 0, -.10)], .032, n=6, zone=w); p.box(at(.66, 0, .15), (.10, .20, .10), bev=.015, zone=w)
    for i in range(5): p.pipe([at(.18 + .02 * i, .05 * (i - 2), .12), at(.42, .05 * (i - 2), .15), at(.70, .03 * (i - 2), .14), at(.92, .10 * (i - 2) / 2, .06)], .009, n=5, zone='black', hi=True, smooth=2)
    lib.FINE = f; wheelset('NoseWheel', (NW[0], 0, NW[1]), 'NoseGear', .435, .28, .255); lib.FINE = 2.2
    for sg, s in ((1, 'L'), (-1, 'R')):
        q = lambda x, y, z: V(W3((x, y * sg, z))); p = Part('MainGear_' + s, 'M_gear', 'Body_C', q(*MG)); a = q(*MG); b = q(*MW); mid = q(MW[0], 2.14, -1.55); at = lambda t: a.lerp(mid, t)
        p.cyl(at(-.02), at(.80), .165, .155, n=20, zone=w, bev=.012); p.cyl(at(.80), at(.90), .20, n=20, zone=w, bev=.015); p.cyl(at(.90), mid + V((0, 0, -.62)), .115, n=18, zone='oleo'); p.cyl(mid + V((0, 0, -.55)), b + V((0, 0, -.12)), .15, .14, n=16, zone=w, bev=.012)
        p.cyl(a - V((.62, 0, 0)), a + V((.62, 0, 0)), .085, n=12, zone=w)
        # складывающийся подкос вперёд и к оси, боковой раскос, тёмные щитки на них
        A, E, G_ = q(*BF[0]), q(-24.80, 1.58, -.92), q(*BF[1]); k = Part('BraceF_' + s, 'M_gear', 'Body_C', A); k.pipe([A, E], .085, n=12, zone=w); k.pipe([E, G_], .075, n=12, zone=w); k.cyl(E - V((.10, 0, 0)), E + V((.10, 0, 0)), .13, n=14, zone=w, bev=.01)
        pl = lambda a, b, k0, k1, y: k.hull([a + V((k0, 0, y)), a + V((k1, 0, y)), b + V((k0, 0, y)), b + V((k1, 0, y)), a + V((k0, 0, y - .035)), a + V((k1, 0, y - .035)), b + V((k0, 0, y - .035)), b + V((k1, 0, y - .035))], bev=0, zone='skin')
        pl(A.lerp(E, .02), E.lerp(A, .06), -.20, .24, -.13); pl(E.lerp(G_, .02), G_.lerp(E, -.12), -.30, .30, -.15)
        k = Part('BraceA_' + s, 'M_gear', 'Body_C', q(*BA[0])); k.pipe([q(-26.75, 1.62, -.25), q(-25.52, 2.02, -1.30)], .055, n=10, zone=w); k.pipe([q(-26.75, 1.32, -.25), q(-25.55, 1.96, -1.34)], .038, n=8, zone=w); k.cyl(q(-26.75, 1.28, -.25), q(-26.75, 1.66, -.25), .05, n=10, zone=w)
        for x in (-25.02, -25.70): p.pipe([q(x, 1.42, -.10), q(-25.36 + (x + 25.36) * .55, 1.94, -1.18)], .058, n=10, zone=w)
        p.pipe([q(-25.02, 1.42, -.10), q(-25.36, 1.68, -.62), q(-25.70, 1.42, -.10)], .040, n=8, zone=w); p.pipe([q(-25.17, 1.94, -1.18), q(-25.36, 1.68, -.62), q(-25.55, 1.94, -1.18)], .036, n=8, zone=w)
        p.box(q(-25.36, 2.10, -1.38), (.52, .22, .24), bev=.02, zone=w); p.cyl(q(-25.72, 2.12, -1.38), q(-25.0, 2.12, -1.38), .075, n=12, zone=w); p.pipe([mid + V((-.19, 0, -.05)), mid + V((-.46, 0, -.52)), b + V((-.14, 0, .14))], .045, n=8, zone=w)
        for i in range(4): p.pipe([a + V((.17, .05 * i - .1, -.2)), at(.5) + V((.18, .05 * i - .1, 0)), mid + V((.17, .04 * i - .08, -.25)), b + V((.2, .1 * i - .2, .15))], .010, n=5, zone='black', hi=True, smooth=2)
        g = Part('Bogie_' + s, 'M_gear', 'MainGear_' + s, b); g.cyl(b - V((.62, 0, 0)), b + V((.62, 0, 0)), .125, n=16, zone=w, bev=.012); g.cyl(b - V((0, .19, 0)), b + V((0, .19, 0)), .15, n=16, zone=w, bev=.012)
        for t in ALL:
            g.pipe([b + V((.60, .13 * t, .15)), b + V((-.60, .13 * t, .15))], .026, n=6, zone='oleo')
            for x in ALL: g.cyl(b + V((x * .60, .10 * t, 0)), b + V((x * .60, .26 * t, 0)), .20, n=16, zone='steel'); g.cyl(b + V((x * .60 + .0, .12 * t, .10)), b + V((x * .60, .24 * t, .13)), .05, n=8, zone='black', hi=True)
        lib.FINE = f
        for i, x in ((1, .60), (2, -.60)): wheelset(f'MainWheel_{s}{i}', (MW[0] + x, MW[1] * sg, MW[2]), 'Bogie_' + s, .585, .40, .43, holes=24)
        lib.FINE = 2.2
    lib.FINE = f


# ---------- контейнер прицела, антенны, приёмники ----------
def pod():
    p = PARTS['Body_M']; y = -1.24; z = -1.02
    p.hull([W3((x, y + k, h)) for x, h in ((-11.25, -.30), (-13.05, -.30), (-11.75, -.86), (-13.0, -.86)) for k in (-.05, .05)], bev=.012, zone='skin'); c = W3((0, y, z)); X0 = lambda s: c + V((-s, 0, 0))
    p.rev([(0, 0), (.02, .10), (.10, .155), (.32, .165), (.42, .155), (2.0, .155), (2.08, .16), (2.32, .15), (2.38, .10), (2.38, 0)], X0(10.95), (-1, 0, 0), n=20, zone='skin'); p.box(X0(11.05) + V((0, 0, 0)), (.16, .20, .20), bev=.03, zone='black'); p.bb(X0(12.95) + V((-.36, -.02, .1)), X0(12.95) + V((0, .02, .24)), zone='skin', bev=0)


def bits():
    b, m, c = PARTS['Body_F'], PARTS['Body_M'], PARTS['Body_C']; f = lib.FINE; lib.FINE = 3.
    def blade(p, s, t, h=.26, ch=.20, sg=1, lean=.10, low=False):
        o = F.X(s, t) * (1, sg, 1); n = F.nrm(s, t) * (1, sg, 1); o, n = V(W3(o)), V(n); x = V((-1, 0, 0)); w = n.cross(x).normalized(); p.hull([o - x * ch / 2 + w * .012 - n * .03, o - x * ch / 2 - w * .012 - n * .03, o + x * ch / 2 + w * .008 - n * .03, o + x * ch / 2 - w * .008 - n * .03, o + n * h + x * (lean - ch * .22) + w * .006, o + n * h + x * (lean - ch * .22) - w * .006, o + n * h + x * (lean + ch * .3)], bev=0, zone='skin')
    blade(b, 8.75, 0); blade(m, 14.9, 0, .22); blade(m, 12.1, .06, .10, .12); blade(b, 9.2, 1., .20); blade(m, 20.0, 1., .22); blade(c, 21.9, .985, .20); blade(c, 27.9, 1., .2)
    for sg in ALL:                                                              # изогнутые приёмники давления по бокам носа
        for s, t in ((2.62, .335), (2.80, .50), (3.02, .655)):
            o, n = V(W3(F.X(s, t) * (1, sg, 1))), V(F.nrm(s, t) * (1, sg, 1)); b.pipe([o - n * .02, o + n * .13, o + n * .145 + V((.09, 0, 0))], .013, n=5, zone='steel')
    for p, q in ((b, 7.64), (m, 12.44)):                                         # жёлтые обтекатели спутниковой связи на хребте
        o, n = V(W3(F.X(q, 0))), V(F.nrm(q, 0)); p.rev([(-.03, .25), (.015, .245), (.045, .225), (.075, .16), (.09, .07), (.093, 0)], o, n, n=24, zone='cover')
    blade(m, 16.12, 0, .16, .34); blade(b, 9.62, 0, .12, .12)
    for sg in ALL:
        blade(m, 16.40, .32, .27, .46, sg, .16); blade(c, 21.95, .115, .22, .30, sg); blade(c, 27.4, .10, .12, .16, sg)
        for q in (28.95, 29.24):                                                # два коротких патрубка за крылом
            o, n = V(W3(F.X(q, .345) * (1, sg, 1))), V(F.nrm(q, .345) * (1, sg, 1)); w = n.cross(V((-1, 0, 0))).normalized(); x = V((-1, 0, 0)); H_ = [o + x * i + w * j + n * k for i, k in ((-.10, .16), (.10, .19), (-.10, -.05), (.10, -.05)) for j in (-.17, .17)]; c.hull(H_, bev=.01, zone='skin'); c.hull([o + x * .101 + w * j + n * k for j in (-.14, .14) for k in (.02, .165)] + [o + x * .106 + w * j + n * k for j in (-.13, .13) for k in (.03, .155)], bev=0, zone='black')
    lib.FINE = f


# ---------- барабан и ракеты ----------
def missile_bm(p, xf, fold=True):
    """Крылатая ракета, только наружная форма: гранёный корпус со скосами, сложенные или раскрытые крылья, один киль. Начало координат в середине корпуса."""
    L = 4.27
    def sec(x, w, ht, hb, k):
        Q = [(w, 0), (w * k, ht), (-w * k, ht), (-w, 0), (-w * .72, -hb), (w * .72, -hb)]; o = []
        for i in range(6):                                                      # каждый угол снят узкой фаской
            a, b, c = (np.array(Q[j % 6]) for j in (i - 1, i, i + 1)); q = min(.030, w * .22) / np.linalg.norm(a - b), min(.030, w * .22) / np.linalg.norm(c - b); o += [b + (a - b) * min(.4, q[0]), b + (c - b) * min(.4, q[1])]
        return [(x, *q) for q in o]
    R = [sec(L / 2, .012, .008, .008, .7), sec(L / 2 - .05, .045, .032, .030, .7), sec(L / 2 - .18, .110, .078, .073, .7), sec(L / 2 - .50, .205, .143, .137, .72), sec(L / 2 - .95, .265, .19, .18, .74), sec(L / 2 - 1.5, .275, .205, .195, .74), sec(0, .275, .205, .195, .74), sec(-L / 2 + .75, .275, .205, .195, .74), sec(-L / 2 + .22, .235, .17, .17, .74), sec(-L / 2, .185, .13, .13, .74)]
    loft(p, R, 'missile', xf_=xf, zf=lambda i, j: 'mslnose' if i < 3 else 'missile'); H_ = lambda P, z='missile': p.hull([xf @ V(q) for q in P], bev=0, zone=z)
    H_([(-L / 2 + .55, .09, -.17), (-L / 2 + .55, -.09, -.17), (-L / 2 + 1.0, .075, -.17), (-L / 2 + 1.0, -.075, -.17), (-L / 2 + .95, .07, -.255), (-L / 2 + .95, -.07, -.255), (-L / 2 + .55, .085, -.225), (-L / 2 + .55, -.085, -.225)]); H_([(-L / 2 + .976, .058, -.20), (-L / 2 + .976, -.058, -.20), (-L / 2 + .962, .052, -.246), (-L / 2 + .962, -.052, -.246), (-L / 2 + .99, .052, -.21), (-L / 2 + .99, -.052, -.21)], 'black')
    t = .22 if fold else .44; H_([(-L / 2 + .46, .012, .14), (-L / 2 + .46, -.012, .14), (-L / 2 + .05, .012, .11), (-L / 2 + .05, -.012, .11), (-L / 2 + .12, .007, t), (-L / 2 - .02, .007, t), (-L / 2 + .12, -.007, t), (-L / 2 - .02, -.007, t)]) if not fold else H_([(-L / 2 + .46, .0, .165), (-L / 2 + .05, .0, .135), (-L / 2 + .44, .20, .160), (-L / 2 + .02, .16, .140), (-L / 2 + .44, .20, .172), (-L / 2 + .05, .0, .160)])
    for s in ALL:
        if fold: H_([(.62, .02 * s, -.197), (.62, .10 * s, -.197), (-.62, .03 * s, -.197), (-.62, .15 * s, -.197), (.60, .03 * s, -.224), (.60, .09 * s, -.224), (-.62, .04 * s, -.224), (-.62, .14 * s, -.224)])
        elif fold is False: H_([(.34, .10 * s, -.180), (-.10, .10 * s, -.180), (.32, .10 * s, -.222), (-.08, .10 * s, -.222), (-.30, 1.18 * s, -.190), (-.52, 1.20 * s, -.190), (-.32, 1.18 * s, -.206), (-.50, 1.20 * s, -.206)])
    for x in (.38, -.38): H_([(x - .05, a, b) for a in (-.02, .02) for b in (.18, .232)] + [(x + .05, a, b) for a in (-.02, .02) for b in (.18, .232)], 'steel')


DRUM = {'Bay1': (1, .565), 'Bay2': (2, .555), 'Bay3': (3, .47)}; RD = .745


def missiles():
    """Поворотные барабаны на восемь ракет во втором и третьем отсеках."""
    for b, (k, zc) in DRUM.items():
        a, c, w = BAYS[b]; o = V(W3((-(a + c) / 2, 0, zc))); d = Part(f'Drum_{k}', 'M_msl', {'Bay1': 'Body_F', 'Bay2': 'Body_M', 'Bay3': 'Body_C'}[b], o); d.cyl(o - V((2.16, 0, 0)), o + V((2.16, 0, 0)), .17, n=16, zone='steel'); at = M.Translation((0, o.y, o.z))
        for x in (-1.75, -.38, .38, 1.75): d.prism(circle(0, 0, .30, 16), 'x', x - .05 + o.x, x + .05 + o.x, bev=0, zone='white2', xf=at)
        for i in range(8):
            t = 2 * math.pi * i / 8; r = M.Translation(o) @ M.Rotation(t, 4, 'X')
            for x in (.38, -.38): d.hull([r @ V((x + q, y, z)) for q in (-.045, .045) for y, z in ((-.07, -.27), (.07, -.27), (-.05, -.525), (.05, -.525))], bev=0, zone='white2')
            q = Part(f'Msl_{k}{i}', 'M_msl', d.name, o + V((0, math.sin(t), -math.cos(t))) * RD); missile_bm(q, r @ M.Translation((0, 0, -RD)))


def flying():
    """Отдельная ракета: корпус и два крыла на своих осях, крылья в раскрытом положении. Начало координат в середине корпуса."""
    p = Part('Missile_Body', 'M_msl', None, (0, 0, 0)); missile_bm(p, M.Identity(4), None)
    for s, n in ((1, 'L'), (-1, 'R')): Part('Missile_Wing_' + n, 'M_msl', 'Missile_Body', (.12, .10 * s, -.20)).hull([(.34, .10 * s, -.180), (-.10, .10 * s, -.180), (.32, .10 * s, -.222), (-.08, .10 * s, -.222), (-.30, 1.18 * s, -.190), (-.52, 1.20 * s, -.190), (-.32, 1.18 * s, -.206), (-.50, 1.20 * s, -.206)], bev=0, zone='missile')
    return p
