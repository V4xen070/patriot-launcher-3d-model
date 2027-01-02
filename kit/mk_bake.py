"""Развёртка и запекание одного атласа: python mk_bake.py <модуль> <атлас> <размер> <папка>
Игровая сетка чистится от невидимых граней; цвет, ORM (затенение, шероховатость, металл) и нормали снимаются с подробной сетки."""
import sys, os; MOD, A, SIZE, OUT = sys.argv[1:5]; sys.argv[1:] = [A, SIZE, OUT]
from mk import *
import tex, unstack, ras, numpy as np, importlib
m = importlib.import_module(MOD); NAMES, NEAR, *KIND = m.ATLAS[A]; tex.K = KIND[0] if KIND else 'cab'
tex.A = A; tex.LT = True; tex.N63 = tex.N85 = tex.GREY = tex.WRAP = tex.CAMO = False; tex.VAR = ''; tex.ART = None; tex.SOLID = bool(NEAR); tex.CUTS = lambda names: [[i] for i in range(len(names))]
tex.MAT.update({k: (tex.g(*c), r, mt, p) for k, (c, r, mt, p) in m.MAT.items()})
for z in ZONES: tex.MAT.setdefault(z, tex.MAT['paint'])
rays = tex.cull


def cull(v, f, occ):
    """Грань остаётся, если наружу выходит луч или её видно с одной из 36 сторон."""
    k = rays(v, f, occ); n = len(f); V_ = np.concatenate([v] + [a for a, _ in occ]).astype('f8'); F_ = np.concatenate([f] + [b + len(v) + sum(len(a) for a, _ in occ[:i]) for i, (_, b) in enumerate(occ)]).astype('i8')
    fn = np.cross(V_[f[:, 1]] - V_[f[:, 0]], V_[f[:, 2]] - V_[f[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]; P = v[f].reshape(-1, 3); c = (P.min(0) + P.max(0)) / 2; r = np.linalg.norm(P - c, axis=1).max() * 1.02; S = 1200; add = np.zeros(n, bool); Q = V_ - c
    for j in range(36):
        h = 1 - 2 * (j + .5) / 36; q = math.sqrt(1 - h * h); d = np.array((q * math.cos(j * 2.39996), q * math.sin(j * 2.39996), h)); u = np.cross(d, (0, 0, 1.)); u /= np.linalg.norm(u); w = np.cross(u, d); ib = np.full((S, S), -1, np.int64)
        ras.zbuf(np.stack((Q @ u * S / 2 / r + S / 2, Q @ w * S / 2 / r + S / 2, 50. - Q @ d), 1), F_, S, S, np.zeros((S, S)), ib, np.zeros((S, S, 3))); g, cnt = np.unique(ib[(ib >= 0) & (ib < n)], return_counts=True); add[g[(cnt > 5) & (fn[g] @ d > .05)]] = True
    return k | add


tex.cull = cull


def parts(lite):
    """Детали стоят порознь по AWAY: подвижные не оставляют тень на соседях."""
    lib.PARTS.clear(); lib.LITE = lite; m.build(); unstack.fix(lib.PARTS); o = lib.finish(hi=not lite); bpy.context.view_layer.update()
    for n, x in o.items(): b = n.replace('_hi', ''); x.parent = None; x.matrix_world = M.Translation(V(m.AWAY.get(b, (0, 0, 0))) + lib.PARTS[b].pivot)
    bpy.context.view_layer.update(); return o


os.makedirs(OUT, exist_ok=True); o = parts(False); hi = tex.arrays([o[q] for k in NAMES for q in (k, k + '_hi') if q in o]); hi[4][:] = 0
for x in list(bpy.data.objects): bpy.data.objects.remove(x)
o = parts(True); mw = np.array([np.array(o[k].matrix_world) for k in NAMES]); tex.bake(NAMES, tex.arrays([o[k] for k in NAMES]), hi, [tex.arrays([o[k]]) for k in NEAR], mw)
