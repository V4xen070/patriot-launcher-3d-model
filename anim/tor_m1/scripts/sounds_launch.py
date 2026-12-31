"""Звук пуска для «Тор-М1» и «Тор-М2»: python sounds_launch.py [папка ...]    launch_eject.ogg выброс вверх, launch_motor.ogg зажигание и уход.
Считается по формулам, чужих записей внутри нет. С двух роликов с «Тор-М2», где пуск слышен без музыки и речи, сняты только числа: уровень шума по октавам через каждую десятую секунды.
Два файла, а не один, чтобы в игре зажигание запускалось в своё время (Kinds.ign в anim/roblox/LaunchFx.lua)."""
import os, sys, numpy as np
from scipy import signal
A = sys.argv[1:]; H = os.path.dirname(os.path.abspath(__file__)); sys.argv = ['x', os.path.join(H, '..', 'sounds')]; sys.path.insert(0, H)
import sounds_tor as S
SR = S.SR; FO = np.array([40, 80, 160, 315, 630, 1250, 2500, 5000, 10000], float)
# время, с, и уровень шума, дБ на герц, по октавам FO
EJECT = [(0., [-90, -86, -84, -80, -76, -73, -72, -78, -88]), (.012, [-60, -49, -50, -56, -60, -61, -61, -67, -80]), (.07, [-64, -54, -57, -62, -63, -64, -63, -69, -82]), (.14, [-74, -68, -69, -74, -66, -67, -64, -69.5, -84]), (.40, [-79, -76, -75, -78, -70, -68, -66, -71, -86]), (.55, [-82, -79, -79, -82, -76, -76, -74, -78, -92]), (.85, [-95, -92, -94, -98, -96, -98, -100, -106, -118])]
MOTOR = [(0., [-80, -76, -74, -76, -76, -78, -80, -86, -98]), (.02, [-53, -48, -48, -54, -56, -62, -64, -71, -84]), (.16, [-60, -55, -53, -55, -56, -62, -64, -71, -84]), (.35, [-68, -60, -56.5, -56.5, -57, -61, -65, -71, -85]), (.90, [-68, -60, -56, -57, -58, -62, -68, -76, -89]), (1.25, [-70, -58, -55, -58, -62, -72, -79, -86, -95]), (1.7, [-75, -60, -61, -65, -73, -81, -87, -95, -106]), (2.4, [-83, -66, -69, -75, -77, -88, -95, -108, -128]), (3.4, [-87, -70, -74, -78, -84, -95, -104, -122, -140]), (4.6, [-94, -80, -80, -84, -91, -101, -114, -128, -142]), (4.9, [-120, -110, -110, -114, -120, -130, -140, -150, -160])]


def noise_t(E, T, seed, n=2048, h=256):
    """шум, у которого состав меняется со временем по таблице E"""
    r = np.random.default_rng(seed); N = int(T * SR); w = np.hanning(n + 1)[:n]; f = np.fft.rfftfreq(n, 1 / SR); lf = np.log(np.maximum(f, 20)); te = np.array([e[0] for e in E]); L = np.array([np.interp(lf, np.log(FO), e[1]) - 7 * np.maximum(0, np.log2(FO[0] / np.maximum(f, 20))) for e in E]); y = np.zeros(N + 2 * n); x = r.normal(size=N + 3 * n)
    for i in range(0, N + n, h):
        t = (i - n / 2) / SR; k = int(np.clip(np.searchsorted(te, t) - 1, 0, len(te) - 2)); q = np.clip((t - te[k]) / (te[k + 1] - te[k]), 0, 1); g = 10 ** ((L[k] + (L[k + 1] - L[k]) * q) / 20) * np.sqrt(SR / 2); g[f < 22] = 0; y[i:i + n] += np.fft.irfft(np.fft.rfft(x[i:i + n] * w) * g, n) * w
    return y[n // 2:n // 2 + N] * h / (w ** 2).sum()


def crackle(n, seed, depth, fc=28.):
    """рваная громкость струи: редкие сильные всплески"""
    r = np.random.default_rng(seed); q = signal.sosfiltfilt(signal.butter(2, fc, fs=SR, output='sos'), r.normal(size=n)); q /= q.std(); m = np.exp(depth * q); return m / np.sqrt((m ** 2).mean())


def eject():
    n = int(.95 * SR); y = noise_t(EJECT, .95, 71) * crackle(n, 72, .16, 60.); return y + S.click(n, .004, .055, (74, 168, 390), 26., 73)
def motor(): T = 4.95; n = int(T * SR); return noise_t(MOTOR, T, 74) * crackle(n, 75, .24)


def levels(x, t0, t1): s = x[int(t0 * SR):int(t1 * SR)]; X = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2 / (SR * len(s) * .375 / 2); f = np.fft.rfftfreq(len(s), 1 / SR); return np.array([10 * np.log10(X[(f >= c / 2 ** .5) & (f < c * 2 ** .5)].mean() + 1e-30) for c in FO])
if __name__ == '__main__':
    e, m = eject(), motor()
    for n, x, a, b, E in (('выброс', e, .16, .38, EJECT), ('струя', m, .40, .85, MOTOR), ('хвост', m, 1.72, 2.35, MOTOR)):
        t = np.linspace(a, b, 20); want = 10 * np.log10(np.mean([10 ** (np.array([np.interp(q, [k[0] for k in E], [k[1][j] for k in E]) for j in range(9)]) / 10) for q in t], 0)); print(f'{n:7s} отличие от замера, дБ:', ' '.join(f'{d:+.1f}' for d in levels(x, a, b) - want))
    for o in A or [os.path.join(H, '..', 'sounds'), os.path.join(H, '..', '..', 'tor_m2', 'sounds')]: S.OUT = o; S.save('launch_eject', e, -20, fade=True); S.save('launch_motor', m, -21, fade=True)
