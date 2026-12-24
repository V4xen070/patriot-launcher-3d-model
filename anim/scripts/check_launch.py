"""Сверка launch_*.glb с расчётом: открыть файл заново, сравнить положение деталей в шести моментах. python check_launch.py 31 42 pair."""
import sys
import bpy, numpy as np, os
from common import *
import launch_anim as LA, export_launch as E
B = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)      # импорт glTF поворачивает и вершины, и оси детали: Y вверх -> Z вверх
bad = 0
for n in sys.argv[1:]:
    c = int(n) if n != 'pair' else 0; A, N = E.tracks([(c, 0., '')] if c else [(E.PAIR[0], 0., ''), (E.PAIR[1], E.GAP, '_2')])
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 60; bpy.ops.import_scene.gltf(filepath=os.path.join(ANIM, 'glb', f'launch_{n}.glb')); e = 0; miss = [k for k in A if k not in bpy.data.objects]; extra = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name not in A]
    for t in (0, .05, .3, .6, 1.5, 5.):
        f = int(round(t * 60)); sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for k, M in A.items():
            if k in miss: continue
            m = np.array(bpy.data.objects[k].evaluated_get(dg).matrix_world); e = max(e, np.abs(m[:3, 3] - M[f][:3, 3]).max(), min(np.abs(m[:3, :3] @ B - M[f][:3, :3]).max(), np.abs(m[:3, :3] @ B.T - M[f][:3, :3]).max()) * .3)
    ok = e < .004 and not miss and not extra; bad += not ok; print('ОК ' if ok else 'НЕТ', f'launch_{n}: деталей {len(A)}, расхождение до {e * 1000:.2f} мм', miss[:3], extra[:3], flush=True)
sys.exit(bad)
