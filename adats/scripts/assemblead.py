"""Готовая машина ADATS из запечённых карт: place(папка карт, **поза) -> модуль, объекты."""
import sys, os, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../mshorad/scripts'), os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import bpy, numpy as np, bhull, lib, math
from assemble import material, mesh
ATL = ('ad_hull', 'ad_gear', 'ad_tur', 'ad_lau'); POSE = {'travel': {}, 'combat': dict(yaw=30., lift=24., gun=16., eye=14., radar=70.)}
MN = {'hull': 'Hull', 'gear': 'Gear', 'tur': 'Turret', 'lau': 'Launcher'}


def build(d):
    lib.PARTS.clear(); lib.LITE = True; m = importlib.import_module('adats'); m.build(); src = lib.finish(); new = {}
    for a in ATL:
        z = np.load(f'{d}/{a}.npz'); mt = material(a, d); mt.name = 'M_ADATS_' + MN[a[3:]]; vv, f, n, uv = z['v'], z['f'], z['n'], z['uv'].reshape(-1, 3, 2)
        for i, nm in enumerate(map(str, z['names'])): k = z['o'] == i; w = np.linalg.inv(z['mw'][i]); new[nm] = mesh(nm, vv @ w[:3, :3].T + w[:3, 3], f[k], n[k] @ w[:3, :3].T, uv[k], mt)
    for nm, x in src.items():
        x.modifiers.clear(); x.data = new[nm]
        for at in ('zone', 'hi'): at in x.data.attributes and x.data.attributes.remove(x.data.attributes[at])
    return m, src


def place(d, **kw):
    m, o = build(d); m.place(o)
    for s in 'LR': x = o.pop('Track_' + s); x.name = 'ADATS_Track_' + s; o[x.name] = x
    m.pose(o, **kw); return m, o
