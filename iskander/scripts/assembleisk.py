"""Готовые машины «Искандер» из запечённых карт: place('m' | 'k', папка карт, поза) -> модуль, объекты."""
import sys, os, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import bpy, numpy as np, lib, math
from assemble import material, glass, lens, mesh, flat_uv
SETS = {'m': ('9P78', 'isk_m', ('ik_body', 'mz_cab', 'ik_roof', 'im_arm', 'im_msl', 'mz_wheel')), 'k': ('9P701', 'isk_k', ('ik_body', 'mz_cab', 'ik_roof', 'ik_arm', 'ik_can', 'mz_wheel'))}
TWIN = {'Band_L1_U': ('Band_L2_U', 'Band_R1_U', 'Band_R2_U'), 'Band_L1_D': ('Band_L2_D', 'Band_R1_D', 'Band_R2_D')}; POSE = {'travel': dict(k=0.), 'deployed': dict(k=1.)}


def build(v, d):
    """Лёгкая сборка с картами. Правая стрела, ракета и контейнер берут сетки левых: детали одинаковые."""
    tag, mod, atl = SETS[v]; lib.PARTS.clear(); lib.LITE = True; m = importlib.import_module(mod); m.build(); src = lib.finish(); new = {}
    for a in atl:
        z = np.load(f'{d}/{a}.npz'); mt = material(a, d); mt.name = f'M_{tag}_' + a.split('_')[-1]; vv, f, n, uv = z['v'], z['f'], z['n'], z['uv'].reshape(-1, 3, 2)
        for i, nm in enumerate(map(str, z['names'])):
            if nm not in src: continue
            k = z['o'] == i; w = np.linalg.inv(z['mw'][i]); me = mesh(nm, vv @ w[:3, :3].T + w[:3, 3], f[k], n[k] @ w[:3, :3].T, uv[k], mt); new[nm] = me
            if a[1] != 'z' and a.split('_')[1] in ('arm', 'msl', 'can'):
                for t in TWIN.get(nm, (nm.replace('_L', '_R'),)):
                    if t in src and t != nm: new[t] = me
    G, L = glass(), lens()
    for nm, x in src.items():
        if nm in new: x.modifiers.clear(); x.data = new[nm]
        else: assert 'Glass' in nm, nm; x.data.materials.clear(); x.data.materials.append(L if nm == 'Lamp_Glass' else G); flat_uv(x.data)
    for x in src.values():
        for at in ('zone', 'hi'): at in x.data.attributes and x.data.attributes.remove(x.data.attributes[at])
    return m, src


def place(v, d, **kw):
    m, o = build(v, d); __import__('mzkt').wheels(o); m.pose(o, **kw); return m, o
