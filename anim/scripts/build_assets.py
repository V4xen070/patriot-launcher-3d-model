"""Собирает anim/Launch_Assets.blend: ракета, вскрытый контейнер, крышки на куски, камни.
Запуск: python build_assets.py"""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
import scipy.sparse as sp, scipy.sparse.csgraph as csg
from scipy.ndimage import gaussian_filter, zoom
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import polygonize, unary_union
from common import *

rng = np.random.default_rng(104)
os.makedirs(TEX, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
SC = bpy.data.scenes['Deployed']
ASSETS = bpy.data.collections.new('Launch_Assets')


def fbm(shape, base=4, octaves=6, seed=0, gain=0.55):
    r = np.random.default_rng(seed); out = np.zeros(shape, np.float32); a = 1.0; tot = 0
    for o in range(octaves):
        n = min(base * 2 ** o, max(shape))
        g = r.random((min(n, shape[0]) + 1, min(n, shape[1]) + 1), np.float32)
        z = zoom(g, (shape[0] / g.shape[0], shape[1] / g.shape[1]), order=1)[:shape[0], :shape[1]]
        z = np.pad(z, ((0, shape[0] - z.shape[0]), (0, shape[1] - z.shape[1])), mode='edge')
        out += a * z; tot += a; a *= gain
    return out / tot


def save_img(name, arr, srgb=True):
    """arr: HxWx3 0..1, строка 0 внизу (как в Blender)."""
    from PIL import Image
    p = os.path.join(TEX, name)
    Image.fromarray((np.clip(arr[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(p)
    im = bpy.data.images.load(p, check_existing=False); im.name = name
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    im.pack()
    return im


def pbr(name, base, orm, normal=None):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs[0])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = base; nt.links.new(t.outputs[0], b.inputs['Base Color'])
    o = nt.nodes.new('ShaderNodeTexImage'); o.image = orm; s = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(o.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs['Roughness']); nt.links.new(s.outputs[2], b.inputs['Metallic'])
    if normal:
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = normal; nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def mesh_obj(name, verts, faces, uvs, mat, smooth=None):
    """uvs: на каждый угол, в порядке граней."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', np.asarray(uvs, np.float32).ravel())
    me.materials.append(mat)
    if smooth is not None: me.polygons.foreach_set('use_smooth', np.asarray(smooth, bool))
    me.validate(); me.update()
    ob = bpy.data.objects.new(name, me); ASSETS.objects.link(ob)
    return ob


# ================================ РАКЕТА ==========================================
L, R = MISSILE_LEN, MISSILE_R
F_NOSE, F_BAND, F_TAIL = 0.175, 0.33, 0.845


def missile_textures(N=2048):
    # v 0..0.78 развёртка корпуса (ось вдоль U), v 0.80..1.0 рули и накладки
    H = int(N * 0.78); x = (np.arange(N) + .5) / N; ang = (np.arange(H) + .5) / H
    X = np.broadcast_to(x, (H, N)); A = np.broadcast_to(ang[:, None], (H, N))
    rgb = np.array
    white, band, red, tail, rail = [np.array(c, np.float32) / 255 for c in ((226, 224, 214), (66, 32, 29), (140, 57, 42), (56, 33, 30), (214, 208, 200))]
    n1, n2, n3 = fbm((H, N), 6, 7, 1), fbm((H, N), 40, 5, 2), fbm((H, N), 3, 5, 3)
    streak = zoom(fbm((H, 64), 64, 4, 4), (1, N / 64), order=1)[:, :N]
    col = np.empty((H, N, 3), np.float32)
    col[:] = white
    col[X > F_NOSE] = band; col[X > F_BAND] = red; col[X > F_TAIL] = tail
    height = np.zeros((H, N), np.float32); rough = np.full((H, N), .46, np.float32); metal = np.zeros((H, N), np.float32)
    rough[X < F_NOSE] = .38; rough[X > F_TAIL] = .55
    # тёмные прямоугольные панели на поясе (видны сверху корпуса на кадрах Форт-Блисс)
    for a0 in (.22, .47, .72, .97):
        d = np.abs((A - a0 + .5) % 1 - .5)
        p = (d < .052) & (X > .205) & (X < .318)
        col[p] = np.array((74, 62, 62), np.float32) / 255; rough[p] = .5
        e = (d < .056) & (X > .2035) & (X < .3195) & ~p; height[e] -= .5
    # кольцевые стыки, крепёж
    def ring(f, w=.0006, depth=1.0):
        height[np.abs(X - f) < w] -= depth
    for f in (F_NOSE, .198, F_BAND, F_BAND + .006, .60, F_TAIL, F_TAIL + .008, .985): ring(f)
    asp = (2 * math.pi * R / H) / (L / N)
    def screws(f, n, r=3.2, phase=0.):
        for k in range(n):
            cy, cx = ((k + phase) / n % 1) * H, f * N
            y0, y1, x0, x1 = int(cy - 6), int(cy + 7), int(cx - 6), int(cx + 7)
            yy, xx = np.mgrid[y0:y1, x0:x1]; d = np.hypot((yy - cy) * asp, xx - cx); m = d < r
            yy, xx = yy % H, np.clip(xx, 0, N - 1)
            height[yy[m], xx[m]] += .6; col[yy[m], xx[m]] *= .8
            m2 = (d >= r) & (d < r + 1.1); height[yy[m2], xx[m2]] -= .5
    for f, n in ((F_NOSE + .004, 24), (.194, 24), (F_BAND - .004, 28), (F_BAND + .010, 28), (F_TAIL - .004, 28), (F_TAIL + .012, 28), (.978, 24)): screws(f, n)
    # светлые метки на стыке обтекателя (две-три чёрточки видны на фото 2024 г.)
    for a0 in (.02, .05, .52, .55):
        col[(np.abs(A - a0) < .006) & (np.abs(X - .186) < .0045)] = white * .95
    # грязь, потёки, выгорание
    col *= (.86 + .28 * n1)[..., None]
    col *= (1 - .10 * np.clip(streak - .5, 0, 1) * 2 * (X > F_NOSE))[..., None]
    col = col * (1 - .25 * (np.clip(n3 - .56, 0, 1) * 4).clip(0, 1)[..., None]) + np.array((.42, .34, .26)) * .25 * (np.clip(n3 - .56, 0, 1) * 4).clip(0, 1)[..., None]
    chips = (n2 > .70) & (X > F_NOSE) & (n1 > .5); col[chips] = col[chips] * .5 + .2
    heat = np.clip((X - .93) / .07, 0, 1); col *= (1 - .55 * heat)[..., None]
    rough += (n2 - .5) * .25
    B = np.full((N, N, 3), .1, np.float32); O = np.zeros((N, N, 3), np.float32); HH = np.zeros((N, N), np.float32)
    O[..., 0] = 1; O[..., 1] = .5
    B[:H] = col; O[:H, :, 1] = rough; O[:H, :, 2] = metal; HH[:H] = height
    # рули: блок u 0..0.45; накладки: u 0.5..1; сопло: угол
    y0 = int(.80 * N); hh = N - y0; nn = fbm((hh, N), 12, 6, 9)
    f = np.broadcast_to(tail, (hh, N, 3)).copy(); f[:, int(.5 * N):int(.9 * N)] = rail; f[:, int(.9 * N):] = (.045, .042, .04)
    f *= (.80 + .4 * nn)[..., None]; B[y0:] = f; O[y0:, :, 1] = .5 + (nn - .5) * .3
    for u in (.02, .10, .18, .26, .34, .42): HH[y0 + 40:, int(u * N):int(u * N) + 2] -= .5
    gy, gx = np.gradient(gaussian_filter(HH, .8)); s = 1.6
    nrm = np.dstack((-gx * s, -gy * s, np.ones_like(gx))); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    ao = np.clip(1 + gaussian_filter(HH, 2) * .6, .4, 1); O[..., 0] = ao; B *= (.6 + .4 * ao)[..., None]
    return save_img('missile_BaseColor.png', B), save_img('missile_ORM.png', O, False), save_img('missile_Normal.png', nrm * .5 + .5, False)


def build_missile():
    M = pbr('M_missile', *missile_textures())
    V, F, UV, SM = [], [], [], []
    NS = 48
    xs = list((1 - np.cos(np.linspace(0, math.pi / 2, 15))) * F_NOSE * L)[1:]
    xs += [F_NOSE * L + .012, .25 * L, F_BAND * L, F_BAND * L + .015, .5 * L, .68 * L, F_TAIL * L, F_TAIL * L + .02, .93 * L, .985 * L, L]
    rad = [float(missile_radius(min(x, L - 1e-4))) for x in xs]
    rad = [r + (.004 if F_BAND * L + .01 < x < F_TAIL * L + .001 else 0) for r, x in zip(rad, xs)]
    rad[-2] = R * .97; rad[-1] = R * .90
    V.append((0, 0, 0))
    for x, r in zip(xs, rad):
        for k in range(NS):
            a = 2 * math.pi * k / NS; V.append((x, r * math.cos(a), r * math.sin(a)))
    vv = .78
    u = lambda x: x / L
    for k in range(NS):
        a, b = 1 + k, 1 + (k + 1) % NS
        F.append((0, b, a)); UV += [(0, (k + .5) / NS * vv), (u(xs[0]), (k + 1) / NS * vv), (u(xs[0]), k / NS * vv)]; SM.append(True)
    for i in range(len(xs) - 1):
        for k in range(NS):
            a, b = 1 + i * NS + k, 1 + i * NS + (k + 1) % NS
            F.append((a, b, b + NS, a + NS)); UV += [(u(xs[i]), k / NS * vv), (u(xs[i]), (k + 1) / NS * vv), (u(xs[i + 1]), (k + 1) / NS * vv), (u(xs[i + 1]), k / NS * vv)]; SM.append(True)
    # задний торец: кольцо и неглубокая тёмная чаша (только то, что видно снаружи)
    base = 1 + (len(xs) - 1) * NS; prev = base; pr, px = rad[-1], L
    dark = (.95, .90)
    for r, x in ((.150, L), (.140, L - .10), (.075, L - .22)):
        st = len(V)
        for k in range(NS):
            a = 2 * math.pi * k / NS; V.append((x, r * math.cos(a), r * math.sin(a)))
        for k in range(NS):
            k2 = (k + 1) % NS; F.append((prev + k, prev + k2, st + k2, st + k)); UV += [dark] * 4; SM.append(True)
        prev = st
    c = len(V); V.append((L - .24, 0, 0))
    for k in range(NS): F.append((prev + k, prev + (k + 1) % NS, c)); UV += [dark] * 3; SM.append(True)
    # две светлые накладки вдоль двигателя
    for ang in (math.radians(-25), math.radians(155)):
        ca, sa = math.cos(ang), math.sin(ang); st = len(V)
        x0, x1 = .335 * L, .842 * L; w, h = .034, .026
        prof = [(-w, -.006), (-w, h * .75), (-w * .7, h), (w * .7, h), (w, h * .75), (w, -.006)]
        for x, s in ((x0, .35), (x0 + .05, 1), (x1 - .05, 1), (x1, .35)):
            for (t, hgt) in prof:
                rr = R + .004 + (hgt * s if hgt > 0 else hgt)
                V.append((x, rr * ca - t * sa, rr * sa + t * ca))
        m = len(prof)
        for i in range(3):
            for j in range(m - 1):
                a = st + i * m + j; F.append((a, a + 1, a + 1 + m, a + m))
                U0 = [.51 + .37 * (0, .03, .97, 1)[i], .51 + .37 * (0, .03, .97, 1)[i + 1]]; W = [.82 + .16 * j / (m - 1), .82 + .16 * (j + 1) / (m - 1)]
                UV += [(U0[0], W[0]), (U0[0], W[1]), (U0[1], W[1]), (U0[1], W[0])]; SM.append(False)
        F.append(tuple(st + j for j in reversed(range(m)))); UV += [(.52, .9)] * m; SM.append(False)
        F.append(tuple(st + 3 * m + j for j in range(m))); UV += [(.52, .9)] * m; SM.append(False)
    # четыре скошенных руля
    out = [(4.55, R - .01), (5.03, .46), (5.27, .46), (5.12, R - .01)]
    for q in range(4):
        ang = math.radians(20 + 90 * q); ca, sa = math.cos(ang), math.sin(ang)
        inner = [(4.70, R + .01), (5.05, .435), (5.23, .435), (5.08, R + .01)]
        st = len(V)
        def P(x, r, t): return (x, r * ca - t * sa, r * sa + t * ca)
        for (x, r) in out: V.append(P(x, r, 0))
        for sgn in (1, -1):
            for (x, r) in inner: V.append(P(x, r, sgn * (.020 if r < .3 else .009)))
        uvf = lambda x, r, s: (.01 + .21 * (x - 4.5) / .8 + (.22 if s < 0 else 0), .82 + .16 * (r - .19) / .28)
        for s, off in ((1, 4), (-1, 8)):
            quads = [(off, off + 1, off + 2, off + 3)] + [(i, (i + 1) % 4, off + (i + 1) % 4, off + i) for i in range(3)]
            for qd in quads:
                qq = qd if s > 0 else tuple(reversed(qd))
                F.append(tuple(st + i for i in qq))
                for i in qq:
                    x, r = (out[i] if i < 4 else inner[(i - 4) % 4]); UV.append(uvf(x, r, s))
                SM.append(False)
    V = np.array(V); V[:, 0] -= L / 2        # центр ракеты в нуле, нос в −X
    ob = mesh_obj('Missile_PAC2', V, F, UV, M, SM)
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    print('missile tris', sum(len(p.vertices) - 2 for p in ob.data.polygons))
    return ob


# ================================ КРЫШКИ ==========================================
CAN = bpy.data.objects['Canister_1']; CME = CAN.data
CO = np.empty(len(CME.vertices) * 3, np.float32); CME.vertices.foreach_get('co', CO); CO = CO.reshape(-1, 3)
ED = np.empty(len(CME.edges) * 2, np.int32); CME.edges.foreach_get('vertices', ED); ED = ED.reshape(-1, 2)
NSH, LAB = csg.connected_components(sp.coo_matrix((np.ones(len(ED)), (ED[:, 0], ED[:, 1])), shape=(len(CO),) * 2), directed=False)
UVL = np.empty(len(CME.loops) * 2, np.float32); CME.uv_layers.active.data.foreach_get('uv', UVL); UVL = UVL.reshape(-1, 2)


def plate_uv(xsel):
    """Линейная развёртка плиты крышки: (y, z, 1) -> uv."""
    A, B = [], []
    for p in CME.polygons:
        if abs(p.normal.x) > .99 and p.normal.x * xsel > 0 and p.area > .3 and abs(p.center.x - xsel) < .002:
            for li, v in zip(p.loop_indices, p.vertices): A.append((CO[v, 1], CO[v, 2], 1)); B.append(UVL[li])
    s, res, *_ = np.linalg.lstsq(np.array(A), np.array(B), rcond=None)
    assert np.abs(np.array(A) @ s - B).max() < 1e-4
    return s


def jag(p, q, n, amp):
    p, q = np.array(p, float), np.array(q, float); d = q - p; nrm = np.array((-d[1], d[0]))
    t = np.linspace(0, 1, n + 1); o = rng.normal(0, amp, n + 1); o[0] = o[-1] = 0
    return [tuple(p + d * a + nrm * b) for a, b in zip(t, o)]


def shatter(half_y, z0, z1, nrad, seed, rim=.035, cz=AXIS_Z):
    global rng
    rng = np.random.default_rng(seed)
    cy = 0.
    full = box(-half_y, z0, half_y, z1)
    pts = []; hy, hz0, hz1 = half_y - rim, z0 + rim, z1 - rim
    for a, b in (((-hy, hz0), (hy, hz0)), ((hy, hz0), (hy, hz1)), ((hy, hz1), (-hy, hz1)), ((-hy, hz1), (-hy, hz0))):
        pts += jag(a, b, 26, .012)[:-1]
    inner = Polygon(pts).buffer(0)
    lines = [LineString(list(inner.exterior.coords))]
    angs = np.sort((np.arange(nrad) + rng.uniform(-.28, .28, nrad)) / nrad * 2 * math.pi + .3)
    ring = []
    for a in angs:
        far = (cy + 2 * math.cos(a), cz + 2 * math.sin(a))
        hit = LineString([(cy, cz), far]).intersection(inner.exterior); hit = hit if hit.geom_type == 'Point' else list(hit.geoms)[0]
        d = math.hypot(hit.x - cy, hit.y - cz); e = (cy + (d + .03) * math.cos(a), cz + (d + .03) * math.sin(a))
        lines.append(LineString(jag((cy, cz), e, 9, .035)))
        ring.append((a, d))
    # поперечные разрывы: у части лепестков кончик отрывается отдельно
    for i, (a, d) in enumerate(ring):
        a2, d2 = ring[(i + 1) % nrad]; a2 += 2 * math.pi if a2 < a else 0
        if rng.random() < .75:
            f1, f2 = rng.uniform(.42, .72, 2)
            lines.append(LineString(jag((cy + d * f1 * math.cos(a - .05), cz + d * f1 * math.sin(a - .05)), (cy + d2 * f2 * math.cos(a2 + .05), cz + d2 * f2 * math.sin(a2 + .05)), 7, .06)))
    polys = [p for p in polygonize(unary_union(lines)) if p.representative_point().within(inner)]
    big = [p for p in polys if p.area > .004]
    small = [p for p in polys if 2e-5 < p.area <= .004]
    return full.difference(inner), big, small, inner


def tess(poly, step=.045):
    poly = poly.simplify(.002)
    def ringpts(r):
        r = LineString(r.coords); n = max(3, int(r.length / step)); return [r.interpolate(i / n, True).coords[0] for i in range(n)] if False else list(r.coords)[:-1]
    rings = [ringpts(poly.exterior)] + [ringpts(i) for i in poly.interiors]
    pts, segs = [], []
    for r in rings:
        s = len(pts); pts += r; segs += [(s + i, s + (i + 1) % len(r)) for i in range(len(r))]
    x0, y0, x1, y1 = poly.bounds; inn = poly.buffer(-step * .45)
    for x in np.arange(x0, x1, step):
        for y in np.arange(y0, y1, step):
            q = (x + rng.uniform(-.2, .2) * step, y + rng.uniform(-.2, .2) * step)
            if inn.contains(Point(q)): pts.append(q)
    v, e, f, *_ = delaunay_2d_cdt([Vector(p) for p in pts], segs, [], 1, 1e-6)
    v = np.array([tuple(a) for a in v]); f = [t for t in f if poly.buffer(1e-5).contains(Point(v[list(t)].mean(0)))]
    return v, f


def cover_material():
    from PIL import Image
    src = bpy.data.images['canister_BaseColor.jpg']; W, H = src.size
    px = np.empty(W * H * 4, np.float32); src.pixels.foreach_get(px); px = px.reshape(H, W, 4)[..., :3]
    out = np.zeros((1024, 2048, 3), np.float32); U = {}
    for k, xs in enumerate((COVER_X, REAR_X)):
        s = plate_uv(xs); y = np.array([-.50, .50]); z = np.array([-.10, .90])
        yy, zz = np.meshgrid(np.linspace(-.5, .5, 512), np.linspace(-.1, .9, 1024), indexing='xy')
        uv = np.stack((yy, zz, np.ones_like(yy)), -1) @ s
        ix = np.clip(uv[..., 0] * W, 0, W - 1).astype(int); iy = np.clip(uv[..., 1] * H, 0, H - 1).astype(int)
        out[:, k * 512:(k + 1) * 512] = px[iy, ix]
    n = fbm((1024, 1024), 10, 7, 21); m = fbm((1024, 1024), 60, 4, 22)
    # изнанка: тёмная, закопчённая, местами светлый металл (на фото 2024 г. видны серебристые смятые куски)
    back = np.array((.16, .145, .13)) * (.6 + .9 * n[..., None]); foil = np.clip((n - .55) * 9, 0, 1)[..., None]
    out[:, 1024:] = back * (1 - foil) + np.array((.50, .50, .49)) * (.75 + .5 * m[..., None]) * foil
    orm = np.ones((1024, 2048, 3), np.float32); orm[..., 1] = .62; orm[..., 2] = 0
    orm[:, 1024:, 1] = .7 - .32 * foil[..., 0]; orm[:, 1024:, 2] = .85 * foil[..., 0]
    return pbr('M_cover', save_img('cover_BaseColor.png', out), save_img('cover_ORM.png', orm, False))


def piece_mesh(name, poly, side, mat, thick=.005):
    """Кусок крышки. Начало координат в середине внешнего края (линия сгиба). Хранит hinge/len."""
    v, f = tess(poly); n = len(v)
    x_out = (COVER_X if side < 0 else REAR_X)
    s = -1 if side < 0 else 1
    V = [(x_out, a[0], a[1]) for a in v] + [(x_out - s * thick, a[0], a[1]) for a in v]
    k = 0 if side < 0 else 1
    fu = lambda p: ((k * 512 + (p[1] + .5) * 512) / 2048, (p[2] + .1))
    bu = lambda p: (.5 + (p[1] + .5) * .5, (p[2] + .1))
    F, UV = [], []
    for t in f:
        a, b, c = t
        nrm = (v[b][0] - v[a][0]) * (v[c][1] - v[a][1]) - (v[b][1] - v[a][1]) * (v[c][0] - v[a][0])   # знак +X
        t1 = (a, b, c) if (nrm > 0) == (s > 0) else (a, c, b)
        F.append(t1); UV += [fu(V[i]) for i in t1]
        t2 = tuple(i + n for i in reversed(t1)); F.append(t2); UV += [bu(V[i]) for i in t2]
    cnt = {}
    for t in F[::2]:
        for i in range(3):
            e = (t[i], t[(i + 1) % 3]); cnt[e] = 1
    for (a, b) in list(cnt):
        if (b, a) not in cnt: F.append((b, a, a + n, b + n)); UV += [bu(V[i]) for i in (b, a, a + n, b + n)]
    ob = mesh_obj(name, V, F, UV, mat)
    return ob


def build_cover(prefix, side, nrad, seed, mat):
    # перёд: вся плита, сзади: только проём рамы
    rimp, big, small, inner = shatter(.4795, -.080, .873, nrad, seed) if side < 0 else shatter(.415, .162, .811, nrad, seed, .018, .486)
    zc = AXIS_Z if side < 0 else .486
    rim = piece_mesh(prefix + '_Rim', rimp, side, mat)
    objs = []
    for i, p in enumerate(sorted(big, key=lambda q: -q.area)):
        ob = piece_mesh(f'{prefix}_Piece_{i + 1:02d}', p, side, mat)
        c = np.array(p.centroid.coords[0]); touch = p.buffer(.004).intersection(inner.exterior)
        root = touch.length > .05
        r = c - (0, zc); d = r / (np.linalg.norm(r) + 1e-6)
        ob['centroid'] = [float(c[0]), float(c[1])]; ob['area'] = p.area; ob['root'] = int(root)
        if root:
            h = np.array(touch.centroid.coords[0]); ob['hinge'] = [float(h[0]), float(h[1])]
        ob['dir'] = [float(d[0]), float(d[1])]
        # центр куска в начало координат: иначе вращение в полёте будет вокруг чужой точки
        o = Vector((COVER_X if side < 0 else REAR_X, c[0], c[1]))
        ob.data.transform(Matrix.Translation(-o)); ob['home'] = list(o); ob.location = o
        # завиток: форма, которую кусок принимает после отрыва
        co = np.empty(len(ob.data.vertices) * 3, np.float32); ob.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        ob.shape_key_add(name='Basis'); kb = ob.shape_key_add(name='Curl')
        ax = np.array((-d[1], d[0])) if rng.random() < .7 else d; ang = rng.uniform(-.6, .6); ax = np.array((ax[0] * math.cos(ang) - ax[1] * math.sin(ang), ax[0] * math.sin(ang) + ax[1] * math.cos(ang)))
        pr = np.array((-ax[1], ax[0])); q = co[:, 1:] @ pr; al = co[:, 1:] @ ax
        rad = max(.10, (q.max() - q.min()) / rng.uniform(1.3, 2.6)); th = q / rad; s = 1 if side < 0 else -1
        rr = rad + s * co[:, 0]
        nq = rr * np.sin(th); nx = s * (rr * np.cos(th) - rad) * -1
        nx = nx + .02 * np.sin(al * 23 + i) * (np.abs(q) / (np.abs(q).max() + 1e-6))
        cc = np.column_stack((nx, nq[:, None] * pr + al[:, None] * ax)).astype(np.float32)
        kb.data.foreach_set('co', cc.ravel())
        objs.append(ob)
    print(prefix, 'pieces', len(objs), 'roots', sum(o['root'] for o in objs), 'chips', len(small))
    return rim, objs


def build_chips(mat, n=8):
    for i in range(n):
        k = rng.integers(5, 8); a = np.sort(rng.uniform(0, 2 * math.pi, k)); sx, sy = rng.uniform(.03, .085), rng.uniform(.012, .05)
        c = (rng.uniform(-.35, .35), rng.uniform(.1, .7)); p = Polygon([(c[0] + sx * math.cos(t) * rng.uniform(.7, 1.1), c[1] + sy * math.sin(t) * rng.uniform(.7, 1.1)) for t in a]).buffer(0)
        if p.geom_type != 'Polygon' or p.area < 1e-4: p = Point(c).buffer(.03, 2)
        ob = piece_mesh(f'Chip_{i + 1}', p, -1, mat, .006); o = Vector((COVER_X, *p.centroid.coords[0]))
        ob.data.transform(Matrix.Translation(-o))
        bm = bmesh.new(); bm.from_mesh(ob.data)
        for v in bm.verts: v.co.x += .35 * (v.co.y ** 2) / max(sx, .03) * (1 if i % 2 else -1)
        bm.to_mesh(ob.data); bm.free()


def build_rocks(n=6):
    base = np.array((.40, .31, .22), np.float32); a = fbm((512, 512), 8, 7, 31)[..., None]
    M = pbr('M_rock', save_img('rock_BaseColor.png', base * (.55 + .9 * a)), save_img('rock_ORM.png', np.dstack((np.ones((512, 512)), np.full((512, 512), .92), np.zeros((512, 512)))), False))
    for i in range(n):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5)
        cut = [(Vector(rng.normal(size=3)).normalized(), rng.uniform(.26, .42)) for _ in range(9)]; st = rng.uniform(.55, 1.0, 3)
        for v in bm.verts:
            for nrm, d in cut:
                e = v.co.dot(nrm) - d
                if e > 0: v.co -= nrm * e
            v.co = Vector((v.co.x * st[0], v.co.y * st[1], v.co.z * st[2]))
        me = bpy.data.meshes.new(f'Rock_{i + 1}'); bm.to_mesh(me); bm.free()
        ul = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co; ul.data[li].uv = (c.x + .5 + .3 * c.z, c.y + .5)
        me.materials.append(M); ASSETS.objects.link(bpy.data.objects.new(f'Rock_{i + 1}', me))


# ================================ ВСКРЫТЫЙ КОНТЕЙНЕР ================================
def build_open():
    me = CME.copy(); me.name = 'Canister_Open'
    front = set(k for k in range(NSH) if CO[LAB == k][:, 0].max() < -2.79 and k != 3)      # плита, заклёпки
    rear = set(k for k in range(NSH) if CO[LAB == k][:, 0].min() > 2.843)
    hy, z0, z1 = .432, .025, .769
    kill = []
    for p in me.polygons:
        k = LAB[p.vertices[0]]; vs = CO[list(p.vertices)]
        if k == 5: kill.append(p.index); continue
        if k in (3, 4) and abs(p.normal.x) > .9 and p.area > .3: kill.append(p.index); continue      # рамка остаётся, полотно убираем
        if k in front | rear | {110}:                                      # заклёпки держит ободок крышки, их оставляем
            continue
        if abs(p.normal.x) > .6 and abs(p.center.y) < hy and z0 < p.center.z < z1 and p.area > .05: kill.append(p.index)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in kill], context='FACES'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('Canister_Open', me); ASSETS.objects.link(ob)
    # внутренняя тёмная труба: просто полость, без устройства
    n = fbm((512, 1024), 8, 7, 41)[..., None]; c = np.array((.085, .078, .070)) * (.4 + 1.3 * n)
    M = pbr('M_tube', save_img('tube_BaseColor.png', c), save_img('tube_ORM.png', np.dstack((np.ones((512, 1024)), .85 - .2 * n[..., 0], np.zeros((512, 1024)))), False))
    xs = np.linspace(-2.842, 2.842, 9); prof = [(-hy, z0), (hy, z0), (hy, z1), (-hy, z1)]
    V = [(x, y, z) for x in xs for y, z in prof]; F, UV = [], []
    for i in range(len(xs) - 1):
        for j in range(4):
            a, b = i * 4 + j, i * 4 + (j + 1) % 4; F.append((a, a + 4, b + 4, b))
            UV += [(i / 8, j / 4), ((i + 1) / 8, j / 4), ((i + 1) / 8, (j + 1) / 4), (i / 8, (j + 1) / 4)]
    # фланцы, закрывающие щель между трубой и рамкой
    for x, s in ((-2.842, -1), (2.842, 1)):
        st = len(V); V += [(x, y, z) for y, z in prof] + [(x, y, z) for y, z in ((-.489, -.089), (.489, -.089), (.489, .881), (-.489, .881))]
        for j in range(4):
            q = (st + j, st + (j + 1) % 4, st + 4 + (j + 1) % 4, st + 4 + j); F.append(q if s < 0 else tuple(reversed(q))); UV += [(.1, .1), (.2, .1), (.2, .2), (.1, .2)]
    t = mesh_obj('Canister_Tube', V, F, UV, M); t.parent = ob
    print('open: removed', len(kill), 'faces')
    return ob


missile = build_missile()
mc = cover_material()
build_cover('Cover', -1, 9, 7, mc)
build_cover('RearCover', 1, 7, 11, mc)
build_chips(mc)
build_rocks()
build_open()
for o in ASSETS.objects: print(f'{o.name:20s} tris', sum(len(p.vertices) - 2 for p in o.data.polygons))
out = os.path.join(CACHE, 'Launch_Assets.blend'); os.makedirs(CACHE, exist_ok=True)
bpy.data.libraries.write(out, {ASSETS}, fake_user=True, compress=True)
print('saved', out, os.path.getsize(out) // 1024, 'KB')
