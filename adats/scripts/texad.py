"""Развёртка и запекание карт ADATS: python texad.py <атлас> <размер> <папка>
Атласы: ad_hull корпус, ad_gear экраны, катки и гусеница, ad_tur башня с прибором, пушкой и антенной, ad_lau пакеты контейнеров с пулемётом."""
import sys, os, math, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../mshorad/scripts'), os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import bhull, tex, lib, unstack, numpy as np
from tex import M, V, g, arrays, bpy
A = sys.argv[1]
SET = {'ad_hull': (['Hull', 'Ramp', 'DriverHatch'], ['Skirts'], 'chassis'), 'ad_gear': (['Skirts', 'Gear', 'RoadWheel', 'Sprocket', 'Idler', 'Link'], ['Hull'], 'cab'), 'ad_tur': (['Turret', 'Optics', 'Gun', 'Barrel', 'Radar'], [], 'cab'), 'ad_lau': (['Launcher'], [], 'cab')}
AWAY = {'RoadWheel': (0, 9, 0), 'Sprocket': (2, 9, 0), 'Idler': (4, 9, 0), 'Link': (6, 9, 0), 'Optics': (0, -6, 0), 'Gun': (0, 7, 0), 'Barrel': (0, 11, 0), 'Radar': (0, 0, 7), 'Ramp': (-9, 0, 0), 'DriverHatch': (0, 0, 9)}      # подвижное запекается поодаль: соседи не оставляют на нём теней
NAMES, NEAR, tex.K = SET[A]
tex.A = A; tex.LT = True; tex.N63 = tex.N85 = tex.GREY = tex.WRAP = False; tex.VAR = ''; tex.SOLID = bool(NEAR); tex.ART = None; tex.CUTS = lambda names: [[i] for i in range(len(names))]
# лесной зелёный цвет опытной машины, медно-синие стёкла прибора, ржавый металл звеньев: по фотографиям армии США
tex.MAT.update({'paint': (g(70, 80, 58), .60, 0, 1), 'dark': (g(33, 34, 33), .55, 0, .7), 'mesh': (g(27, 29, 26), .62, .2, .5), 'lid': (g(60, 69, 50), .55, 0, 1), 'band': (g(150, 118, 74), .60, 0, .6), 'rust': (g(92, 76, 62), .62, .55, .8), 'rubber': (g(38, 37, 36), .86, 0, .8), 'steel': (g(118, 115, 108), .42, .85, 0),
    'white': (g(186, 187, 182), .50, 0, .6), 'lensb': (g(30, 62, 150), .05, .35, 0), 'mirror': (g(120, 118, 128), .06, .80, 0), 'glass': (g(26, 34, 46), .07, 0, 0), 'brass': (g(150, 112, 52), .42, .7, .3), 'canvas': (g(104, 99, 72), .92, 0, 0), 'seat': (g(126, 150, 124), .55, 0, .8), 'lamp_w': (g(196, 198, 190), .12, .2, 0), 'lamp_a': (g(196, 96, 28), .12, 0, 0), 'lamp_r': (g(140, 20, 16), .12, 0, 0)})

for z in tex.ZONES: tex.MAT.setdefault(z, tex.MAT['paint'])                         # зоны других машин здесь не встречаются


C0 = tex.cull
def cull(v, f, occ):
    """Общий отсев лучами плюс проверка взглядом: грань, которую видно снаружи хотя бы с одной из 36 сторон, остаётся."""
    import ras; k = C0(v, f, occ); n = len(f); V_ = np.concatenate([v] + [a for a, _ in occ]).astype('f8'); F_ = np.concatenate([f] + [b + len(v) + sum(len(a) for a, _ in occ[:i]) for i, (_, b) in enumerate(occ)]).astype('i8'); fn = np.cross(V_[f[:, 1]] - V_[f[:, 0]], V_[f[:, 2]] - V_[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]; P = v[f].reshape(-1, 3); c = (P.min(0) + P.max(0)) / 2; r = np.linalg.norm(P - c, axis=1).max() * 1.02; S = 1200; add = np.zeros(n, bool)
    for j in range(36):
        h = 1 - 2 * (j + .5) / 36; q = math.sqrt(1 - h * h); d = np.array((q * math.cos(j * 2.39996), q * math.sin(j * 2.39996), h)); u = np.cross(d, (0, 0, 1.)); u /= np.linalg.norm(u); w = np.cross(u, d); Q = V_ - c; ib = np.full((S, S), -1, np.int64); ras.zbuf(np.stack((Q @ u * S / 2 / r + S / 2, Q @ w * S / 2 / r + S / 2, 50. - Q @ d), 1), F_, S, S, np.zeros((S, S)), ib, np.zeros((S, S, 3))); g_, m = np.unique(ib[(ib >= 0) & (ib < n)], return_counts=True); add[g_[(m > 5) & (fn[g_] @ d > .05)]] = True
    print(A, 'возвращено видимых граней', int((add & ~k).sum()), flush=True); return k | add


tex.cull = cull


def make(lite):
    lib.PARTS.clear(); lib.LITE = lite; m = importlib.import_module('adats'); m.build(); unstack.fix(lib.PARTS); o = lib.finish(hi=not lite); bpy.context.view_layer.update()
    for n, x in o.items(): b = n.replace('_hi', ''); x.parent = None; x.matrix_world = M.Translation(V(AWAY.get(b, (0, 0, 0))) + lib.PARTS[b].pivot)
    bpy.context.view_layer.update(); return o


def main():
    os.makedirs(sys.argv[3], exist_ok=True); o = make(False); hi = arrays([o[q] for k in NAMES for q in (k, k + '_hi') if q in o]); hi[4][:] = 0
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    o = make(True); mw = np.array([np.array(o[k].matrix_world) for k in NAMES]); tex.bake(NAMES, arrays([o[k] for k in NAMES]), hi, [arrays([o[k]]) for k in NEAR], mw)


if __name__ == '__main__': main()
