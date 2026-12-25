"""Свободно висящие цепи не задевают контейнеры, пусковую и грузовик: python check_chains.py <pac2|pac3>. Все кадры, где цепи свободны."""
import sys, os, numpy as np, bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import clips_reload as C
CA = os.environ.get('RELOAD_CACHE', os.path.join(HERE, '..', 'cache')); kind = sys.argv[1]; k = C.full(kind); Z = np.load(os.path.join(CA, f'{kind}_lite.npz'), allow_pickle=True); A = Z['M']; names = [str(n) for n in Z['names']]; bpy.ops.wm.open_mainfile(filepath=os.path.join(CA, f'{kind}_lite.blend')); D = bpy.data.objects
def geo(n): me = D[n].data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); return v.reshape(-1, 3), [tuple(p.vertices) for p in me.polygons]
i0, i1 = names.index('M985_Spreader'), names.index('M985_Spreader_Free'); v, f = geo('M985_Spreader_Free'); free = np.nonzero((k['beam'] > .5) & (k['taut'] < .5))[0]
box = [n for n in names if n.startswith(('Old_', 'New_'))]; T = {n: BVHTree.FromPolygons(*map(lambda q: q.tolist() if hasattr(q, 'tolist') else q, geo(n))) for n in box}; P, F, own, m = [], [], [], 0
for i, n in enumerate(names):
    if n in box or n.startswith(('M985_', 'GMT_Crane', 'Launcher_Cables_On', 'Launcher_PAC3_Cables_On')) or np.ptp(A[300:3000, i], axis=0).max() > 1e-4: continue
    a, b = geo(n); M = A[900, i]
    if np.abs(M[:3, :3]).max() < 1e-6: continue
    P.append(a @ M[:3, :3].T + M[:3, 3]); F += [tuple(q + m for q in p) for p in b]; own += [n] * len(b); m += len(a)
S = BVHTree.FromPolygons(np.concatenate(P).tolist(), F); hit = {}
for fr in free:
    M = A[fr, i1] if np.abs(A[fr, i1, :3, :3]).max() > 0 else A[fr, i0]; w = v @ M[:3, :3].T + M[:3, 3]; B = BVHTree.FromPolygons(w.tolist(), f)
    for _, q in B.overlap(S): hit.setdefault(own[q], set()).add(int(fr))
    for n in box:
        N = A[fr, names.index(n)]
        if np.linalg.norm(N[:3, 3] - M[:3, 3]) > 4.5: continue
        R = N[:3, :3]; l = (w - N[:3, 3]) @ R      # в осях контейнера
        if BVHTree.FromPolygons(l.tolist(), f).overlap(T[n]): hit.setdefault(n, set()).add(int(fr))
print(kind, 'кадров со свободными цепями', len(free), 'ОК' if not hit else 'ЕСТЬ КАСАНИЯ', {n: (min(s), max(s), len(s)) for n, s in hit.items()})
