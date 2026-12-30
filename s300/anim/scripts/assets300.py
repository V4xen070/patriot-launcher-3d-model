"""Детали пуска С-300ПС: ракета 5В55Р снаружи, осколки крышки, вскрытая труба, комья земли. python assets300.py
Для С-400 тот же код с числами из k400: s400/anim/scripts/assets400.py.
Форма и окраска ракеты по фото missilery.info (музейный образец и разрез), размеры осколков по кадрам пуска."""
import bpy, bmesh
from k300 import *
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
from scipy.ndimage import gaussian_filter, zoom
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import polygonize, unary_union
import assets_common as AC
from assets_common import fbm, save_img, pbr

rng = np.random.default_rng(55); bpy.ops.wm.open_mainfile(filepath=SRC_BLEND); ASSETS = bpy.data.collections.new('Launch_Assets')
def mesh_obj(*a, **k): return AC.mesh_obj(ASSETS, *a, **k)
L, R = MISSILE_LEN, MISSILE_R; SEAM = .43 * L; DL = L - 7.25; DR = R - .254; opt = lambda n, d: globals().get(n, d)      # отличия С-400 приходят из k400


# ================================ РАКЕТА ==========================================
def missile_textures(N=2048):
    H = int(N * .78); X = np.broadcast_to((np.arange(N) + .5) / N * L, (H, N)); A = np.broadcast_to(((np.arange(H) + .5) / H)[:, None], (H, N))      # X метры от носа, A доля окружности
    c = lambda *q: np.array(q, np.float32) / 255; grey, black = c(*opt('BODY_RGB', (136, 146, 152))), c(28, 30, 32)
    n1, n2, n3 = fbm((H, N), 5, 7, 1), fbm((H, N), 60, 5, 2), fbm((H, N), 3, 5, 3); streak = zoom(fbm((H, 48), 48, 4, 4), (1, N / 48), order=1)[:, :N]
    col = np.empty((H, N, 3), np.float32); col[:] = grey; rough = np.full((H, N), .40, np.float32); metal = np.full((H, N), .10, np.float32); hgt = np.zeros((H, N), np.float32)
    nose = X < BLACK_L; col[nose] = black; rough[nose] = .46; metal[nose] = 0; edge = np.abs(X - BLACK_L) < .004; hgt[edge] -= .6
    def ring(x, w=.0025, d=1.): hgt[np.abs(X - x) < w] -= d
    def patch(x0, x1, a0, a1, f, shade=None, d=.5, r=None):          # прямоугольник: люк, накладка, метка
        da = np.abs((A - (a0 + a1) / 2 + .5) % 1 - .5); m = (X > x0) & (X < x1) & (da < (a1 - a0) / 2); g = (X > x0 - .004) & (X < x1 + .004) & (da < (a1 - a0) / 2 + .0025) & ~m
        if f: hgt[g] -= d
        if shade is not None: col[m] = shade
        if r: rough[m] = r
    for x in (SEAM, SEAM + .035, .262 * L, .60 * L, .885 * L, .962 * L): ring(x)
    asp = (2 * math.pi * R / H) / (L / N)
    def screws(x, n, r=2.6, ph=0.):
        for k in range(n):
            cy, cx = ((k + ph) / n % 1) * H, x / L * N; yy, xx = np.mgrid[int(cy - 6):int(cy + 7), int(cx - 6):int(cx + 7)]; d = np.hypot((yy - cy) * asp, xx - cx); m = d < r; e = (d >= r) & (d < r + 1.); yy = yy % H; xx = np.clip(xx, 0, N - 1)
            hgt[yy[m], xx[m]] += .5; col[yy[m], xx[m]] *= .86; hgt[yy[e], xx[e]] -= .5
    for x, n in ((BLACK_L + .03, 24), (SEAM - .02, 28), (SEAM + .055, 28), (.885 * L + .02, 28), (.962 * L - .02, 24)): screws(x, n)
    for a in (.0, .5): patch(.315 * L, .345 * L, a - .035, a + .035, True, c(52, 55, 58), r=.5)         # тёмные накладки сверху и снизу корпуса
    for a in (.25, .75):                                                                       # две бурые метки у стыка, видны на фото
        for q in (0, 1): patch(SEAM - .125, SEAM - .075, a - .016 + q * .018, a - .002 + q * .018, False, c(84, 40, 34))
        patch(SEAM - .40, SEAM - .16, a - .0015, a + .0005, False, c(96, 100, 104))
    for x0, x1, a0, a1 in ((.47 * L, .50 * L, .10, .17), (.47 * L, .50 * L, .60, .67), (.20 * L, .235 * L, .36, .44), (.20 * L, .235 * L, .86, .94), (.905 * L, .945 * L, .20, .30), (.905 * L, .945 * L, .70, .80)): patch(x0, x1, a0, a1, True, d=.8)
    col *= (.92 + .16 * n1)[..., None]; col *= (1 - .09 * np.clip(streak - .5, 0, 1) * 2 * ~nose)[..., None]
    d = (np.clip(n3 - .60, 0, 1) * 4).clip(0, 1)[..., None] * .16; col = col * (1 - d) + np.array((.42, .36, .28)) * d
    chips = (n2 > .772) & ~nose & (n1 > .53); col[chips] = col[chips] * .5 + np.array((.60, .60, .59)) * .5; metal[chips] = .7; rough[chips] = .32; rough += (n2 - .5) * .22 + (n1 - .5) * .10
    heat = np.clip((X / L - .955) / .045, 0, 1); col *= (1 - .45 * heat * (.6 + .8 * n1))[..., None]
    B = np.full((N, N, 3), .1, np.float32); O = np.zeros((N, N, 3), np.float32); O[..., 0] = 1; O[..., 1] = .5; Q = np.zeros((N, N), np.float32); B[:H] = col; O[:H, :, 1] = rough; O[:H, :, 2] = metal; Q[:H] = hgt
    y0 = int(.80 * N); h = N - y0; nn = fbm((h, N), 12, 6, 9); f = np.broadcast_to(grey * .97, (h, N, 3)).copy(); f[:, int(.9 * N):] = (.040, .038, .036); f *= (.90 + .2 * nn)[..., None]
    y = int((.82 + .16 * .47) * N) - y0; u = int(.88 * N); Q[y0 + y - 2:y0 + y + 2, :u] -= .9; f[y - 2:y + 2, :u] *= .5                             # линия, по которой складывается киль
    B[y0:] = f; O[y0:, :, 1] = .42 + (nn - .5) * .25; O[y0:, :, 2] = .10; O[y0:, int(.9 * N):, 1] = .8; O[y0:, int(.9 * N):, 2] = 0
    gy, gx = np.gradient(gaussian_filter(Q, .8)); nr = np.dstack((-gx * 1.6, -gy * 1.6, np.ones_like(gx))); nr /= np.linalg.norm(nr, axis=2, keepdims=True); ao = np.clip(1 + gaussian_filter(Q, 2) * .6, .4, 1); O[..., 0] = ao; B *= (.6 + .4 * ao)[..., None]
    return save_img('missile_BaseColor.png', B), save_img('missile_ORM.png', O, False), save_img('missile_Normal.png', nr * .5 + .5, False)


def build_missile():
    M = pbr('M_missile', *missile_textures()); V, F, UV, SM = [(0, 0, 0)], [], [], []; NS, vv = 56, .78
    xs = list((1 - np.cos(np.linspace(0, math.pi / 2, 20))) * NOSE_L)[1:] + [SEAM, .6 * L, .885 * L, .962 * L, .988 * L, L]; rad = [float(profile(x)) for x in xs]; rad[-2], rad[-1] = R * .985, R * .93
    ca = [(math.cos(2 * math.pi * k / NS), math.sin(2 * math.pi * k / NS)) for k in range(NS)]
    for x, r in zip(xs, rad): V += [(x, r * c, r * s) for c, s in ca]
    for k in range(NS): F.append((0, 1 + (k + 1) % NS, 1 + k)); UV += [(0, (k + .5) / NS * vv), (xs[0] / L, (k + 1) / NS * vv), (xs[0] / L, k / NS * vv)]; SM.append(True)
    for i in range(len(xs) - 1):
        for k in range(NS): a, b = 1 + i * NS + k, 1 + i * NS + (k + 1) % NS; u0, u1 = xs[i] / L, xs[i + 1] / L; F.append((a, b, b + NS, a + NS)); UV += [(u0, k / NS * vv), (u0, (k + 1) / NS * vv), (u1, (k + 1) / NS * vv), (u1, k / NS * vv)]; SM.append(True)
    prev = 1 + (len(xs) - 1) * NS; dark = (.95, .90)                    # торец: только тёмная чаша, видная снаружи
    for r, x in ((.185, L), (.178, L - .05), (.10, L - .24)):
        st = len(V); V += [(x, r * c, r * s) for c, s in ca]
        for k in range(NS): q = (k + 1) % NS; F.append((prev + k, prev + q, st + q, st + k)); UV += [dark] * 4; SM.append(True)
        prev = st
    V.append((L - .26, 0, 0))
    for k in range(NS): F.append((prev + k, prev + (k + 1) % NS, len(V) - 1)); UV += [dark] * 3; SM.append(True)
    # четыре киля: корень на корпусе, наружная половина отдельной деталью, она складывается вдоль петли (видно на фото хвоста)
    uvf = lambda x, r, sg: (.01 + .42 * (x - DL - 6.4) / .85 + (.44 if sg < 0 else 0), .82 + .16 * (r - .24) / .32); lead, trail = lambda r: DL + 6.40 + .53 * (r - DR - .242) / .31, lambda r: DL + 7.13 + .08 * (r - DR - .242) / .31; th = lambda r: np.interp(r - DR, (.242, .39, .53, .552), (.024, .016, .011, .003))
    def fin(rs, put, F, UV, SM, st):
        W, H6 = [], 6; hexa = lambda r: [(lead(r), 0), (lead(r) + .055, 1), (trail(r) - .035, 1), (trail(r), 0), (trail(r) - .035, -1), (lead(r) + .055, -1)]
        for r in rs: W += [put(x, r, k * th(r)) for x, k in hexa(r)]
        for i in range(len(rs) - 1):
            for j in range(6): q = [i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j]; sg = 1 if j < 3 else -1; F.append(tuple(st + k for k in q)); SM.append(False); UV += [uvf(hexa(rs[k // 6])[k % 6][0], rs[k // 6], sg) for k in q]
        for i in (0, len(rs) - 1): F.append(tuple(st + i * 6 + j for j in range(6))); SM.append(False); UV += [uvf(x, rs[i], 1) for x, _ in hexa(rs[i])]
        return W
    for q in range(4):
        an = math.radians(45 + 90 * q); c, s = math.cos(an), math.sin(an); V += fin((R - .012, R_HINGE - .002), lambda x, r, t: (x, r * c - t * s, r * s + t * c), F, UV, SM, len(V))
        f2, u2, s2 = [], [], []; v2 = fin((R_HINGE + .002, .535 + DR, .552 + DR), lambda x, r, t: (x - X_HINGE, (r - R_HINGE) * c - t * s, (r - R_HINGE) * s + t * c), f2, u2, s2, 0); o2 = mesh_obj(f'Missile_Fin_{q + 1}', v2, f2, u2, M, s2); bm = bmesh.new(); bm.from_mesh(o2.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o2.data); bm.free()
        st = len(V); w, h_ = .042, .020; pr = [(-w, -.012), (-w, h_ * .6), (-w * .55, h_), (w * .55, h_), (w, h_ * .6), (w, -.012)]; m = len(pr)      # подошва киля
        for x, k in ((6.30, .25), (6.36, 1), (7.10, 1), (7.14, .5)): V += [(x + DL, (R + (b * k if b > 0 else b)) * c - t * s, (R + (b * k if b > 0 else b)) * s + t * c) for t, b in pr]
        for i in range(3):
            for j in range(m - 1): a = st + i * m + j; F.append((a, a + 1, a + 1 + m, a + m)); UV += [(.02 + .1 * i, .83 + .02 * j), (.02 + .1 * i, .85 + .02 * j), (.12 + .1 * i, .85 + .02 * j), (.12 + .1 * i, .83 + .02 * j)]; SM.append(False)
        for a in (st, st + 3 * m): F.append(tuple(a + j for j in range(m))); UV += [(.05, .85)] * m; SM.append(False)
    V = np.array(V, float); V[:, 0] -= L / 2; ob = mesh_obj(MISSILE, V, F, UV, M, SM); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); return ob


# ================================ КРЫШКА ==========================================
# оси трубы: X вдоль неё к крышке, начало у донца, как у Tube_n
XR = opt('CAP_PROFILE', ((0, .010), (.20, .006), (.36, -.008), (.47, -.030), (.49, -.046), (.513, -.050))); X_CAP = opt('CAP_X', 7.79); THICK = .042; DISC = opt('CAP_DISC', 0.)
def dome(r): return X_CAP + np.interp(r, [a for a, _ in XR], [b for _, b in XR])


def cover_material():
    n, m, k = fbm((1024, 1024), 8, 7, 21)[..., None], fbm((1024, 1024), 70, 4, 22)[..., None], fbm((1024, 1024), 3, 5, 23)[..., None]; red = np.array(opt('CAP_RGB', (158, 20, 26)), np.float32) / 255; foam = np.array(opt('CAP_FOAM', (.78, .73, .62)), np.float32); O = np.ones((1024, 2048, 3), np.float32); C = np.zeros((1024, 2048, 3), np.float32)
    a = red * (.80 + .4 * n); a[np.hypot(*np.meshgrid(((np.arange(1024) + .5) / 1024 * .5 - .25) / .45, ((np.arange(1024) + .5) / 1024 - .5) / .9)) < DISC] = np.array((.36, .35, .13)) * .9; ch = np.clip((m - .735) * 16, 0, 1) * (n > .52); a = a * (1 - ch) + np.array((.70, .64, .55)) * ch; C[:, :1024] = a; O[:, :1024, 1] = .40 + .25 * ch[..., 0]
    w = foam * (.72 + .5 * m) * (.9 + .2 * n); s = np.clip((k - .47) * 5, 0, .85); C[:, 1024:] = w * (1 - s) + np.array((.10, .085, .075)) * s; O[:, 1024:, 1] = .92; O[..., 2] = 0
    return pbr('M_cover', save_img('cover_BaseColor.png', C), save_img('cover_ORM.png', O, False))


def jag(p, q, n, amp):
    p, q = np.array(p, float), np.array(q, float); d = q - p; nr = np.array((-d[1], d[0])); t = np.linspace(0, 1, n + 1); o = rng.normal(0, amp, n + 1); o[0] = o[-1] = 0; return [tuple(p + d * a + nr * b) for a, b in zip(t, o)]


def tess(poly, step=.05):
    poly = poly.simplify(.0025); pts, segs = [], []
    for r in [poly.exterior] + list(poly.interiors): q = list(r.coords)[:-1]; s = len(pts); pts += q; segs += [(s + i, s + (i + 1) % len(q)) for i in range(len(q))]
    x0, y0, x1, y1 = poly.bounds; inn = poly.buffer(-step * .5); pts += [q for q in ((x + rng.uniform(-.2, .2) * step, y + rng.uniform(-.2, .2) * step) for x in np.arange(x0, x1, step) for y in np.arange(y0, y1, step)) if inn.contains(Point(q))]
    v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], segs, [], 1, 1e-6); v = np.array([tuple(a) for a in v]); return v, [t for t in f if poly.buffer(1e-5).contains(Point(v[list(t)].mean(0)))]


def slab(name, poly, mat, thick=THICK, step=.05, clean=False):
    """Кусок купола: снаружи красный, внутри и по излому светлая масса."""
    v, f = tess(poly, step); n = len(v); x = dome(np.hypot(*v.T)); jit = rng.normal(0, .004, n); V = [(a, *b) for a, b in zip(x, v)] + [(a - thick + j, *(b * .985)) for a, b, j in zip(x, v, jit)]; F, UV = [], []
    fu = lambda p: (.25 + p[1] * .45, .5 + p[2] * .9); bu = lambda p: (.75 + p[1] * .45, .5 + p[2] * .9); eu = lambda p, i: (.75 + p[1] * .45, .5 + p[2] * .9 + (.03 if i >= n else 0)); E = {}
    for a, b, c in f:
        nr = (v[b][0] - v[a][0]) * (v[c][1] - v[a][1]) - (v[b][1] - v[a][1]) * (v[c][0] - v[a][0]); t = (a, b, c) if nr > 0 else (a, c, b); F.append(t); UV += [fu(V[i]) for i in t]; q = tuple(i + n for i in t[::-1]); F.append(q); UV += [bu(V[i]) for i in q]
        for i in range(3): E[(t[i], t[(i + 1) % 3])] = 1
    for a, b in E:
        if (b, a) not in E: q = (b, a, a + n, b + n); F.append(q); UV += [fu(V[i]) if clean else eu(V[i], i) for i in q]
    return mesh_obj(name, V, F, UV, mat)


def centre(ob, home=None):
    co = np.array([v.co for v in ob.data.vertices]); o = Vector(co.mean(0)) if home is None else Vector(home); ob.data.transform(Matrix.Translation(-o)); ob['home'] = list(o); return ob


def build_cap():
    mat = cover_material(); Ro = .468; NR = 13; an = (np.arange(NR) + rng.uniform(-.22, .22, NR)) / NR * 2 * math.pi; circ = lambda r, n=72, amp=0.: Polygon([((r + rng.normal(0, amp)) * math.cos(a), (r + rng.normal(0, amp)) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
    inner = circ(Ro, 64, .006); L_ = [LineString(list(inner.exterior.coords))]; pol = lambda r, a: (r * math.cos(a), r * math.sin(a))
    for a in an: L_.append(LineString(jag(pol(rng.uniform(.02, .16) if not DISC else DISC * .82, a), pol(Ro + .03, a + rng.uniform(-.08, .08)), 8, .03)))      # радиальные насечки, по которым крышка и рвётся
    core = [pol(rng.uniform(.10, .19) if not DISC else DISC * rng.uniform(.97, 1.03), a) for a in np.linspace(0, 2 * math.pi, 9, endpoint=False)]; L_.append(LineString(core + core[:1])); DISC or L_.append(LineString(jag(core[0], core[4], 6, .05)))
    for i, a in enumerate(an):
        b = an[(i + 1) % NR] + (2 * math.pi if i == NR - 1 else 0)
        if rng.random() < .62: r0, r1 = rng.uniform(.26, .37, 2); L_.append(LineString(jag(pol(r0, a - .06), pol(r1, b + .06), 5, .07)))
    P = [p for p in polygonize(unary_union(L_)) if inner.contains(p.representative_point())]; big = sorted((p for p in P if p.area > .0025), key=lambda p: -p.area); n = 0
    for p in big: n += 1; c = p.centroid; ob = centre(slab(f'Cap_Piece_{n:02d}', p, mat)); ob['area'] = p.area
    slab('Cap_Rim', circ(.512).difference(inner), mat, .034, .2, bool(DISC))
    for i in range(8):
        k = rng.integers(5, 8); c = pol(rng.uniform(.05, .4), rng.uniform(0, 6.28)); s = rng.uniform(.018, .05); p = Polygon([(c[0] + s * math.cos(t) * rng.uniform(.6, 1.2), c[1] + s * .7 * math.sin(t) * rng.uniform(.6, 1.2)) for t in np.sort(rng.uniform(0, 6.283, k))]).buffer(0); p = p if p.geom_type == 'Polygon' and p.area > 2e-4 else Point(c).buffer(.025, 2); centre(slab(f'Chip_{i + 1}', p, mat, .03))
    print('осколков', n, 'размеры, см', [round(100 * math.sqrt(p.area)) for p in big])


# ================================ ПУСТАЯ ТРУБА ======================================
def build_open():
    """Дно и светлую стенку у среза убираем: дальше идёт тёмный ствол."""
    me = bpy.data.objects['Tube_1'].data.copy(); me.name = 'Tube_Open'; bm = bmesh.new(); bm.from_mesh(me); kill = [f for f in bm.faces if all(math.hypot(v.co.y, v.co.z) < opt('OPEN_R', .4315) and opt('OPEN_X', 7.2) < v.co.x for v in f.verts)]; n = len(kill); bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free(); ASSETS.objects.link(bpy.data.objects.new('Tube_Open', me))
    k = fbm((512, 1024), 8, 7, 41)[..., None]; c = np.array((.085, .080, .076)) * (.45 + 1.1 * k); c[:, 880:] *= np.linspace(1, 1.9, 144)[None, :, None]; M = pbr('M_bore', save_img('bore_BaseColor.png', c), save_img('bore_ORM.png', np.dstack((np.ones((512, 1024)), .80 - .25 * k[..., 0], np.zeros((512, 1024)))), False))
    xs = np.linspace(.35, opt('BORE_X', 7.707), 8); NS = 28; rb = opt('BORE_R', .430); V = [(x, rb * math.cos(2 * math.pi * (j + .5) / NS), rb * math.sin(2 * math.pi * (j + .5) / NS)) for x in xs for j in range(NS)]; F, UV = [], []
    for i in range(7):
        for j in range(NS): a, b = i * NS + j, i * NS + (j + 1) % NS; F.append((a, a + NS, b + NS, b)); UV += [(i / 7, j / NS), ((i + 1) / 7, j / NS), ((i + 1) / 7, (j + 1) / NS), (i / 7, (j + 1) / NS)]
    V.append((.35, 0, 0)); F += [(j, (j + 1) % NS, len(V) - 1) for j in range(NS)]; UV += [(.02, .5)] * 3 * NS; ob = mesh_obj('Tube_Bore', V, F, UV, M, [True] * len(F)); print('снято граней дна', n)
    bm = bmesh.new(); bm.from_mesh(ob.data); e = max((f for f in bm.faces), key=lambda f: f.calc_center_median().x); q = e.calc_center_median(); flip = e.normal.y * q.y + e.normal.z * q.z > 0; [f.normal_flip() for f in bm.faces] if flip else None; bm.to_mesh(ob.data); bm.free()      # нормали внутрь: Roblox не рисует изнанку


def geo():
    """Сетки в geo.npz для растеризатора и физики осколков."""
    out, names = {}, []; TEXI = {'M_missile': 0, 'M_cover': 1, 'M_rock': 2}
    for o in ASSETS.objects:
        if not o.name.startswith(('Missile', 'Cap_Piece', 'Chip_', 'Rock_', 'Band_')): continue
        me = o.data; me.calc_loop_triangles(); g = lambda c, k, m, t: (lambda q: (c.foreach_get(k, q), q.reshape(-1, m))[1])(np.empty(len(c) * m, t)); lt, vt = g(me.loop_triangles, 'loops', 3, np.int32), g(me.loop_triangles, 'vertices', 3, np.int32); P, uv, nr = g(me.vertices, 'co', 3, np.float32), g(me.uv_layers[0].data, 'uv', 2, np.float32), g(me.corner_normals, 'vector', 3, np.float32)
        k = o.name; names.append(k); out.update({k + ':P': P, k + ':C': P, k + ':T': vt, k + ':N': nr[lt], k + ':U': uv[lt], k + ':m': np.array(TEXI[me.materials[0].name])})
        for q in ('home', 'area'):
            if q in o: out[f'{k}:{q}'] = np.array(o[q])
    out['names'] = np.array(names); np.savez(os.path.join(CACHE, 'geo.npz'), **out)


def save():
    geo()
    for o in ASSETS.objects: o.data.calc_loop_triangles(); print(f'{o.name:16s}{len(o.data.loop_triangles)}', end='  ')
    out = os.path.join(CACHE, 'Launch_Assets.blend'); bpy.data.libraries.write(out, {ASSETS}, fake_user=True, compress=True); print('\nсохранено', out, os.path.getsize(out) // 1024, 'КБ')


os.makedirs(CACHE, exist_ok=True)
if not globals().get('PARTIAL'): build_missile(); build_cap(); build_open(); AC.build_rocks(ASSETS, rng); save()      # PARTIAL: своя машина собирает детали сама (assetsisk.py)
