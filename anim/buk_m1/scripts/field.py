"""Сцена для роликов: летнее поле, грунтовая площадка, лесополоса, небо. Всё построено программой, чужих картинок нет."""
import bpy, math
import numpy as np
from mathutils import Vector
TO_SUN = Vector((.72, -.36, .59)).normalized(); SUN_E = 4.6; SKY = 1.0


def fbm(g, x, y, octv):
    n = len(g); s = a = 0.
    for o in range(octv):
        f = 6 * 2 ** o; X, Y = x * f + o * 17.3, y * f + o * 9.1; i, j = np.floor(X).astype(int), np.floor(Y).astype(int); u, v = X - i, Y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        q = (g[i % n, j % n] * (1 - u) + g[(i + 1) % n, j % n] * u) * (1 - v) + (g[i % n, (j + 1) % n] * (1 - u) + g[(i + 1) % n, (j + 1) % n] * u) * v; w = .5 ** o; s = s + q * w; a += w
    return s / a


NZ = np.random.default_rng(8).random((256, 256))
def height(x, y):
    """Площадка ровная, дальше пологие волны, у горизонта низкие холмы"""
    x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x, y); a = np.clip((r - 60) / 260, 0, 1) ** 1.4; b = np.clip((r - 900) / 1600, 0, 1); b = b * b * (3 - 2 * b)
    return (fbm(NZ, x / 1500 + .4, y / 1500 + .1, 3) - .5) * 9 * a + b * (fbm(NZ, x / 9000 + .2, y / 9000 + .6, 4) - .30) * 230


def bare(x, y):
    """Где голая земля: 1 на накатанной площадке и дорогах, 0 в траве. Край рваный, внутри редкие островки травы"""
    x, y = np.asarray(x, float), np.asarray(y, float); d = np.minimum(np.hypot(x / 1.2, y) - 15, np.abs(x + 3 * np.sin(y / 60)) - 3.6); d = np.minimum(d, np.abs(y + 14.5 + 4 * np.sin(x / 70)) - 3.8); n = (fbm(NZ, x / 46 + .2, y / 46 + .8, 5) - .5) * 15
    return 1 / (1 + np.exp((d + n) / 1.0))


def tex(nt):
    N, K = nt.nodes.new, nt.links.new; g = N('ShaderNodeNewGeometry')
    def noise(sc, det, rough=.6, dist=0.):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist; K(g.outputs['Position'], n.inputs['Vector']); return n.outputs[0]
    def ramp(f, stops):
        r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
        K(f, r.inputs[0]); return r.outputs[0]
    def mix(f, a, c, mode='MIX'):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode; fi = [i for i in x.inputs if i.name == 'Factor' and i.type == 'VALUE'][0]; A = [i for i in x.inputs if i.name == 'A' and i.type == 'RGBA'][0]; B = [i for i in x.inputs if i.name == 'B' and i.type == 'RGBA'][0]
        if isinstance(f, (int, float)): fi.default_value = f
        else: K(f, fi)
        K(a, A); K(c, B); return [o for o in x.outputs if o.type == 'RGBA'][0]
    return noise, ramp, mix, N, K


def ground():
    m = bpy.data.materials.new('Field'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); noise, ramp, mix, N, K = tex(nt); out, b = N('ShaderNodeOutputMaterial'), N('ShaderNodeBsdfPrincipled'); K(b.outputs[0], out.inputs[0])
    big, mid, fine, grit = noise(.03, 5, .6, .5), noise(.42, 9, .66), noise(4.2, 9, .74), noise(30, 6, .75)
    soil = ramp(mid, [(.28, (.235, .150, .083)), (.50, (.345, .235, .140)), (.74, (.470, .345, .220))]); soil = mix(.75, soil, ramp(fine, [(.30, (.46, .43, .40)), (.5, (1., 1., 1.)), (.70, (1.45, 1.41, 1.34))]), 'MULTIPLY'); soil = mix(.70, soil, ramp(grit, [(.32, (.36, .35, .34)), (.5, (.95, .95, .95)), (.68, (1.5, 1.47, 1.42))]), 'MULTIPLY')
    v = N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 7.; K(N('ShaderNodeNewGeometry').outputs['Position'], v.inputs['Vector']); peb = ramp(v.outputs['Distance'], [(0., (1, 1, 1)), (.09, (1, 1, 1)), (.14, (0, 0, 0))]); pm = mix(1., peb, ramp(noise(1.1, 3), [(.53, (0, 0, 0)), (.62, (1, 1, 1))]), 'MULTIPLY'); soil = mix(pm, soil, ramp(noise(9, 2), [(.35, (.20, .17, .14)), (.65, (.50, .44, .37))]))
    grass = ramp(big, [(.30, (.105, .125, .034)), (.50, (.185, .185, .060)), (.70, (.300, .250, .105))]); grass = mix(.9, grass, ramp(fine, [(.28, (.34, .37, .30)), (.5, (.95, .95, .90)), (.72, (1.7, 1.58, 1.3))]), 'MULTIPLY'); grass = mix(.7, grass, ramp(grit, [(.3, (.38, .41, .36)), (.5, (.95, .95, .95)), (.7, (1.5, 1.42, 1.2))]), 'MULTIPLY')
    a = N('ShaderNodeAttribute'); a.attribute_name = 'bare'
    def lin(src, k, c): q = N('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; K(src, q.inputs[0]); q.inputs[1].default_value = k; q.inputs[2].default_value = c; return q.outputs[0]
    def add(p, r): q = N('ShaderNodeMath'); q.operation = 'ADD'; K(p, q.inputs[0]); K(r, q.inputs[1]); return q.outputs[0]
    w = ramp(add(add(lin(a.outputs['Fac'], .74, 0.), lin(noise(.75, 6, .62, .3), 2.1, -1.05)), lin(fine, 1.2, -.6)), [(.20, (0, 0, 0)), (.46, (1, 1, 1))])
    K(mix(w, grass, soil), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .2
    h = N('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; K(grit, h.inputs[0]); h.inputs[1].default_value = .25; h2 = N('ShaderNodeMath'); h2.operation = 'MULTIPLY_ADD'; K(fine, h2.inputs[0]); h2.inputs[1].default_value = .8; K(mid, h2.inputs[2]); K(h2.outputs[0], h.inputs[2]); bm = N('ShaderNodeBump'); bm.inputs['Strength'].default_value = .6; bm.inputs['Distance'].default_value = .055; K(h.outputs[0], bm.inputs['Height']); K(bm.outputs[0], b.inputs['Normal']); return m


def leafmat(name, a, c, tr=.35):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; N, K = nt.nodes.new, nt.links.new; oi = N('ShaderNodeObjectInfo'); r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*a, 1); r.color_ramp.elements[1].color = (*c, 1); K(oi.outputs['Random'], r.inputs[0]); K(r.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62; b.inputs['Specular IOR Level'].default_value = .25
    t = N('ShaderNodeBsdfTranslucent'); K(r.outputs[0], t.inputs[0]); x = N('ShaderNodeMixShader'); x.inputs[0].default_value = tr; K(b.outputs[0], x.inputs[1]); K(t.outputs[0], x.inputs[2]); K(x.outputs[0], nt.nodes['Material Output'].inputs[0]); return m


def mesh(name, V, Q, mats, mi=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], Q); [me.materials.append(m) for m in mats]
    if mi: me.polygons.foreach_set('material_index', mi)
    me.update(); return me


def tuft(seed, mat, tall=1.):
    """Пучок травы: изогнутые травинки"""
    g = np.random.default_rng(seed); V, Q = [], []
    for _ in range(46):
        a, r = g.uniform(0, 6.28), .16 * g.random() ** .6; p = np.array((r * math.cos(a), r * math.sin(a), -.01)); d = np.array((math.cos(a) * g.uniform(.1, .55), math.sin(a) * g.uniform(.1, .55), 1.)); L = g.uniform(.10, .26) * tall; s = np.cross(d, (g.normal(), g.normal(), .2)); s /= np.linalg.norm(s); w = g.uniform(.0028, .0055)
        for k in range(3): e = p + d / np.linalg.norm(d) * L / 3; w1 = w * (1 - (k + 1) / 3.2); i = len(V); V += [p - s * w, p + s * w, e + s * w1, e - s * w1]; Q.append((i, i + 1, i + 2, i + 3)); p, w = e, w1; d = d + np.array((math.cos(a), math.sin(a), -.25)) * g.uniform(.15, .55)
    return mesh(f'tuft{seed}', V, Q, [mat])


def tree(seed, leaf, bark, bush=False):
    """Дерево лесополосы: ствол, ветви и плотная крона из отдельных листьев. bush: куст без ствола"""
    g = np.random.default_rng(seed); V, Q, mi = [], [], []; H = g.uniform(8., 11.) if not bush else g.uniform(2.2, 3.2); R = H * (g.uniform(.24, .32) if not bush else .55); z0 = H * .20 if not bush else -.1
    def stick(p, e, r0, r1):
        d = e - p; u = np.cross(d, (.3, .2, .9)); u /= np.linalg.norm(u); v = np.cross(d, u); v /= np.linalg.norm(v); i = len(V)
        for q, rr in ((p, r0), (e, r1)): V.extend([q + (u * math.cos(a) + v * math.sin(a)) * rr for a in (0, 1.257, 2.513, 3.77, 5.027)])
        for j in range(5): Q.append((i + j, i + (j + 1) % 5, i + 5 + (j + 1) % 5, i + 5 + j)); mi.append(0)
    if not bush: stick(np.array((0, 0, -.3)), np.array((g.normal(0, .15), g.normal(0, .15), H * .62)), H * .019, H * .010)
    # крона: облака листвы, у вершины уже, снизу рыхлее
    for _ in range(64 if not bush else 26):
        h = g.random() ** .85; a = g.uniform(0, 6.283); prof = math.sin(math.pi * min(1., .16 + .84 * h) ** .80) ** .75; r = R * prof * g.uniform(.45, 1.) ; c = np.array((r * math.cos(a), r * math.sin(a), z0 + (H - z0) * h)); rad = (R * .36) * g.uniform(.7, 1.15)
        if not bush: stick(np.array((0, 0, max(z0 * .8, c[2] - r * .9))), c, H * .005, H * .002)
        for _ in range(105):
            d = g.normal(size=3); d /= np.linalg.norm(d); q = c + d * rad * g.random() ** .35 * (1, 1, .8); n = d + g.normal(0, .7, 3); n /= np.linalg.norm(n); u = np.cross(n, g.normal(size=3)); u /= np.linalg.norm(u); w = np.cross(n, u); s = g.uniform(.10, .19) * (1 if not bush else .7); i = len(V); V += [q - u * s, q + w * s * .62, q + u * s, q - w * s * .62]; Q.append((i, i + 1, i + 2, i + 3)); mi.append(1)
    return mesh(f"{'bush' if bush else 'tree'}{seed}", V, Q, [bark, leaf], mi)


def sky(sc):
    w = bpy.data.worlds.new('Sky'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new; s = N('ShaderNodeTexSky')
    for t in ('MULTIPLE_SCATTERING', 'NISHITA'):
        try: s.sky_type = t; break
        except Exception: pass
    s.sun_elevation = math.asin(TO_SUN.z); s.sun_rotation = math.atan2(TO_SUN.x, TO_SUN.y); s.sun_disc = False
    b = N('ShaderNodeBackground'); b.inputs[1].default_value = .15 * SKY; o = N('ShaderNodeOutputWorld'); tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1., 1., 4.6); K(tc.outputs['Generated'], mp.inputs[0]); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.1; n.inputs['Detail'].default_value = 11; n.inputs['Roughness'].default_value = .58; n.inputs['Distortion'].default_value = .25; K(mp.outputs[0], n.inputs['Vector'])
    r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position = .50; e[0].color = (0, 0, 0, 1); e[1].position = .70; e[1].color = (.92, .92, .92, 1); K(n.outputs[0], r.inputs[0]); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; K(r.outputs[0], x.inputs['Factor']); K(s.outputs[0], x.inputs[6]); x.inputs[7].default_value = (5.6, 5.8, 6.1, 1); K(x.outputs[2], b.inputs[0]); K(b.outputs[0], o.inputs[0]); return b


def build(sc, keep=None, near=70.):
    """keep(x, y) -> True там, где траве расти нельзя (путь машины, место перед камерой)"""
    g = np.random.default_rng(12); n = 700; t = np.linspace(-1, 1, n); t = np.sign(t) * np.abs(t) ** 2.3 * 5200; x, y = np.meshgrid(t, t, indexing='ij'); V = np.c_[x.ravel(), y.ravel(), height(x, y).ravel()]; i = np.arange(n * n).reshape(n, n); Q = np.c_[i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()]
    me = bpy.data.meshes.new('Field'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.ravel()); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(len(Q)) * 4); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update(calc_edges=True); me.materials.append(ground()); at = me.attributes.new('bare', 'FLOAT', 'POINT'); at.data.foreach_set('value', bare(x, y).ravel()); sc.collection.objects.link(bpy.data.objects.new('Field', me))
    gm = leafmat('Grass', (.135, .165, .045), (.330, .290, .120)); T = [tuft(k, gm, 1. + .5 * (k % 3)) for k in range(6)]; C = 0; M = 60000
    r = 3 + near * g.random(M) ** .75; a = g.uniform(0, 6.283, M); X, Y = r * np.cos(a), r * np.sin(a); ok = (bare(X, Y) + g.normal(0, .12, M)) < .42; link = sc.collection.objects.link
    for X_, Y_ in zip(X[ok], Y[ok]):
        if keep and keep(X_, Y_): continue
        q = bpy.data.objects.new('grass', T[g.integers(6)]); k = g.uniform(.7, 1.5); q.location = (X_, Y_, float(height(X_, Y_))); q.scale = (k, k, k * g.uniform(.8, 1.2)); q.rotation_euler = (0, 0, g.uniform(0, 6.28)); link(q); C += 1
    bk = bpy.data.materials.new('Bark'); bk.use_nodes = True; bk.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .095, .07, 1); bk.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; lf = leafmat('Leaf', (.060, .098, .024), (.135, .165, .045), .32); R = [tree(k, lf, bk) for k in range(5)]; U = [tree(k, lf, bk, True) for k in range(3)]; nt = 0
    # лесополосы: ряды деревьев вдоль полей
    for (x0, y0, x1, y1, cnt) in ((-300, 150, 360, 178, 420), (-190, -420, -165, 160, 380), (-420, -430, 520, -395, 420), (300, -400, 330, 170, 330), (-900, 620, 1100, 560, 520), (-1000, -900, 1200, -980, 520), (820, -900, 760, 700, 360), (-820, 640, -760, -900, 360)):
        for _ in range(cnt):
            u = g.random(); X_, Y_ = x0 + (x1 - x0) * u + g.normal(0, 3.2), y0 + (y1 - y0) * u + g.normal(0, 3.2)
            if fbm(NZ, np.array(X_ / 420), np.array(Y_ / 420), 3) < .34: continue
            low = g.random() < .42; q = bpy.data.objects.new('tree', U[g.integers(3)] if low else R[g.integers(5)]); k = g.uniform(.65, 1.35); q.location = (X_, Y_, float(height(X_, Y_))); q.scale = (k * g.uniform(.9, 1.25), k * g.uniform(.9, 1.25), k); q.rotation_euler = (0, 0, g.uniform(0, 6.28)); link(q); nt += 1
    bg = sky(sc); L = bpy.data.lights.new('Sun', 'SUN'); L.energy = SUN_E; L.angle = math.radians(.6); L.color = (1., .945, .86); su = bpy.data.objects.new('Sun', L); su.rotation_euler = TO_SUN.to_track_quat('Z', 'Y').to_euler(); link(su); print('трава', C, 'деревья', nt, flush=True); return bg, su
