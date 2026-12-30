"""Сцена для роликов С-300: сухая степь, небо с перистыми облаками, солнце, камеры. Детали модели не меняются."""
import bpy
from k300 import *
from mathutils import Vector, Matrix
import scene as SCN
from scene import cycles, fbm, fbm_grid, cam_rays, camera, SUN_E, SUN_C
from assets_common import fbm as fbm2

TO_SUN = Vector((.50, .66, .52)).normalized(); SCN.TO_SUN = TO_SUN
CAMS = {  # положение, цель, фокусное, сдвиг по вертикали
    'side': dict(loc=(-1.5, 70, 1.7), tgt=(-1.5, 0, 1.7), lens=40, shift=.222),       # как фрагмент 5 ролика: вся машина сбоку и 37 м неба
    'close': dict(loc=(-17.5, 11.5, 1.5), tgt=(-6.2, -.2, 7.6), lens=25, shift=0),   # снизу у труб, как фрагмент 4
    'cap': dict(loc=(-11.6, 6.4, 10.6), tgt=(-6.25, .55, 8.35), lens=36, shift=0),  # крышка крупно, для замедления
    'rts': dict(loc=(23, 33, 46), tgt=(-4.4, -1.2, 12.), lens=37, shift=0),           # как видит игрок
    'hero': dict(loc=(14.5, 13.5, 1.3), tgt=(-2.6, 0, 4.6), lens=28, shift=0),
    'arc': dict(loc=(-126, 122, 2.2), tgt=(-70, -30, 74), lens=20, shift=0),        # полёт сбоку, дуга уходит вправо, как в ролике
    'rtswide': dict(loc=(62, 128, 150), tgt=(-74, -34, 62), lens=26, shift=0),     # полёт сверху
    # движение: дорога и площадка, машина рисуется поверх
    'drive': dict(loc=(29., 9.5, 1.7), tgt=(9.5, .6, 2.5), lens=37, shift=0),
    'turn': dict(loc=(33., 40., 2.0), tgt=(14., 8.5, 3.0), lens=40, shift=0),
    'turnrts': dict(loc=(56, 58, 52), tgt=(10., 8., 0.), lens=46, shift=0),
    'deploy': dict(loc=(-20, 15.5, 2.1), tgt=(-2.4, 0, 3.9), lens=35, shift=0),
    'r_deploy': dict(loc=(15.5, 15., 2.3), tgt=(.6, 0, 4.3), lens=34, shift=0),      # станция 5Н63С
    'r_turn': dict(loc=(-13.5, 13., 4.2), tgt=(.2, 0, 4.0), lens=34, shift=0),
    'r_top': dict(loc=(24, 21, 27), tgt=(.2, 0, 2.2), lens=52, shift=0),
    'rear': dict(loc=(15, 16.5, 2.4), tgt=(-1.8, 0, 3.8), lens=32, shift=0),
}
SCN.CAMS.clear(); SCN.CAMS.update(CAMS)
SPAN = 90.      # полуразмер участка с травой, м


def road():
    """Точки, по которым едет машина в клипах движения."""
    import clips300 as C; k = C.get('drive_turn_left')[0]; q = np.radians(k['yaw']); return np.concatenate([np.column_stack((k['x'] + d * np.cos(q), k['y'] + d * np.sin(q))) for d in (-4, 0, 4)] + [np.column_stack((np.linspace(-60, 40, 200), np.zeros(200))), np.column_stack((np.full(90, k['x'][-1]), np.linspace(k['y'][-1], 70, 90)))])


def soil_mask(n=2048, motion=False):
    """Где голая земля: пятна, колеи, площадка под машиной. 1 = земля."""
    x = np.linspace(-SPAN, SPAN, n); X, Y = np.meshgrid(x, x, indexing='ij'); a = fbm2((n, n), 5, 8, 71); b = fbm2((n, n), 40, 5, 72); m = np.clip((a - .56) * 7, 0, 1) * .9
    d = np.hypot(np.maximum(np.abs(X + .6) - 6.8, 0), np.maximum(np.abs(Y) - 1.9, 0)); m = np.maximum(m, np.clip(1.15 - d / 1.5 + (b - .5) * 1.6, 0, 1))
    for s in (-1.19, 1.19): bend = .0042 * np.maximum(-X - 8, 0) ** 2; m = np.maximum(m, np.where(X < 5, np.clip(1.5 - np.abs(Y - s + bend) / .28 + (b - .5) * 2.2, 0, 1) * .92, 0))
    if motion:
        from scipy.spatial import cKDTree
        s = X.ravel(), Y.ravel(); d = cKDTree(road()).query(np.column_stack(s), distance_upper_bound=6.)[0].reshape(n, n); m = np.maximum(m, np.clip((2.75 - np.minimum(d, 9.)) / .8 + (b - .5) * 2.4 + (a - .5) * 1.5, 0, 1) * .97)
    return np.clip(m, 0, 1).astype(np.float32)


def ground_mat(mask):
    m = bpy.data.materials.new('Steppe'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new
    im = bpy.data.images.new('soil', *mask.shape, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; a = np.ones((mask.shape[1], mask.shape[0], 4), np.float32); a[..., :3] = mask.T[..., None]; im.pixels.foreach_set(a.ravel()); im.pack()
    out, b, geo = N('ShaderNodeOutputMaterial'), N('ShaderNodeBsdfPrincipled'), N('ShaderNodeNewGeometry'); K(b.outputs[0], out.inputs[0]); mp = N('ShaderNodeVectorMath'); mp.operation = 'MULTIPLY_ADD'; mp.inputs[1].default_value = (.5 / SPAN,) * 3; mp.inputs[2].default_value = (.5,) * 3; K(geo.outputs['Position'], mp.inputs[0]); tx = N('ShaderNodeTexImage'); tx.image = im; tx.extension = 'MIRROR'; K(mp.outputs[0], tx.inputs[0])
    def noise(s, d, r=.6): n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = r; K(geo.outputs['Position'], n.inputs['Vector']); return n.outputs[0]
    def ramp(f, st):
        r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements
        while len(e) < len(st): e.new(.5)
        for q, (p, c) in zip(e, st): q.position = p; q.color = (*c, 1)
        K(f, r.inputs[0]); return r.outputs[0]
    def mix(f, a, c, mode='MIX'):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode; I = lambda n, t: [i for i in x.inputs if i.name == n and i.type == t][0]
        if isinstance(f, float): I('Factor', 'VALUE').default_value = f
        else: K(f, I('Factor', 'VALUE'))
        K(a, I('A', 'RGBA')); K(c, I('B', 'RGBA')); return [o for o in x.outputs if o.type == 'RGBA'][0]
    big, mid, fine, grit = noise(.035, 6), noise(.5, 8, .68), noise(7, 8, .72), noise(45, 5, .7)
    gr = mix(mid, ramp(big, [(.36, (.165, .170, .066)), (.52, (.285, .240, .110)), (.70, (.390, .305, .160))]), ramp(fine, [(.3, (.130, .125, .052)), (.7, (.400, .325, .170))])); so = mix(mid, ramp(fine, [(.3, (.200, .135, .082)), (.7, (.380, .275, .180))]), ramp(grit, [(.35, (.170, .118, .075)), (.65, (.430, .320, .215))]))
    v = N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 7.; K(geo.outputs['Position'], v.inputs['Vector']); so = mix(ramp(v.outputs['Distance'], [(.08, (.7, .7, .7)), (.15, (0, 0, 0))]), so, ramp(fine, [(.3, (.17, .135, .10)), (.7, (.36, .29, .215))]))
    c = mix(tx.outputs[0], gr, so); c = mix(.45, c, ramp(grit, [(.3, (.45, .43, .41)), (.5, (.95, .95, .95)), (.72, (1.2, 1.17, 1.1))]), 'MULTIPLY'); K(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .2
    h = N('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; K(fine, h.inputs[0]); h.inputs[1].default_value = .7; K(mid, h.inputs[2]); h2 = N('ShaderNodeMath'); h2.operation = 'MULTIPLY_ADD'; K(grit, h2.inputs[0]); h2.inputs[1].default_value = .25; K(h.outputs[0], h2.inputs[2]); bm = N('ShaderNodeBump'); bm.inputs['Strength'].default_value = .6; bm.inputs['Distance'].default_value = .07; K(h2.outputs[0], bm.inputs['Height']); K(bm.outputs[0], b.inputs['Normal']); return m


def grass_mat():
    m = bpy.data.materials.new('Grass'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'c'; nt.links.new(at.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .75; b.inputs['Specular IOR Level'].default_value = .25
    if 'Transmission Weight' in b.inputs: b.inputs['Transmission Weight'].default_value = 0.
    return m


def grass(name, P, S, mat, g, blades=9):
    """Пучки травы одной сеткой: по изогнутой травинке из двух четырёхугольников."""
    n = len(P) * blades; p = np.repeat(P, blades, 0) + g.normal(0, .055, (n, 2)) * np.repeat(S, blades)[:, None] ** .5; h = np.repeat(S, blades) * g.uniform(.10, .34, n); az = g.uniform(0, 6.283, n); ln = g.uniform(.05, .75, n) * h; w = g.uniform(.0035, .0075, n) * (1 + .5 * np.repeat(S, blades)); d = np.column_stack((np.cos(az), np.sin(az))); q = np.column_stack((-d[:, 1], d[:, 0])) * w[:, None]
    V = np.zeros((n, 6, 3)); z = np.zeros(n)
    for i, (k, sh, ww) in enumerate(((0, 0, 1.), (.55, .32, .8), (1, 1, .12))): c = p + d * (ln * sh)[:, None]; V[:, 2 * i, :2] = c - q * ww; V[:, 2 * i + 1, :2] = c + q * ww; V[:, 2 * i:2 * i + 2, 2] = (h * k)[:, None] - .01
    i = np.arange(n)[:, None] * 6; F = np.concatenate((i + (0, 1, 3, 2), i + (2, 3, 5, 4)), 0); me = bpy.data.meshes.new(name); me.from_pydata(V.reshape(-1, 3), [], F.tolist()); a = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); t = g.random((n, 1)) ** 1.3; k = np.repeat(g.random((len(P), 1)), blades, 0)
    col = (np.array((.205, .220, .072)) * (1 - t) + np.array((.590, .470, .225)) * t) * (.65 + .6 * k); C = np.ones((n, 6, 4), np.float32); C[..., :3] = col[:, None] * np.array((.45, .45, .85, .85, 1.1, 1.1))[None, :, None]; a.data.foreach_set('color', C.ravel()); me.materials.append(mat); me.update(); return me


def world(sc, night):
    w = bpy.data.worlds.new('Sky'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new; out, bg, sky = N('ShaderNodeOutputWorld'), N('ShaderNodeBackground'), N('ShaderNodeTexSky'); kinds = [e.identifier for e in sky.bl_rna.properties['sky_type'].enum_items]
    sky.sky_type = next(k for k in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING') if k in kinds); sky.sun_disc = False; sky.sun_elevation = math.asin(TO_SUN.z); sky.sun_rotation = math.atan2(TO_SUN.x, TO_SUN.y)
    for k, v in (('altitude', 100.), ('air_density', 1.), ('aerosol_density', 1.1), ('dust_density', 1.1), ('ozone_density', 1.8)):
        if hasattr(sky, k): setattr(sky, k, v)
    # перистые облака: шум на плоскости высоко над землёй
    tc, sp = N('ShaderNodeTexCoord'), N('ShaderNodeSeparateXYZ'); K(tc.outputs['Generated'], sp.inputs[0]); mz = N('ShaderNodeMath'); mz.operation = 'MAXIMUM'; mz.inputs[1].default_value = .045; K(sp.outputs[2], mz.inputs[0]); dv = N('ShaderNodeVectorMath'); dv.operation = 'DIVIDE'; K(tc.outputs['Generated'], dv.inputs[0]); cz = N('ShaderNodeCombineXYZ'); [K(mz.outputs[0], cz.inputs[i]) for i in range(3)]; K(cz.outputs[0], dv.inputs[1]); st = N('ShaderNodeVectorMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = (.32, .85, 0); K(dv.outputs[0], st.inputs[0])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.05; nz.inputs['Detail'].default_value = 9; nz.inputs['Roughness'].default_value = .58; nz.inputs['Distortion'].default_value = .9; K(st.outputs[0], nz.inputs['Vector']); rp = N('ShaderNodeMapRange'); rp.inputs[1].default_value = .47; rp.inputs[2].default_value = .80; rp.inputs[4].default_value = .62; rp.interpolation_type = 'SMOOTHSTEP'; K(nz.outputs[0], rp.inputs[0]); fd = N('ShaderNodeMapRange'); fd.inputs[1].default_value = .02; fd.inputs[2].default_value = .22; K(sp.outputs[2], fd.inputs[0]); ml = N('ShaderNodeMath'); ml.operation = 'MULTIPLY'; K(rp.outputs[0], ml.inputs[0]); K(fd.outputs[0], ml.inputs[1])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; I = lambda n, t: [i for i in mx.inputs if i.name == n and i.type == t][0]; K(ml.outputs[0], I('Factor', 'VALUE')); K(sky.outputs[0], I('A', 'RGBA')); I('B', 'RGBA').default_value = (15.5, 14.6, 13.6, 1); K([o for o in mx.outputs if o.type == 'RGBA'][0], bg.inputs[0]); K(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = .058; sc.world = w
    sd = bpy.data.lights.new('SunLight', 'SUN'); sd.energy = SUN_E; sd.color = SUN_C; sd.angle = math.radians(.6); s = bpy.data.objects.new('SunLight', sd); s.rotation_euler = TO_SUN.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(s); return s


def environment(sc, col, near=None, motion=False):
    """near: положение камеры, у которой траву не ставим вплотную к объективу."""
    for o in list(sc.objects):
        if o.name.startswith(('Ground', 'Sun', 'Cam_', 'Light', 'Key', 'Fill', 'Rim')) or o.type in ('LIGHT', 'CAMERA'): o.hide_render = True
    g = np.random.default_rng(12); nz = fbm_grid(); mask = soil_mask(motion=motion); RD = road() if motion else np.array([(1e3, 1e3)])
    def zf(x, y): r = np.hypot(x, y); return (fbm(nz, x / 190 + .3, y / 190 + .7, 4) - .5) * 2.6 * np.clip((r - 40) / 160, 0, 1) ** 1.3 + (fbm(nz, x / 5200 + .1, y / 5200 + .4, 5) - .36) * 95 * np.clip((r - 700) / 3500, 0, 1)
    gr = SCN.grid_mesh('Steppe', 5200, 900, zf, ground_mat(mask)); sc.collection.objects.link(gr); M = grass_mat(); n = mask.shape[0]; at = lambda P: mask[np.clip(((P[:, 0] + SPAN) / (2 * SPAN) * n).astype(int), 0, n - 1), np.clip(((P[:, 1] + SPAN) / (2 * SPAN) * n).astype(int), 0, n - 1)]
    # рядом с машиной трава по маске, дальше повторяющимися кусками
    ST = 9.6
    N = 31500; P = g.uniform((-2 - 3.5 * ST, 2 - 3.5 * ST), (-2 + 3.5 * ST, 2 + 3.5 * ST), (N, 2)); k = at(P); P = P[g.random(N) > k ** .6 * 1.02]; high = near is not None and near[2] > 80; P = P[g.random(len(P)) > np.clip((np.hypot(P[:, 0] + 2, P[:, 1] - 2) - 12) / 20, 0, 1)] if high else P; P = P[np.linalg.norm(P - np.array(near[:2]), axis=1) > 1.6] if near and near[2] < 6 else P; sc.collection.objects.link(bpy.data.objects.new('grass_near', grass('grass_near', P, g.uniform(.55, 1.25, len(P)), M, g)))
    T = [grass(f'grass_{i}', g.uniform(-5, 5, (1300, 2)), g.uniform(.6, 1.35, 1300), M, g) for i in range(5)]; F = [grass(f'grassf_{i}', g.uniform(-10, 10, (1500, 2)), g.uniform(1.1, 2.0, 1500), M, g, 7) for i in range(4)]
    for K_, st, B in ((10, ST, T), (17, 19., F)) if not high else ():      # с большой высоты отдельной травы не видно
        for i in range(-K_, K_ + 1):
            for j in range(-K_, K_ + 1):
                x, y = -2 + i * st, 2 + j * st
                if (st < 10 and max(abs(i), abs(j)) <= 3) or (st > 10 and max(abs(i), abs(j)) <= 4): continue
                o = bpy.data.objects.new('grass', B[g.integers(len(B))]); o.location = (x, y, float(zf(np.array(x), np.array(y)))); o.rotation_euler = (0, 0, g.integers(4) * math.pi / 2); sc.collection.objects.link(o)
    rocks = [o for o in col.objects if o.name.startswith('Rock_')]
    for _ in range(900):
        x, y = g.uniform(-32, 30), g.uniform(-28, 32); s = .03 + .10 * g.random() ** 5
        if (abs(y) < 1.9 and -7.8 < x < 7) or np.hypot(*(RD - (x, y)).T).min() < 2.1: continue
        o = bpy.data.objects.new('scatter', rocks[g.integers(6)].data); o.location = (x, y, s * .12); o.scale = (s, s, s); o.rotation_euler = g.uniform(0, 6.28, 3); sc.collection.objects.link(o)
    return world(sc, False)


def load_assets():
    with bpy.data.libraries.load(os.path.join(CACHE, 'Launch_Assets.blend')) as (a, b): b.collections = ['Launch_Assets']
    return b.collections[0]


def tube_matrix(c): return Matrix(((0, 0, -1, TUBES[c][0]), (0, 1, 0, TUBES[c][1]), (1, 0, 0, .01), (0, 0, 0, 1)))


def open_tube(sc, c):
    """Ставит вскрытую трубу. Возвращает (что видно до пуска, что после)."""
    A = bpy.data.objects; O = []
    for n in ('Tube_Open', 'Tube_Bore', 'Cap_Rim'):
        o = A[n] if n in A and A[n].name not in sc.collection.objects else A[n].copy()
        sc.collection.objects.link(o); o.matrix_world = tube_matrix(c); O.append(o)
    return [A[f'Tube_{c}'], A[f'Tube_{c}_Cap']], O
