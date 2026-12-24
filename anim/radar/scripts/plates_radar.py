"""Фон и ночной свет для роликов радара, Cycles.
python plates_radar.py bg <камера> <ширина> <сэмплы>       пустая площадка: cache/plates/<камера>_<ширина>_bg/{sky,sun}.exr
python plates_radar.py lights <камера> <ширина> <сэмплы>   машина в походном положении, каждый огонь отдельным проходом: ..._rlights/{sky,sun,mark,head,brake}.exr"""
import bpy, bmesh, time
from cams_radar import *
from scene import *
HEAD = [(1.10, -8.76, 1.46), (-1.10, -8.76, 1.46)]      # центры фар модели


def rocks():
    col = bpy.data.collections.new('Rocks'); r = np.random.default_rng(5); m = bpy.data.materials.new('M_rock'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.36, .28, .20, 1); b.inputs['Roughness'].default_value = .92
    for i in range(6):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5); cut = [(Vector(r.normal(size=3)).normalized(), r.uniform(.26, .42)) for _ in range(9)]; st = r.uniform(.55, 1., 3)
        for v in bm.verts:
            for n, d in cut:
                e = v.co.dot(n) - d
                if e > 0: v.co -= n * e
            v.co = Vector([v.co[q] * st[q] for q in range(3)])
        me = bpy.data.meshes.new(f'Rock_{i + 1}'); bm.to_mesh(me); bm.free(); me.materials.append(m); col.objects.link(bpy.data.objects.new(f'Rock_{i + 1}', me))
    return col


def clear_path(sc, name):
    """Машина не едет сквозь кусты и камни, перед низкой камерой пусто."""
    import clips_radar as clips
    k = clips.get('drive_turn_left')[0]; q = np.radians(k['yaw']); p = np.concatenate([np.column_stack((k['x'] + d * np.sin(q), k['y'] - d * np.cos(q))) for d in (-10, -4, 0, 5)] + [np.column_stack((np.zeros(60), np.linspace(-34, 14, 60)))]); p = np.concatenate((p, p * (-1, 1))); c = CAMS[name]['loc']
    for o in list(sc.objects):
        if o.name.startswith(('scatter', 'shrub')):
            d = float(np.hypot(*(p - np.array(o.location)[:2]).T).min()); near = math.dist(c[:2], o.location[:2]) < 48 and max(abs(o.location[0]), abs(o.location[1])) < 48
            if d < 2.4 or (o.name.startswith('shrub') and (d < 3.2 or (c[2] < 5 and near))): o.hide_render = True


def exr_out(sc):
    s = sc.render.image_settings; s.media_type = 'MULTI_LAYER_IMAGE'; s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '16'; sc.view_layers[0].use_pass_position = True


if __name__ == '__main__':
    mode, name, W, spp = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); H = W * 9 // 16; th = int(os.environ.get('THREADS', 4))
    if mode == 'bg': bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    else:
        bpy.ops.wm.open_mainfile(filepath=SRC_RADAR); sc = bpy.data.scenes['Travel']; bpy.context.window.scene = sc
        for o in list(sc.objects):
            if o.type in ('CAMERA', 'LIGHT') or o.name.startswith('Ground'): o.hide_render = True
    if name in PAN:      # широкая полоса из той же точки
        c = PAN[name]; W0, H, f, to = plate(name, W); CAMS[name] = dict(loc=c['loc'], tgt=tuple(to), lens=f / W0 * 36, shift=0); w1 = W0
    else: w1 = W
    sun = environment(sc, rocks()); clear_path(sc, name); camera(sc, name, w1, H); cycles(sc, spp, th); exr_out(sc); out = os.path.join(CACHE, 'plates', f'{name}_{W}_' + ('bg' if mode == 'bg' else 'rlights')); os.makedirs(out, exist_ok=True); bg = [n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'][0]; b0 = bg.inputs[1].default_value; L = {}; sp = []
    if mode == 'lights':
        def bsdf(m): return next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        for n, c in (('amber', (1, .42, .06)), ('red', (1, .035, .015)), ('clear', (1, .93, .78))):
            m = bpy.data.materials['M_lamp_' + n]; b = bsdf(m); [m.node_tree.links.remove(k) for k in list(m.node_tree.links) if k.to_socket in (b.inputs['Emission Color'], b.inputs['Emission Strength'])]; b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = 0.; L[n] = b.inputs['Emission Strength']
        for ob, n in (('Radar_Trailer_Stoplights', 'stop'), ('Radar_Trailer_Markers', 'marker')):      # светится сам рисунок линзы
            o = bpy.data.objects[ob + '_T']; m = o.data.materials[0].copy(); o.data.materials[0] = m; nt = m.node_tree; b = bsdf(m); tex = next(k.from_socket for k in nt.links if k.to_socket == b.inputs['Base Color']); g = nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value = 2.; nt.links.new(tex, g.inputs[0]); nt.links.new(g.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0.; L[n] = b.inputs['Emission Strength']
        for p in HEAD:
            d = bpy.data.lights.new('Head', 'SPOT'); d.spot_size = math.radians(62); d.spot_blend = .85; d.shadow_soft_size = .07; d.color = (1, .93, .78); o = bpy.data.objects.new('Head', d); o.location = (p[0], p[1] - .06, p[2]); o.rotation_euler = Vector((p[0] * .02, -1, -.095)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sp.append(d)
    for p in ('sky', 'sun') if mode == 'bg' else ('sky', 'sun', 'mark', 'head', 'brake'):
        if os.path.exists(os.path.join(out, p + '.exr')): continue
        bg.inputs[1].default_value = b0 if p == 'sky' else 0.; sun.hide_render = p != 'sun'
        for n, on in (('amber', 22. * (p == 'mark')), ('red', 10. * (p == 'mark') + 60. * (p == 'brake')), ('clear', 260. * (p == 'head')), ('stop', 12. * (p == 'mark') + 90. * (p == 'brake')), ('marker', 45. * (p == 'mark'))):
            if n in L: L[n].default_value = on
        for d in sp: d.energy = 2600. if p == 'head' else 0.
        sc.render.filepath = os.path.join(out, p); t = time.time(); bpy.ops.render.render(write_still=True, scene=sc.name); print('PLATE', name, p, f'{time.time() - t:.0f}s', flush=True)
