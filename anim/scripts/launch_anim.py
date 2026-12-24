"""Движение деталей при пуске: ракета, лепестки и обломки крышек, камни. Чистый numpy, без Blender.
Одни и те же траектории идут в ролик, в .blend и в GLB."""
import math, numpy as np
from common import *
from smoke_sim import AX, UP, CANS, BLOCKS, REAR_X, can_point, WIND, ground_hit

HZ = 480; G = 9.81; MISSILE = 'Missile_PAC3' if PAC3 else 'Missile_PAC2'
LX, LY, LZ = -AX, np.cross(UP, -AX), UP; CANR = np.column_stack((LX, LY, LZ))        # оси контейнера в мире


def q_mul(a, b):
    w, x, y, z = a.T; W, X, Y, Z = b.T
    return np.column_stack((w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W))


def q_rot(ax, an): an = np.asarray(an, float)[:, None] / 2; return np.hstack((np.cos(an), np.sin(an) * ax))


def q_mat(q):
    w, x, y, z = q.T
    return np.stack((np.stack((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)), -1), np.stack((2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)), -1), np.stack((2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)), -1)), -2)


def mat_q(M):
    from scipy.spatial.transform import Rotation as R
    x, y, z, w = R.from_matrix(M).as_quat(); return np.array((w, x, y, z))


BOXES = [(-1.25, 1.25, 1.3, 9.2, .0, 1.75), (-.95, .95, -1.8, 0., 1.9, 3.6), (-1.25, 1.25, -8.7, -7.1, .4, 2.9), (-1.25, 1.25, -7.1, 1.4, .4, 1.9)]


def parts_pac2(can, g, r, names, add, qc, W):
    """Крышка рвётся на лепестки, клочья и камни."""
    for n in names:
        if ':' in n or not n.startswith(('Cover_P', 'RearCover_P')): continue
        front = n.startswith('Cover'); home = g[n + ':home']; d = g[n + ':dir']; dw = CANR[:, 1] * d[0] + CANR[:, 2] * d[1]; root = bool(g[n + ':root']) if n + ':root' in g else False; small = not root
        if front:
            if root:     # лепесток: ракета отгибает, вспышка отрывает
                tr = T_TAIL + r.uniform(.004, .05); v = AX * r.uniform(9, 26) + dw * r.uniform(13, 27) + r.normal(0, 3, 3); kind = 'petal'
            else: tr = T_NOSE + r.uniform(-.004, .008); v = AX * r.uniform(9, 15) + dw * r.uniform(4, 9) + r.normal(0, 1.5, 3); kind = 'free'
        else: tr = r.uniform(.004, .018); v = -AX * r.uniform(38, 75) + dw * r.uniform(4, 16) + r.normal(0, 4, 3); kind = 'free'
        ar = float(g[n + ':area']) if n + ':area' in g else .02
        add(mesh=n, scale=1., tr=tr, p=W(home), q=qc.copy(), v=v, w=r.normal(0, 1, 3) * r.uniform(9, 26), drag=r.uniform(.022, .045), kind=kind, home=home, hinge=g[n + ':hinge'] if root else None, dir=d, side=-1 if front else 1, curl=r.uniform(.6, 1.), open=r.uniform(.8, 1.05), born=0.)
    front, hit = can_point(can, COVER_X - .3), ground_hit(can)
    for i in range(110):          # клочья и мелкие куски из огненного шара
        s = r.uniform(.6, 1.5) if i < 85 else r.uniform(1.6, 2.6); d = r.normal(size=3); d /= np.linalg.norm(d); d = d + AX * .25 + np.array((0, 0, .22)); d /= np.linalg.norm(d); t = T_TAIL + r.uniform(.0, .12)
        add(mesh=f'Chip_{r.integers(1, 9)}', scale=s, tr=t, p=front + d * r.uniform(.2, .7), q=(lambda q: q / np.linalg.norm(q))(r.normal(size=4)), v=d * r.uniform(12, 36), w=r.normal(0, 1, 3) * r.uniform(8, 30), drag=r.uniform(.03, .09), kind='free', born=t, curl=0.)
    for i in range(170):          # камни и комья из-под струи
        s = .025 + .11 * r.random() ** 3.2; a = r.normal(0, .75); e = abs(r.normal(0, .42)) + .06; t = .02 + .42 * r.random() ** 1.6; sp = r.uniform(7, 30) * (1 - .45 * s / .13); y = r.uniform(-.8, 3.2)
        add(mesh=f'Rock_{r.integers(1, 7)}', scale=s, tr=t, p=np.array((hit[0] + r.normal(0, .5), hit[1] + y, .02)), q=(lambda q: q / np.linalg.norm(q))(r.normal(size=4)), v=np.array((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * sp, w=r.normal(0, 1, 3) * r.uniform(5, 25), drag=.012 / max(s * 10, .3), kind='free', born=t, curl=0.)


def parts_pac3(can, g, r, names, add, qc, W):
    """Числа сняты с замедленного плана DVIDS 782607. Крышка целая: +0,022 с, 11 м/с, на 15 градусов ниже оси, пол-оборота за 0,073 с. Колодки: 4 у торца на +0,21 с и 4 на +0,31 с, со скоростью ракеты в этот момент, вбок 4 м/с."""
    k = can % 10; w = lambda v: CANR @ np.asarray(v, float)
    d = AX * math.cos(math.radians(15)) - UP * math.sin(math.radians(15)); add(mesh=f'Cover_Piece_{k:02d}', scale=1., tr=T_OPEN, p=W((COVER_X, 0, 0)), q=qc.copy(), v=d * 11.4, w=UP * 43. * r.uniform(.9, 1.1) + r.normal(0, 3., 3), drag=.13, kind='free', born=0., curl=0.)
    # задняя крышка: на видео её закрывает огонь. Принято, что она такая же целая
    add(mesh=f'RearCover_Piece_{k:02d}', scale=1., tr=.004, p=W((2.668, 0, 0)), q=qc.copy(), v=-AX * 34. + r.normal(0, 2., 3), w=r.normal(0, 1, 3) * 14., drag=.05, kind='free', born=0., curl=0.)
    for x, t in ((.395, None), (.90, None)):      # доля длины ракеты, где сидят колодки; отпускает их срез трубы
        s = NOSE_X0 - COVER_X + x * MISSILE_LEN; t = t_of_travel(s)
        for i in range(4):
            a = math.radians(45 + 90 * i); o = CANR[:, 1] * math.cos(a) + CANR[:, 2] * math.sin(a); add(mesh='Block_1', scale=1., tr=t, p=W((COVER_X, 0, 0)) + o * (MISSILE_R + .06), q=mat_q(np.column_stack((LX, np.cross(o, LX), o))), v=AX * float(speed(t)) * r.uniform(.90, 1.) + o * r.uniform(3.6, 4.6), w=r.normal(0, 1, 3) * 9., drag=.035, kind='free', born=t, curl=0.)
    front, hit = can_point(can, COVER_X - .3), ground_hit(can)
    for i in range(46):           # мелкие тёмные крошки у торца, видны на фото 6741999
        d = r.normal(size=3); d /= np.linalg.norm(d); d = d + AX * .3 + np.array((0, 0, .25)); d /= np.linalg.norm(d); t = T_TAIL + r.uniform(-.02, .10); add(mesh=f'Chip_{r.integers(1, 7)}', scale=r.uniform(.7, 1.6), tr=t, p=front + d * r.uniform(.15, .5), q=(lambda q: q / np.linalg.norm(q))(r.normal(size=4)), v=d * r.uniform(9, 28), w=r.normal(0, 1, 3) * r.uniform(8, 30), drag=r.uniform(.04, .10), kind='free', born=t, curl=0.)
    for i in range(150):          # камни и комья из-под струи
        s = .022 + .09 * r.random() ** 3.2; a = r.normal(0, .75); e = abs(r.normal(0, .42)) + .06; t = .02 + .36 * r.random() ** 1.6; sp = r.uniform(7, 28) * (1 - .45 * s / .13); y = r.uniform(-.8, 3.2)
        add(mesh=f'Rock_{r.integers(1, 7)}', scale=s, tr=t, p=np.array((hit[0] + r.normal(0, .5), hit[1] + y, .02)), q=(lambda q: q / np.linalg.norm(q))(r.normal(size=4)), v=np.array((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * sp, w=r.normal(0, 1, 3) * r.uniform(5, 25), drag=.012 / max(s * 10, .3), kind='free', born=t, curl=0.)


def build(can=1, dur=6.0, geo=None, seed=4):
    """Возвращает список экземпляров: имя сетки, масштаб, t0 появления, позиции и кватернионы на сетке HZ, завиток."""
    g = np.load(os.path.join(CACHE, 'geo.npz')) if geo is None else geo; r = np.random.default_rng(seed + can); names = [str(n) for n in g['names']]; nt = int(dur * HZ) + 1; T = np.arange(nt) / HZ
    I = []; add = lambda **k: (I.append(k), len(I) - 1)[1]; qc = mat_q(CANR); o0 = np.array(CANS[can]); W = lambda p: o0 + CANR @ np.asarray(p, float)
    (parts_pac3 if PAC3 else parts_pac2)(can, g, r, names, add, qc, W)
    n = len(I); P = np.array([a['p'] for a in I]); Q = np.array([a['q'] for a in I]); V = np.array([a['v'] for a in I]); w = np.array([a['w'] for a in I]); tr = np.array([a['tr'] for a in I]); dr = np.array([a['drag'] for a in I]); sc = np.array([a['scale'] for a in I]); cu = np.array([a['curl'] for a in I])
    H = np.zeros((n, 26, 3))      # опорные точки для точного касания земли
    for i, a in enumerate(I):
        q = g[a['mesh'] + ':C'] * a['scale'] if a['mesh'].startswith(('Cover', 'Rear')) else g[a['mesh'] + ':P'] * a['scale']; D = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float); H[i] = q[np.argmax(D @ q.T, 1)]; a['r'] = float(np.linalg.norm(q, axis=1).max())
    PP, QQ = np.zeros((n, nt, 3), np.float32), np.zeros((n, nt, 4), np.float32); TH = np.zeros((n, nt), np.float32); wind = np.array(WIND); rest = np.zeros(n, bool); e_ = r.uniform(.15, .38, n); wob = r.uniform(0, 6.28, n); dt = 1 / HZ; pet = [i for i, a in enumerate(I) if a['kind'] == 'petal']; prev = {}
    for k in range(nt):
        t = T[k]; fly = (t >= tr) & ~rest
        for i in pet:             # до отрыва: поворот вокруг линии сгиба
            a = I[i]
            if t >= tr[i]: continue
            s = float(travel(t)) + NOSE_X0 - 0.; pen = -(COVER_X) + NOSE_X0; pen = float(travel(t)) - (NOSE_X0 - COVER_X); rad = float(missile_radius(max(pen, 0.))) if pen > 0 else 0.; L = np.linalg.norm(np.array(a['home'][1:]) - a['hinge']) * 2; hr = np.linalg.norm(np.array(a['hinge']) - (0, AXIS_Z)); gap = max(hr - rad, .01)
            th = 0. if pen <= 0 else math.radians(min(96., 100 * min(1., (rad / MISSILE_R) ** .8) * a['open'])) * (1 + .07 * math.sin(150 * (t - T_NOSE) + wob[i]) * math.exp(-9 * (t - T_NOSE)))
            ax = np.cross((-1., 0, 0), (0, *a['dir'])); h = np.array((COVER_X, *a['hinge'])); c = np.cos(th); R = np.eye(3) * c + np.sin(th) * np.array(((0, -ax[2], ax[1]), (ax[2], 0, -ax[0]), (-ax[1], ax[0], 0))) + (1 - c) * np.outer(ax, ax)
            pw = W(h + R @ (np.array(a['home']) - h)); P[i] = pw; Q[i] = mat_q(CANR @ R)
            if TH[i, k - 1] == 0 and th == 0: TH[i, k] = 0
            else: TH[i, k] = min(.35, th * .3)
        PP[:, k], QQ[:, k] = P, Q; f = fly
        if k: TH[:, k] = np.where(t >= tr, np.minimum(cu, TH[:, k - 1] + dt * 7), TH[:, k])
        if f.any():
            rel = V - wind; sp = np.linalg.norm(rel, axis=1, keepdims=True); A = -dr[:, None] * sp * rel; A[:, 2] -= G; V[f] += A[f] * dt; P[f] += V[f] * dt; an = np.linalg.norm(w, axis=1); Q[f] = q_mul(q_rot(w / (an[:, None] + 1e-9), an * dt), Q)[f]; Q /= np.linalg.norm(Q, axis=1, keepdims=True); w[f] *= 1 - .25 * dt
            for b in BOXES:       # машина: отталкивание от ближайшей грани
                ins = f & (P[:, 0] > b[0]) & (P[:, 0] < b[1]) & (P[:, 1] > b[2]) & (P[:, 1] < b[3]) & (P[:, 2] > b[4]) & (P[:, 2] < b[5])
                for i in np.nonzero(ins)[0]:
                    ds = [P[i, 0] - b[0], b[1] - P[i, 0], P[i, 1] - b[2], b[3] - P[i, 1], 9, b[5] - P[i, 2]]; m = int(np.argmin(ds)); c = m // 2; P[i, c] = b[m] + (.01 if m % 2 else -.01); V[i, c] *= -.3; V[i] *= .7; w[i] *= .6
            C = np.einsum('nij,nkj->nki', q_mat(Q), H)[..., 2]; low = C.min(1) + P[:, 2]; c = f & (low < 0); P[c, 2] -= low[c]
            hitv = c & (V[:, 2] < -.5); V[hitv, 2] *= -e_[hitv]; V[hitv, :2] *= .68; w[hitv] = w[hitv] * .55 + np.column_stack((-V[hitv, 1], V[hitv, 0], np.zeros(hitv.sum()))) * 1.5
            slow = c & ~hitv; V[slow, 2] = np.maximum(V[slow, 2], 0); V[slow, :2] *= 1 - 7 * dt; w[slow] *= 1 - 9 * dt
            # укладывание плашмя
            i0 = np.argmin(np.einsum('nij,nkj->nki', q_mat(Q), H)[..., 2], 1); 
            for i in np.nonzero(slow)[0]:
                lev = q_mat(Q[i:i + 1])[0] @ H[i, i0[i]]; tq = np.cross(lev, (0, 0, 1.)); w[i] += tq / (I[i]['r'] ** 2 + 1e-4) * G * dt * .8
                if np.linalg.norm(V[i]) < .12 and np.linalg.norm(w[i]) < .5: rest[i] = True
    for i in pet:                 # хвост вышел, а вспышка ещё не оторвала: лепесток остаётся отогнутым и за 0,06 с переходит в полёт
        kr = int(np.argmax(T >= tr[i])); kb = min(int(T_TAIL * HZ) - 2, kr - 1); u = np.clip(1 - (T[kr:] - T[kr]) / .06, 0, 1); u = (u * u * (3 - 2 * u))[:, None].astype(np.float32); q0 = QQ[i, kb].copy(); PP[i, kr:] += (PP[i, kb] - PP[i, kr]) * u
        q = QQ[i, kr:]; q = q * np.where(q @ q0 < 0, -1, 1)[:, None]; q = q * (1 - u) + q0 * u; QQ[i, kr:] = q / np.linalg.norm(q, axis=1, keepdims=True); TH[i, kr:] = np.maximum(TH[i, kr:], TH[i, kb]); PP[i, kb:kr], QQ[i, kb:kr], TH[i, kb:kr] = PP[i, kb], q0, TH[i, kb]
    for i, a in enumerate(I): a.update(P=PP[i], Q=QQ[i], curl_t=TH[i]); a['n'] = i
    m = np.column_stack([can_point(can, 0.) + AX * 0 for _ in range(1)]).T; tv = travel(T); MP = can_point(can, NOSE_X0 + MISSILE_LEN / 2) + tv[:, None] * AX
    I.insert(0, dict(mesh=MISSILE, scale=1., P=MP.astype(np.float32), Q=np.tile(qc, (nt, 1)).astype(np.float32), curl_t=np.zeros(nt, np.float32), born=0., tr=0., kind='missile', r=3.))
    return I


def at(a, t):
    """Положение, матрица поворота и завиток экземпляра a в момент t."""
    k = min(max(t * HZ, 0.), len(a['P']) - 1.001); i = int(k); f = k - i; q0, q1 = a['Q'][i], a['Q'][i + 1]; q = q0 * (1 - f) + (q1 if q0 @ q1 > 0 else -q1) * f; q = q / np.linalg.norm(q)
    return a['P'][i] * (1 - f) + a['P'][i + 1] * f, q_mat(q[None])[0], a['curl_t'][i] * (1 - f) + a['curl_t'][i + 1] * f


if __name__ == '__main__':
    import time; t = time.time(); I = build(); print(len(I), 'объектов', f'{time.time() - t:.1f}s')
    P = np.array([a['P'] for a in I[1:]]); print('max |p|', np.abs(P).max((0, 1)), 'на земле в конце', (P[:, -1, 2] < .2).sum(), 'мин z', P[..., 2].min())
