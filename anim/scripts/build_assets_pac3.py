"""Детали пуска PAC-3 CRI: ракета, блок без крышек с четырьмя открытыми трубами, целые крышки, колодки, крошки, камни.
Запуск: VARIANT=pac3 python build_assets_pac3.py  ->  cache/pac3/Launch_Assets.blend
Источники внешнего вида: DVIDS 782607 (замедленный план), DVIDS 6741999, фото JASDF PAC-3 в Хамамацу (Wikimedia Commons). Внутренностей нет."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Matrix, Vector
import scipy.sparse as sp, scipy.sparse.csgraph as csg
from scipy.ndimage import gaussian_filter, zoom
from common import *
import assets_common as AC
from assets_common import fbm, save_img, pbr
assert PAC3, 'запускать с VARIANT=pac3'

rng = np.random.default_rng(104); L, R = MISSILE_LEN, MISSILE_R
bpy.ops.wm.open_mainfile(filepath=SRC_BLEND); ASSETS = bpy.data.collections.new('Launch_Assets')
def mesh_obj(*a, **k): return AC.mesh_obj(ASSETS, *a, **k)


# ================================ РАКЕТА ==========================================
# доли длины сняты с выпрямленных кадров 782607 (e82-e94)
F_TIP, F_SEAM, F_BAND, F_BODY, F_TAIL = .080, .200, .285, .330, .765
FIN = (.560, .765); CTRL = (.918, .957)


def missile_textures(N=2048):
    # v 0..0.70 развёртка корпуса (ось вдоль U), v 0.72..1.0 стабилизаторы, рули, колодка
    H = int(N * .70); x = (np.arange(N) + .5) / N; ang = (np.arange(H) + .5) / H; X = np.broadcast_to(x, (H, N)); A = np.broadcast_to(ang[:, None], (H, N))
    tip, white, band, olive, tail, dark, pad = [np.array(c, np.float32) / 255 for c in ((84, 86, 89), (222, 220, 212), (40, 38, 36), (100, 90, 64), (176, 167, 150), (46, 43, 40), (74, 58, 46))]
    n1, n2, n3 = fbm((H, N), 6, 7, 1), fbm((H, N), 40, 5, 2), fbm((H, N), 3, 5, 3); streak = zoom(fbm((H, 64), 64, 4, 4), (1, N / 64), order=1)[:, :N]
    col = np.empty((H, N, 3), np.float32); col[:] = tip
    for f, c in ((F_TIP, white), (F_BAND, band), (F_BODY, olive), (F_TAIL, tail), (.962, dark)): col[X > f] = c
    height = np.zeros((H, N), np.float32); rough = np.full((H, N), .46, np.float32); rough[X < F_TIP] = .34; rough[X > F_BODY] = .56; metal = np.zeros((H, N), np.float32)
    def ring(f, w=.0006, depth=1.): height[np.abs(X - f) < w] -= depth
    col[np.abs(X - F_SEAM) < .0022] = band * 1.6
    for f in (F_TIP, F_SEAM - .003, F_SEAM + .003, F_BAND, F_BODY, .455, FIN[0] - .008, F_TAIL, .905, .962): ring(f)
    asp = (2 * math.pi * R / H) / (L / N)
    def dots(f, n, r, depth, shade, phase=0.):
        for k in range(n):
            cy, cx = ((k + phase) / n % 1) * H, f * N; m0 = int(r * 2.2 + 4); my = int(r * 2.2 / asp + 4); yy, xx = np.mgrid[int(cy) - my:int(cy) + my + 1, int(cx) - m0:int(cx) + m0 + 1]; d = np.hypot((yy - cy) * asp, xx - cx); m = d < r; yy, xx = yy % H, np.clip(xx, 0, N - 1); height[yy[m], xx[m]] += depth; col[yy[m], xx[m]] *= shade
    for f, n in ((F_TIP + .004, 20), (F_SEAM - .006, 20), (F_SEAM + .006, 20), (F_BAND - .004, 24), (F_BODY + .004, 24), (.455, 24), (F_TAIL + .004, 24), (.905, 24)): dots(f, n, 2.6, .5, .82)
    col *= (.86 + .28 * n1)[..., None]; col *= (1 - .12 * np.clip(streak - .5, 0, 1) * 2)[..., None]; k = (np.clip(n3 - .57, 0, 1) * 4).clip(0, 1)[..., None] * (X > F_BODY)[..., None]; col = col * (1 - .18 * k) + np.array((.42, .35, .26)) * .18 * k
    chips = (n2 > .70) & (n1 > .52); col[chips] = col[chips] * .6 + .15; col *= (1 - .45 * np.clip((X - .955) / .045, 0, 1))[..., None]; rough += (n2 - .5) * .25
    B = np.full((N, N, 3), .1, np.float32); O = np.zeros((N, N, 3), np.float32); HH = np.zeros((N, N), np.float32); O[..., 0] = 1; O[..., 1] = .5; B[:H] = col; O[:H, :, 1] = rough; O[:H, :, 2] = metal; HH[:H] = height
    y0 = int(.72 * N); hh = N - y0; nn = fbm((hh, N), 12, 6, 9); q = np.arange(N) / N; V = (np.arange(hh) / hh)[:, None]; f = np.broadcast_to(olive, (hh, N, 3)).copy()
    # стабилизатор 0..0.50: светлая плоскость, тёмная кромка, две тёмные метки у края (на них сидели колодки); руль 0.52..0.66; накладка 0.68..0.80; колодка 0.82..0.94; сопло 0.95..1
    U = np.broadcast_to(q, (hh, N)); VV = np.broadcast_to(V, (hh, N)); fin = U < .50; f[fin] = np.array((196, 190, 176), np.float32) / 255
    f[fin & ((VV > .90) | (U < .012) | (U > .488))] = dark
    for a, b in ((.145, .205), (.315, .375)): f[fin & (U > a) & (U < b) & (VV > .55) & (VV < .90)] = pad
    f[(U > .51) & (U < .67)] = dark; f[(U > .67) & (U < .81)] = tail * .96; w = (U > .81) & (U < .945); f[w] = np.array((116, 84, 60), np.float32) / 255; f[w & (VV > .72)] = np.array((206, 184, 150), np.float32) / 255; f[U > .945] = (.045, .042, .04)
    f *= (.80 + .4 * nn)[..., None]; B[y0:] = f; O[y0:, :, 1] = .55 + (nn - .5) * .3
    gy, gx = np.gradient(gaussian_filter(HH, .8)); nrm = np.dstack((-gx * 1.6, -gy * 1.6, np.ones_like(gx))); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True); ao = np.clip(1 + gaussian_filter(HH, 2) * .6, .4, 1); O[..., 0] = ao; B *= (.6 + .4 * ao)[..., None]
    return save_img('missile_BaseColor.png', B), save_img('missile_ORM.png', O, False), save_img('missile_Normal.png', nrm * .5 + .5, False)


M_MIS = None
def build_missile():
    V, F, UV, SM = [], [], [], []; NS = 40; vv = .70; u = lambda x: x / L; dark = (.97, .86)
    xs = list((1 - np.cos(np.linspace(0, math.pi / 2, 15))) * NOSE_F * L)[1:] + [F_SEAM * L, F_BAND * L, F_BODY * L, .455 * L, FIN[0] * L, F_TAIL * L, F_TAIL * L + .015, .905 * L, .962 * L, L]
    xs = sorted(set(round(a, 5) for a in xs)); rad = [float(missile_radius(min(a, L - 1e-4))) for a in xs]; rad[-1] = R * .93; V.append((0, 0, 0))
    for a, r in zip(xs, rad): V += [(a, r * math.cos(2 * math.pi * k / NS), r * math.sin(2 * math.pi * k / NS)) for k in range(NS)]
    for k in range(NS): F.append((0, 1 + (k + 1) % NS, 1 + k)); UV += [(0, (k + .5) / NS * vv), (u(xs[0]), (k + 1) / NS * vv), (u(xs[0]), k / NS * vv)]; SM.append(True)
    for i in range(len(xs) - 1):
        for k in range(NS): a, b = 1 + i * NS + k, 1 + i * NS + (k + 1) % NS; F.append((a, b, b + NS, a + NS)); UV += [(u(xs[i]), k / NS * vv), (u(xs[i]), (k + 1) / NS * vv), (u(xs[i + 1]), (k + 1) / NS * vv), (u(xs[i + 1]), k / NS * vv)]; SM.append(True)
    prev = 1 + (len(xs) - 1) * NS       # задний торец: кольцо и неглубокая тёмная чаша, только то, что видно снаружи
    for r, a in ((R * .80, L), (R * .74, L - .06), (R * .40, L - .13)):
        st = len(V); V += [(a, r * math.cos(2 * math.pi * k / NS), r * math.sin(2 * math.pi * k / NS)) for k in range(NS)]
        for k in range(NS): k2 = (k + 1) % NS; F.append((prev + k, prev + k2, st + k2, st + k)); UV += [dark] * 4; SM.append(True)
        prev = st
    c = len(V); V.append((L - .14, 0, 0))
    for k in range(NS): F.append((prev + k, prev + (k + 1) % NS, c)); UV += [dark] * 3; SM.append(True)
    y = lambda q: .72 + .28 * q
    def plate(ang, prof, th, uvf):      # плоская деталь с толщиной по контуру prof [(x, r)]
        ca, sa = math.cos(ang), math.sin(ang); n = len(prof); P = lambda a, r, t: (a, r * ca - t * sa, r * sa + t * ca)
        for s in (1, -1):
            st = len(V); V.extend(P(a, r, s * th) for a, r in prof); F.append(tuple(range(st, st + n)) if s > 0 else tuple(reversed(range(st, st + n)))); q = [uvf(a, r) for a, r in prof]; UV.extend(q if s > 0 else q[::-1]); SM.append(False)
        a0 = len(V) - 2 * n
        for i in range(n):
            j = (i + 1) % n; F.append((a0 + i, a0 + i + n, a0 + j + n, a0 + j)); UV.extend([uvf(*prof[i])] * 2 + [uvf(*prof[j])] * 2); SM.append(False)
    fa, fb = FIN[0] * L, FIN[1] * L; r1 = R + .086
    for q in range(4):      # стабилизаторы: скошенная передняя кромка, прямой край, срезанный зад
        plate(math.radians(45 + 90 * q), [(fa, R - .006), (fa + .115, r1), (fb - .045, r1), (fb, R - .006)], .007, lambda a, r: (.004 + .492 * (a - fa) / (fb - fa), y(np.clip((r - R + .006) / (r1 - R + .006), .01, .99))))
    ca_, cb_ = CTRL[0] * L, CTRL[1] * L; r2 = .250
    for q in range(4): plate(math.radians(45 + 90 * q), [(ca_ + .01, R - .006), (ca_ + .02, r2), (cb_, r2), (cb_, R - .006)], .008, lambda a, r: (.52 + .14 * (a - ca_) / (cb_ - ca_), y(np.clip((r - R + .006) / (r2 - R + .006), .02, .98))))
    for ang in (0., math.pi):           # гладкие накладки вдоль двигателя до хвоста, видны на 6741999
        ca, sa = math.cos(ang), math.sin(ang); st = len(V); x0, x1 = .60 * L, .900 * L; w, h = .030, .024; prof = [(-w, -.006), (-w * .85, h * .7), (-w * .4, h), (w * .4, h), (w * .85, h * .7), (w, -.006)]; m = len(prof); K = ((x0, .05), (x0 + .08, 1), (x1 - .08, 1), (x1, .05))
        for a, s in K: V += [(a, (R + (e * s if e > 0 else e)) * ca - t * sa, (R + (e * s if e > 0 else e)) * sa + t * ca) for t, e in prof]
        for i in range(3):
            for j in range(m - 1): a = st + i * m + j; F.append((a, a + 1, a + 1 + m, a + m)); U0, U1 = .685 + .11 * i / 3, .685 + .11 * (i + 1) / 3; W0, W1 = y(.05 + .9 * j / (m - 1)), y(.05 + .9 * (j + 1) / (m - 1)); UV += [(U0, W0), (U0, W1), (U1, W1), (U1, W0)]; SM.append(True)
    V = np.array(V, float); V[:, 0] -= L / 2; ob = mesh_obj('Missile_PAC3', V, F, UV, M_MIS, SM); bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); print('ракета, треугольников', sum(len(p.vertices) - 2 for p in ob.data.polygons), 'длина', np.ptp(V[:, 0]))


def box_mesh(name, s, uv, bevel):
    """Колодка: брусок со снятыми кромками, светлая сторона и тёмная."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); [setattr(v, 'co', Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))) for v in bm.verts]; bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES'); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ul = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        lt = p.normal.z > .5
        for li in p.loop_indices: c = me.vertices[me.loops[li].vertex_index].co; a, b = (c.x / s[0], c.y / s[1]) if abs(p.normal.z) > .5 else (c.x / s[0] + .3 * c.y / s[1], c.z / s[2]); ul.data[li].uv = (uv[0] + (uv[1] - uv[0]) * np.clip(a + .5, .03, .97), .72 + .28 * ((.76 + .2 * np.clip(b + .5, 0, 1)) if lt else (.05 + .6 * np.clip(b + .5, 0, 1))))
    me.materials.append(M_MIS); ob = bpy.data.objects.new(name, me); ASSETS.objects.link(ob); return ob


# ================================ БЛОК И КРЫШКИ ====================================
CAN = bpy.data.objects['Canister_1']; CME = CAN.data
def arr(c, k, m, t): q = np.empty(len(c) * m, t); c.foreach_get(k, q); return q.reshape(-1, m) if m > 1 else q
CO, ED = arr(CME.vertices, 'co', 3, np.float32), arr(CME.edges, 'vertices', 2, np.int32); NSH, LAB = csg.connected_components(sp.coo_matrix((np.ones(len(ED)), (ED[:, 0], ED[:, 1])), shape=(len(CO),) * 2), directed=False)
LO, HI = np.array([CO[LAB == k].min(0) for k in range(NSH)]), np.array([CO[LAB == k].max(0) for k in range(NSH)])


def sector(k, front):
    """Оболочки передней или задней крышки трубы k: целиком лежат в её квадрате у торца."""
    y, z = TUBE_YZ[k]; h = .176; q = (LO[:, 1] > y - h) & (HI[:, 1] < y + h) & (LO[:, 2] > z - h) & (HI[:, 2] < z + h); return np.nonzero(q & (HI[:, 0] < -2.60 if front else LO[:, 0] > 2.60))[0]


def part(name, shells, origin):
    """Кусок исходного меша как отдельная деталь: та же форма, UV и материал, свой ноль."""
    me = CME.copy(); me.name = name; keep = np.isin(LAB, shells); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS'); bmesh.ops.translate(bm, verts=bm.verts, vec=-Vector(origin)); bm.to_mesh(me); bm.free(); me.update()
    ob = bpy.data.objects.new(name, me); ob['home'] = [float(a) for a in origin]; ASSETS.objects.link(ob); return ob


def build_block():
    used = []
    for k in (1, 2, 3, 4):
        y, z = TUBE_YZ[k]
        for front, nm in ((True, 'Cover'), (False, 'RearCover')):
            s = sector(k, front); used += list(s); m = np.isin(LAB, s); c = (CO[m].min(0) + CO[m].max(0)) / 2; part(f'{nm}_Piece_{k:02d}', s, (float(c[0]), y, z)); print(nm, k, 'оболочек', len(s), 'x', LO[s, 0].min().round(3), HI[s, 0].max().round(3))
    # блок без крышек: убраны их оболочки и две глухие плоскости за ними
    planes = [k for k in range(NSH) if (LAB == k).sum() == 4 and HI[k, 0] - LO[k, 0] < 1e-4 and HI[k, 1] - LO[k, 1] > .6]; print('глухие плоскости', planes); kill = np.isin(LAB, used + planes); me = CME.copy(); me.name = 'Canister_Open'; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if kill[v.index]], context='VERTS'); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('Canister_Open', me); ASSETS.objects.link(ob)
    # тёмные трубы: просто полость со скруглёнными углами, без устройства
    n = fbm((512, 1024), 8, 7, 41)[..., None]; M = pbr('M_tube', save_img('tube_BaseColor.png', np.array((.085, .078, .070)) * (.4 + 1.3 * n)), save_img('tube_ORM.png', np.dstack((np.ones((512, 1024)), .85 - .2 * n[..., 0], np.zeros((512, 1024)))), False))
    def rr(h, r, m=4): return [(sy * (h - r) + r * math.cos(a), sz * (h - r) + r * math.sin(a)) for i, (sy, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in np.linspace(i * math.pi / 2, (i + 1) * math.pi / 2, m)]
    pr = rr(.150, .035); N = len(pr); V, F, UV = [], [], []; xs = np.linspace(-2.6405, 2.6195, 7)
    for k, (y, z) in TUBE_YZ.items():
        st = len(V); V += [(a, y + p, z + q) for a in xs for p, q in pr]
        for i in range(len(xs) - 1):
            for j in range(N): a, b = st + i * N + j, st + i * N + (j + 1) % N; F.append((a, a + N, b + N, b)); UV += [(i / 6, j / N), ((i + 1) / 6, j / N), ((i + 1) / 6, (j + 1) / N), (i / 6, (j + 1) / N)]
        for a, s in ((xs[0], -1), (xs[-1], 1)):      # фланец закрывает щель между трубой и рамой
            f0 = len(V); V += [(a, y + p, z + q) for p, q in pr] + [(a, y + p, z + q) for p, q in rr(.1835, .02)]
            for j in range(N): q_ = (f0 + j, f0 + (j + 1) % N, f0 + N + (j + 1) % N, f0 + N + j); F.append(q_ if s < 0 else q_[::-1]); UV += [(.1, .1), (.2, .1), (.2, .2), (.1, .2)]
    t = mesh_obj('Canister_Tube', V, F, UV, M, np.ones(len(F), bool)); t.parent = ob


def build_chips(n=6):
    """Мелкие лоскуты уплотнения вокруг торца (на 6741999 в небе видны тёмные крошки)."""
    for i in range(n):
        k = rng.integers(5, 8); a = np.sort(rng.uniform(0, 2 * math.pi, k)); sx, sy = rng.uniform(.012, .035), rng.uniform(.008, .02); P = [(sx * math.cos(t) * rng.uniform(.7, 1.1), sy * math.sin(t) * rng.uniform(.7, 1.1)) for t in a]; V = [(.35 * p[0] ** 2 / sx, *p) for p in P] + [(.35 * p[0] ** 2 / sx + .004, *p) for p in P]; F = [tuple(range(k)), tuple(reversed(range(k, 2 * k)))] + [(j, j + k, (j + 1) % k + k, (j + 1) % k) for j in range(k)]
        mesh_obj(f'Chip_{i + 1}', V, F, [(.58, .85)] * sum(len(f) for f in F), M_MIS)


M_MIS = pbr('M_missile', *missile_textures()); build_missile(); box_mesh('Block_1', (.17, .17, .13), (.82, .94), .006); build_block(); build_chips(); AC.build_rocks(ASSETS, rng)
for o in ASSETS.objects: print(f'{o.name:20s} треугольников', sum(len(p.vertices) - 2 for p in o.data.polygons))
out = os.path.join(CACHE, 'Launch_Assets.blend'); os.makedirs(CACHE, exist_ok=True); bpy.data.libraries.write(out, {ASSETS}, fake_user=True, compress=True); print('saved', out, os.path.getsize(out) // 1024, 'KB')
