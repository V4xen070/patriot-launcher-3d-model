"""Звуки Т-72А для Roblox: python sounds_t72.py [папка]. Всё считается по формулам, чужих записей внутри нет.
Двигатель: спектр снят с видео «Тора» (там мотор того же семейства В-46), см. ../../tor_m2/scripts/sounds_tor2.py. Гусеницы: шаг звена 137 мм.
Выстрел, привод башни и пушки, автомат заряжания: допущение, с записями Т-72 не сверялись."""
import os, sys, numpy as np
from scipy import signal
HERE = os.path.dirname(os.path.abspath(__file__)); A = sys.argv; sys.argv = ['x', A[1] if len(A) > 1 else os.path.join(HERE, '..', 'sounds')]; sys.path.insert(0, os.path.join(HERE, '..', '..', 'tor_m2', 'scripts'))
from sounds_tor2 import *
import sounds_tor2 as B
B.PITCH = .137; V0 = 5.17; WM = 18.; HI = np.interp(np.arange(len(FC)), [0, 8, 14, 28], [-20, -9, 0, 8]); ramp = lambda t, a, b: ss((t - a) / (b - a))
N_ = lambda T: int(round(T * SR)); T_ = lambda T: np.arange(N_(T)) / SR


LV = {}      # громкость холостых и хода берётся у циклов, чтобы стыки не прыгали
def ride(T, v, rpm):
    """езда одним файлом: двигатель и гусеницы идут за скоростью"""
    t = T_(T); r = rpm(t); q = np.clip((r - 750) / 1134, 0, 1); a = engine(np.cumsum(r / 60) / SR, SLOW, False); b = engine(np.cumsum(r / 60) / SR, PASS, False); k = shape(tracks(np.cumsum(v(t)) / SR, False), np.array(PASS) + HI, False) * np.clip(v(t) / V0, 0, 1) ** .6
    return LV['idle'] * a * (1 - q) ** .7 + LV['drive'] * b * q ** .7 + LV['tracks'] * k


def drive(w, wm, f0, hum, seed, loop=False):
    """гидропривод: насос гудит ровно, пока идёт движение, гидромотор воет выше вместе со скоростью"""
    n = len(w); r = np.random.default_rng(seed); q = np.clip(np.abs(w) / wm, 0, 1); T = n / SR; t = np.arange(n) / SR
    if loop: c = round(f0 * T); ph = 2 * np.pi * c * t / T + 2.5 * (slow(T, 20, 1., seed) - 1); ph2 = 2 * np.pi * round(hum * T) * t / T
    else: j = signal.sosfiltfilt(signal.butter(2, 10, fs=SR, output='sos'), r.normal(size=n)); ph = 2 * np.pi * np.cumsum(f0 * q * (1 + .004 * j / j.std())) / SR; ph2 = 2 * np.pi * hum * t
    on = np.ones(n) if loop else signal.sosfiltfilt(signal.butter(1, 6, fs=SR, output='sos'), (q > .01).astype(float)).clip(0, 1)
    return .030 * on * (np.sin(ph2) + .55 * np.sin(2 * ph2 + 1) + .22 * np.sin(4 * ph2 + 2)) + .034 * q ** .7 * (np.sin(ph) + .30 * np.sin(2 * ph + .7) + .12 * np.sin(3 * ph)) + 1.7 * noise(T, HULL, seed + 1) * (.35 * on + .65 * q)


def swing(deg, rise=.7, fall=.6):
    """скорость башни, как в клипах: разгон 0,7 с, 18 градусов в секунду, торможение 0,6 с, начало на 0,2 с"""
    hold = deg / WM - (rise + fall) / 2; T = rise + hold + fall; t = T_(np.ceil((T + .5) * 10) / 10) - .2; return WM * np.clip(np.minimum(t / rise, (T - t) / fall), 0, 1), .2 + T
def turret(deg): w, e = swing(deg); n = len(w); return drive(w, WM, 640., 196., 31) + click(n, .19, .020, seed=32) + click(n, e - .02, .045, (82, 190, 430, 1020), 34, 33)


def fire(T=4.2):
    """выстрел: резкий удар, низкий толчок, шипение дульного облака и раскат"""
    n = N_(T); t = T_(T); r = np.random.default_rng(125); w = r.normal(size=n); y = np.zeros(n)
    f = 62 * np.exp(-t / .16) + 31; y += 1.05 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .20) * np.minimum(1, t / .0012)                     # толчок воздуха
    y += .9 * np.where(t < .0060, 1 - t / .0030, 0) * np.minimum(1, t / .00012)                                                                               # фронт ударной волны
    for lo, hi, g, tau in ((900, 9000, .62, .030), (260, 2400, .60, .085), (70, 700, .85, .21), (28, 220, .80, .55)): s = signal.butter(2, (lo, hi), 'band', fs=SR, output='sos'); x = signal.sosfilt(s, w); y += g * x / x.std() * .42 * np.exp(-t / tau) * np.minimum(1, t / .0009)
    s = signal.butter(2, (32, 380), 'band', fs=SR, output='sos'); x = signal.sosfilt(s, r.normal(size=n)); x /= x.std(); g = sum(a * np.where(t > d, (1 - np.exp(-(t - d).clip(0) / .05)) * np.exp(-(t - d).clip(0) / q), 0) for d, a, q in ((.16, .13, .45), (.47, .10, .55), (.92, .075, .7), (1.5, .045, .8)))      # раскат от земли и леса
    return np.tanh(1.25 * (y + x * g)) * ramp(T - t, 0, .7)


def loader(T=6.8):
    """автомат заряжания, слышно сквозь броню: карусель, подъёмник, два хода досылателя, затвор. Моменты движения пушки как в клипе reload, остальное допущение"""
    n = N_(T); t = T_(T); y = np.zeros(n); seg = lambda a, b, k=.12: ramp(t, a, a + k) * ramp(-t, -b, -b + k)
    y += drive(3.5 * seg(.1, 1.3), 3.5, 410., 196., 41) * .7 + drive(3.5 * seg(5.5, 6.7), 3.5, 410., 196., 43) * .7
    for a, b, f, g in ((.25, 2.0, 330, .9), (2.25, 3.0, 520, .7), (3.15, 3.7, 760, .8), (3.9, 4.15, 520, .5), (4.3, 4.85, 760, .8), (4.95, 5.25, 470, .5)):       # электромоторы: карусель, подъём, досылка, второй ярус, досылка, вниз
        q = seg(a, b); ph = 2 * np.pi * np.cumsum(f * (.55 + .45 * q)) / SR; y += g * q * (.020 * np.sin(ph) + .010 * np.sin(2 * ph + 1) + .006 * np.sin(5 * ph) + .8 * noise(T, HULL, int(f)))
    for t0, a, M, d in ((2.0, .10, (120, 270, 640, 1400), 45), (3.0, .07, (180, 420, 960), 60), (3.68, .13, (92, 210, 520, 1300), 36), (4.15, .06, (180, 420, 960), 60), (4.83, .13, (96, 220, 540, 1350), 36), (5.30, .17, (140, 330, 820, 1900, 3300), 26)): y += click(n, t0, a, M, d, int(t0 * 100))
    s = signal.butter(1, 2600, fs=SR, output='sos'); return signal.sosfilt(s, y)


if __name__ == '__main__':
    t = T_(8.); rms = lambda x: np.sqrt(((x - x.mean()) ** 2).mean()); LV['idle'] = db(-20) / rms(engine(100 * t / 8, SLOW)); LV['drive'] = db(-18) / rms(engine(np.round(31.4 * 8.) * t / 8., PASS)); save('engine_idle', engine(100 * t / 8, SLOW) + tones(8., [(75., -26.5), (37.5, -33), (112.5, -39), (150., -40)]), -20)
    save('engine_drive', engine(np.round(31.4 * 8.) * t / 8., PASS) + tones(8., [(188.4, -33), (59.2, -44), (118.4, -47), (376.8, -52)]), -18)
    K = round(10. * V0 / B.PITCH); T = K * B.PITCH / V0; n = N_(T); x = shape(tracks(np.arange(n) * K * B.PITCH / n), np.array(PASS) + HI); LV['tracks'] = db(-23) / rms(x); save('tracks_loop', x, -23)
    save('start_move', ride(4., lambda t: V0 * ramp(t, .3, 3.6), lambda t: 750 + 1300 * ramp(t, .05, 1.1) - 166 * ramp(t, 2.6, 3.9)), fade=True)
    save('brake_stop', ride(4.2, lambda t: V0 * (1 - ramp(t, .6, 3.3)), lambda t: 1884 - 1134 * ramp(t, .45, 2.4)), fade=True)
    save('turret_90', turret(90.), -24, fade=True); save('turret_180', turret(180.), -24, fade=True); save('turret_loop', drive(np.full(N_(3.), WM), WM, 640., 196., 35, True), -24)
    g = drive(3.5 * ramp(T_(5.9), .15, 1.6) * ramp(-T_(5.9), -5.65, -4.2), 3.5, 410., 196., 37); save('gun_move', g + click(len(g), 5.58, .03, (90, 210, 480), 40, 38), -28, fade=True)
    save('fire', fire(), None, .97, fade=False); save('reload', loader(), -27, fade=True)
