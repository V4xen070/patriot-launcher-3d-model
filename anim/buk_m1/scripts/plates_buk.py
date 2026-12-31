"""Фон роликов, Cycles: python plates_buk.py <field.blend> <камера> <ширина> <сэмплы>  ->  cache/plates/<камера>_<ширина>.exr. Без сцены в файле она строится заново (field.py)."""
import bpy, time
from cams_buk import *
OUTP = os.path.join(os.path.dirname(CACHE), 'plates'); os.makedirs(OUTP, exist_ok=True)


def clear(sc, name):
    """Трава не должна стоять между камерой и машиной: машина рисуется поверх фона"""
    o = np.array((CAMS.get(name) or PAN[name])['loc']); y0, y1 = (PAN[name]['y0'] + 6, PAN[name]['y1'] - 6) if name in PAN else (-34, 9); n = 0
    G = [q for q in sc.objects if q.name.startswith('grass')]; P = np.array([q.location[:2] for q in G]); c = o[:2]; ins = np.zeros(len(G), bool)
    for y in np.linspace(y0, y1, 90):      # полоса от камеры до машины
        d = np.array((0., y)) - c; L = np.linalg.norm(d); d /= L; r = P - c; t = r @ d; ins |= (t > 0) & (t < L + 3.5) & (np.abs(r @ (-d[1], d[0])) < .9)
    ins |= (np.abs(P[:, 0]) < 3.2) & (P[:, 1] > -40) & (P[:, 1] < 32) | (np.hypot(*(P - c).T) < 1.2)
    if name.endswith('turn'): ax, ay, ar = CAMS[name].get('arc', (11, -4.14, 11)); ins |= np.abs(np.hypot(P[:, 0] - ax, P[:, 1] - ay) - ar) < 3.2      # arc: где на поле проходит поворот
    for q, i in zip(G, ins):
        if i: q.hide_render = True; n += 1
    print('травы убрано', n, 'из', len(G), flush=True)


if __name__ == '__main__':
    src, name, W, spp = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); t0 = time.time()
    if os.path.exists(src): bpy.ops.wm.open_mainfile(filepath=src)
    else: import field; bpy.ops.wm.read_factory_settings(use_empty=True); field.build(bpy.context.scene); bpy.ops.wm.save_as_mainfile(filepath=src)
    sc = bpy.context.scene; clear(sc, name); from mathutils import Vector
    if name in PAN: w, h, f, t = plate(name, W); c = dict(loc=PAN[name]['loc'], tgt=tuple(t), lens=f / w * 36)
    else: w, h, c = W, W * 9 // 16, CAMS[name]
    o = bpy.data.objects.new('Shot', bpy.data.cameras.new('Shot')); sc.collection.objects.link(o); sc.camera = o; o.data.lens = c['lens']; o.data.sensor_width = 36; o.data.sensor_fit = 'HORIZONTAL'; o.data.clip_end = 20000; o.location = c['loc']; o.rotation_euler = (Vector(c['tgt']) - Vector(c['loc'])).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.render.engine = 'CYCLES'; k = sc.cycles; k.samples = spp; k.use_adaptive_sampling = True; k.adaptive_threshold = .02; k.use_denoising = True; k.denoiser = 'OPENIMAGEDENOISE'; k.max_bounces = 5; k.transmission_bounces = 3; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 4))
    s = sc.render.image_settings; s.media_type = 'MULTI_LAYER_IMAGE'; s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '16'; sc.render.filepath = os.path.join(OUTP, f'{name}_{W}'); bpy.ops.render.render(write_still=True); print('PLATE', name, w, h, round(time.time() - t0), 'с', flush=True)
