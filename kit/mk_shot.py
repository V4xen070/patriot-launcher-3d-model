"""Красивый кадр готовой модели: python mk_shot.py <модуль> <папка карт> <поза> <файл.jpg> <вид> <ШxВ> <лучей> [studio]
Вид: имя из VIEWS (fl, rr, rts…) или глаз;цель;объектив, например 8,5,3;0,0,1.5;40"""
from mk import *
m = start(); import mk_model; from look import studio, day
d, pose, out, v, res, spp = sys.argv[2:8]; o = mk_model.load(m, d, m.POSE[pose]); sc = bpy.context.scene; W, H = map(int, res.split('x')); S = 'studio' in sys.argv
if ';' in v: e, a, l = v.split(';'); e, a, l = V(map(float, e.split(','))), V(map(float, a.split(','))), float(l)
else: e, a, l = view(o, v, aspect=W / H)
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(spp); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
c = bpy.data.cameras.new('c'); c.clip_end = 2e4; c.lens = l; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; co.matrix_world = M.Translation(e) @ (a - e).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
studio(sc) if S else day(sc, co); sc.render.film_transparent = S; f = sc.render.image_settings; f.file_format = 'PNG'; f.color_mode = 'RGBA'; t = os.path.abspath(out) + '.png'; sc.render.filepath = t; bpy.ops.render.render(write_still=True)
from PIL import Image; im = Image.open(t).convert('RGBA'); bg = Image.new('RGBA', im.size, '#f4f4f4'); bg.alpha_composite(im); bg.convert('RGB').save(out, quality=93); os.remove(t); print('готово', out)
