"""Развёртка и запекание карт «Искандера»: python texisk.py <атлас> <размер> <папка>
Атласы: ik_body ik_roof (общие), im_arm im_msl (версия М), ik_arm ik_can (версия К). Кабина и колёса берут готовые карты mz_cab и mz_wheel от С-400."""
import sys, os, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import tex, lib, numpy as np
from tex import M, V, g, arrays, bpy
A = sys.argv[1]; K = A.split('_')[1]; RF = [f'{n}_{s}' for n in ('Roof', 'Grate', 'Link', 'Door', 'Flap') for s in 'LR']
# атлас: модуль, детали, что стоит рядом неподвижно, сколько первых деталей составляют одно тело
SET = {'ik_body': ('isk_k', ['Frame', 'Hull', 'Leg_FL', 'Leg_FR', 'Leg_RL', 'Leg_RR'], ['Cab', 'Hood'], 2), 'ik_roof': ('isk_k', ['Roof_Kit'] + RF, [], 1), 'im_arm': ('isk_m', ['Arm_L', 'Cyl_L', 'Rod_L', 'Band_L1_U', 'Band_L1_D'], [], 1),
       'im_msl': ('isk_m', ['Missile_L'], [], 1), 'ik_arm': ('isk_k', ['Arm_L', 'Cyl_L', 'Rod_L', 'Net_Frame'], [], 1), 'ik_can': ('isk_k', ['Can_L', 'Cap_L'], [], 1)}
mod, NAMES, NEAR, BODY = SET[A]
tex.A = A; tex.K = {'body': 'chassis', 'roof': 'cab', 'arm': 'boom'}.get(K, 'tube'); tex.LT = True; tex.N63 = tex.N85 = False; tex.VAR = ''; tex.GREY = K == 'msl'; tex.WRAP = False; tex.SOLID = bool(NEAR); tex.ART = __import__('artisk') if K == 'msl' else __import__('types').SimpleNamespace(CUT=3.80, U0=0, U1=1) if K == 'can' else None
tex.CUTS = lambda names: [list(range(BODY))] + [[i] for i in range(BODY, len(names))]
PNT = (g(73, 78, 55), .56, 0, 1); tex.MAT.update({'paint': PNT, 'radome': (g(100, 103, 80), .74, 0, .3), 'sleeve': (g(56, 58, 43), .90, 0, 0), 'canvas': (g(104, 104, 80), .90, 0, 0), 'dark': (g(31, 32, 32), .48, 0, .8)})
if K == 'msl': tex.MAT.update({'tubegrey': (g(86, 86, 55), .46, 0, 1), 'steel': (g(96, 88, 66), .60, .30, 0)})
if K == 'can': tex.MAT['red'] = (g(214, 74, 34), .55, 0, 1)


def make(lite):
    lib.PARTS.clear(); lib.LITE = lite; m = importlib.import_module(mod); m.build(); o = lib.finish(hi=not lite); base = lambda n: n.replace('_hi', ''); m.pose(o, 0.)
    for n, x in o.items():
        b = base(n)
        if b not in NAMES: continue
        if K in ('msl', 'can'): x.parent = None; x.matrix_world = M.Translation(V((0, 0, 3)) + lib.PARTS[b].pivot - lib.PARTS[NAMES[0]].pivot)          # ось трубы вдоль X, ноль на донце
        elif K == 'arm' and NAMES.index(b): x.matrix_world = M.Translation((0, 4 + 3 * NAMES.index(b), 0)) @ x.matrix_world                          # детали стоят поодаль и не затеняют друг друга
        elif b.startswith('Link_'): x.matrix_world = M.Translation((0, 6 if b[-1] == 'L' else -6, 0)) @ x.matrix_world
    bpy.context.view_layer.update(); return o


def main():
    os.makedirs(sys.argv[3], exist_ok=True); o = make(False); hi = arrays([o[q] for k in NAMES for q in (k, k + '_hi') if q in o]); hi[4][:] = 0
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    o = make(True); mw = np.array([np.array(o[k].matrix_world) for k in NAMES]); tex.bake(NAMES, arrays([o[k] for k in NAMES]), hi, [arrays([o[k]]) for k in NEAR], mw)


if __name__ == '__main__': main()
