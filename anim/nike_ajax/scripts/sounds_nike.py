"""Звуки Nike Ajax и его радара: python sounds_nike.py   ->  anim/nike_ajax/sounds, anim/nike_ajax_radar/sounds
Записи самого Nike в доступных источниках не нашлось. Основа: настоящие записи Patriot, снятые армией США (DVIDS, общественное достояние, docs/SOURCES.md), они уже лежат в anim/sounds.
Рёв пуска пересчитан под Ajax: ускоритель горит 3 с, ракета уходит вверх с разгоном 215 м/с2, поэтому звук приходит всё позже, тише и ниже тоном (запаздывание и эффект Доплера, 340 м/с)."""
import os, sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from scipy.ndimage import gaussian_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.abspath(os.path.join(HERE, '..', '..')); SRC = os.path.join(AN, 'sounds'); SR = 48000; A0, BURN, C = 215., 3., 340.
rd = lambda n: (lambda q: q[0] if q[1] == SR else resample_poly(q[0], SR, q[1], axis=0))(sf.read(os.path.join(SRC, n + '.ogg'), always_2d=True))
flt = lambda x, f, kind='low', o=2: sosfilt(butter(o, f, kind, fs=SR, output='sos'), x, axis=0)
rms = lambda x: float(np.sqrt((x ** 2).mean()) + 1e-9)


def loop(x, xf=.5):
    """кусок записи без шва"""
    k = int(xf * SR); w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; y = x[:-k].copy(); y[:k] = y[:k] * w + x[-k:] * w[::-1]; return y / rms(y)
def read(l, p): p = np.mod(p, len(l) - 1); i = p.astype(int); f = (p - i)[:, None]; return l[i] * (1 - f) + l[(i + 1) % len(l)] * f
def play(l, rate): return read(l, np.cumsum(rate))
def flat(x):
    """ровный рёв: из записи убран спад громкости"""
    e = np.sqrt(gaussian_filter1d((x ** 2).mean(1), .12 * SR)); return x / e[:, None]


def launch(dur, x0=14., low=None, tail=.9):
    """x0: сколько метров от пусковой до слушателя, low: срез верхних частот для вида сверху"""
    r = rd('launch_near'); m = r.mean(1); on = int(np.argmax(np.abs(m) > .25 * np.abs(m).max())); hit = r[max(0, on - 200):on + int(.9 * SR)]; roar = loop(flat(r[on + int(.25 * SR):on + int(2.4 * SR)]), .6); n = int(dur * SR)
    te = np.linspace(0, 12., int(12 * 2000)); s = np.where(te < BURN, A0 / 2 * te ** 2, A0 / 2 * BURN ** 2 + A0 * BURN * (te - BURN)); R = np.sqrt(s ** 2 + x0 ** 2); ta = te + (R - x0) / C      # когда звук, изданный в te, доходит до слушателя
    T = np.arange(n) / SR; q = np.interp(T, ta, te); d = np.interp(q, te, R); g = (x0 / d) ** .62      # в жизни громкость падает быстрее, здесь смягчено, чтобы звук в игре не пропадал
    on_ = np.clip(q / .05, 0, 1) * (1 - np.clip((q - BURN) / .10, 0, 1)); a = read(roar, q * SR * .86); b = read(roar, q * SR * .43 + 9000)      # второй слой на октаву ниже: ускоритель вдвое сильнее, чем у Patriot
    y = (a * .85 + flt(b, 420) * 1.1) * (on_ * g)[:, None]; w = np.clip(1.4 - np.log2(np.maximum(d, x0) / x0) * .16, .12, 1)[:, None]; y = y * w + flt(y, 900, o=1) * (1 - w)      # воздух съедает высокие частоты
    crack = 1 + .55 * np.clip(gaussian_filter1d(np.random.default_rng(3).normal(size=n), 40) * 12, -1, 2.5) * np.clip(q / .3, 0, 1); y *= crack[:, None]
    sus = flt(read(roar, q * SR * .5 + 3000), 260) * (np.clip((q - BURN) / .3, 0, 1) * g * .5)[:, None]; y += sus      # свой двигатель ракеты, слабый и далёкий
    pop = (T - (BURN + (np.hypot(A0 / 2 * BURN ** 2, x0) - x0) / C)); y += (flt(np.random.default_rng(5).normal(size=(n, 2)), 180) * (np.exp(-np.maximum(pop, 0) / .16) * (pop > 0) * .5)[:, None]) * 1.0      # отделение ускорителя
    h = np.zeros_like(y); h[:len(hit)] = hit[:n] / rms(hit) * np.exp(-np.arange(len(hit[:n])) / SR / .35)[:, None]; y += h * .8; y += flt(y, 95) * .6
    e = np.zeros_like(y); [e.__setitem__(slice(int(t * SR), None), e[int(t * SR):] + flt(y, 700, o=1)[:n - int(t * SR)] * k) for t, k in ((.41, .10), (.93, .07), (1.7, .05))]; y += e      # отклик местности
    if low: y = flt(y, low, o=1)
    y = np.tanh(y * .30 / rms(y[:int(1.5 * SR)]) * 1.05) / 1.05; k = int(tail * SR); y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5; return y


def drive(speed, base, idle, lo=.86, hi=.16, g=1.):
    """привод: настоящий насос пусковой, высота и громкость идут за скоростью"""
    a = np.clip(speed, 0, 1); n = len(a); return play(idle, np.full(n, 1.)) * .10 + play(base, lo + hi * a) * (a ** .8 * g)[:, None]
def clunk(n, t0, a, M=(62, 141, 318, 770, 1640), d=24., seed=6):
    r = np.random.default_rng(seed); i = int(t0 * SR); t = np.arange(max(0, n - i)) / SR; y = np.zeros(n); y[i:] = a * sum(np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * (d + f * .035)) / (1 + .5 * j) for j, f in enumerate(M)) * np.minimum(1, t / .0008); return y[:, None]
def edge(y, a=.03, b=.08): i, j = int(a * SR), int(b * SR); y = y.copy(); y[:i] *= np.linspace(0, 1, i)[:, None]; y[-j:] *= np.linspace(1, 0, j)[:, None]; return y
def seam(x, xf=.6): k = int(xf * SR); w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; y = x[:-k].copy(); y[:k] = y[:k] * w + x[-k:] * w[::-1]; return y
def save(d, n, y, db, cyc=False):
    y = y - y.mean(0); y = y * 10 ** (db / 20) / rms(y); y = np.tanh(y * 1.05) / 1.05; p = os.path.join(AN, d, 'sounds'); os.makedirs(p, exist_ok=True); sf.write(os.path.join(p, n + '.ogg'), y.astype(np.float32), SR, format='OGG', subtype='VORBIS'); print(f'{d}/{n:18s}{len(y) / SR:6.2f} с  пик {np.abs(y).max():.2f}  {20 * np.log10(rms(y)):.1f} дБ{"  цикл" if cyc else ""}')


def clip_speed(veh, name, chan, tail=.35):
    """скорость канала из клипа, по секундам звука"""
    import subprocess, json
    q = json.loads(subprocess.run([sys.executable, '-c', f"import sys,json;sys.path.insert(0,{os.path.join(AN, 'buk_m1', 'scripts')!r});import clips_buk as C;k=C.CLIPS[{name!r}][0]();print(json.dumps([list(k['t']),*[list(k[c]) for c in {chan!r}]]))"], env={**os.environ, 'VEH': os.path.join(AN, veh)}, capture_output=True, text=True, check=True).stdout.splitlines()[-1]); t = np.array(q[0]); v = sum(np.abs(np.gradient(np.array(c), t)) for c in q[1:]); T = np.arange(int((t[-1] + tail) * SR)) / SR; return np.interp(T, t, v, right=0.)


if __name__ == '__main__':
    pump = loop(flat(rd('deploy_game')[int(1.2 * SR):int(5.2 * SR)]), .8); gen = loop(rd('generator_idle'), .6); az = rd('azimuth_near'); serv = loop(flat(az[int(.8 * SR):-int(.8 * SR)]), .5)
    save('nike_ajax', 'launch_near', launch(9.), -15); save('nike_ajax', 'launch_rts', launch(9., 45., 4200), -18); save('nike_ajax', 'launch_far', launch(9., 320., 1500), -20)
    for nm, up in (('raise_game', 1), ('lower_game', 0)):
        v = clip_speed('nike_ajax', nm, ['beam']); y = drive(v / v.max(), pump, gen, .92 if up else .80, .16, 1. if up else .8); n = len(y); y = y / rms(y) + clunk(n, .10, .5, d=40.) + clunk(n, 5.80, 3.4 if up else 4.2); save('nike_ajax', nm, edge(y, .03, .25), -20)
    n = 6 * SR; save('nike_ajax', 'raise_loop', seam(play(pump, np.full(n, 1.06)) + .12 * play(gen, np.full(n, 1.))), -21, True)
    n = 8 * SR; hum = np.sin(2 * np.pi * 400 * np.arange(n) / SR)[:, None] * .05 + np.sin(2 * np.pi * 120 * np.arange(n) / SR)[:, None] * .08; save('nike_ajax_radar', 'radar_idle', seam(flt(play(gen, np.full(n, 1.12)), 2600, o=1) + hum), -27, True)
    for nm, ch in (('slew_180', ['az']), ('slew_left', ['az']), ('antenna_up', ['elev'])): v = clip_speed('nike_ajax_radar', nm, ch); y = drive(v / v.max(), serv, gen, .95, .55, 1.); y = y / rms(y) + clunk(len(y), len(y) / SR - .42, .5, (118, 260, 590, 1300), 45.); save('nike_ajax_radar', nm.replace('_left', '_90'), edge(y, .03, .2), -23 if ch == ['az'] else -26)
    n = 5 * SR; save('nike_ajax_radar', 'slew_loop', seam(play(serv, np.full(n, 1.5))), -23, True)
