"""Сцена роликов С-400: та же степь, что у С-300, свои камеры, площадка и колея. Модуль scene300 после импорта отдаёт уже эти камеры."""
from k400 import *
import scene300 as S
from scene300 import *
S.CAMS.update({
    'hero': dict(loc=(19.5, 13.5, 1.4), tgt=(-1.2, 0, 4.5), lens=28, shift=0),
    'side': dict(loc=(.5, 72, 1.7), tgt=(.5, 0, 1.7), lens=40, shift=.222),
    'rts': dict(loc=(26, 34, 46), tgt=(-2.6, -1.2, 11.), lens=36, shift=0),
    'mid': dict(loc=(-24., 17., 1.6), tgt=(-5.4, 0, 9.0), lens=24, shift=0),            # пуск снизу с земли, как камера у пусковой в ролике Минобороны
    'drive': dict(loc=(29., 9.5, 1.7), tgt=(8.0, .6, 2.6), lens=42, shift=0),
    'pass': dict(loc=(13., 11., 1.2), tgt=(3.5, 0., 2.3), lens=26, shift=0),
    'turn': dict(loc=(34., 42., 2.2), tgt=(12.5, 8., 3.2), lens=43, shift=0),
    'turnrts': dict(loc=(56, 58, 52), tgt=(9.5, 8., 0.), lens=48, shift=0),
    'deploy': dict(loc=(-21, 17., 2.1), tgt=(-.6, 0, 3.9), lens=36, shift=0),
    'front': dict(loc=(20.5, 15.5, 2.6), tgt=(-.4, 0, 3.9), lens=38, shift=0),
    'rtsd': dict(loc=(23, 28, 33), tgt=(-.8, 0, 2.6), lens=46, shift=0),                # развёртывание глазами игрока
    'r_deploy': dict(loc=(17.5, 16.5, 2.2), tgt=(-1.0, 0, 4.7), lens=36, shift=0),
    'r_turn': dict(loc=(-14.5, 15., 4.4), tgt=(-.6, 0, 4.1), lens=32, shift=0),
    'r_close': dict(loc=(9.4, 6.2, 2.0), tgt=(.3, .2, 4.9), lens=33, shift=0),
    'r_top': dict(loc=(25, 23, 29), tgt=(-.8, 0, 2.6), lens=48, shift=0),
})
S.CAMS.update({'p_' + k: v for k, v in list(S.CAMS.items())})      # те же камеры для 51П6: кадры и фоны обеих пусковых не смешиваются
SCN.CAMS.clear(); SCN.CAMS.update(S.CAMS); CAMS = S.CAMS; XM = 3.85      # где стоит начало координат машины в клипах езды


def road():
    """Точки, по которым едут обе машины в клипах движения."""
    P = [np.column_stack((np.linspace(-60, 40, 200), np.zeros(200)))]
    for f, part, d in (('t2', 'T_Frame', (0, -5)), ('t2', 'Trailer', None), ('p51', 'Frame', (0, -4, -8))):
        z = np.load(os.path.join(CACHE, 'clips', f'{f}_drive_turn_left.npz')); M = z['M:' + part].astype(float)
        if d is None: r = np.load(os.path.join(CACHE, 'clips', f + '_rest.npz'))[part]; M = M @ np.linalg.inv(r); d = (-11.3,)
        P += [(M @ np.array((a, 0, 0, 1.)))[:, :2] + (XM, 0) for a in d]
    e = P[-1][-1]; P.append(np.column_stack((np.full(90, e[0]), np.linspace(e[1], 70, 90)))); return np.concatenate(P)


def soil_mask(n=2048, motion=False):
    """Где голая земля: пятна, колеи, площадка под машиной. 1 = земля."""
    x = np.linspace(-SPAN, SPAN, n); X, Y = np.meshgrid(x, x, indexing='ij'); a = fbm2((n, n), 5, 8, 71); b = fbm2((n, n), 40, 5, 72); m = np.clip((a - .56) * 7, 0, 1) * .9
    d = np.hypot(np.maximum(np.abs(X - .8) - 8.6, 0), np.maximum(np.abs(Y) - 2.0, 0)); m = np.maximum(m, np.clip(1.25 - d / 1.7 + (b - .5) * 1.6, 0, 1))
    for s in (-1.12, 1.12): bend = .0042 * np.maximum(-X - 8, 0) ** 2; m = np.maximum(m, np.where(X < 8, np.clip(1.5 - np.abs(Y - s + bend) / .30 + (b - .5) * 2.2, 0, 1) * .92, 0))
    if motion:
        from scipy.spatial import cKDTree
        s = X.ravel(), Y.ravel(); d = cKDTree(road()).query(np.column_stack(s), distance_upper_bound=6.)[0].reshape(n, n); m = np.maximum(m, np.clip((2.75 - np.minimum(d, 9.)) / .8 + (b - .5) * 2.4 + (a - .5) * 1.5, 0, 1) * .97)
    return np.clip(m, 0, 1).astype(np.float32)


S.road, S.soil_mask = road, soil_mask
