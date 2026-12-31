"""Звук к роликам Nike Ajax и радара: VEH=anim/nike_ajax python mix_nike.py [план,план]   дорожка собирается из ../sounds и вкладывается в video/*.mp4 и в презентацию"""
import os, sys, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.environ['VEH'] = os.path.abspath(os.environ.get('VEH', os.path.join(HERE, '..'))); ONLY = sys.argv[1].split(',') if len(sys.argv) > 1 else None; sys.argv = ['x']; sys.path[:0] = [os.path.join(HERE, '..', '..', 'buk_m1', 'scripts'), HERE]
import numpy as np, soundfile as sf
import dump_buk as D, sounds_nike as S
SR = 48000; FPS = 30; TITLE = 2.4; rd = lambda n: sf.read(os.path.join(V, 'sounds', n + '.ogg'), always_2d=True)[0]


def loop(n, N): x = rd(n); return x[np.arange(N) % len(x)]
def once(n, N, t0):
    y = np.zeros((N, 2)); x = rd(n); i = int(round(t0 * SR)); a, b = max(0, i), min(N, i + len(x))
    if b > a: y[a:b] = x[a - i:b - i]
    return y


def track(name):
    s = D.SHOTS[name]; n = int(round((s['to'] - s['from']) * FPS)) + 1; N = int(round(n / FPS * SR)); t = np.arange(N) / SR; c = s['clip']; y = np.zeros((N, 2)); t0 = -s['from']
    if c in ('raise_game', 'lower_game'): y = once(c, N, t0) * (1. if name == 'raise' else .8)
    elif c.startswith('fire'): y = once('launch_near' if name == 'close' else 'launch_rts', N, .2 + t0) * (1.25 if name == 'close' else 1.15)
    elif c in ('slew_180', 'antenna_up'): y = once(c, N, t0) * 1.2 + loop('radar_idle', N) * .8
    else: k = D.chan(c, s['from'], s['to'], 240); T = k['t'] - k['t'][0]; v = np.clip(np.interp(t, T, np.hypot(np.gradient(k['az'], T) / 39.4, np.gradient(k['elev'], T) / 24)), 0, 1); y = S.play(rd('slew_loop'), .6 + .4 * v) * (v ** .8)[:, None] * 1.2 + loop('radar_idle', N) * .8
    return y * np.minimum(1, np.minimum(t / .06, (N / SR - t) / .15))[:, None]


def mux(mp4, x):
    x = np.where(np.abs(x) > .8, np.sign(x) * (.8 + .17 * np.tanh((np.abs(x) - .8) / .17)), x)
    with tempfile.TemporaryDirectory() as d: w, o = os.path.join(d, 'a.wav'), os.path.join(d, 'o.mp4'); sf.write(w, x, SR); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp4, '-i', w, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', o], check=True); subprocess.run(['cp', o, mp4], check=True)
    print(os.path.basename(mp4), round(len(x) / SR, 2), 'с, rms %.1f дБ' % (20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)), flush=True)


if __name__ == '__main__':
    X = {n: track(n) for n in D.SHOTS if not ONLY or n in ONLY}
    for n, x in X.items(): mux(os.path.join(V, 'video', D.SHOTS[n]['file'] + '.mp4'), x)
    if not ONLY: mux(os.path.join(V, 'video', f"presentation_{os.path.basename(D.CFG['glb']).split('_lite')[0]}.mp4"), np.concatenate([np.zeros((int(round(TITLE * SR)), 2))] + list(X.values())))
