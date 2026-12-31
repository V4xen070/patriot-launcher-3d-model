"""Разводит детали, у которых грани лежат точно в одной плоскости: unstack.fix(lib.PARTS) перед lib.finish().
Такие грани мерцают в игре и чернеют при запекании. Меньшая деталь выдвигается наружу на STEP, на вид это незаметно."""
import numpy as np
STEP = .0012


def _parts(bm):
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update(); bm.faces.index_update(); c = [-1] * len(bm.verts); n = 0
    for v in bm.verts:
        if c[v.index] >= 0: continue
        st = [v]; c[v.index] = n
        while st:
            for e in st.pop().link_edges:
                for q in e.verts:
                    if c[q.index] < 0: c[q.index] = n; st.append(q)
        n += 1
    return np.array(c), n


def _pass(bm, shift):
    C, n = _parts(bm); tr = bm.calc_loop_triangles(); T = np.array([[l.vert.co[:] for l in t] for t in tr]); fi = np.array([t[0].face.index for t in tr]); cc = np.array([C[t[0].vert.index] for t in tr]); g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(g, axis=1) / 2; g /= np.maximum(2 * a, 1e-12)[:, None]; d = (g * T[:, 0]).sum(1); size = np.bincount(cc, a, n); key = {}; mv = {}
    for i in np.nonzero(a > 5e-6)[0]:
        for s in (0, 1): key.setdefault((*(np.round(g[i], 2) + 0.), int(np.floor(d[i] / .0008 + s / 2)), s), []).append(i)
    for L in key.values():
        L = np.array(L)
        if len(set(cc[L])) < 2: continue
        k = g[L[0]]; u = np.cross(k, (0, 0, 1) if abs(k[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(k, u); P = np.stack((T[L] @ u, T[L] @ w), -1); lo, hi = P.min(1), P.max(1); E = np.roll(P, -1, 1) - P
        for i in range(len(L)):
            m = (cc[L] != cc[L[i]]) & (np.abs(d[L] - d[L[i]]) < 4e-4) & (g[L] @ g[L[i]] > .9995) & (lo < hi[i] - 2e-4).all(1) & (hi > lo[i] + 2e-4).all(1)
            for j in np.nonzero(m)[0]:           # треугольники пересекаются, если ни одна из шести сторон их не разделяет
                sep = False
                for A, B, e in ((P[i], P[j], E[i]), (P[j], P[i], E[j])):
                    for q in range(3): nn = np.array((e[q][1], -e[q][0])) / (np.linalg.norm(e[q]) + 1e-12); sep |= ((B - A[q]) @ nn).min() > -2e-4
                if sep: continue
                x, y = L[i], L[j]; s = x if (size[cc[x]], cc[x]) < (size[cc[y]], cc[y]) else y; mv[fi[s]] = g[s]
    move = {}
    for f, k in mv.items():
        for v in bm.faces[f].verts: move.setdefault(v.index, []).append(k)
    for i, K in move.items():
        U = []; [U.append(k) for k in K if not any(k @ q > .98 for q in U)]; shift[0] += 1; bm.verts[i].co += type(bm.verts[i].co)(sum(U) * STEP)
    return len(mv)


def fix(parts, passes=4):
    for p in parts.values():
        if not p.lo.faces: continue
        k = [0]; c = []
        for _ in range(passes):
            c.append(_pass(p.lo, k))
            if not c[-1]: break
        if c[0]: print('разведено', p.name, *c, flush=True)
