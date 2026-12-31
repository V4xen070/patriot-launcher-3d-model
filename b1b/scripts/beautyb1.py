"""Кадры готового B-1B: beautyb1.py <папка карт> <поза из b1b.POSE или JSON> <файл> <ex,ey,ez> <ax,ay,az> <объектив> <ШxВ> <лучей> [apron|clouds|studio] [az=] [el=] [bank=] [pitch=] [msl=x,y,z,тангаж,курс] [solo=1: одна ракета]"""
import sys, os, math, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s300/scripts')]
AV = sys.argv[1:]; sys.argv = ['x', 'model', '1', '/tmp']
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import assembleb1 as A, b1b, lookb1; from mathutils import Vector as V, Matrix as M
d, k, out, e, a, lens, res, spp = AV[:8]; opt = dict(q.split('=') for q in AV[8:] if '=' in q); G = lambda n, x: float(opt.get(n, x))
o = A.build(d); sc = bpy.context.scene; fly = o.pop('_fly'); b1b.pose(o, **(b1b.POSE[k] if k in b1b.POSE else json.loads(k))); root = o['Body_C']; root.matrix_basis = M.Rotation(math.radians(G('pitch', 0)), 4, 'Y') @ M.Rotation(math.radians(G('bank', 0)), 4, 'X') @ root.matrix_basis
if 'msl' in opt:                                                                # отдельная ракета с раскрытыми крыльями рядом с самолётом
    import texb1; x, y, z, p, w = map(float, opt['msl'].split(',')); Q = M.Translation((x, y, z)) @ M.Rotation(math.radians(w), 4, 'Z') @ M.Rotation(math.radians(-p), 4, 'Y')
    for n, me in fly.items(): m = bpy.data.objects.new(n, me); sc.collection.objects.link(m); m.matrix_world = Q @ M.Translation(V(texb1.model()[n][5]))
if 'solo' in opt:
    for m in o.values(): m.hide_render = True
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(spp); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 14; sc.render.resolution_x, sc.render.resolution_y = map(int, res.split('x')); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = G('exp', .25); sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 4))
c = bpy.data.cameras.new('c'); c.clip_end = 2e5; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; e, a = [V(tuple(map(float, q.split(',')))) for q in (e, a)]; co.matrix_world = M.Translation(e) @ (a - e).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); c.lens = float(lens)
lookb1.sky(sc, G('el', 34), G('az', 60)); lookb1.clouds(sc) if 'clouds' in AV else lookb1.apron(sc)
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93; sc.render.filepath = out; bpy.ops.render.render(write_still=True); print('готово', out)
