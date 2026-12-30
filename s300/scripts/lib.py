"""Построение игровых моделей С-300: простые формы с фасками.
Каждая деталь (Part) хранит две сетки: игровую (lo) и дополнительные мелочи (hi),
которые нужны только для запекания рельефа. Оси: X вперёд, Y влево, Z вверх, метры."""
import bpy, bmesh, math
from mathutils import Vector as V, Matrix as M
from mathutils.geometry import delaunay_2d_cdt

# зоны окраски: номер пишется в грань, цвета задаются при сборке текстур
ZONES = ['paint', 'dark', 'rubber', 'steel', 'chrome', 'red', 'tubegrey', 'white', 'yellow', 'glass',
         'lamp_w', 'lamp_a', 'lamp_r', 'canvas', 'brass', 'inner', 'cabin', 'seat', 'lamp_y', 'radome', 'sleeve']
Z = {n: i for i, n in enumerate(ZONES)}
PARTS = {}
FINE = 1.                                                                   # во сколько раз мельче детали сохраняет лёгкая сборка (для антенны)
LITE = False                                                                # лёгкая сборка: мелочь остаётся только в запечённом рельефе


def few(n, r):
    """Сколько граней хватает круглой детали радиуса r в лёгкой сборке."""
    r *= FINE; return min(n, 5 if r < .013 else 6 if r < .032 else 8 if r < .05 else 12 if r < .10 else 16 if r < .16 else 20 if r < .30 else 28)


def thin_profile(prof, zone):
    """Убирает из профиля вращения точки, которые почти не меняют силуэт."""
    z = list(zone) if isinstance(zone, (list, tuple)) else None; P = list(prof); tol = max(.0022, .018 * max(r for _, r in P)); i = 1
    while i < len(P) - 1:
        a, b, c = V(P[i - 1]), V(P[i]), V(P[i + 1]); d = c - a; h = abs(d.x * (b - a).y - d.y * (b - a).x) / d.length if d.length > 1e-6 else (b - a).length
        if h < tol and (z is None or z[i - 1] == z[i]): P.pop(i); z and z.pop(i); i = max(1, i - 1)
        else: i += 1
    return P, z if z is not None else zone


class Part:
    def __init__(s, name, mat, parent=None, pivot=(0, 0, 0)):
        s.name, s.mat, s.parent, s.pivot = name, mat, parent, V(pivot)
        s.lo, s.hi = bmesh.new(), bmesh.new()
        for b in (s.lo, s.hi):
            b.faces.layers.int.new('zone')
        s.xf = M.Identity(4)
        PARTS[name] = s

    def _take(s, bm, zone, hi, xf=None):
        """Переносит временную сетку в деталь."""
        lay = bm.faces.layers.int.get('zone') or bm.faces.layers.int.new('zone')
        if zone:
            for f in bm.faces: f[lay] = Z[zone]
        if bm.faces and all(len(e.link_faces) == 2 for e in bm.edges):          # замкнутое тело: грани всегда наружу
            bm.normal_update()
            if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        m = s.xf @ (xf or M.Identity(4))
        bm.transform(m)
        if m.determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free()
        (s.hi if hi else s.lo).from_mesh(me); bpy.data.meshes.remove(me)

    # ---------- простые формы ----------
    def box(s, c, d, bev=.008, zone='paint', hi=False, rot=None, seg=1):
        if LITE:
            if hi or max(d) * FINE < .034: return
            bev, seg = bev if bev >= .005 and min(d) * FINE > .045 else 0, 1
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        bm.transform(M.Diagonal((*d, 1)))
        _bevel(bm, min(bev, min(d) * .45), seg)
        s._take(bm, zone, hi, M.Translation(c) @ (rot.to_4x4() if rot else M.Identity(4)))

    def bb(s, a, b, **k):
        """Коробка по двум углам."""
        a, b = V(a), V(b)
        s.box((a + b) / 2, [abs(v) for v in (b - a)], **k)

    def prism(s, pts, axis, a, b, bev=.008, zone='paint', hi=False, holes=(), seg=1, xf=None):
        """Многоугольник pts, вытянутый по оси axis от a до b; holes: круги (u,v,r) или контуры."""
        if LITE:
            q = [V(p[:2]) for p in pts]; w = max(max(p[i] for p in q) - min(p[i] for p in q) for i in (0, 1))
            if hi or (axis == 'z' and xf and -.007 <= min(a, b) and max(a, b) <= .0125 and zone not in ('glass', 'white')) or max(w, abs(b - a)) * FINE < .034: return
            bev, seg = bev if bev >= .005 and (abs(b - a) * FINE > .05 or w > .20 and bev > .0055 and abs(b - a) > .012) and w * FINE > .05 else 0, seg if FINE > 1 else 1; holes = [h for h in holes if isinstance(h[0], (tuple, list)) or h[2] > .045]
        bm = _poly(pts, holes)
        bm.verts.ensure_lookup_table()
        top = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        bmesh.ops.translate(bm, vec=(0, 0, 1), verts=[g for g in top['geom'] if isinstance(g, bmesh.types.BMVert)])
        for v in bm.verts:
            u, w, t = v.co; t = a + (b - a) * t
            v.co = (t, u, w) if axis == 'x' else (u, t, w) if axis == 'y' else (u, w, t)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bev: _bevel(bm, bev, seg)
        s._take(bm, zone, hi, xf)

    def hull(s, pts, bev=.01, zone='paint', hi=False, seg=1):
        """Выпуклая оболочка по точкам: скошенные кабины и кожухи."""
        if LITE:
            if hi: return
            bev, seg = bev if bev >= .010 else 0, 1
        bm = bmesh.new(); [bm.verts.new(p) for p in pts]
        r = bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert) and g.is_valid}), context='VERTS')
        bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts[:], edges=bm.edges[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if bev: _bevel(bm, bev, seg)
        s._take(bm, zone, hi)

    def cyl(s, a, b, r, r2=None, n=16, bev=0, zone='paint', hi=False, caps=True):
        a, b = V(a), V(b); L = (b - a).length
        if LITE:
            if hi or max(L, 2 * r) * FINE < .036 or (L < .014 and r < .04): return
            n, bev = few(n, r), bev if bev > .005 and r > .05 else 0
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=caps, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=L)
        if bev: _bevel(bm, bev, 1, 60)
        s._take(bm, zone, hi, M.Translation((a + b) / 2) @ (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4())

    def rev(s, prof, a, d, n=32, zone='paint', hi=False, close=False, out=False):
        """Тело вращения: prof = [(вдоль оси, радиус)], ось из точки a по направлению d."""
        if LITE:
            m = max(r for _, r in prof); h = max(q for q, _ in prof) - min(q for q, _ in prof)
            if hi or max(2 * m, h) * FINE < .040 or (h < .010 and m < .06): return
            (prof, zone), n = thin_profile(prof, zone), few(n, m)
        bm = bmesh.new(); rings = []
        for h, r in prof:
            rings.append([bm.verts.new((0, 0, h))] if r < 1e-6 else
                         [bm.verts.new((r * math.cos(t), r * math.sin(t), h)) for t in [2 * math.pi * i / n for i in range(n)]])
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if close else [])
        lay = bm.faces.layers.int.new('zone'); multi = isinstance(zone, (list, tuple))
        for k, (p, q) in enumerate(pairs):
            for i in range(n):
                j = (i + 1) % n
                f = [p[i % len(p)], p[j % len(p)], q[j % len(q)], q[i % len(q)]]
                f = list(dict.fromkeys(f))
                if len(f) > 2: bm.faces.new(f)[lay] = Z[zone[k]] if multi else 0
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        if out: bm.normal_update(); sum(f.normal.z * f.calc_area() for f in bm.faces) < 0 and bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        s._take(bm, None if multi else zone, hi, M.Translation(a) @ V(d).to_track_quat('Z', 'Y').to_matrix().to_4x4())

    def pipe(s, pts, r, n=8, zone='paint', hi=False, smooth=0, caps=True):
        """Труба или кабель по точкам; smooth: сколько раз скруглить углы."""
        P = [V(p) for p in pts]
        if LITE:
            L = sum((q - p).length for p, q in zip(P, P[1:]))
            if hi or r * FINE < .006 or L * FINE < .05 or (r * FINE < .0085 and L < .13): return
            n, smooth = few(n, r), min(smooth, 1)
        for _ in range(smooth):
            Q = [P[0]]
            for p, q in zip(P, P[1:]): Q += [p.lerp(q, .25), p.lerp(q, .75)]
            P = Q + [P[-1]]
        bm = bmesh.new(); rings = []; up = None
        for i, p in enumerate(P):
            t = ((P[min(i + 1, len(P) - 1)] - p).normalized() + (p - P[max(i - 1, 0)]).normalized())
            t = t.normalized() if t.length > 1e-6 else (P[-1] - P[0]).normalized()
            if up is None: up = t.orthogonal().normalized()
            up = (up - t * up.dot(t)).normalized(); w = t.cross(up)
            k = 1.0
            if 0 < i < len(P) - 1:
                c = (P[i + 1] - p).normalized().dot((p - P[i - 1]).normalized()); k = 1 / max(.5, math.sqrt(max(.01, (1 + c) / 2)))
            rings.append([bm.verts.new(p + (up * math.cos(a) + w * math.sin(a)) * r * (k if n > 4 else 1)) for a in [2 * math.pi * j / n for j in range(n)]])
        for p, q in zip(rings, rings[1:]):
            for i in range(n): bm.faces.new((p[i], p[(i + 1) % n], q[(i + 1) % n], q[i]))
        if caps: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        s._take(bm, zone, hi)

    # ---------- мелочь ----------
    def bolt(s, p, d, r=.012, h=.008, n=6, zone='paint', hi=True):
        if LITE: return
        p, d = V(p), V(d).normalized(); s.cyl(p - d * .002, p + d * h, r, r * .92, n=n, zone=zone, hi=hi)

    def rivets(s, a, b, n, d, r=.007, zone='paint'):
        if LITE: return
        a, b, d = V(a), V(b), V(d).normalized()
        for i in range(n):
            p = a.lerp(b, i / max(1, n - 1)); s.rev([(-.001, r), (r * .45, r * .75), (r * .7, 0)], p, d, n=8, zone=zone, hi=True)

    def handle(s, a, b, d, h=.05, r=.008, n=6, zone='paint', hi=False):
        a, b, d = V(a), V(b), V(d).normalized() * h
        s.pipe([a, a + d, b + d, b], r, n=n, zone=zone, hi=hi, smooth=1)

    def panel(s, o, u, v, w, h, t=.012, bev=.006, zone='paint', hi=False, r=0, frame=0, bolts=0):
        """Накладная панель: угол o, направления u и v, размеры w x h, толщина t наружу."""
        o, u, v = V(o), V(u).normalized(), V(v).normalized(); n = u.cross(v)
        m = M((( *u, 0), (*v, 0), (*n, 0), (0, 0, 0, 1))).transposed(); m.translation = o
        s.prism(rrect(0, 0, w, h, r) if r else [(0, 0), (w, 0), (w, h), (0, h)], 'z', -.004, t, bev=min(bev, t * .7), zone=zone, hi=hi, xf=m)
        if frame:
            s.prism(rrect(frame, frame, w - frame, h - frame, max(.01, r - frame * .5)), 'z', t - .002, t + .006, bev=.004, zone=zone, hi=True, xf=m)
        if bolts:
            for i in range(bolts):
                f = (i + .5) / bolts
                for q in (o + u * w * f + v * .018, o + u * w * f + v * (h - .018)): s.bolt(q + n * t, n)

    def louvre(s, o, u, v, w, h, k, depth=.02, zone='paint', hi=False, back='inner'):
        """Жалюзи: k наклонных ламелей в рамке."""
        if LITE and depth < .021: return
        o, u, v = V(o), V(u).normalized(), V(v).normalized(); n = u.cross(v)
        m = M(((*u, 0), (*v, 0), (*n, 0), (0, 0, 0, 1))).transposed(); m.translation = o
        s.prism([(0, 0), (w, 0), (w, h), (0, h)], 'z', -.003, .002, bev=0, zone=back, hi=hi, xf=m)
        q = h / k
        for i in range(k):
            y = i * q
            s.prism([(y + q * .1, .002), (y + q * .98, depth), (y + q * .98, depth + .004), (y + q * .06, .007)], 'x', .004, w - .004, bev=0, zone=zone, hi=hi, xf=m)
        for a, b in (((-.012, -.012), (w + .012, .004)), ((-.012, h - .004), (w + .012, h + .012)), ((-.012, 0), (.004, h)), ((w - .004, 0), (w + .012, h))):
            s.prism([a, (b[0], a[1]), b, (a[0], b[1])], 'z', 0, depth + .008, bev=.003, zone=zone, hi=hi, xf=m)

    def text(s, txt, m, size, zone='white', t=.0012):
        """Надпись: видна только в текстуре (подробная сетка). m: плоскость, u вправо, v вверх, центр надписи в нуле."""
        if LITE: return
        c = bpy.data.curves.new('t', 'FONT'); c.body = txt; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = t; c.resolution_u = 4; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o)
        dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new(); bm.from_mesh(o.evaluated_get(dg).to_mesh()); bpy.data.objects.remove(o); bpy.data.curves.remove(c); bmesh.ops.triangulate(bm, faces=bm.faces[:]); s._take(bm, zone, True, m)

    def mirror_y(s, fn):
        """Повторяет вызов fn для левой и правой стороны: fn(+1), fn(-1)."""
        fn(1); fn(-1)


def rrect(x0, y0, x1, y1, r, k=3):
    if LITE:
        if r < .019: return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        k = min(k, 1 if r < .04 else 2)
    P = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        P += [(cx + r * math.cos(math.radians(a + 90 * i / k)), cy + r * math.sin(math.radians(a + 90 * i / k))) for i in range(k + 1)]
    return P


def circle(u, v, r, n=16, a0=0):
    if LITE: n = few(n, r)
    return [(u + r * math.cos(a0 + 2 * math.pi * i / n), v + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def _poly(pts, holes=()):
    bm = bmesh.new()
    if not holes:
        bm.faces.new([bm.verts.new((*p, 0)) for p in pts]); return bm
    loops = [list(pts)] + [circle(*h, n=14) if len(h) == 3 and not isinstance(h[0], (tuple, list)) else list(h) for h in holes]
    vs, es, k = [], [], 0
    for L in loops:
        vs += [V(p) for p in L]; es += [(k + i, k + (i + 1) % len(L)) for i in range(len(L))]; k += len(L)
    co, _, fs, *_ = delaunay_2d_cdt(vs, es, [], 1, 1e-6)

    def inside(p, L):
        c = False
        for i in range(len(L)):
            (x1, y1), (x2, y2) = L[i][:2], L[i - 1][:2]
            if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: c = not c
        return c
    bv = [bm.verts.new((*c, 0)) for c in co]
    for f in fs:
        c = sum((co[i] for i in f), V((0, 0))) / len(f)
        if inside(c, loops[0]) and not any(inside(c, h) for h in loops[1:]): bm.faces.new([bv[i] for i in f])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    return bm


def _bevel(bm, w, seg=1, ang=28):
    if w <= 0: return
    if LITE: seg = min(seg, 2) if FINE > 1 else 1
    bm.normal_update()
    e = [x for x in bm.edges if len(x.link_faces) == 2 and x.calc_face_angle(0) > math.radians(ang)]
    if e: bmesh.ops.bevel(bm, geom=e, offset=w, segments=seg, profile=.6, affect='EDGES', clamp_overlap=True)


def finish(coll='Model', hi=False):
    """Собирает объекты Blender из всех деталей."""
    col = bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
    if col.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(col)
    out = {}
    for p in PARTS.values():
        for suffix, bm in (('', p.lo),) + ((('_hi', p.hi),) if hi else ()):
            if not bm.faces: continue
            me = bpy.data.meshes.new(p.name + suffix); bm.transform(M.Translation(-p.pivot)); bm.to_mesh(me); bm.transform(M.Translation(p.pivot))
            me.materials.append(bpy.data.materials.get(p.mat) or bpy.data.materials.new(p.mat))
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(62 if LITE else 50))
            ob = bpy.data.objects.new(p.name + suffix, me); ob.location = p.pivot; col.objects.link(ob); wn = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 60; out[p.name + suffix] = ob
    for p in PARTS.values():
        if p.parent and p.name in out and p.parent in out:
            out[p.name].parent = out[p.parent]; out[p.name].matrix_parent_inverse = M.Translation(-PARTS[p.parent].pivot)
    return out


def rpoly(P, r, k=3):
    """Многоугольник со скруглёнными углами."""
    if LITE: r = [q if q >= .012 else 0 for q in (r if isinstance(r, (list, tuple)) else [r] * len(P))]; k = min(k, 2)
    out = []; n = len(P); r = [r] * n if not isinstance(r, (list, tuple)) else r
    for i in range(n):
        a, b, c = V(P[i - 1]), V(P[i]), V(P[(i + 1) % n]); u, v = (a - b), (c - b); q = min(r[i], u.length * .45, v.length * .45)
        if q < 1e-4: out.append(tuple(b)); continue
        p0, p1 = b + u.normalized() * q, b + v.normalized() * q
        for j in range(k + 1):
            t = j / k; out.append(tuple(p0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + p1 * t * t))
    return out


def hull_bm(pts, bev=0, seg=1):
    bm = bmesh.new(); [bm.verts.new(p) for p in pts]
    r = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert) and g.is_valid}), context='VERTS')
    bmesh.ops.dissolve_limit(bm, angle_limit=.01, verts=bm.verts[:], edges=bm.edges[:]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bev: _bevel(bm, bev, seg)
    return bm


def outward(bm):
    """Нормали наружу: по знаку объёма, иначе булева операция молча ничего не вырежет."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:]); bm.normal_update()
    return bm


def prism_bm(pts, m, a, b):
    bm = _poly(pts); r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
    bmesh.ops.translate(bm, vec=(0, 0, b - a), verts=[g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]); bmesh.ops.translate(bm, vec=(0, 0, a), verts=bm.verts[:])
    bm.transform(m); return outward(bm)


def carve(part, outer, cutters, zone='paint', inside=None):
    """Вырезает из outer все cutters. inside(центр, нормаль) -> имя зоны для внутренних граней."""
    obs = []; vol = outward(outer).calc_volume(signed=True); [outward(c) for c in cutters]
    for i, bm in enumerate([outer] + cutters):
        me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('c', me); bpy.context.scene.collection.objects.link(o); obs.append(o)
    for c in obs[1:]:
        md = obs[0].modifiers.new('b', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = c
    dg = bpy.context.evaluated_depsgraph_get(); ev = obs[0].evaluated_get(dg); bm = bmesh.new(); bm.from_mesh(ev.to_mesh()); assert bm.calc_volume(signed=True) < vol - 1e-6, part.name + ': вырез не сработал'
    for o in obs: bpy.data.objects.remove(o)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    lay = bm.faces.layers.int.new('zone') if not bm.faces.layers.int.get('zone') else bm.faces.layers.int['zone']; keep = {f.index: (inside(f.calc_center_median(), f.normal) if inside else None) for f in bm.faces}
    n0 = len(part.lo.faces); part._take(bm, zone, False); part.lo.faces.ensure_lookup_table(); L = part.lo.faces.layers.int['zone']
    for i, z in keep.items():
        if z: part.lo.faces[n0 + i][L] = Z[z]


def tris(ob):
    ob.data.calc_loop_triangles(); return len(ob.data.loop_triangles)
