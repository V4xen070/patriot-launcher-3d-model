"""Звук пуска из живых записей DVIDS (общественное достояние): python make_audio.py <камера> <длительность> <предыстория> <out.wav>
Источники: ролик A (902897) и ролик B (975591). Для PAC-3 удар и рёв берутся только из ролика 782607 (PAC-3, два плана), фон площадки из A. Записи лежат вне репозитория, в REF_AUDIO."""
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from common import *
cam, dur, pre, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; D = os.environ['REF_AUDIO']; SR = 48000; n = int(dur * SR); t0 = pre
A, _ = sf.read(os.path.join(D, 'A.wav'), always_2d=True); B, _ = sf.read(os.path.join(D, 'B.wav'), always_2d=True)
f = lambda x, lo=None, hi=None, o=2: sosfilt(butter(o, [q for q in (lo, hi) if q][0] if not (lo and hi) else (lo, hi), 'band' if lo and hi else 'high' if lo else 'low', fs=SR, output='sos'), x, axis=0)
def put(y, x, t, g):
    i = int(t * SR); a = max(0, -i); x = x[a:]; i = max(i, 0); m = min(len(x), n - i)
    if m > 0: y[i:i + m] += g * x[:m]
def cut(x, a, b, fi=.004, fo=.4):
    y = x[int(a * SR):int(b * SR)].copy(); i, o = int(fi * SR), int(fo * SR); y[:i] *= np.linspace(0, 1, i)[:, None]; y[-o:] *= np.linspace(1, 0, o)[:, None] ** 2; return y
if PAC3: C, _ = sf.read(os.path.join(D, 'pac3.wav'), always_2d=True); far, near = cut(C, 8.257, 12.54, .002, 1.6), cut(C, 16.300, 20.45, .002, 1.9); far = far / far[:SR].std(); near = near / near[:SR].std()      # дальний и ближний планы одного пуска
y = np.zeros((n, 2)); dist = {'side': 60., 'close': 16., 'rts': 48., 'slow': 16.}[cam]; dly = dist / 343.
if cam != 'slow':
    # фон площадки: работает генератор (ролик A, до пуска), закольцован внахлёст
    amb = cut(A, 64.0, 70.0, .5, .5); k = 0.
    while k < dur: put(y, amb, k - .5, .27 if PAC3 else .55); k += 5.2
    if PAC3:
        q = {'side': (.115, .050), 'close': (.060, .130), 'rts': (.120, .045)}[cam]; put(y, far, t0 + dly, q[0]); put(y, near, t0 + dly, q[1]); tl = f(cut(C, 10.2, 12.54, .9, 1.3), None, 700.); put(y, tl / tl.std(), t0 + dly + 2.6, .030); put(y, f(near, None, 110.), t0 + dly, .05)      # эхо в конце: тот же рёв, глухо
    else: put(y, cut(A, 104.21, 113.9, .003, 2.5), t0 + dly, 1.0); put(y, cut(B, 20.975, 27.7, .003, 2.), t0 + dly, .75)
    if not PAC3: e = f(cut(A, 42.19, 46.5, .003, 1.5), None, 110.); put(y, e, t0 + dly, .8 if cam != 'rts' else .5)            # низ удара
    if not PAC3: e = f(cut(A, 42.60, 43.6, .002, .5), 1500., None); put(y, e, t0 + T_TAIL + dly, .30 if cam == 'close' else .15)      # хлопок у передней крышки
    if cam == 'rts': y = .72 * f(y, None, 7000., 1)
elif PAC3: put(y, f(resample_poly(near[:int(2.4 * SR)], 4, 1, axis=0), 28., None), t0 + dly * 5, .11); put(y, resample_poly(far[:int(3.2 * SR)], 2, 1, axis=0), t0 + dly * 5, .06)
else:   # замедление в 5 раз: тон ниже на две октавы, чтобы удар остался слышным
    k = resample_poly(cut(A, 42.19, 44.6, .003, .8), 4, 1, axis=0); put(y, f(k, 28., None), t0 + dly * 5, 1.1); put(y, resample_poly(cut(A, 104.21, 107.5, .003, 1.2), 2, 1, axis=0), t0 + dly * 5, .5); put(y, f(resample_poly(cut(A, 42.60, 43.6, .002, .5), 3, 1, axis=0), 200., None), t0 + 5 * (T_TAIL + dly), .5)
y = f(y, 25., None); y *= 10 ** (-13 / 20) / np.sqrt((y[int(t0 * SR):int((t0 + 2) * SR)] ** 2).mean()); y = np.tanh(y * 1.05) / 1.05; y *= min(1., .95 / np.abs(y).max()); o = int(.35 * SR); y[-o:] *= np.linspace(1, 0, o)[:, None]
sf.write(out, y.astype(np.float32), SR, subtype='PCM_16'); print(out, f'{dur:.2f} s', 'пик %.2f' % np.abs(y).max())
