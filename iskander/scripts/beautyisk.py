"""Кадры готовых машин «Искандер»: beautyisk.py <m|k> <папка карт> <подъём 0..1> <файл> <ex,ey,ez> <ax,ay,az> <объектив> <ШxВ> <лучей> [both] [cap=0..1] [studio] [sun=градусы] [cam=x1,..,x8: камера настоящего снимка]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import assembleisk, subprocess
from mathutils import Vector as V, Matrix
from look import studio, day
v, d, k, out, e, a, lens, res, spp = sys.argv[1:10]; k = float(k); opt = dict(q.split('=') for q in sys.argv if '=' in q); kw = {q: True for q in ('both',) if q in sys.argv}; 'cap' in opt and kw.update(cap=float(opt['cap']))
_, o = assembleisk.place(v, d, k=k, **kw); sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(spp); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 12; sc.render.resolution_x, sc.render.resolution_y = map(int, res.split('x')); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
c = bpy.data.cameras.new('c'); c.clip_end = 2e4; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; e, a = [V(tuple(map(float, q.split(',')))) for q in (e, a)]; co.matrix_world = Matrix.Translation(e) @ (a - e).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); c.lens = float(lens)
if 'cam' in opt:
    import fitcam; pos, R, f = fitcam.cam(list(map(float, opt['cam'].split(',')))); c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = f * 36; co.matrix_world = Matrix([[R[0][i], -R[1][i], -R[2][i], pos[i]] for i in range(3)] + [[0, 0, 0, 1]])
S = 'studio' in sys.argv; studio(sc) if S else day(sc, co, float(opt.get('sun', -42)))
sc.render.image_settings.file_format = 'PNG' if S else 'JPEG'; sc.render.image_settings.quality = 93; sc.render.filepath = out + '.png' * S
if S: sc.render.image_settings.color_mode = 'RGBA'
bpy.ops.render.render(write_still=True)
if S: subprocess.run(['convert', out + '.png', '-background', '#f4f4f4', '-flatten', '-quality', '93', out]); os.remove(out + '.png')
print('готово', out)
