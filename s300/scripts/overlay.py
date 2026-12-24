"""Накладывает серую модель на настоящее фото: камера берётся из fitcam. overlay.py <ключ> <фото> <папка> [наклон труб в градусах]"""
import sys, math, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Matrix, Vector
import fitcam, shot, ps
from lib import *
key, photo, out = sys.argv[1:4]; ang = float(sys.argv[4]) if len(sys.argv) > 4 else 90
import json; p = np.array(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'refcams.json')))[key]); W, H = {'k03': (1600, 982), 'k24': (1600, 1200), 'sn2': (700, 489), 'v1': (1139, 768), 'w262': (500, 294), 'k22': (1600, 1015)}[key]
bpy.ops.wm.read_factory_settings(use_empty=True)
ps.build(); o = ps.assemble(finish(hi=False)); ps.pose(o, ang > 45, ang) if ang not in (0, 90) else ps.pose(o, ang == 90)
k = 1600 / W; g = shot.setup((1600, round(H * k)), 6); shot.clay(o.values()); g.hide_render = True
pos, R, f = fitcam.cam(p[:8]); c = bpy.context.scene.camera; c.data.sensor_fit = 'HORIZONTAL'; c.data.sensor_width = 36; c.data.lens = f * 36; c.data.shift_x = -f * p[8]; c.data.shift_y = f * p[9]
c.matrix_world = Matrix([[R[0][i], -R[1][i], -R[2][i], pos[i]] for i in range(3)] + [[0, 0, 0, 1]])
sc = bpy.context.scene; sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = f'{out}/{key}_m.png'; bpy.ops.render.render(write_still=True)
