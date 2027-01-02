"""Не режут ли подвижные детали соседей: python mk_clash.py <модуль> <поза А> <поза Б> [шагов] [детали через запятую]
Сначала пары, что касаются друг друга уже в позе А (их надо посмотреть глазами), затем новые, появившиеся на ходу."""
from mk import *
import numpy as np
from mathutils.bvhtree import BVHTree
m = start(); a, b = m.POSE[sys.argv[2]], m.POSE[sys.argv[3]]; N = int(sys.argv[4]) if len(sys.argv) > 4 else 12; only = sys.argv[5].split(',') if len(sys.argv) > 5 else None; o = make(m, True); dg = bpy.context.evaluated_depsgraph_get(); G = {}
for n, x in o.items(): me = x.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); G[n] = (np.array([v.co[:] for v in me.vertices]), [tuple(t.vertices) for t in me.loop_triangles])
base = None; seen = {}; near = lambda p: o[p[0]].parent is o[p[1]] or o[p[1]].parent is o[p[0]]
for i in range(N + 1):
    k = i / N; m.pose(o, **{q: a.get(q, 0.) + (b.get(q, 0.) - a.get(q, 0.)) * k for q in {*a, *b}}); bpy.context.view_layer.update(); B = {n: BVHTree.FromPolygons((v @ np.array(o[n].matrix_world)[:3, :3].T + np.array(o[n].matrix_world)[:3, 3]).tolist(), f) for n, (v, f) in G.items()}; K = sorted(B)
    c = {(p, q): len(B[p].overlap(B[q])) for j, p in enumerate(K) for q in K[j + 1:] if not only or p in only or q in only}; base = base or c
    for p, h in c.items():
        if h > base[p] + 3: seen.setdefault(p, []).append((round(k, 2), h - base[p]))
print('уже в позе А, кроме соседей по подвеске:', {f'{p} и {q}': h for (p, q), h in base.items() if h and not near((p, q))} or 'нет')
print('новых пересечений нет' if not seen else 'ПЕРЕСЕЧЕНИЯ (доля хода, лишних пар):'); [print(' ', *p, s) for p, s in seen.items()]
