"""Фоны для кадров B-1B: бетонная стоянка аэродрома и полёт над облаками. Всё процедурное, чужих картинок нет."""
import bpy, math
from mathutils import Vector as V


class T:
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.p = s.t.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    def n(s, typ, i={}, out=0, **kw):
        n = s.t.nodes.new('ShaderNode' + typ); [setattr(n, k, v) for k, v in kw.items()]
        for k, x in i.items(): s.t.links.new(x, n.inputs[k]) if isinstance(x, bpy.types.NodeSocket) else setattr(n.inputs[k], 'default_value', x)
        return n.outputs[out]
    def m_(s, op, a, b=0., c=0.): return s.n('Math', {0: a, 1: b, 2: c}, operation=op)
    def noise(s, sc, d=8., r=.6, vec=None, off=0.): return s.n('TexNoise', {'Vector': s.n('VectorMath', {0: vec or s.p, 1: (off, off * .7, 0)}, operation='ADD'), 'Scale': sc, 'Detail': d, 'Roughness': r})
    def ramp(s, x, a, b, c=0., d=1.): return s.n('MapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d}, interpolation_type='SMOOTHSTEP')
    def mix(s, f, a, b):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.clamp_factor = True
        for i, x in ((0, f), (6, a), (7, b)): s.t.links.new(x, n.inputs[i]) if isinstance(x, bpy.types.NodeSocket) else setattr(n.inputs[i], 'default_value', x if i == 0 else (*x[:3], 1))
        return n.outputs[2]
    def to(s, x, name): s.t.links.new(x, s.b.inputs[name])


def sky(sc, elev=34, az=40, sat=.75, k=.085, power=4.2, dust=.6):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sk = nt.nodes.new('ShaderNodeTexSky'); ids = [i.identifier for i in sk.bl_rna.properties['sky_type'].enum_items]; sk.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in ids else 'HOSEK_WILKIE'
    sk.sun_elevation = math.radians(elev); sk.sun_rotation = math.radians(90 - az); sk.sun_disc = False; hasattr(sk, 'aerosol_density') and setattr(sk, 'aerosol_density', dust); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; nt.links.new(sk.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = k
    s = bpy.data.lights.new('s', 'SUN'); s.energy = power; s.angle = .010; s.color = (1, .95, .87); so = bpy.data.objects.new('s', s); d = V((math.cos(math.radians(az)) * math.cos(math.radians(elev)), math.sin(math.radians(az)) * math.cos(math.radians(elev)), math.sin(math.radians(elev)))); so.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(so); return d


def quad(sc, name, r, z, mat, c=(0, 0)): me = bpy.data.meshes.new(name); me.from_pydata([(c[0] - r, c[1] - r, z), (c[0] + r, c[1] - r, z), (c[0] + r, c[1] + r, z), (c[0] - r, c[1] + r, z)], [], [(0, 1, 2, 3)]); me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o


def apron(sc, line=True):
    """Бетонные плиты со швами, масляными пятнами и жёлтой осевой, дальше трава и дымка."""
    t = T('apron'); sp = t.n('SeparateXYZ', {0: t.p}); x, y = sp, sp.node.outputs[1]; Q = 7.6; fx, fy = t.m_('FRACT', t.m_('DIVIDE', x, Q)), t.m_('FRACT', t.m_('DIVIDE', y, Q)); e = lambda f: t.m_('MULTIPLY', t.m_('SUBTRACT', .5, t.m_('ABSOLUTE', t.m_('SUBTRACT', f, .5))), Q); d = t.m_('MINIMUM', e(fx), e(fy)); joint = t.ramp(d, .035, .012)
    cell = t.n('TexWhiteNoise', {'Vector': t.n('VectorMath', {0: t.n('VectorMath', {0: t.p, 'Scale': 1 / Q}, operation='SCALE')}, operation='FLOOR')}, noise_dimensions='2D'); big, mid, fine = t.noise(.05, 6), t.noise(.6, 8, .65), t.noise(14., 6, .7)
    v = t.m_('MULTIPLY_ADD', cell, .10, .95); v = t.m_('ADD', v, t.m_('MULTIPLY', t.m_('SUBTRACT', mid, .5), .42)); v = t.m_('ADD', v, t.m_('MULTIPLY', t.m_('SUBTRACT', fine, .5), .30)); c = t.n('VectorMath', {0: t.mix(t.ramp(big, .4, .62), (.215, .205, .185), (.265, .25, .222)), 'Scale': v}, operation='SCALE'); st = t.m_('MULTIPLY', t.ramp(t.noise(.23, 9, .7, off=40.), .60, .74), .45); c = t.mix(st, c, (.085, .078, .07)); c = t.mix(t.m_('MULTIPLY', joint, .85), c, (.06, .055, .05))
    if line: ln = t.m_('MULTIPLY', t.ramp(t.m_('ABSOLUTE', y), .085, .07), t.ramp(fine, .30, .48)); c = t.mix(t.m_('MULTIPLY', ln, .85), c, (.55, .36, .05))
    r = t.n('VectorMath', {0: t.p}, 1, operation='LENGTH'); gr = t.mix(t.ramp(t.noise(.02, 10, .7), .4, .62), (.085, .105, .040), (.17, .155, .075)); gr = t.mix(t.ramp(t.noise(.9, 8, .75), .35, .7), gr, (.055, .070, .026)); ed = t.m_('GREATER_THAN', t.m_('ABSOLUTE', y), 92.); hz = t.ramp(r, 250., 5200., 0., .82); c = t.mix(ed, c, gr); c = t.mix(hz, c, (.42, .48, .55)); t.to(c, 'Base Color'); t.b.inputs['Roughness'].default_value = .86
    h = t.m_('ADD', t.m_('MULTIPLY', fine, .010), t.m_('MULTIPLY', joint, -.02)); t.to(t.n('Bump', {'Height': h, 'Distance': 1., 'Strength': .6}), 'Normal'); quad(sc, 'apron', 6000, 0, t.m)


def clouds(sc, z=-900., n=7, step=55., drift=0.):
    """Земля в дымке и слоистые кучевые облака под самолётом."""
    t = T('land'); g = t.mix(t.ramp(t.noise(.0005, 10, .65), .40, .62), (.10, .12, .07), (.24, .20, .13)); g = t.mix(t.ramp(t.noise(.0021, 9, .7, off=900.), .5, .66), g, (.05, .075, .045)); r = t.n('VectorMath', {0: t.p}, 1, operation='LENGTH'); g = t.mix(t.ramp(r, 1500., 42000., .28, .97), g, (.40, .52, .66)); t.to(g, 'Base Color'); t.b.inputs['Roughness'].default_value = 1.; quad(sc, 'land', 90000, -5200, t.m)
    for i in range(n):
        t = T(f'cloud{i}'); k = i / (n - 1); p = t.n('VectorMath', {0: t.p, 1: (1, 1, 0)}, operation='MULTIPLY'); d = t.m_('ADD', t.m_('MULTIPLY', t.noise(.00055, 3, .5, p, 100. + drift), 1.0), t.m_('MULTIPLY', t.noise(.0032, 9, .62, p, 7. + drift), .55)); a = t.ramp(d, .80 + .085 * k, .885 + .085 * k); far = t.ramp(t.n('VectorMath', {0: t.p}, 1, operation='LENGTH'), 45000., 20000.); a = t.m_('MULTIPLY', t.m_('MULTIPLY', a, far), .85); sh = t.mix(k, (.46, .53, .63), (.97, .97, .98)); r = t.n('VectorMath', {0: t.p}, 1, operation='LENGTH'); t.to(t.mix(t.ramp(r, 4000., 40000., 0., .75), sh, (.62, .72, .84)), 'Base Color'); t.b.inputs['Roughness'].default_value = 1.; t.to(a, 'Alpha'); q = quad(sc, f'cloud{i}', 46000, z + i * step, t.m); q.visible_shadow = False
