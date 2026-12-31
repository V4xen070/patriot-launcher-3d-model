"""Готовая машина M-SHORAD из запечённых карт: place(папка карт, **поза) -> модуль, объекты."""
import sys, os, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import bpy, numpy as np, lib, math
from assemble import material, glass, lens, mesh, flat_uv
ATL = ('ms_hull', 'ms_kit', 'ms_tur', 'ms_lau', 'ms_whl'); POSE = {'travel': {}, 'combat': dict(yaw=28., gun=22., pod=22., hell=30., sight=(6., 12.))}


def build(d):
    lib.PARTS.clear(); lib.LITE = True; m = importlib.import_module('mshorad'); m.build(); src = lib.finish(); new = {}
    for a in ATL:
        z = np.load(f'{d}/{a}.npz'); mt = material(a, d); mt.name = 'M_SHORAD_' + {'hull': 'Hull', 'kit': 'Kit', 'tur': 'Turret', 'lau': 'Launchers', 'whl': 'Wheel'}[a[3:]]; vv, f, n, uv = z['v'], z['f'], z['n'], z['uv'].reshape(-1, 3, 2)
        for i, nm in enumerate(map(str, z['names'])): k = z['o'] == i; w = np.linalg.inv(z['mw'][i]); new[nm] = mesh(nm, vv @ w[:3, :3].T + w[:3, 3], f[k], n[k] @ w[:3, :3].T, uv[k], mt)
    G, L = glass(), lens()
    for nm, x in src.items():
        if nm in new: x.modifiers.clear(); x.data = new[nm]
        else: assert 'Glass' in nm, nm; x.data.materials.clear(); x.data.materials.append(L if nm == 'Lamp_Glass' else G); flat_uv(x.data)
        for at in ('zone', 'hi'): at in x.data.attributes and x.data.attributes.remove(x.data.attributes[at])
    return m, src


def place(d, **kw): m, o = build(d); m.place(o); m.pose(o, **kw); return m, o
