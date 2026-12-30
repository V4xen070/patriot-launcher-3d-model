"""Сцена роликов: модель из models/, сдвинутая вперёд на X0. CAR=t2|p51|r92 python prep400.py"""
import bpy
from k400 import *
from mathutils import Matrix
os.makedirs(CACHE, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=MODEL_BLEND)
for sc in bpy.data.scenes:
    bpy.context.window.scene = sc; bpy.context.view_layer.update(); T = Matrix.Translation((X0, 0, 0))
    for o in sc.objects: o.matrix_world = T @ o.matrix_world
bpy.ops.wm.save_as_mainfile(filepath=SRC_BLEND, compress=False); print(SRC_BLEND, os.path.getsize(SRC_BLEND) // 1000000, 'МБ', [(s.name, len(s.objects)) for s in bpy.data.scenes])
