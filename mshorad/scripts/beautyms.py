"""Кадры готового M-SHORAD: beautyms.py <папка карт> <travel|combat|словарь позы JSON> <файл> <ex,ey,ez> <ax,ay,az> <объектив> <ШxВ> <лучей> [studio] [sun=градусы]"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import assemblems, subprocess, json
from mathutils import Vector as V, Matrix
from look import studio, day
d, k, out, e, a, lens, res, spp = sys.argv[1:9]; opt = dict(q.split('=') for q in sys.argv[9:] if '=' in q)
_, o = assemblems.place(d, **(assemblems.POSE[k] if k in assemblems.POSE else json.loads(k))); sc = bpy.context.scene; o['StingerFins'].hide_render = True
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(spp); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 12; sc.render.resolution_x, sc.render.resolution_y = map(int, res.split('x')); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
c = bpy.data.cameras.new('c'); c.clip_end = 2e4; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; e, a = [V(tuple(map(float, q.split(',')))) for q in (e, a)]; co.matrix_world = Matrix.Translation(e) @ (a - e).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); c.lens = float(lens)
S = 'studio' in sys.argv; studio(sc) if S else day(sc, co, float(opt.get('sun', -42)))
sc.render.image_settings.file_format = 'PNG' if S else 'JPEG'; sc.render.image_settings.quality = 93; sc.render.filepath = out + '.png' * S
if S: sc.render.image_settings.color_mode = 'RGBA'
bpy.ops.render.render(write_still=True)
if S: subprocess.run(['convert', out + '.png', '-background', '#f4f4f4', '-flatten', '-quality', '93', out]); os.remove(out + '.png')
print('готово', out)
