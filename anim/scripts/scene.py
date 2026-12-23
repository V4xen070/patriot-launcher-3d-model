"""Сцена для роликов: пустыня, небо, солнце, камеры. Исходные детали модели не меняются."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix
from common import *

TO_SUN = Vector((.24, -.78, .58)).normalized()
CAMS = {  # положение, цель, фокусное, сдвиг по вертикали
    'side': dict(loc=(60, 1.2, 1.7), tgt=(0, 1.2, 1.7), lens=49, shift=.205),
    'close': dict(loc=(10.5, -9.0, 1.7), tgt=(.4, 2.6, 6.3), lens=28, shift=0),
    'drive': dict(loc=(13, -27, 1.7), tgt=(1.2, -8, 2.4), lens=34, shift=0),        # езда и торможение, навстречу камере
    'drive2': dict(loc=(13, -27, 1.7), tgt=(1.2, -8, 2.4), lens=34, shift=0, sx=-172 / 1920),      # тот же кадр, сдвинутый на 172 точки: машина не упирается в край
    'turn': dict(loc=(19, -36, 1.9), tgt=(3, -13, 2.3), lens=30, shift=0),          # поворот, видно рулевые колёса
    'turnrts': dict(loc=(52, -58, 46), tgt=(12.5, -10, 0), lens=47, shift=0),       # поворот сверху
    'deploy': dict(loc=(16, -11, 2.2), tgt=(.2, 2.2, 3.3), lens=26, shift=0),       # развёртывание
    'rear': dict(loc=(17, 16, 3.2), tgt=(0, 4.2, 3.6), lens=28, shift=0),           # поворот пусковых, сворачивание
    'hero': dict(loc=(17.6, -13.6, 1.0), tgt=(.3, .7, 4.35), lens=30, shift=0),       # кадр для загрузочного экрана: вся машина
    'lfront': dict(loc=(8.5, -19.5, 1.6), tgt=(-.2, -4.5, 2.1), lens=33, shift=0),  # свет спереди
    'lrear': dict(loc=(6.8, 16.6, 2.0), tgt=(-.5, 3.5, 1.9), lens=30, shift=0),      # свет сзади
    'back': dict(loc=(-112, 38, 2.6), tgt=(0, -80, 63), lens=24, shift=0),        # полёт: из-за пусковой вслед ракете
    'rtswide': dict(loc=(80, 62, 96), tgt=(0, -62, 28), lens=26, shift=0),       # полёт: сверху
    'rts': dict(loc=(27, -17, 36), tgt=(0, 3.5, 2.5), lens=42, shift=0),
}


def load_assets():
    with bpy.data.libraries.load(os.path.join(CACHE, 'Launch_Assets.blend')) as (a, b): b.collections = ['Launch_Assets']
    return b.collections[0]


def ground_material(night=False):
    m = bpy.data.materials.new('Desert'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, K = nt.nodes.new, nt.links.new
    out, b, tc = N('ShaderNodeOutputMaterial'), N('ShaderNodeBsdfPrincipled'), N('ShaderNodeNewGeometry'); K(b.outputs[0], out.inputs[0])
    def noise(sc, det, rough=.6, dist=0.):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist; K(tc.outputs['Position'], n.inputs['Vector']); return n.outputs['Fac'] if 'Fac' in n.outputs else n.outputs[0]
    def ramp(f, stops):
        r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1)
        K(f, r.inputs[0]); return r.outputs[0]
    def mix(f, a, c, mode='MIX'):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode
        fi = [i for i in x.inputs if i.name == 'Factor' and i.type == 'VALUE'][0]; A = [i for i in x.inputs if i.name == 'A' and i.type == 'RGBA'][0]; B = [i for i in x.inputs if i.name == 'B' and i.type == 'RGBA'][0]
        if isinstance(f, (int, float)): fi.default_value = f
        else: K(f, fi)
        K(a, A); K(c, B); return [o for o in x.outputs if o.type == 'RGBA'][0]
    big, mid, fine, grit = noise(.045, 5, .6, .6), noise(.55, 8, .65), noise(6, 8, .7), noise(38, 5, .7)
    c = ramp(big, [(.30, (.350, .232, .135)), (.52, (.455, .325, .205)), (.72, (.540, .415, .280))])
    c = mix(ramp(mid, [(.35, (0, 0, 0)), (.65, (.55, .55, .55))]), c, ramp(fine, [(.3, (.29, .19, .11)), (.7, (.56, .43, .29))]))
    c = mix(.55, c, ramp(grit, [(.32, (.35, .33, .31)), (.5, (.9, .9, .9)), (.72, (1.2, 1.17, 1.1))]), 'MULTIPLY')
    v = N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 5.5; K(tc.outputs['Position'], v.inputs['Vector'])
    peb = ramp(v.outputs['Distance'], [(.0, (1, 1, 1)), (.10, (1, 1, 1)), (.16, (0, 0, 0))]); pm = mix(1., peb, ramp(noise(1.3, 3), [(.52, (0, 0, 0)), (.62, (1, 1, 1))]), 'MULTIPLY')
    c = mix(pm, c, ramp(noise(9, 2), [(.35, (.17, .135, .105)), (.65, (.40, .33, .26))]))
    K(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .93; b.inputs['Specular IOR Level'].default_value = .25
    add = N('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; K(fine, add.inputs[0]); add.inputs[1].default_value = .7
    a2 = N('ShaderNodeMath'); a2.operation = 'MULTIPLY_ADD'; K(grit, a2.inputs[0]); a2.inputs[1].default_value = .22; K(mid, a2.inputs[2]); K(a2.outputs[0], add.inputs[2])
    a3 = N('ShaderNodeMath'); a3.operation = 'MULTIPLY_ADD'; K(pm, a3.inputs[0]); a3.inputs[1].default_value = .5; K(add.outputs[0], a3.inputs[2])
    bm = N('ShaderNodeBump'); bm.inputs['Strength'].default_value = .55; bm.inputs['Distance'].default_value = .06; K(a3.outputs[0], bm.inputs['Height']); K(bm.outputs[0], b.inputs['Normal'])
    return m


def grid_mesh(name, R, n, zf, mat):
    t = np.linspace(-1, 1, n); t = np.sign(t) * np.abs(t) ** 1.9 * R; x, y = np.meshgrid(t, t, indexing='ij'); V = np.column_stack((x.ravel(), y.ravel(), zf(x, y).ravel()))
    i = np.arange(n * n).reshape(n, n); Q = np.column_stack((i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()))
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], Q.tolist()); me.materials.append(mat); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update()
    return bpy.data.objects.new(name, me)


def fbm_grid(n=256, seed=8): return np.random.default_rng(seed).random((n, n))


def fbm(g, x, y, octv):
    """Гладкий шум по сетке случайных чисел, сумма октав, 0..1."""
    n = len(g); s = a = 0.
    for o in range(octv):
        f = 6 * 2 ** o; X, Y = x * f + o * 17.3, y * f + o * 9.1; i, j = np.floor(X).astype(int), np.floor(Y).astype(int); u, v = X - i, Y - j; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        q = (g[i % n, j % n] * (1 - u) + g[(i + 1) % n, j % n] * u) * (1 - v) + (g[i % n, (j + 1) % n] * (1 - u) + g[(i + 1) % n, (j + 1) % n] * u) * v; w = .5 ** o; s = s + q * w; a += w
    return s / a


def shrub(name, seed, mat):
    """Низкий пустынный куст: прутья из одного корня и мелкие листья."""
    g = np.random.default_rng(seed); V, Q = [], []
    def quad(p, a, b): i = len(V); V.extend([p - a - b, p + a - b, p + a + b, p - a + b]); Q.append((i, i + 1, i + 2, i + 3))
    for _ in range(70):
        az, tl = g.uniform(0, 6.283), g.uniform(.05, 1.15); L = g.uniform(.6, 1.1); d = np.array((math.cos(az) * math.sin(tl), math.sin(az) * math.sin(tl), math.cos(tl))); P = np.zeros(3)
        for s in range(6):
            e = P + d * L / 6; sd = np.cross(d, (0, 0, 1)); sd /= np.linalg.norm(sd) + 1e-6; w = .008 * (1 - s / 7); i = len(V); V.extend([P - sd * w, P + sd * w, e + sd * w, e - sd * w]); Q.append((i, i + 1, i + 2, i + 3)); P = e; d = d + g.normal(0, .16, 3); d /= np.linalg.norm(d)
            if s > 1:
                for _ in range(9):
                    a = g.normal(size=3); a /= np.linalg.norm(a); b = np.cross(a, g.normal(size=3)); b /= np.linalg.norm(b); quad(P + g.normal(0, .05, 3), a * g.uniform(.012, .026), b * g.uniform(.006, .012))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], Q); me.materials.append(mat); me.update(); return me


def environment(sc, col, night=False):
    for o in list(sc.objects):
        if o.name.startswith(('Ground', 'Sun', 'Cam_')): sc.collection.objects.unlink(o) if o.name in sc.collection.objects else setattr(o, 'hide_render', True)
    g = np.random.default_rng(12); ph = g.uniform(0, 6.28, (24, 3)); fr = g.normal(0, 1, (24, 2)) * np.linspace(.002, .02, 24)[:, None]
    nz = fbm_grid()
    def zf(x, y):
        r = np.hypot(x, y); h = sum(np.sin(x * f[0] + y * f[1] + p[0]) / (1 + i * .35) for i, (f, p) in enumerate(zip(fr, ph)))
        flat = np.clip((r - 45) / 120, 0, 1) ** 1.5; far = np.clip((r - 1300) / 1500, 0, 1); far = far * far * (3 - 2 * far)
        low = fbm(nz, x / 5200 + .3, y / 5200 + .7, 1); rid = 1 - np.abs(2 * fbm(nz, x / 2600, y / 2600, 6) - 1)
        return h * .28 * flat + far * np.clip(low * 1.6 - .42, 0, 1) * (rid ** 2.2) * 330
    gr = grid_mesh('Desert', 4600, 900, zf, ground_material()); sc.collection.objects.link(gr)
    # камни на грунте: только вокруг площадки, машину не задевают
    rocks = [o for o in col.objects if o.name.startswith('Rock_')]; n = 0
    for _ in range(2600):
        r = 4 + 70 * g.random() ** .8; a = g.uniform(0, 6.283); x, y = r * math.cos(a), r * math.sin(a) + 1
        if abs(x) < 4.6 and -11.5 < y < 13: continue
        s = .035 + .16 * g.random() ** 5; q = bpy.data.objects.new('scatter', rocks[g.integers(len(rocks))].data); q.location = (x, y, s * .12); q.scale = (s, s, s); q.rotation_euler = g.uniform(0, 6.28, 3); sc.collection.objects.link(q); n += 1
    sm = bpy.data.materials.new('Shrub'); sm.use_nodes = True; sb = sm.node_tree.nodes['Principled BSDF']; oi = sm.node_tree.nodes.new('ShaderNodeObjectInfo'); rp = sm.node_tree.nodes.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements
    e[0].color = (.115, .120, .050, 1); e[1].color = (.250, .215, .110, 1); sm.node_tree.links.new(oi.outputs['Random'], rp.inputs[0]); sm.node_tree.links.new(rp.outputs[0], sb.inputs['Base Color']); sb.inputs['Roughness'].default_value = .85
    sh = [shrub(f'shrub{i}', i, sm) for i in range(4)]
    for _ in range(7000):
        r = 30 + 900 * g.random() ** 1.7; a = g.uniform(0, 6.283); x, y = r * math.cos(a), r * math.sin(a) + 2
        if (abs(x) < 24 and -38 < y < 60) or (x > 0 and abs(y - 1) < 6 + x * .5 and x < 75) or fbm(nz, np.array(x / 700), np.array(y / 700), 3) < .47: continue
        k = g.uniform(.5, 1.5); q = bpy.data.objects.new('shrub', sh[g.integers(4)]); q.location = (x, y, float(zf(np.array(x), np.array(y))) - .03); q.scale = (k * g.uniform(.9, 1.3), k * g.uniform(.9, 1.3), k * g.uniform(.7, 1.)); q.rotation_euler = (0, 0, g.uniform(0, 6.28)); sc.collection.objects.link(q)
    for _ in range(420):      # редкие кусты у площадки, вне струи и не перед камерами
        x, y = g.uniform(-34, 26), g.uniform(-34, 44)
        if abs(x) < 9 or (y > 4 and abs(x) < 9 + (y - 4) * .8) or (x > 6 and (y < 24 and y > -22)) or g.random() < .35: continue
        k = g.uniform(.25, .75); q = bpy.data.objects.new('shrub', sh[g.integers(4)]); q.location = (x, y, -.02); q.scale = (k * 1.2, k * 1.2, k * .8); q.rotation_euler = (0, 0, g.uniform(0, 6.28)); sc.collection.objects.link(q)
    w = bpy.data.worlds.new('Sky'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); out, bg, sky = nt.nodes.new('ShaderNodeOutputWorld'), nt.nodes.new('ShaderNodeBackground'), nt.nodes.new('ShaderNodeTexSky')
    kinds = [e.identifier for e in sky.bl_rna.properties['sky_type'].enum_items]
    sky.sky_type = next(k for k in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING') if k in kinds); sky.sun_disc = False
    sky.sun_elevation = math.asin(TO_SUN.z); sky.sun_rotation = math.atan2(TO_SUN.x, TO_SUN.y)
    for k, v in (('altitude', 1200.), ('air_density', 1.), ('aerosol_density', .9), ('dust_density', .9), ('ozone_density', 1.6)):
        if hasattr(sky, k): setattr(sky, k, v)
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = .058; sc.world = w
    if night:   # лунная ночь: то же небо, приглушено и сдвинуто в синий
        h = nt.nodes.new('ShaderNodeMix'); h.data_type = 'RGBA'; h.blend_type = 'MULTIPLY'; h.inputs[0].default_value = 1
        A = [i for i in h.inputs if i.name == 'A' and i.type == 'RGBA'][0]; B = [i for i in h.inputs if i.name == 'B' and i.type == 'RGBA'][0]; nt.links.new(sky.outputs[0], A); B.default_value = (.0055, .0065, .010, 1)
        nt.links.new([o for o in h.outputs if o.type == 'RGBA'][0], bg.inputs[0])
    sd = bpy.data.lights.new('SunLight', 'SUN'); sd.energy = SUN_E * (.004 if night else 1); sd.color = (.62, .78, 1.) if night else SUN_C; sd.angle = math.radians(.6)
    s = bpy.data.objects.new('SunLight', sd); s.rotation_euler = TO_SUN.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(s)
    return s


SUN_E = 4.6; SUN_C = (1., .93, .82)


def camera(sc, name, w, h):
    c = CAMS[name]; cd = bpy.data.cameras.new('Cam_' + name); o = bpy.data.objects.new('Shot_' + name, cd); sc.collection.objects.link(o)
    cd.lens = c['lens']; cd.sensor_width = 36; cd.shift_y = c['shift']; cd.shift_x = c.get('sx', 0.); cd.clip_end = 20000; o.location = c['loc']; o.rotation_euler = (Vector(c['tgt']) - Vector(c['loc'])).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    return o


def cam_rays(name, w, h):
    """Та же камера для объёмного рендера: начало и базис луча, d = b0 + px*b1 + py*b2 (py вниз)."""
    c = CAMS[name]; q = (Vector(c['tgt']) - Vector(c['loc'])).to_track_quat('-Z', 'Y'); R = np.array(q.to_matrix()); f = c['lens'] / 36.
    r, u, b = R[:, 0], R[:, 1], R[:, 2]; b0 = -b * f + r * (-.5 + c.get('sx', 0.)) + u * (.5 * h / w + c['shift']); return np.array(c['loc'], np.float32), b0.astype(np.float32), (r / w).astype(np.float32), (-u / w).astype(np.float32)


def cycles(sc, spp, threads=4):
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.caustics_reflective = False; c.caustics_refractive = False
    sc.render.threads_mode = 'FIXED'; sc.render.threads = threads; sc.render.use_persistent_data = True; sc.render.film_transparent = False
