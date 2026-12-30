"""Сцена роликов «Искандера»: та же степь, что у С-300 и С-400, свои камеры, площадка, колея и открытая стрела."""
from kisk import *
import scene300 as S
from scene300 import *
XM = X0; XT, YT_ = TUBES[1]
S.CAMS.update({
    'side': dict(loc=(XT + 4., 62, 1.7), tgt=(XT + 4., 0, 1.7), lens=36, shift=.20),              # пуск сбоку, как в ролике Сары-Шагана
    'mid': dict(loc=(16.5, 19.5, 1.5), tgt=(XT + 2.2, 0, 7.2), lens=26, shift=0),                 # от носа машины снизу
    'rts': dict(loc=(24, 33, 40), tgt=(XT + 3.4, 0, 6.), lens=36, shift=0),
    'close': dict(loc=(XT - 9.5, 12.5, 2.2), tgt=(XT + .6, .3, 5.6), lens=30, shift=0),           # хомуты и срез контейнера вблизи
    'arc': dict(loc=(118, 176, 9.), tgt=(-18, 0, 62.), lens=24, shift=0),
    'drive': dict(loc=(29., 9.5, 1.7), tgt=(8.0, .6, 2.6), lens=42, shift=0),
    'turn': dict(loc=(34., 42., 2.2), tgt=(12.5, 8., 3.2), lens=43, shift=0),
    'turnrts': dict(loc=(56, 58, 52), tgt=(9.5, 8., 0.), lens=48, shift=0),
    'deploy': dict(loc=(-21, 17., 2.4), tgt=(-1.6, 0, 3.9), lens=36, shift=0),
    'front': dict(loc=(20.5, 15.5, 2.6), tgt=(-1.4, 0, 3.9), lens=38, shift=0),
    'stern': dict(loc=(-15.5, 4.6, 3.4), tgt=(-4.2, 0, 2.9), lens=30, shift=0),                   # двери и лестницы
    'rtsd': dict(loc=(21, 27, 31), tgt=(-1.2, 0, 2.6), lens=46, shift=0),
})
SCN.CAMS.clear(); SCN.CAMS.update(S.CAMS); CAMS = S.CAMS


def road():
    """Точки, по которым машина едет в клипах движения."""
    P = [np.column_stack((np.linspace(-60, 40, 200), np.zeros(200)))]; f = os.path.join(CACHE, 'clips', f'{CAR}_drive_turn_left.npz')
    if os.path.exists(f): M = np.load(f)['M:Frame'].astype(float); P += [(M @ np.array((a, 0, 0, 1.)))[:, :2] + (XM, 0) for a in (0, -4, -8)]; e = P[-1][-1]; P.append(np.column_stack((np.full(90, e[0]), np.linspace(e[1], 70, 90))))
    return np.concatenate(P)


def soil_mask(n=2048, motion=False):
    """Где голая земля: пятна, колеи, площадка под машиной. 1 = земля."""
    x = np.linspace(-SPAN, SPAN, n); X, Y = np.meshgrid(x, x, indexing='ij'); a = fbm2((n, n), 5, 8, 71); b = fbm2((n, n), 40, 5, 72); m = np.clip((a - .56) * 7, 0, 1) * .9
    d = np.hypot(np.maximum(np.abs(X - .4) - 7.6, 0), np.maximum(np.abs(Y) - 1.8, 0)); m = np.maximum(m, np.clip(1.25 - d / 1.7 + (b - .5) * 1.6, 0, 1)); d = np.hypot(X - XT, Y - YT_); m = np.maximum(m, np.clip(1.6 - d / 3.2 + (b - .5) * 1.6, 0, 1))
    for s in (-1.165, 1.165): bend = .0042 * np.maximum(-X - 8, 0) ** 2; m = np.maximum(m, np.where(X < 8, np.clip(1.5 - np.abs(Y - s + bend) / .34 + (b - .5) * 2.2, 0, 1) * .92, 0))
    if motion:
        from scipy.spatial import cKDTree
        s = X.ravel(), Y.ravel(); d = cKDTree(road()).query(np.column_stack(s), distance_upper_bound=6.)[0].reshape(n, n); m = np.maximum(m, np.clip((2.75 - np.minimum(d, 9.)) / .8 + (b - .5) * 2.4 + (a - .5) * 1.5, 0, 1) * .97)
    return np.clip(m, 0, 1).astype(np.float32)


def open_tube(sc, c):
    """Что убрать со стрелы на время пуска: у М ракета и хомуты летят отдельно, у К контейнер остаётся, крышка уже откинута."""
    s = 'LR'[c - 1]; O = {o.name.split('.')[0]: o for o in sc.objects}
    if MM: return [o for n, o in O.items() if n == 'Missile_' + s or n.startswith('Band_' + s)], []
    if not O['Cap_' + s].get('open'): O['Cap_' + s].matrix_world = O['Cap_' + s].matrix_world @ Matrix.Rotation(-math.radians(118), 4, 'Y'); O['Cap_' + s]['open'] = 1
    return [], []


S.road, S.soil_mask, S.open_tube = road, soil_mask, open_tube
