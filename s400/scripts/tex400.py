"""Развёртка и запекание карт машин С-400: python tex400.py <атлас> <размер> <папка> [green]
Атласы: t2_tractor t2_trailer t2_boom t2_wheel (5П85Т2), p51_body p51_boom (51П6), r92_body r92_rot r92_ant r92_box (92Н6), общие mz_cab mz_wheel tube.
Сборка идёт дважды: подробная даёт рельеф, лёгкая становится игровой сеткой. green: контейнер целиком зелёный, как на выставках."""
import sys, os, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s300/scripts')]
import tex, lib, numpy as np
from tex import M, V, g, arrays, bpy
import art400
A, GREEN = sys.argv[1], 'green' in sys.argv; MOD, K = (A.split('_') + [''])[:2]; pad = [f'{n}_{q}' for q in ('FL', 'FR', 'RL', 'RR') for n in ('Jack', 'Pad')]; LR = [f'{n}_{s}{i}' for s in 'LR' for n, i in (('Strut', 1), ('Strut', 2), ('Strut', 3), ('Rail', ''), ('Post', ''))]; LEG = ['Leg_FL', 'Leg_FR', 'Leg_RL', 'Leg_RR']
# атлас: модуль, детали, что стоит рядом неподвижно, что затеняет, детали одного тела
SET = {'t2_tractor': ('t2', ['T_Frame', 'T_Cab', 'T_Body'], [], 3), 't2_trailer': ('t2', ['Trailer', 'Trailer_Cabin'] + pad, [], 2), 't2_boom': ('t2', ['Boom', 'Boom_Rig', 'Lift_Frame', 'Lift_Cyl', 'Lift_Rod'], [], 2), 't2_wheel': ('t2', ['T_Wheel', 'T_Spare', 'TR_Wheel'], [], 1),
       'p51_body': ('p51', ['Frame', 'Equipment', 'Deck'] + LEG, ['Cab', 'Hood'], 3), 'p51_boom': ('p51', ['Boom', 'Boom_Rig', 'Lift_Cyl', 'Lift_Rod'], [], 2),
       'r92_body': ('r92', ['Frame', 'Platform'] + LEG, ['Cab', 'Hood', 'Station'], 2), 'r92_rot': ('r92', ['Turret', 'Feed'], [], 1), 'r92_ant': ('r92', ['Antenna'] + LR + ['Mast_1', 'Mast_2', 'Mast_3', 'Mast_4', 'Mast_Wires', 'Mast_Cable'], [], 1), 'r92_box': ('r92', ['Station'], ['Frame', 'Platform'], 1),
       'mz_cab': ('r92', ['Cab', 'Hood', 'Cab_Extra'], ['Frame'], 3), 'mz_wheel': ('r92', ['Wheel'], [], 1), 'tube': ('p51', ['Tube_1', 'Tube_1_Cap'], [], 1)}
mod, NAMES, NEAR, BODY = SET[A]; AO = {'r92_rot': ['Antenna'], 'r92_ant': ['Turret']}.get(A, NEAR)
tex.A = A; tex.K = {'wheel': 'wheel', 'ant': 'array', 'boom': 'boom', 'cab': 'cab'}.get(K, 'chassis' if K else 'tube'); tex.LT = True; tex.N63 = tex.N85 = False; tex.VAR = 'green' if GREEN else ''; tex.GREY = A == 'tube' and not GREEN; tex.ART = art400 if A == 'tube' else None; tex.WRAP = K == 'wheel'; tex.SOLID = bool(NEAR)
tex.CUTS = lambda names: [list(range(BODY))] + [[i] for i in range(BODY, len(names))]
PNT = (g(73, 78, 55), .56, 0, 1); tex.MAT.update({'paint': PNT, 'radome': (g(100, 103, 80), .74, 0, .3), 'sleeve': (g(56, 58, 43), .90, 0, 0), 'canvas': (g(104, 104, 80), .90, 0, 0), 'dark': (g(31, 32, 32), .48, 0, .8)})
if A == 'r92_ant': tex.MAT['tubegrey'] = (g(192, 195, 194), .36, .55, 0)
if A == 'tube': tex.MAT.update({'tubegrey': PNT, 'steel': (g(70, 72, 52), .55, .1, 0)} if GREEN else {**{q: (g(163, 171, 172), .38, .26, 1) for q in ('tubegrey', 'white')}, 'paint': (g(176, 183, 182), .40, .22, 1), 'steel': (g(122, 98, 74), .62, .45, 0)})      # серая эмаль с отблеском металла, хомуты в рыжей пыли


def make(lite):
    lib.PARTS.clear(); lib.LITE = lite; m = importlib.import_module(mod); m.build(); o = lib.finish(hi=not lite); base = lambda n: n.replace('_hi', '')
    if K == 'wheel':
        for n, x in o.items(): base(n) in NAMES and setattr(x, 'matrix_world', M.Translation((3 * NAMES.index(base(n)), 0, 0)))              # разные колёса стоят в ряд через 3 м
    elif A == 'tube':
        for n, x in o.items():
            if base(n) in NAMES: x.parent = None; x.matrix_world = M.Translation((lib.PARTS[base(n)].pivot.x, 0, 3))
    else:
        m.pose(o, 1., 0., 1., 1.) if mod == 'r92' else m.pose(o, 0., 1.)
        if K == 'boom':
            for n, x in o.items():
                if base(n).startswith('Lift_'): x.matrix_world = M.Translation((0, 5 + 3 * NAMES.index(base(n)), 0)) @ x.matrix_world      # подвижные детали стоят поодаль и не затеняют стрелу
    bpy.context.view_layer.update(); return o


def main():
    os.makedirs(sys.argv[3], exist_ok=True); o = make(False); hi = arrays([o[q] for k in NAMES for q in (k, k + '_hi') if q in o]); hi[4][:] = 0
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    o = make(True); mw = np.array([np.array(o[k].matrix_world) for k in NAMES]); tex.bake(NAMES, arrays([o[k] for k in NAMES]), hi, [arrays([o[k]]) for k in AO], mw)


if __name__ == '__main__': main()
