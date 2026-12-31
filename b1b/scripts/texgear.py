"""Карты шасси и ракет B-1B: python texgear.py <b1_gear|b1_msl> <размер> <папка>. Рельеф переносится с подробной сборки, раскраска общая с другими машинами (tex.py): белые стойки, резина, грязь в углах."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../mshorad/scripts'), os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import numpy as np, tex, lib, b1b
from tex import bpy, M, V, g, arrays
A = sys.argv[1]; SET = {'b1_gear': ['NoseGear', 'NoseWheel', 'MainGear_L', 'MainGear_R', 'Bogie_L', 'Bogie_R', 'BraceF_L', 'BraceF_R', 'BraceA_L', 'BraceA_R', 'MainWheel_L1'], 'b1_msl': ['Msl_20', 'Drum_2', 'Missile_Body', 'Missile_Wing_L', 'Missile_Wing_R']}; NAMES = SET[A]
tex.A = A; tex.LT = True; tex.K = 'cab'; tex.N63 = tex.N85 = tex.GREY = tex.WRAP = False; tex.VAR = ''; tex.SOLID = False; tex.ART = None; tex.CUTS = lambda n: [[i] for i in range(len(n))]
tex.MAT.update({'skin': (g(74, 79, 85), .55, 0, 0), 'white2': (g(205, 207, 203), .42, 0, 0), 'steel': (g(150, 150, 148), .34, .85, 0), 'oleo': (g(208, 210, 212), .12, 1, 0), 'tire': (g(35, 35, 36), .88, 0, 0), 'black': (g(20, 20, 21), .7, 0, 0), 'lamp_w': (g(226, 229, 222), .10, 0, 0), 'missile': (g(128, 134, 138), .50, 0, 0), 'mslnose': (g(92, 97, 100), .45, 0, 0), 'cover': (g(214, 178, 96), .42, 0, 0)})
for z in tex.ZONES: tex.MAT.setdefault(z, tex.MAT['skin'])


def make(lite):
    lib.PARTS.clear(); lib.LITE = lite; b1b.PARTS.clear()
    if A == 'b1_gear':
        for n in ('Body_F', 'Body_C'): b1b.Part(n, 'x', None, (0, 0, 0))
        b1b.gear()
    else:
        for n in ('Body_F', 'Body_M', 'Body_C'): b1b.Part(n, 'x', None, (0, 0, 0))
        b1b.missiles(); b1b.flying()
    o = lib.finish(hi=not lite); bpy.context.view_layer.update()
    for i, n in enumerate(o): k = n.replace('_hi', ''); x = o[n]; x.parent = None; x.matrix_world = M.Translation(V((0, 9. * (NAMES.index(k) if k in NAMES else 20), 3)) + lib.PARTS[k].pivot * 0)
    bpy.context.view_layer.update(); return o


def main():
    os.makedirs(sys.argv[3], exist_ok=True); o = make(False); hi = arrays([o[q] for k in NAMES for q in (k, k + '_hi') if q in o]); hi[4][:] = 0
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    o = make(True); mw = np.array([np.array(o[k].matrix_world) for k in NAMES]); tex.bake(NAMES, arrays([o[k] for k in NAMES]), hi, [], mw)


if __name__ == '__main__': main()
