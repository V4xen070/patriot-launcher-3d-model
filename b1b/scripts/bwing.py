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


def wing(sg, s):
    fine = True; h = .8 if fine else 1.5; n = 13 if fine else 8; w = Part('Wing_' + s, 'M_wing', 'Body_C', (HP.x, HP.y * sg, HP.z)); R = []; Zf = []
    def add(y, a, b): le, c, tc = _w(y); R.append(P3(prof(le, c, tc, a, b, n, blunt=.05 if a else 0) if a else np.insert(prof(le, c, tc, 0, b, n), n, [prof(le, c, tc, 0, b, n)[n - 1]] * 4, axis=0), y)); Zf.append(a > 0)
    bf = lambda y: (_w(y)[0] - xf(y)) / _w(y)[1]
    for y in [-1.2, .8] + ys_(2.2, SLAT[0], .8): add(y, 0, 1.)
    add(SLAT[0], KS, 1.)
    for y in ys_(SLAT[0], FLAP[0], h)[1:]: add(y, KS, 1.)
    for y in ys_(FLAP[0], FLAP[1], h): add(y, KS, bf(y))
    for y in ys_(FLAP[1], SLAT[1], h): add(y, KS, 1.)
    for y in [SLAT[1], 17.95, 18.3, 18.6, 18.82, 18.95, 19.0]: add(y, 0, 1.)
    m = len(R[0]); loft(w, R, 'skin', sg, zf=lambda i, j: 'metal' if Zf[i] and Zf[i + 1] and n - 1 <= j <= n + 2 else 'skin')
    # хромированная полоса под предкрылком: верх носка основной части
    sl = Part('Slats_' + s, 'M_wing', 'Wing_' + s, (HP.x + 2.0, (HP.y + 17.0) * sg, HP.z)); R = []; k = 9 if fine else 6
    for y in ys_(SLAT[0] + .015, SLAT[1] - .015, h):
        le, c, tc = _w(y); u = KS * (1 - np.cos(np.linspace(0, np.pi / 2, k))); U = [(le - q * c, zs(0, q, tc, True) * c) for q in u[::-1]]; L = [(le - q * c, zs(0, q, tc, False) * c) for q in u[1:] * .45]; e = L[-1]; t = U[0]; R.append(P3(U + L + [(e[0] + .02, e[1] + .012), (le - KS * .30 * c, (zs(0, KS * .30, tc, True) - .008) * c * .55), (t[0] + .01, t[1] - .02)], y))
    loft(sl, R, 'skin', sg)
    fl = Part('Flaps_' + s, 'M_wing', 'Wing_' + s, (HP.x + float(xf(9.8)), (HP.y + 9.8) * sg, HP.z - .1)); R = []
    for y in ys_(FLAP[0] + .02, FLAP[1] - .02, h): le, c, tc = _w(y); a = bf(y) + .015; q = prof(le, c, tc, a, 1., 6 if fine else 4, blunt=.09); R.append(P3(q, y))
    loft(fl, R, 'skin', sg)
    sp = Part('Spoilers_' + s, 'M_wing', 'Wing_' + s, (HP.x + float(xb(11.4)) - .06, (HP.y + 11.4) * sg, HP.z + .12))
    for i in range(3):
        a = SPOIL[0] + (SPOIL[1] - SPOIL[0]) / 3 * i + .012; b = a + (SPOIL[1] - SPOIL[0]) / 3 - .024; R = []
        for y in (a, (a + b) / 2, b): le, c, tc = _w(y); u0, u1 = (le - xb(y) + .06) / c, (le - xf(y) - .015) / c; U = [(le - q * c, zs(0, q, tc, True) * c + .010) for q in np.linspace(u0, u1, 3)]; R.append(P3(U + [(x, z - .035) for x, z in U[::-1]], y))
        loft(sp, R, 'skin', sg)
    for y in np.linspace(5.35, 14.35, 6):                                        # кронштейны закрылка: видны только при выпущенном
        x = float(xf(y)); w.hull([(HP.x + x + a, (HP.y + y + k) * sg, HP.z - .055 + z) for a, z in ((.10, .035), (.10, -.045), (-.30, .012), (-.30, -.030), (-.12, -.045)) for k in (-.035, .035)], bev=0, zone='cover')
    le, c, tc = _w(18.0); w.hull([(HP.x + le - q, (HP.y + 18.35 + r) * sg, HP.z + z) for q, r, z in ((.34, .02, -.03), (.34, .02, .03), (.62, .30, -.02), (.62, .30, .02), (.75, .28, 0), (.38, -.05, 0))], bev=0, zone='lamp_r' if sg > 0 else 'lamp_g')


def _f(z): le = float(H.F_LE(z)); return le, float(H.F_TE(z)) - le, float(H.F_TC(z))


def tail():
    fine = True; n = 11 if fine else 7; b = PARTS['Body_R']; R = []; RU = (2.98, 6.12); ub = .70
    def sec(z, a, u1, bl=0.): le, c, tc = _f(z); q = prof(-le, c, tc, a, u1, n, blunt=bl); q[:, 1] -= [0.] * len(q); return [(x + OX, yy, z + OZ) for x, yy in q]
    Zs = [.7, 1.3, 1.9, 2.3, 2.62, RU[0]]; R = [sec(z, 0, 1.) for z in Zs] + [sec(z, 0, ub) for z in ys_(RU[0], RU[1], .55 if fine else .8)] + [sec(z, 0, 1.) for z in (RU[1], 6.3, 6.48, 6.62, 6.70, 6.74)]; loft(b, R, 'skin')
    r = Part('Rudder', 'M_tail', 'Body_R', W3((-(H.F_LE(4.55) + (H.F_TE(4.55) - H.F_LE(4.55)) * ub), 0, 4.55))); loft(r, [sec(z, ub + .008, 1., .10) for z in ys_(RU[0] + .015, RU[1] - .015, .8 if fine else 1.6)], 'skin')
    b.rev([(-x, q) for x, q in ((36.7, 0), (36.95, .10), (37.6, .20), (38.6, .30), (39.8, .36), (40.9, .36), (41.7, .29), (42.4, .17), (42.8, .07), (42.95, 0))][::-1], W3((0, 0, H.S_Z)), (1, 0, 0), n=20, zone='skin')
    # обтекатели станции помех по бокам хвоста и снизу
    for s in (1, -1): _egg(b, W3((-38.25, .80 * s, .12)), (.95, .24, .40), 'skin', 12)
    _egg(b, W3((-39.6, 0, -.70)), (.62, .26, .17), 'skin', 10); b.bb(W3((-37.35, -.05, -1.12)), W3((-37.05, .05, -.8)), zone='skin', bev=.01)
    for sg, s in ((1, 'L'), (-1, 'R')):
        t = Part('Stab_' + s, 'M_tail', 'Body_R', W3((-40.35, .45 * sg, H.S_Z))); R = []
        for y in [.28] + ys_(.6, 6.3, 1.0 if fine else 1.9) + [6.6, 6.82, 6.97, 7.04]: le, c, tc = float(H.S_LE(y)), float(H.S_TE(y) - H.S_LE(y)), float(H.S_TC(y)); q = prof(-le, c, tc, 0, 1., n); R.append([(x + OX, y, z * .92 + H.S_Z + OZ) for x, z in q])
        loft(t, R, 'skin', sg)


def _egg(p, c, r, zone, n, hi=False):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=n if lib.LITE else n * 2, v_segments=max(6, n // 2) if lib.LITE else n, radius=1); bm.transform(M.Rotation(math.pi / 2, 4, 'Y')); p._take(bm, zone, hi, M.Translation(c) @ M.Diagonal((*r, 1)))


def canards():
    b = PARTS['Body_F']
    for sg in (1, -1):
        R = []
        for k in (0, .5, .93, 1.): y, z = .70 + .88 * k, -.09 - .45 * k; le = 4.05 + 1.22 * k; c = .98 - .76 * k; q = prof(-le, c, .07 if k < 1 else .03, 0, 1., 9); R.append([(x + OX, y + dz * .45, z + dz * .9 + OZ) for x, dz in q])
        loft(b, R, 'skin', sg)
