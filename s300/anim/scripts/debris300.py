"""Движение деталей при пуске С-300: ракета, осколки крышки, комья земли. Одни и те же траектории идут в ролик и в GLB."""
from k300 import *
from launch_anim import q_mul, q_rot, q_mat, mat_q, at, HZ
BOXES = BOXES if 'BOXES' in globals() else [(-5.4, 6.4, -1.55, 1.55, .5, 1.7), (3.9, 6.4, -1.7, 1.8, .9, 3.15), (1.8, 3.9, -1.6, 1.6, .6, 4.3), (-7.45, -5.35, -1.6, 1.6, 0., Z_TOP)]
RT = np.array(((0., 0, -1), (0, 1, 0), (1, 0, 0)))      # оси трубы (X к крышке) -> мир


def missile_rot(t):
    """Матрицы ракеты: нос смотрит в -X сетки. Наклон вокруг горизонтальной оси, без вращения по крену."""
    th = np.interp(np.atleast_1d(t), _T, _TH); k = np.cross((0., 0, 1), _AZ); K = np.array(((0, -k[2], k[1]), (k[2], 0, -k[0]), (-k[1], k[0], 0))); R0 = np.column_stack(((0., 0, -1), (0, 1, 0), (1, 0, 0))); return np.array([(np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K) @ R0 for a in th])


from k300 import _T, _TH, _AZ


def fins(I, can, T, R):
    """Складные половины килей едут вместе с ракетой и раскрываются на выходе из трубы."""
    P0 = center(can, T); f = fin_angle(T); C, S = np.cos(f), np.sin(f); Z, O = np.zeros_like(f), np.ones_like(f); X = np.stack((np.stack((O, Z, Z), -1), np.stack((Z, C, -S), -1), np.stack((Z, S, C), -1)), 1); M = R @ X; q = np.array([mat_q(m) for m in M[::8]]); k = np.arange(len(T)) // 8
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] *= -1
    Q = np.stack([np.interp(T, T[::8], q[:, c]) for c in range(4)], -1); Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    for n in range(4): a = math.radians(45 + 90 * n); h = np.array((X_HINGE - MISSILE_LEN / 2, R_HINGE * math.cos(a), R_HINGE * math.sin(a))); I.insert(1 + n, dict(mesh=f'Missile_Fin_{n + 1}', scale=1., P=(P0 + R @ h).astype(np.float32), Q=Q.astype(np.float32), curl_t=np.zeros(len(T), np.float32), born=0., tr=0., kind='missile', r=.4))


def pieces(can, g, names, r):
    """Осколки, крошка и комья: откуда, куда и когда. Своя машина может подставить свою функцию."""
    o = np.array((*TUBES[can], .01)); W = lambda p: o + RT @ np.asarray(p, float); qc = mat_q(RT); I = []; add = lambda **k: I.append(k); rq = lambda: (lambda q: q / np.linalg.norm(q))(r.normal(size=4))
    for n in names:                               # крышка: середина летит вверх до 36 м/с, края больше вбок
        if ':' in n or not n.startswith('Cap_Piece'): continue
        h = g[n + ':home']; p = W(h); d = np.append(p[:2] - o[:2], 0); rr = np.linalg.norm(d); d = d / max(rr, 1e-3); k = min(rr / .42, 1.); late = r.random() < .15
        v = np.array((0, 0, 35. * (1 - .62 * k) + r.normal(0, 4.))) + d * (2. + 12. * k) * r.uniform(.6, 1.3) + np.append(r.normal(0, 1.6, 2), 0); v[2] = max(v[2], 5.); add(mesh=n, scale=1., tr=T_OPEN + (r.uniform(.03, .07) if late else r.uniform(0, .006)), p=p, q=qc.copy(), v=v * (.45 if late else 1), w=r.normal(0, 1, 3) * r.uniform(7, 20), drag=r.uniform(.012, .030), kind='free', born=0.)
    top = mouth(can, .08)
    for i in range(70):
        a = r.uniform(0, 6.283); q = r.uniform(0, .42); e = np.array((math.cos(a), math.sin(a), 0)); t = T_OPEN + r.uniform(0, .02); add(mesh=f'Chip_{r.integers(1, 9)}', scale=r.uniform(.5, 1.5), tr=t, p=top + e * q, q=rq(), v=e * r.uniform(2, 17) + np.array((0, 0, r.uniform(6, 38))), w=r.normal(0, 1, 3) * r.uniform(8, 30), drag=r.uniform(.04, .10), kind='free', born=t)
    for i in range(190):                          # комья и камни из-под струи
        s = .022 + .11 * r.random() ** 3.4; a = r.uniform(0, 6.283); e = abs(r.normal(0, .40)) + .08; t = T_IGN + .10 + .34 * r.random() ** 1.5; sp = r.uniform(7, 30) * (1 - .45 * s / .13); q = r.uniform(.9, 3.2); add(mesh=f'Rock_{r.integers(1, 7)}', scale=s, tr=t, p=np.array((o[0] - .3 + q * math.cos(a) * 1.1, q * math.sin(a), .03)), q=rq(), v=np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * sp, w=r.normal(0, 1, 3) * r.uniform(5, 25), drag=.012 / max(s * 10, .3), kind='free', born=t)
    return I


def build(can=1, dur=6.2, geo=None, seed=4):
    g = np.load(os.path.join(CACHE, 'geo.npz')) if geo is None else geo; r = np.random.default_rng(seed + can); names = [str(n) for n in g['names']]; nt = int(dur * HZ) + 1; T = np.arange(nt) / HZ; I = pieces(can, g, names, r)
    n = len(I); A = lambda k: np.array([a[k] for a in I], float); P, Q, V, w, tr, dr = (A(k) for k in ('p', 'q', 'v', 'w', 'tr', 'drag')); H = np.zeros((n, 26, 3)); D = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float)
    for i, a in enumerate(I): q = g[a['mesh'] + ':P'] * a['scale']; H[i] = q[np.argmax(D @ q.T, 1)]; a['r'] = float(np.linalg.norm(q, axis=1).max())
    PP, QQ = np.zeros((n, nt, 3), np.float32), np.zeros((n, nt, 4), np.float32); wind = np.array(WIND); rest = np.zeros(n, bool); e_ = r.uniform(.12, .32, n); dt = 1 / HZ; rad = np.array([a['r'] for a in I])
    for k in range(nt):
        PP[:, k], QQ[:, k] = P, Q; f = (T[k] >= tr) & ~rest
        if not f.any(): continue
        rel = V - wind; sp = np.linalg.norm(rel, axis=1, keepdims=True); ac = -dr[:, None] * sp * rel; ac[:, 2] -= G; V[f] += ac[f] * dt; P[f] += V[f] * dt; an = np.linalg.norm(w, axis=1); Q[f] = q_mul(q_rot(w / (an[:, None] + 1e-9), an * dt), Q)[f]; Q /= np.linalg.norm(Q, axis=1, keepdims=True); w[f] *= 1 - .25 * dt
        for b in BOXES[:4 if T[k] > T_OPEN + .35 else 3]:
            for i in np.nonzero(f & (P[:, 0] > b[0]) & (P[:, 0] < b[1]) & (P[:, 1] > b[2]) & (P[:, 1] < b[3]) & (P[:, 2] > b[4]) & (P[:, 2] < b[5]))[0]: ds = [P[i, 0] - b[0], b[1] - P[i, 0], P[i, 1] - b[2], b[3] - P[i, 1], 9, b[5] - P[i, 2]]; m = int(np.argmin(ds)); c = m // 2; P[i, c] = b[m] + (.01 if m % 2 else -.01); V[i, c] *= -.3; V[i] *= .7; w[i] *= .6
        lo = f & (P[:, 2] < rad)
        if not lo.any(): continue
        ix = np.nonzero(lo)[0]; C = np.einsum('nij,nkj->nki', q_mat(Q[ix]), H[ix])[..., 2]; low = C.min(1) + P[ix, 2]; c = ix[low < 0]; P[c, 2] -= low[low < 0]; hit = c[V[c, 2] < -.5]; V[hit, 2] *= -e_[hit]; V[hit, :2] *= .62; w[hit] = w[hit] * .5 + np.column_stack((-V[hit, 1], V[hit, 0], np.zeros(len(hit)))) * 1.5
        sl = np.setdiff1d(c, hit); V[sl, 2] = np.maximum(V[sl, 2], 0); V[sl, :2] *= 1 - 8 * dt; w[sl] *= 1 - 9 * dt
        for i in sl:
            R = q_mat(Q[i:i + 1])[0]; lev = R @ H[i, np.argmin((R @ H[i].T)[2])]; w[i] += np.cross(lev, (0, 0, 1.)) / (rad[i] ** 2 + 1e-4) * G * dt * .8
            if np.linalg.norm(V[i]) < .12 and np.linalg.norm(w[i]) < .5: rest[i] = True
    for i, a in enumerate(I): a.update(P=PP[i], Q=QQ[i], curl_t=np.zeros(nt, np.float32), n=i)
    R = missile_rot(T); I.insert(0, dict(mesh=MISSILE, scale=1., P=center(can, T).astype(np.float32), Q=np.array([mat_q(m) for m in R], np.float32), curl_t=np.zeros(nt, np.float32), born=0., tr=0., kind='missile', r=4.)); fins(I, can, T, R) if 'X_HINGE' in globals() else None; return I


if __name__ == '__main__':
    import time; t = time.time(); I = build(); P = np.array([a['P'] for a in I[5:]]); print(len(I), 'деталей', f'{time.time() - t:.1f} с', 'на земле в конце', int((P[:, -1, 2] < .2).sum()), 'ниже земли', round(float(P[..., 2].min()), 3)); c = P[:18]
    for q in (.06, .10, .14, .2): print(f'+{q - T_OPEN:.3f} с после разрыва: высота осколков над срезом', np.round(np.sort(c[:, int(q * HZ), 2] - Z_TOP)[[0, 5, 9, 14, 17]], 1), 'разлёт вбок', np.round(np.sort(np.hypot(c[:, int(q * HZ), 0] - TUBES[1][0], c[:, int(q * HZ), 1] - TUBES[1][1]))[[5, 9, 17]], 1))
