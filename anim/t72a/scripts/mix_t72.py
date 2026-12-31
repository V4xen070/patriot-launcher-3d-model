"""Звук к роликам Т-72А и Т-72Б: python mix_t72.py [план,план]  собирает дорожку из ../sounds по событиям клипов и вкладывает её в ../video/*.mp4 и в презентацию.
Громкость и сторона считаются от расстояния до камеры, время событий то же, что в clips_own.py."""
import os, sys
os.environ.setdefault('VEH', os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))); V = os.environ['VEH']; ONLY = sys.argv[1].split(',') if len(sys.argv) > 1 else None; sys.argv = ['x']; sys.path.insert(0, os.path.join(V, '..', 'tor_m2', 'scripts'))
from mix_tor2 import *
import mix_tor2 as M
M.V = V


def track(name):
    """одна дорожка плана: моно машины, потом громкость и сторона по положению относительно камеры"""
    s = D.SHOTS[name]; k = D.chan(s['clip'], s['from'], s['to'], 240); n = int(round((s['to'] - s['from']) * FPS)) + 1; N = int(round(n / FPS * SR)); t = np.arange(N) / SR; T = k['t'] - k['t'][0]; q = lambda a: np.interp(t, T, k[a]); g = lambda a, b: S.ss((t - a) / (b - a)); c = s['clip']; r = lambda x: np.interp(t, T, np.gradient(x, T)); v = np.maximum(np.abs(r(k['dl'])), np.abs(r(k['dr']))); m = np.clip(v / 5.17, 0, 1.2); w = np.clip(m * 1.6, 0, 1)
    e = '_worn' if s.get('tank', 'rf') in ('reb', 'k1') else ''      # у повстанцев мотор и гусеницы без ухода
    if c == 'brake_stop': y = once(c + e, N, 0) + loop('engine_idle' + e, N) * g(3.6, 4.1)
    else: y = loop('engine_idle' + e, N) * (1 - w) ** .7 * .8 + loop('engine_drive' + e, N) * w ** .7 + loop('tracks_loop' + e, N) * np.clip(m, 0, 1) ** .8
    if c == 'turret_left': y += 1.5 * once('turret_90', N, 0)
    if c == 'track_target': y += 1.5 * loop('turret_loop', N) * np.clip(np.abs(r(k['az'])) / 18, 0, 1) ** .6
    if c == 'gun_up': y += 1.5 * once('gun_move', N, 0)
    if c in ('fire_view', 'fire_series'):
        for _, t0 in C.LAUNCH[c]: y += 2. * once('fire', N, t0) + (1.6 * once('reload', N, t0 + .7) if c == 'fire_series' and t0 < 10 or c == 'fire_view' else 0)
    P = np.c_[q('x') + s.get('x', 0.), q('y') + s.get('y', 0.)]; cam = (D.PAN if s['cam'] in D.PAN else D.CAMS)[s['cam']]; o = np.array(cam['loc']); d = np.c_[P, np.full(N, 2.)] - o; L = np.linalg.norm(d, axis=1); G = np.clip(16 / np.maximum(L, 5), .35, 1.9) ** .8; tg = np.array(cam['tgt'])[:2] - o[:2] if 'tgt' in cam else P[N // 2] - o[:2]; rt = np.array((tg[1], -tg[0])) / np.linalg.norm(tg); pan = np.clip((d[:, :2] @ rt) / L, -1, 1) * .6; a = (pan + 1) * np.pi / 4; F = np.minimum(1, np.minimum(t / .06, (N / SR - t) / .10)); return (y * G * F)[:, None] * np.c_[np.cos(a), np.sin(a)] * np.sqrt(2) * .75


if __name__ == '__main__':
    X = {n: track(n) for n in D.SHOTS if not ONLY or n in ONLY}
    for n, x in X.items(): mux(os.path.join(V, 'video', D.SHOTS[n]['file'] + '.mp4'), x)
    if not ONLY: mux(os.path.join(V, 'video', 'presentation_T_72.mp4'), np.concatenate([np.zeros((int(round(TITLE * SR)), 2))] + list(X.values())))
