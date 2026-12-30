"""Что летит при пуске: ракета, лопнувшие хомуты (М), комья земли и камни из-под струи."""
from kisk import *
import debris300 as D
from debris300 import RT, HZ, q_mul, q_rot, mat_q, missile_rot


def pieces(can, g, names, r):
    o = np.array((*TUBES[can], 0.)); I = []; add = lambda **k: I.append(k); rq = lambda: (lambda q: q / np.linalg.norm(q))(r.normal(size=4)); q0 = mat_q(missile_rot(0.)[0])
    if MM:                                        # половины хомутов: до T_BAND едут на ракете, потом расходятся вперёд и назад, на видео 8 м/с, быстро теряют скорость
        v0 = float(speed300(T_BAND))
        for (j, k), u in BANDS.items():
            s = -1 if k == 'U' else 1; add(mesh=f'Band_{j}_{k}', scale=1., tr=T_BAND + .012 * (j == 1), p=tail(can, T_BAND) + (0, 0, u), q=q0.copy(), v=np.array((s * r.uniform(9.5, 11.5), r.uniform(-1.2, 1.2), v0 * r.uniform(.80, .95))), w=np.array((r.uniform(-1, 1), s * r.uniform(3.5, 6.5), r.uniform(-2, 2))), drag=.075, kind='free', born=0., u=u)
    n, t0 = (330, .05) if MM else (230, .06)
    for i in range(n):                            # комья и камни: струя бьёт в землю сразу за кормой
        s = .022 + (.12 if MM else .09) * r.random() ** 3.2; a = r.uniform(0, 6.283); e = abs(r.normal(0, .36)) + .07; t = t0 + (.55 if MM else .9) * r.random() ** 1.6; sp = r.uniform(7, 34 if MM else 26) * (1 - .45 * s / .14); q = r.uniform(.7, 2.8); add(mesh=f'Rock_{r.integers(1, 7)}', scale=s, tr=t, p=np.array((o[0] + q * math.cos(a), o[1] + q * math.sin(a), .03)), q=rq(), v=np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * sp, w=r.normal(0, 1, 3) * r.uniform(5, 25), drag=.012 / max(s * 10, .3), kind='free', born=t)
    return I


B0 = D.build
def build(can=1, dur=6.2, geo=None, seed=4):
    I = B0(can, dur, geo, seed); T = np.arange(I[0]['P'].shape[0]) / HZ; q0 = mat_q(missile_rot(0.)[0])
    for a in I:
        if a['mesh'].startswith('Band_'): k = T <= a['tr']; a['P'][k] = (tail(can, T[k]) + np.array((0, 0, a['u']))).astype(np.float32); a['Q'][k] = q0
    return I


D.pieces, D.build = pieces, build
if __name__ == '__main__':
    I = build(1, 4.); B = [a for a in I if a['mesh'].startswith('Band')]; print(len(I), 'деталей, ниже земли', round(min(float(a['P'][:, 2].min()) for a in I), 3))
    for t in (.2, .3, .4, .5, .6, .8, 1.2, 2., 3.): print(t, 'хвост', np.round(tail(1, t), 1), 'хомуты x', [round(float(a['P'][int(t * HZ), 0] - TUBES[1][0]), 1) for a in B], 'z', [round(float(a['P'][int(t * HZ), 2]), 1) for a in B])
