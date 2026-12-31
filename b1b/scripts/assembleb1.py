"""Готовый B-1B из запечённых карт: build(папка карт) -> объекты по именам. Позы: b1b.pose(объекты, sweep=…, gear=…, bay2=…)."""
import sys, os, math; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../mshorad/scripts'), os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import bpy, numpy as np, types; from mathutils import Matrix as M, Vector as V
ATL = dict(b1_fore='Fore', b1_mid='Mid', b1_tail='Tail', b1_wing='Wing', b1_eng='Engine', b1_gear='Gear', b1_msl='Rack', b1_cm='Missile')


def material(a, d):
    from assemble import material as mk; m = mk(a, d); m.name = 'M_B1B_' + ATL[a]; return m


def parts():
    """Оси и родители деталей из кэша модели."""
    a, sys.argv = sys.argv, ['x', 'model', '1', '/tmp']; import texb1; sys.argv = a; return {n: (V(q[5]), q[6]) for n, q in texb1.model().items() if not n.startswith('Missile_')}


def build(d, col='Model', skip=()):
    TR = parts(); from assemble import mesh; import b1b, lib; c = bpy.data.collections.get(col) or bpy.data.collections.new(col)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    me, o = {}, {}
    for a in ATL:
        if a in skip: continue
        z = np.load(f'{d}/{a}.npz'); mt = material(a, d); vv, f, n, uv = z['v'], z['f'], z['n'], z['uv'].reshape(-1, 3, 2)
        for i, nm in enumerate(map(str, z['names'])): k = z['o'] == i; w = np.linalg.inv(z['mw'][i]); me[nm] = mesh(nm, vv @ w[:3, :3].T + w[:3, 3], f[k], n[k] @ w[:3, :3].T, uv[k], mt)
    for i in 'LR':
        for j in '12': me[f'MainWheel_{i}{j}'] = me['MainWheel_L1']
    if 'Drum_2' in me: me['Drum_1'] = me['Drum_3'] = me['Drum_2']
    for k in '123':
        for i in range(8): me[f'Msl_{k}{i}'] = me['Msl_20']
    for n, (p, par) in TR.items():
        lib.PARTS[n] = types.SimpleNamespace(pivot=p, parent=par, name=n); x = bpy.data.objects.new(n, me[n]); c.objects.link(x); o[n] = x
        x.matrix_basis = M.Translation(p) @ (M.Rotation(2 * math.pi * int(n[-1]) / 8, 4, 'X') if n.startswith('Msl_') else M.Identity(4))
    for n, (p, par) in TR.items():
        if par: o[n].parent = o[par]; o[n].matrix_parent_inverse = M.Translation(-TR[par][0])
    bpy.context.view_layer.update(); o['_fly'] = {n: me[n] for n in ('Missile_Body', 'Missile_Wing_L', 'Missile_Wing_R', 'Missile_Fin') if n in me}; return o
