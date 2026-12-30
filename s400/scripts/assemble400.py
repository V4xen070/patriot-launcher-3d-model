"""Готовые машины С-400 из запечённых карт: build('t2' | 'p51' | 'r92', папка карт, вариант контейнера '' | 'green') -> объекты."""
import sys, os, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s300/scripts')]
import bpy, numpy as np, lib
from assemble import material, glass, lens, mesh, flat_uv, tubes
SETS = {'t2': ('5P85T2', ('t2_tractor', 't2_trailer', 't2_boom', 't2_wheel', 'tube')), 'p51': ('51P6', ('p51_body', 'mz_cab', 'p51_boom', 'mz_wheel', 'tube')), 'r92': ('92N6', ('r92_body', 'mz_cab', 'r92_rot', 'r92_ant', 'r92_box', 'mz_wheel'))}


def build(v, d, var=''):
    """Лёгкая сборка с картами; колёса ещё не расставлены (это делает place модуля)."""
    lib.PARTS.clear(); lib.LITE = True; m = importlib.import_module(v); m.build(); src = lib.finish(); dg = bpy.context.evaluated_depsgraph_get(); new = {}
    for a in SETS[v][1]:
        z = np.load(f'{d}/{a}.npz'); mt = material(a, d, var); mt.name = f'M_{SETS[v][0]}_' + a.split('_')[-1]; vv, f, n, uv = z['v'], z['f'], z['n'], z['uv'].reshape(-1, 3, 2)
        if a == 'tube': new.update(tubes(src, dg, z['keep'], uv, mt)); continue
        for i, nm in enumerate(map(str, z['names'])):                       # запекалось в рабочей позе: возврат в свои оси
            if nm in src: k = z['o'] == i; w = np.linalg.inv(z['mw'][i]); new[nm] = mesh(nm, vv @ w[:3, :3].T + w[:3, 3], f[k], n[k] @ w[:3, :3].T, uv[k], mt)
    G, L = glass(), lens()
    for nm, x in src.items():
        if nm in new: x.modifiers.clear(); x.data = new[nm]
        else: assert 'Glass' in nm, nm; x.data.materials.clear(); x.data.materials.append(L if nm == 'Lamp_Glass' else G); flat_uv(x.data)
    for x in src.values():
        for at in ('zone', 'hi'): at in x.data.attributes and x.data.attributes.remove(x.data.attributes[at])
    return m, src


def place(v, d, var='', k=0., j=0., **kw):
    """Собранная машина в позе: k подъём (контейнеры или антенна), j опоры; для станции ещё yaw и mst."""
    m, o = build(v, d, var)
    if v == 't2': m.assemble(o); m.pose(o, k, j, **kw)
    else: __import__('mzkt').wheels(o); m.pose(o, k, j=j, **kw)
    return m, o
