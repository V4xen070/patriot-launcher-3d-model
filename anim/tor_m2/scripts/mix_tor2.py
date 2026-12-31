"""Звук к роликам: python mix_tor2.py [план,план]  собирает дорожку из ../sounds по событиям клипов и вкладывает её в ../video/*.mp4 и в презентацию.
Громкость и сторона считаются от расстояния до камеры, время событий то же, что в clips_own.py."""
import os, sys, json, subprocess, tempfile
os.environ.setdefault('VEH', os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))); V = os.environ['VEH']; ROOT = os.path.abspath(os.path.join(V, '..')); ONLY = sys.argv[1].split(',') if len(sys.argv) > 1 else None; sys.argv = ['x']; sys.path[:0] = [os.path.join(ROOT, 'buk_m1', 'scripts'), os.path.dirname(os.path.abspath(__file__))]
import numpy as np
from scipy.io import wavfile
import dump_buk as D, sounds_tor2 as S
C = D.C; SR = 44100; FPS = 30; TITLE = 2.4


def rd(n):
    with tempfile.TemporaryDirectory() as d: w = os.path.join(d, 'a.wav'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(V, 'sounds', n + '.ogg'), '-ac', '1', '-ar', str(SR), w], check=True); return wavfile.read(w)[1] / 32768.
SND = {}
def snd(n):
    if n not in SND: SND[n] = rd(n)
    return SND[n]
def loop(n, N, a=0): x = snd(n); return np.resize(np.roll(x, -int(a * SR)), N)
def once(n, N, t0):
    y = np.zeros(N); x = snd(n); i = int(round(t0 * SR)); a, b = max(0, i), min(N, i + len(x))
    if b > a: y[a:b] = x[a - i:b - i]
    return y


def track(name):
    """одна дорожка плана: моно машины, потом громкость и сторона по положению относительно камеры"""
    s = D.SHOTS[name]; k = D.chan(s['clip'], s['from'], s['to'], 240); n = int(round((s['to'] - s['from']) * FPS)) + 1; N = int(round(n / FPS * SR)); t = np.arange(N) / SR; T = k['t'] - k['t'][0]; q = lambda a: np.interp(t, T, k[a]); g = lambda a, b: S.ss((t - a) / (b - a)); c = s['clip']; y = np.zeros(N); r = lambda x: np.interp(t, T, np.gradient(x, T))
    if c == 'pass': y = loop('engine_drive', N) + loop('tracks_loop', N)
    elif c == 'brake_stop': y = once(c, N, 0) + loop('engine_idle', N) * g(3.6, 4.1)
    elif 'turn_in' in c or 'drive_turn' in c: v = np.maximum(np.abs(r(k['dl'])), np.abs(r(k['dr']))); m = np.clip(v / C.V0, 0, 1.2); w = np.clip(m * 1.6, 0, 1); y = loop('engine_idle', N) * (1 - w) ** .7 + loop('engine_drive', N) * w ** .7 * 1.05 + loop('tracks_loop', N) * np.clip(m, 0, 1) ** .8
    if c in ('deploy_real', 'stow_game', 'search_start', 'track_target', 'lids_open'): y += loop('turbine_loop', N) * .8
    if c == 'deploy_real': y += once('antenna_fold', N, .3) + once('turret_180', N, 6.5)
    if c == 'stow_game': w = np.abs(r(k['az'])); f = np.abs(r(k['fold'])) * 6; f = f / max(f.max(), 1e-6); y += .9 * S.whine(w / 2, seed=21) + .8 * S.whine(S.VM * f, 9., -33, seed=22)      # ролик ускорен вдвое, высота звука как у настоящего темпа
    if c == 'track_target': y += S.whine(np.abs(r(k['az'])), seed=23) + 1.6 * S.noise(N / SR, S.HULL, 24) * np.clip(np.abs(r(k['az'])) / S.VM, 0, 1)
    if c in ('search_start', 'track_target'): v = np.clip(np.abs(r(k['ant'])) / C.OM, 0, 1); y += 2. * loop('antenna_loop', N) * v
    if c == 'lids_open': y += 1.6 * once('lids_open', N, .03)
    if c in ('fire', 'salvo'):      # створки, потом каждый пуск: выброс и через ign секунд зажигание
        y += loop('turbine_loop', N) * .8 + 1.6 * loop('antenna_loop', N) + 1.6 * once('lids_open', N, .05) + 1.6 * once('lids_close', N, C.LAUNCH[c][-1][1] + C.HOLD); z = 1.25 / np.clip(16 / np.linalg.norm(np.array(D.CAMS[s['cam']]['loc'])), .35, 1.9) ** .8
        for _, t0 in C.LAUNCH[c]: y += z * (1.5 * once('launch_eject', N, t0) + 2.3 * once('launch_motor', N, t0 + D.CFG['plume']['ign']))
    P = np.c_[q('x') + s.get('x', 0.), q('y') + s.get('y', 0.)]; cam = (D.PAN if s['cam'] in D.PAN else D.CAMS)[s['cam']]; o = np.array(cam['loc']); d = np.c_[P, np.full(N, 2.)] - o; L = np.linalg.norm(d, axis=1); G = np.clip(16 / np.maximum(L, 5), .35, 1.9) ** .8; tg = np.array(cam['tgt'])[:2] - o[:2] if 'tgt' in cam else P[N // 2] - o[:2]; rt = np.array((tg[1], -tg[0])) / np.linalg.norm(tg); pan = np.clip((d[:, :2] @ rt) / L, -1, 1) * .6; a = (pan + 1) * np.pi / 4; F = np.minimum(1, np.minimum(t / .06, (N / SR - t) / .10)); return (y * G * F)[:, None] * np.c_[np.cos(a), np.sin(a)] * np.sqrt(2) * .75


def mux(mp4, x):
    p = np.abs(x).max(); x = np.where(np.abs(x) > .8, np.sign(x) * (.8 + .17 * np.tanh((np.abs(x) - .8) / .17)), x)
    with tempfile.TemporaryDirectory() as d: w = os.path.join(d, 'a.wav'); o = os.path.join(d, 'o.mp4'); wavfile.write(w, SR, (np.clip(x, -1, 1) * 32767).astype('<i2')); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp4, '-i', w, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', o], check=True); os.replace(o, mp4) if os.stat(d).st_dev == os.stat(os.path.dirname(mp4)).st_dev else subprocess.run(['cp', o, mp4], check=True)
    print(os.path.basename(mp4), round(len(x) / SR, 2), 'с, rms %.1f дБ, пик %.2f' % (20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9), p), flush=True)


if __name__ == '__main__':
    X = {n: track(n) for n in D.SHOTS if not ONLY or n in ONLY}
    for n, x in X.items(): mux(os.path.join(V, 'video', D.SHOTS[n]['file'] + '.mp4'), x)
    if not ONLY: mux(os.path.join(V, 'video', 'presentation_Tor_M2.mp4'), np.concatenate([np.zeros((int(round(TITLE * SR)), 2))] + list(X.values())))
