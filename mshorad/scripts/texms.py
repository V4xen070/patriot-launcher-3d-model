"""Развёртка и запекание карт M-SHORAD: python texms.py <атлас> <размер> <папка>
Атласы: ms_hull корпус, ms_kit навесное, ms_tur башня и пушка, ms_lau пусковые, радар и ракеты, ms_whl колесо."""
import sys, os, math, importlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '../../s400/scripts'), os.path.join(HERE, '../../s300/scripts')]
import tex, lib, unstack, numpy as np
from tex import M, V, g, arrays, bpy
A = sys.argv[1]; K = A.split('_')[1]
SET = {'ms_hull': (['Hull', 'Ramp', 'DriverHatch'], ['Kit'], 'chassis'), 'ms_kit': (['Kit', 'WireCutter'], ['Hull'], 'cab'), 'ms_tur': (['Turret', 'Gun', 'GunBarrel', 'SightYoke', 'Sight', 'CommanderHatch'], [], 'cab'), 'ms_lau': (['Pod', 'HellfireMount', 'Radar', 'Hellfire', 'Stinger', 'StingerFins'], [], 'cab'), 'ms_whl': (['Wheel'], [], 'wheel')}
AWAY = {'Radar': (0, 6, 3), 'Hellfire': (0, 9, 3), 'Stinger': (0, 11, 3), 'StingerFins': (0, 13, 3), 'Gun': (0, 5, 0), 'GunBarrel': (0, 9, 0), 'Sight': (0, -5, 0), 'SightYoke': (0, -8, 0), 'CommanderHatch': (0, -11, 0), 'Ramp': (-9, 0, 0), 'DriverHatch': (0, 0, 9)}      # подвижное запекается поодаль: соседи не оставляют на нём теней
NAMES, NEAR, tex.K = SET[A]
tex.A = A; tex.LT = True; tex.N63 = tex.N85 = tex.GREY = tex.WRAP = False; tex.VAR = ''; tex.SOLID = bool(NEAR); tex.ART = None; tex.CUTS = lambda names: [[i] for i in range(len(names))]
# краска CARC «зелёная», стропы, пластик канистр, ракеты: цвета подобраны по фотографиям DVIDS
tex.MAT.update({'paint': (g(74, 83, 57), .60, 0, 1), 'dark': (g(30, 31, 31), .50, 0, .7), 'canvas': (g(104, 99, 72), .92, 0, 0), 'cloth2': (g(62, 68, 48), .92, 0, 0), 'tan': (g(181, 146, 110), .62, 0, 0), 'wood': (g(166, 122, 72), .70, 0, 0), 'white': (g(186, 187, 182), .42, .35, .6), 'tubegrey': (g(120, 124, 126), .40, .55, .3), 'red': (g(170, 34, 26), .45, 0, 1),
    'lensg': (g(120, 214, 60), .08, 0, 0), 'lensc': (g(40, 176, 196), .08, 0, 0), 'glass': (g(26, 34, 52), .07, 0, 0), 'vio': (g(98, 54, 150), .10, 0, 0), 'lamp_y': (g(190, 62, 34), .10, 0, 0), 'blue': (g(56, 118, 146), .50, 0, 1), 'cream': (g(220, 202, 142), .42, 0, 0), 'brass': (g(132, 84, 36), .55, 0, 1), 'steel': (g(118, 115, 108), .42, .85, 0)})



C0 = tex.cull
def cull(v, f, occ):
    """Общий отсев лучами плюс проверка взглядом: грань, которую видно снаружи хотя бы с одной из 36 сторон, остаётся. Лучи теряют листы, лежащие вплотную к соседним."""
    import ras; k = C0(v, f, occ); n = len(f); V_ = np.concatenate([v] + [a for a, _ in occ]).astype('f8'); F_ = np.concatenate([f] + [b + len(v) + sum(len(a) for a, _ in occ[:i]) for i, (_, b) in enumerate(occ)]).astype('i8'); fn = np.cross(V_[f[:, 1]] - V_[f[:, 0]], V_[f[:, 2]] - V_[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]; P = v[f].reshape(-1, 3); c = (P.min(0) + P.max(0)) / 2; r = np.linalg.norm(P - c, axis=1).max() * 1.02; S = 1200; add = np.zeros(n, bool)
    for j in range(36):
        h = 1 - 2 * (j + .5) / 36; q = math.sqrt(1 - h * h); d = np.array((q * math.cos(j * 2.39996), q * math.sin(j * 2.39996), h)); u = np.cross(d, (0, 0, 1.)); u /= np.linalg.norm(u); w = np.cross(u, d); Q = V_ - c; ib = np.full((S, S), -1, np.int64); ras.zbuf(np.stack((Q @ u * S / 2 / r + S / 2, Q @ w * S / 2 / r + S / 2, 50. - Q @ d), 1), F_, S, S, np.zeros((S, S)), ib, np.zeros((S, S, 3))); g, m = np.unique(ib[(ib >= 0) & (ib < n)], return_counts=True); add[g[(m > 5) & (fn[g] @ d > .05)]] = True
    print(A, 'возвращено видимых граней', int((add & ~k).sum()), flush=True); return k | add


tex.cull = cull


def make(lite):
    lib.PARTS.clear(); lib.LITE = lite; m = importlib.import_module('mshorad'); m.build(); unstack.fix(lib.PARTS); o = lib.finish(hi=not lite); W = {n: x.matrix_world.copy() for n, x in o.items()}; bpy.context.view_layer.update()
    for n, x in o.items(): b = n.replace('_hi', ''); x.parent = None; x.matrix_world = M.Translation(V(AWAY.get(b, (0, 0, 0))) + lib.PARTS[b].pivot)
    bpy.context.view_layer.update(); return o


def main():
    os.makedirs(sys.argv[3], exist_ok=True); o = make(False); hi = arrays([o[q] for k in NAMES for q in (k, k + '_hi') if q in o]); hi[4][:] = 0
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    o = make(True); mw = np.array([np.array(o[k].matrix_world) for k in NAMES]); tex.bake(NAMES, arrays([o[k] for k in NAMES]), hi, [arrays([o[k]]) for k in NEAR], mw)


if __name__ == '__main__': main()
