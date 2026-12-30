"""Сцена роликов движения M-SHORAD: та же сухая степь, что у С-300 и С-400, свои камеры и колея."""
from kms import *
import scene300 as S
from scene300 import *
XM = -11.0      # откуда машина стартует в клипах езды
S.CAMS.update({
    'drive': dict(loc=(15.8, 6.4, 1.4), tgt=(2.6, -.1, 1.45), lens=40, shift=0),
    'turn': dict(loc=(23.5, 27., 1.9), tgt=(3., 7.2, 1.7), lens=45, shift=0),
    'turnrts': dict(loc=(26, 35, 31), tgt=(0., 7., 0.), lens=42, shift=0),
    'turret': dict(loc=(10.8, 9.2, 2.7), tgt=(.8, 0, 1.95), lens=40, shift=0),
    'rtsd': dict(loc=(13.5, 15.5, 18.5), tgt=(1., 0, 1.1), lens=50, shift=0),
    'hatch': dict(loc=(-9.6, 6.2, 3.5), tgt=(.3, 0, 1.35), lens=36, shift=0),
})
SCN.CAMS.clear(); SCN.CAMS.update(S.CAMS); CAMS = S.CAMS


def road():
    """Точки, по которым машина едет в клипах движения."""
    P = [np.column_stack((np.linspace(-60, 40, 200), np.zeros(200)))]; f = os.path.join(CACHE, 'clips', 'ms_drive_turn_left.npz')
    if os.path.exists(f): M = np.load(f)['M:Hull'].astype(float); P += [(M @ np.array((a, 0, 0, 1.)))[:, :2] + (XM, 0) for a in (0, -2, -4)]; e = P[-1][-1]; P.append(np.column_stack((np.full(90, e[0]), np.linspace(e[1], 70, 90))))
    return np.concatenate(P)


def soil_mask(n=2048, motion=False):
    """Где голая земля: пятна, колеи, площадка под машиной. 1 = земля."""
    x = np.linspace(-SPAN, SPAN, n); X, Y = np.meshgrid(x, x, indexing='ij'); a = fbm2((n, n), 5, 8, 71); b = fbm2((n, n), 40, 5, 72); m = np.clip((a - .56) * 7, 0, 1) * .9
    d = np.hypot(np.maximum(np.abs(X - .9) - 4.6, 0), np.maximum(np.abs(Y) - 1.7, 0)); m = np.maximum(m, np.clip(1.25 - d / 1.7 + (b - .5) * 1.6, 0, 1))
    for s in (-1.125, 1.125): bend = .0042 * np.maximum(-X - 8, 0) ** 2; m = np.maximum(m, np.where(X < 6, np.clip(1.5 - np.abs(Y - s + bend) / .30 + (b - .5) * 2.2, 0, 1) * .92, 0))
    if motion:
        from scipy.spatial import cKDTree
        s = X.ravel(), Y.ravel(); d = cKDTree(road()).query(np.column_stack(s), distance_upper_bound=6.)[0].reshape(n, n); m = np.maximum(m, np.clip((2.4 - np.minimum(d, 9.)) / .8 + (b - .5) * 2.4 + (a - .5) * 1.5, 0, 1) * .97)
    return np.clip(m, 0, 1).astype(np.float32)


S.road, S.soil_mask = road, soil_mask
