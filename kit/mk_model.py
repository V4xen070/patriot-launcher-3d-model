"""Готовая машина из запечённых карт: load(модуль, папка карт, поза) -> {имя: объект}."""
from mk import *
import numpy as np
from assemble import material, mesh


def load(m, d, pose=None):
    lib.PARTS.clear(); lib.LITE = True; m.build(); o = lib.finish(); new = {}; lost = set(o) - {n for a in m.ATLAS.values() for n in a[0]}
    if lost: raise SystemExit(f'этих деталей нет ни в одном атласе ATLAS: {sorted(lost)}')
    for a in m.ATLAS:
        z = np.load(f'{d}/{a}.npz'); mt = material(a, d); mt.name = f'M_{m.__name__}_{a}'; uv = z['uv'].reshape(-1, 3, 2)
        for i, n in enumerate(map(str, z['names'])): k = z['o'] == i; w = np.linalg.inv(z['mw'][i]); new[n] = mesh(n, z['v'] @ w[:3, :3].T + w[:3, 3], z['f'][k], z['n'][k] @ w[:3, :3].T, uv[k], mt)
    for n, x in o.items(): x.modifiers.clear(); x.data = new[n]
    m.place(o); m.pose(o, **(pose or {})); bpy.context.view_layer.update(); return o
