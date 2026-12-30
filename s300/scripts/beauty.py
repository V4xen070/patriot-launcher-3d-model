"""Кадры готовой модели: beauty.py <папка карт> <поза 0|1> <файл> <ex,ey,ez> <ax,ay,az> <объектив> <ШxВ> <лучей> [camo|parade] [studio] [cam=ключ] [n63 yaw=градусы: станция 5Н63С] [lite: лёгкая 5П85С]; поза: 0 походная, 1 трубы вертикально, другое число = градусы подъёма"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math; bpy.ops.wm.read_factory_settings(use_empty=True)
import assemble, ps
from look import studio, day
from mathutils import Vector as V
d, dep, out, e, a, lens, res, spp = sys.argv[1:9]; S63 = 'n63' in sys.argv; MOD = __import__('n63') if S63 else ps; o = (assemble.build63 if S63 else assemble.build85 if 'lite' in sys.argv else assemble.build)(d, next((q for q in ('camo', 'parade') if q in sys.argv), '')); MOD.pose(o, dep == '1', **({'yaw': float(next((q[4:] for q in sys.argv if q.startswith('yaw=')), 0))} if S63 else {})) if dep in '01' else MOD.pose(o, True, float(dep))
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(spp); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 12; sc.render.resolution_x, sc.render.resolution_y = map(int, res.split('x')); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
c = bpy.data.cameras.new('c'); c.clip_end = 2e4; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; e, a = [V(tuple(map(float, q.split(',')))) for q in (e, a)]; co.matrix_world = __import__('mathutils').Matrix.Translation(e) @ (a - e).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); c.lens = float(lens)
for q in sys.argv:                                                                             # cam=k24: камера настоящего снимка вместо заданной
    if q.startswith('cam='):
        import json, numpy as np, fitcam; from mathutils import Matrix
        p = np.array(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'refcams.json')))[q[4:]]); pos, R, f = fitcam.cam(p[:8]); c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = f * 36; c.shift_x = -f * p[8]; c.shift_y = f * p[9]
        co.matrix_world = Matrix([[R[0][i], -R[1][i], -R[2][i], pos[i]] for i in range(3)] + [[0, 0, 0, 1]])
studio(sc) if 'studio' in sys.argv else day(sc, co, float(next((q[4:] for q in sys.argv if q.startswith('sun=')), -42)))
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93; sc.render.filepath = out
if 'studio' in sys.argv: sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = out + '.png'
bpy.ops.render.render(write_still=True)
if 'studio' in sys.argv: import subprocess; subprocess.run(['convert', out + '.png', '-background', '#f4f4f4', '-flatten', '-quality', '93', out]); os.remove(out + '.png')
print('готово', out)
