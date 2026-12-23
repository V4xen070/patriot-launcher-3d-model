"""Клип lights: габариты, фары, стоп-сигналы ночью. Каждый огонь отдельным проходом Cycles, включение - сумма проходов.
python lights.py plates <lfront|lrear> <ширина> <сэмплы>        python lights.py clip <lfront|lrear> <ширина> <папка кадров>"""
import sys, time
from common import *
mode, cam, W = sys.argv[1], sys.argv[2], int(sys.argv[3]); H = W * 9 // 16; DIR = os.path.join(CACHE, 'plates', f'{cam}_{W}_lights')
HEAD = [(1.10, -8.76, 1.46), (-1.10, -8.76, 1.46)]      # центры фар модели
STEPS = {'lfront': (('mark', 1.0), ('head', 2.2)), 'lrear': (('mark', 1.0), ('head', 1.6), ('brake', 2.6), ('brake', -3.7))}; DUR = 5.0

if mode == 'plates':
    from scene import *
    spp = int(sys.argv[4]); bpy.ops.wm.open_mainfile(filepath=SRC_BLEND); sc = bpy.data.scenes['Travel']; vl = sc.view_layers[0]; vl.update(); col = load_assets(); sun = environment(sc, col); camera(sc, cam, W, H); cycles(sc, spp, int(os.environ.get('THREADS', 4))); os.makedirs(DIR, exist_ok=True)
    s = sc.render.image_settings; s.media_type = 'MULTI_LAYER_IMAGE'; s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '16'; vl.use_pass_position = True
    bg = [n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'][0]; b0 = bg.inputs[1].default_value; L = {}
    for n, c in (('amber', (1, .42, .06)), ('red', (1, .035, .015)), ('clear', (1, .93, .78))):
        m = bpy.data.materials['M_lamp_' + n]; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); e = b.inputs['Emission Color']
        for k in list(m.node_tree.links):
            if k.to_socket in (e, b.inputs['Emission Strength']): m.node_tree.links.remove(k)
        e.default_value = (*c, 1); L[n] = b.inputs['Emission Strength']
    sp = []
    for p in HEAD:
        d = bpy.data.lights.new('Head', 'SPOT'); d.spot_size = math.radians(62); d.spot_blend = .85; d.shadow_soft_size = .07; d.color = (1, .93, .78); o = bpy.data.objects.new('Head', d); o.location = (p[0], p[1] - .06, p[2]); o.rotation_euler = Vector((p[0] * .02, -1, -.095)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sp.append(d)
    for p in ('sky', 'sun', 'mark', 'head', 'brake'):
        bg.inputs[1].default_value = b0 if p == 'sky' else 0.; sun.hide_render = p != 'sun'; L['amber'].default_value = 22. if p == 'mark' else 0.; L['red'].default_value = 10. if p == 'mark' else 60. if p == 'brake' else 0.; L['clear'].default_value = 260. if p == 'head' else 0.
        for d in sp: d.energy = 2600. if p == 'head' else 0.
        sc.render.filepath = os.path.join(DIR, p); t = time.time(); bpy.ops.render.render(write_still=True, scene=sc.name); print('PLATE', p, f'{time.time() - t:.0f}s', flush=True)
else:
    out = sys.argv[4]; sys.argv = ['x']
    from compose import *
    P = {p: rd(DIR, p) for p in ('sky', 'sun', 'mark', 'head', 'brake')}; q = exr(os.path.join(DIR, 'sky.exr')); s = type('S', (), {})(); s.pos = np.stack([q[f'ViewLayer.Position.{a}'] for a in 'XYZ'], -1); s.W, s.H = W, H
    base = Shot.moon(None, P['sky'], 0) + Shot.moon(None, P['sun'], 1) + Shot.stars(s); os.makedirs(out, exist_ok=True); done = {}
    for f in range(int(DUR * 30)):
        lv = dict(mark=0., head=0., brake=0.)
        for n, t0 in STEPS[cam]: k = 1 - math.exp(-max(0., f / 30 - abs(t0)) / (.055 if t0 > 0 else .075)); lv[n] = lv[n] * (1 - k) + (k if t0 > 0 else 0.)      # нить лампы разгорается и гаснет не мгновенно
        key = tuple(round(a, 4) for a in lv.values()); p = os.path.join(out, f'{f:04d}.png')
        if key not in done: im = grade(base * (1.9 if cam == 'lfront' else 3.0) + sum(P[n] * a for n, a in lv.items()), exposure=-.35, bloom=.16); done = {key: (im[..., ::-1] * 255 + np.random.default_rng(1).random(im.shape)).clip(0, 255).astype(np.uint8)}
        cv2.imwrite(p, done[key], [cv2.IMWRITE_PNG_COMPRESSION, 2])
