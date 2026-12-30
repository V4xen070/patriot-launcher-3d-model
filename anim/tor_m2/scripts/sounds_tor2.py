"""Звуки «Тор-М2» для Roblox: python sounds_tor2.py [папка]. Всё считается по формулам, ни одной чужой записи внутри нет.
С видео сняты только числа: частоты тонов, уровни шума по третям октавы и время движений (см. SOUNDS.md).
Циклы сходятся точно: в каждом укладывается целое число периодов всех составляющих, шум тоже периодический."""
import sys, os, subprocess, tempfile, numpy as np
from scipy import signal
from scipy.io import wavfile
SR = 44100; OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sounds'); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(965)
FC = np.array([25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000])
# шум без тонов, дБ на герц по третям октавы, замерено на видео. Выше 10 кГц сжатие видео срезало звук, там продолжен плавный спад
SLOW = [-68.8, -68.8, -67.7, -66.9, -64.1, -59.4, -56.6, -55.8, -54.8, -55.3, -59.9, -64.3, -65.8, -67.4, -67.4, -67.3, -66.1, -65.7, -68.4, -71.7, -77.1, -76.2, -80.6, -83.7, -91, -96, -101, -106, -112]      # машина медленно подъезжает
PASS = [-76, -74, -69, -66.8, -65.2, -62.6, -60.5, -59.0, -57.5, -59.0, -65.1, -69.9, -73.6, -74, -72.2, -68.3, -65.4, -69.0, -67.4, -68.2, -74.0, -79.6, -84.7, -88.3, -88.1, -91.2, -94, -100, -107]      # проезжает мимо
TURB = [-75.2, -74.1, -72.5, -70.7, -66.1, -66.0, -67.0, -66.5, -68.1, -65.5, -70.7, -71.4, -71.0, -72.5, -72.4, -71.3, -71.9, -74.9, -77.1, -75.6, -70.1, -78.5, -78.1, -82.5, -83.5, -86.1, -91.8, -98, -106]      # «Тор-М2» стоит, работает агрегат питания
NEAR = [-84.9, -84.8, -80.3, -77.4, -71.7, -73.4, -72.8, -72.5, -72.1, -70.8, -71.5, -71.4, -75.2, -74.8, -72.9, -70.4, -75.8, -78.4, -72.1, -77.1, -74.1, -77.4, -76.1, -80.0, -78.3, -84.5, -91.3, -97, -105]      # рядом с башней крутится верхняя антенна
HULL = [-90, -86, -80, -74, -70, -66, -64, -62.0, -58.0, -54.1, -59.1, -60.6, -63.2, -63.4, -62.5, -63.6, -63.1, -68.7, -75.7, -81.1, -88.6, -91.4, -95.1, -97.7, -102, -105.7, -110, -114, -118]      # камера стоит на корпусе
db = lambda x: 10 ** (np.asarray(x, float) / 20)
ss = lambda x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(np.clip(x, 0, 1))


def level(env, f): return np.interp(np.log(np.maximum(f, 8.)), np.log(FC), env)


def noise(T, env, seed=None):
    """шум заданного состава, замкнутый в кольцо длиной T секунд"""
    r = np.random.default_rng(seed) if seed is not None else rng; n = int(round(T * SR)); f = np.fft.rfftfreq(n, 1 / SR); a = db(level(env, f)) * np.sqrt(SR * n / 2); X = a * (r.normal(size=len(f)) + 1j * r.normal(size=len(f))) / np.sqrt(2); X[f < 18] = 0; return np.fft.irfft(X, n)


def slow(T, k, depth, seed):
    """медленное случайное колебание вокруг 1, периодическое; k самых медленных гармоник"""
    r = np.random.default_rng(seed); n = int(round(T * SR)); t = np.arange(n) / n; y = sum(r.normal() / np.sqrt(i) * np.sin(2 * np.pi * (i * t + r.uniform())) for i in range(1, k + 1)); return 1 + depth * y / max(np.abs(y).max(), 1e-9)


def tones(T, L, wob=.0006):
    """тоны (частота, уровень дБ): частота подтянута к целому числу периодов, высота и громкость слегка гуляют"""
    n = int(round(T * SR)); t = np.arange(n) / SR; y = np.zeros(n)
    for i, (f, a) in enumerate(L):
        c = round(f * T); w = (slow(T, 7, 1., 50 + i) - 1) * wob * c; y += db(a) * np.sqrt(2) * slow(T, 9, .30, 90 + i) * np.sin(2 * np.pi * (c * t / T + w) + i * 1.7)
    return y


def shape(x, env, loop=True, w=.16):
    """подгоняет состав сигнала под замеренные уровни, сохраняя его ритм"""
    n = len(x); m = n if loop else n + SR; X = np.fft.rfft(x, m); f = np.fft.rfftfreq(m, 1 / SR); p = np.abs(X) ** 2; q = np.linspace(np.log(15), np.log(SR / 2), 600); e = np.exp(q); c = np.r_[0, np.cumsum(p)]; i0, i1 = np.searchsorted(f, e * np.exp(-w)), np.searchsorted(f, e * np.exp(w)) + 1; i1 = np.minimum(i1, len(f)); s = (c[i1] - c[i0]) / np.maximum(i1 - i0, 1); s = np.interp(np.log(np.maximum(f, 15)), q, np.log(s + 1e-20)); g = db(level(env, f)) * np.sqrt(SR * n / 2) / np.exp(s / 2); g[f < 18] = 0; return np.fft.irfft(X * g, m)[:n]


CYL = 1 + .17 * np.array([.9, -.6, .3, 1., -.9, -.1, .7, -1., .2, .5, -.4, -.6])      # цилиндры звучат чуть по-разному, отсюда полугармоники, слышные на холостых
def firing(turns, loop):
    """моменты вспышек V12: turns(t) это накопленные обороты вала по времени; 6 вспышек за оборот"""
    n = len(turns); k = np.arange(int(np.floor(turns[-1] * 6 - (1e-6 if loop else 0))) + 1); at = np.interp(k / 6, turns, np.arange(n) / SR); at += rng.normal(0, .00032, len(at)); a = CYL[k % 12] * (1 + rng.normal(0, .10, len(k))); return at, a
def pulses(at, a, n, tau, loop):
    """вспышки как короткие затухающие толчки, доли отсчёта учтены"""
    x = np.zeros(n + SR); i = np.floor(at * SR).astype(int); fr = at * SR - i; ok = (i >= 0) & (i < n - 1); np.add.at(x, i[ok], a[ok] * (1 - fr[ok])); np.add.at(x, i[ok] + 1, a[ok] * fr[ok]); h = np.exp(-np.arange(int(tau * 9 * SR)) / tau / SR); y = signal.fftconvolve(x, h)[:n + SR]
    if loop: y[:SR] += y[n:]
    return y[:n]
def engine(turns, env, loop=True, rattle=.75):
    n = len(turns); at, a = firing(turns, loop); T = n / SR; lo = pulses(at, a, n, .0024, loop); lo = shape(lo - lo.mean(), env, loop); e = pulses(at, a, n, .0055, loop); e = e / e.mean(); hi = noise(T, env, 7) * (1 - rattle + rattle * e); f1 = signal.butter(2, 520, fs=SR, output='sos'); f2 = signal.butter(2, 520, 'high', fs=SR, output='sos')
    flt = (lambda s, x: signal.sosfilt(s, np.tile(x, 3))[n:2 * n]) if loop else (lambda s, x: signal.sosfilt(s, x)); return 1.0 * flt(f1, lo) + flt(f2, hi) + .35 * noise(T, env, 8)


def clank(at, a, n, loop, seed=3):
    """лязг гусеницы: каждый трак ложится на каток и даёт короткий металлический удар, все удары разные"""
    r = np.random.default_rng(seed); x = np.zeros(n + SR); M = np.array([410, 730, 1180, 1720, 2510, 3390, 4620])
    for t0, q in zip(at, a):
        i = int(t0 * SR); m = 1500
        if i < 0 or i >= n: continue
        t = np.arange(m) / SR; f = M * (1 + r.normal(0, .035, len(M))); g = r.uniform(.3, 1, len(M)) / np.array([1, 1, 1.1, 1.3, 1.9, 2.8, 4]); x[i:i + m] += q * (np.sin(2 * np.pi * f[:, None] * t + r.uniform(0, 6, (len(M), 1))) * np.exp(-t * (150 + f[:, None] * .11)) * g[:, None]).sum(0)
    if loop: x[:SR] += x[n:]
    return x[:n]
PITCH = .125219
def tracks(s, loop=True):
    """s(t): путь в метрах. Две гусеницы вразнобой, удары тем сильнее, чем выше скорость"""
    n = len(s); y = np.zeros(n); v = np.gradient(s) * SR
    for j, ph in enumerate((0., .43)):
        k = np.arange(int(np.floor(s[-1] / PITCH - ph - (1e-6 if loop else 0))) + 1); at = np.interp((k + ph) * PITCH, s, np.arange(n) / SR); r = np.random.default_rng(20 + j); at = at + r.normal(0, .0022, len(at)); a = r.lognormal(-.25, .55, len(at)) * np.interp(at, np.arange(n) / SR, np.clip(v / 5.06, 0, 1.3)) ** 1.2; y += clank(at, a, n, loop, 30 + j)
    return y


APU = [(61.9, -41), (123.8, -31.6), (185.7, -51), (285.3, -50), (309.5, -58), (596.2, -52.5), (1003., -53.3), (1199., -60), (2262., -61), (5655., -75)]      # ровный гул агрегата «Тор-М2», одинаковый на трёх видео
def turbine(T, g=1., env=TURB): return g * (noise(T, env, 11) * slow(T, 12, .10, 5) + tones(T, APU, .0002))
VM = 63.; RISE, FALL = 1.70, .90; HOLD = 180 / VM - (RISE + FALL) / 2      # разворот башни «Тор-М2» по видео: разгон, торможение, градусов в секунду
def speed(t, hold=HOLD): t = np.asarray(t, float); return VM * np.clip(np.minimum(t / RISE, (RISE + hold + FALL - t) / FALL), 0, 1)
def whine(w, k=31.25, a=-23., jit=.0016, seed=2):
    """вой привода: высота пропорциональна скорости, 1970 Гц при 63 градусах в секунду, так записано на видео"""
    n = len(w); r = np.random.default_rng(seed); j = signal.sosfiltfilt(signal.butter(2, 14, fs=SR, output='sos'), r.normal(size=n)); j = j / j.std() * jit; f = k * w * (1 + j); ph = 2 * np.pi * np.cumsum(f) / SR; q = np.clip(w / VM, 0, 1); am = signal.sosfiltfilt(signal.butter(2, 22, fs=SR, output='sos'), r.normal(size=n)); am = 1 + .28 * am / am.std(); return db(a) * q ** .55 * am * (np.sin(ph) + .10 * np.sin(2 * ph + 1) + .04 * np.sin(3 * ph + 2) + .16 * np.sin(ph * 38 / 48 + .7))
def click(n, t0, a, M=(180, 420, 960, 2100), d=60., seed=1):
    r = np.random.default_rng(seed); i = int(t0 * SR); t = np.arange(max(0, n - i)) / SR; y = np.zeros(n); y[i:] = a * sum(np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * (d + f * .05)) / (1 + .5 * j) for j, f in enumerate(M)); return y * np.r_[np.ones(i), np.minimum(1, t / .0006)]
def turn(hold):
    T = RISE + hold + FALL + .35; n = int(round(T * SR)); t = np.arange(n) / SR; w = speed(t, hold); y = whine(w); q = w / VM; acc = (t < RISE) * ss(t / .12) * ss((RISE - .15 - t) / .12); br = (t > RISE + hold) * ss((t - RISE - hold) / .05) * ss((T - .02 - t) / .30)
    for m, a0 in ((acc, 0.), (br, RISE + hold)): f = 2984 - 62 * np.clip((t - a0) / 1.5, 0, 1); ph = 2 * np.pi * np.cumsum(f) / SR; y += m * db(-37) * (np.sin(ph) + .25 * np.sin(ph * .888) + .2 * np.sin(ph * .852))      # свист преобразователя при разгоне и торможении
    y += noise(T, HULL, 13) * 2.2 * q ** .8; return y + click(n, .01, .020, seed=4) + click(n, RISE + hold, .016, seed=5) + click(n, RISE + hold + FALL - .01, .030, (95, 210, 480, 1150), 38, 6)


def save(name, x, rms=None, peak=.89, fade=False):
    x = np.asarray(x, float); x = x - x.mean()
    if rms is not None: x = x * db(rms) / np.sqrt((x ** 2).mean())
    p = np.abs(x).max()
    if p > peak: k = peak * .8; x = np.where(np.abs(x) > k, np.sign(x) * (k + (peak - k) * np.tanh((np.abs(x) - k) / (peak - k))), x)
    if fade: m = int(.004 * SR); x[:m] *= np.linspace(0, 1, m); x[-m * 4:] *= np.linspace(1, 0, m * 4)
    with tempfile.TemporaryDirectory() as d: w = os.path.join(d, 'a.wav'); wavfile.write(w, SR, (np.clip(x, -1, 1) * 32767).astype('<i2')); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libvorbis', '-q:a', '6', '-map_metadata', '-1', '-bitexact', os.path.join(OUT, name + '.ogg')], check=True)
    print(f'{name:18s}{len(x) / SR:6.2f} с  rms {20 * np.log10(np.sqrt((x ** 2).mean())):6.1f} дБ  пик {np.abs(x).max():.2f}' + ('' if fade else '  цикл'), flush=True)


if __name__ == '__main__':
    V0 = 27 * 15 * PITCH / 10.      # скорость клипа drive_loop, м/с
    n = 8 * SR; t = np.arange(n) / SR; idle = engine(100 * t / 8, SLOW) + tones(8., [(75., -26.5), (37.5, -33), (112.5, -39), (150., -40)])                 # 750 об/мин: на видео «Тор-М2» вспышки 75,4 Гц и их половина 37,7 Гц
    save('engine_idle', idle, -20)
    T = 8.; n = int(T * SR); t = np.arange(n) / SR; dr = engine(np.round(31.4 * T) * t / T, PASS)      # 1884 об/мин: вспышки 188 Гц
    save('engine_drive', dr + tones(T, [(188.4, -33), (59.2, -44), (118.4, -47), (376.8, -52)]), -18)
    T = 10.; n = int(T * SR); t = np.arange(n) / SR; save('tracks_loop', shape(tracks(V0 * t), np.array(PASS) + np.interp(np.arange(len(FC)), [0, 8, 14, 28], [-20, -9, 0, 8])), -23)
    save('turbine_loop', turbine(8.), -22)
    def ride(T, v, rpm):
        """езда одним файлом: двигатель и гусеницы идут за скоростью"""
        n = int(T * SR); t = np.arange(n) / SR; r = rpm(t); q = np.clip((r - 750) / 1134, 0, 1); a = engine(np.cumsum(r / 60) / SR, SLOW, False); b = engine(np.cumsum(r / 60) / SR, PASS, False); ph = 2 * np.pi * np.cumsum(r / 10) / SR; s = np.cumsum(v(t)) / SR; k = shape(tracks(s, False), np.array(PASS) + np.interp(np.arange(len(FC)), [0, 8, 14, 28], [-20, -9, 0, 8]), False); k *= np.clip(v(t) / V0, 0, 1) ** .6; return (a / a.std() * .75 + .95 * np.sin(ph)) * db(-20) * (1 - q) ** .6 + (b / b.std() + .35 * np.sin(ph)) * db(-18.5) * q ** .6 + k / k.std() * db(-24)
    ramp = lambda t, a, b: ss((t - a) / (b - a))
    save('start_move', ride(4., lambda t: V0 * ramp(t, .3, 3.6), lambda t: 750 + 1300 * ramp(t, .05, 1.1) - 166 * ramp(t, 2.6, 3.9)), fade=True)
    save('brake_stop', ride(4.2, lambda t: V0 * (1 - ramp(t, .6, 3.3)), lambda t: 1884 - 1134 * ramp(t, .45, 2.4)), fade=True)
    save('turret_180', turn(HOLD), -23, fade=True); save('turret_90', turn(HOLD - 90 / VM), -23, fade=True)
    # для наведения на цель: ровный ход, высоту в Roblox вести через PlaybackSpeed = скорость / 63
    T = 3.; n = int(T * SR); w = np.full(n, VM); c = round(1970 * T); tt = np.arange(n) / SR; y = db(-23) * slow(T, 40, .25, 3) * (np.sin(2 * np.pi * c * tt / T + 3 * (slow(T, 24, 1., 4) - 1)) + .10 * np.sin(4 * np.pi * c * tt / T + 1) + .04 * np.sin(6 * np.pi * c * tt / T + 2) + .16 * np.sin(2 * np.pi * round(c * 38 / 48) * tt / T)); save('turret_loop', y + 2.2 * noise(T, HULL, 14), -23)
    # антенна: четыре оборота в цикле, два взмаха за оборот, вдвое чаще, чем у «Тор-М1»
    T = 4 * 29 / 30; n = int(round(T * SR)); t = np.arange(n) / SR; sw = .55 + .45 * np.cos(2 * np.pi * 4 * t / T) ** 2; ae = np.array(NEAR) + np.interp(np.arange(len(FC)), [0, 9, 16, 28], [-6, -2, 2, 3]); save('antenna_loop', tones(T, [(61.9, -52), (123.8, -42), (185.7, -53), (285.3, -50), (1194., -62)]) + noise(T, ae, 15) * sw, -28)
    def lid(T, opening):
        n = int((T + .45) * SR); t = np.arange(n) / SR; m = ss(t / .10) * ss((T - t) / .14); y = noise(T + .45, np.array(TURB) + np.interp(np.arange(len(FC)), [0, 10, 28], [-20, -2, -8]), 16) * m * .9 + .012 * m * np.sin(2 * np.pi * np.cumsum(230 + 60 * m) / SR); y += click(n, .02, .05, (260, 610, 1450, 3100), 70, 7) if opening else 0; return y + click(n, T - .03, .11 if opening else .15, (74, 163, 392, 890, 1900), 26, 8)
    save('lids_open', lid(1.4, True), -26, fade=True); save('lids_close', lid(1.4, False), -25, fade=True)
    # складывание антенны: на видео привод не слышен за гулом агрегата, поэтому он сделан тихим. Высота это допущение
    def fold(T): n = int((T + .4) * SR); t = np.arange(n) / SR; w = VM * np.clip(np.minimum(t / .36, (T - t) / .36), 0, 1); q = w / VM; return whine(w, 9., -33, seed=9) + noise(T + .4, HULL, 17) * 1.2 * q + click(n, .01, .02, seed=10) + click(n, T - .05, .10, (68, 150, 330, 820), 24, 11)
    save('antenna_fold', fold(6.), -24, fade=True)
