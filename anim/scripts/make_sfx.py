"""Звук клипов движения из живых записей DVIDS (общественное достояние): python make_sfx.py <клип> <план: near|rts> <out.wav> [хвост, с]
Дизель: настоящий HEMTT в кадре, ролик 586378 (52,6-64 с). Подъём с насосом и генератором: настоящая пусковая Patriot, ролик 874523 (650-665 с). Генератор: там же (851-863 с).
Выпуск воздуха из тормозов: 586378 (20,35-21,4 с). Записи лежат вне репозитория, в REF_AUDIO: p.wav и f.wav."""
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt
from scipy.ndimage import gaussian_filter1d
from common import *
import clips
SR = 48000; D = os.environ['REF_AUDIO']
flt = lambda x, f, kind, o=2: sosfilt(butter(o, f, kind, fs=SR, output='sos'), x, axis=0)


def src(n, a, b): return sf.read(os.path.join(D, n + '.wav'), start=int(a * SR), stop=int(b * SR), always_2d=True)[0]


def loop(x, xf=1.2):
    """Кусок записи без шва: конец плавно перетекает в начало."""
    k = int(xf * SR); w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; y = x[:-k].copy(); y[:k] = y[:k] * w + x[-k:] * w[::-1]; return y / (np.sqrt((y ** 2).mean()) + 1e-9)


def play(l, rate):
    """Закольцованный кусок с меняющейся скоростью чтения: обороты двигателя, разгон насоса."""
    p = np.cumsum(rate) % (len(l) - 1); i = p.astype(int); f = (p - i)[:, None]; return l[i] * (1 - f) + l[(i + 1) % len(l)] * f


def tracks(name, n):
    k, m = clips.get(name); T = np.arange(n) / SR; g = lambda v: np.interp(T, k['t'], v); d = lambda v: g(gaussian_filter1d(np.abs(np.gradient(v, k['t'])), 1.5)); return k, m, g, d


def build(name, view, tail=0.):
    k, m = clips.get(name); dur = float(k['t'][-1]) + tail; n = int(dur * SR); k, m, g, d = tracks(name, n); y = np.zeros((n, 2)); T = np.arange(n) / SR
    v = np.hypot(np.gradient(k['x'], k['t']), np.gradient(k['y'], k['t'])) if name != 'drive_loop' else np.full(len(k['t']), 4.); drive = v.max() > .1
    if drive or name.startswith('drive'):
        q = g(gaussian_filter1d(v, 3)); q = q / max(q.max(), 1e-3); eng = loop(src('p', 52.7, 63.8)); r = .84 + .34 * q; y += play(eng, r) * (.42 + .58 * q)[:, None]
        roll = flt(loop(src('p', 52.7, 63.8)[::-1]), 420, 'low'); y += 1.1 * play(roll, .55 + .35 * q) * (q ** 1.5)[:, None]      # гул колёс: та же запись, ниже тоном
        if name == 'brake_stop':
            t0 = k['t'][np.argmax(v < .06)] + .10; a = flt(src('p', 20.35, 21.4), 900, 'high'); a /= np.abs(a).max(); w = np.minimum(1, np.minimum(np.arange(len(a)) / 700, (len(a) - np.arange(len(a))) / (.35 * SR)))[:, None]; i = int(t0 * SR); e = min(n - i, len(a))
            if e > 0: y[i:i + e] += (a * w)[:e] * 4.
    else:
        gen = loop(src('f', 851.5, 863.0)); hyd = loop(src('f', 650., 665.)); R = [d(k[c]) for c in ('elev', 'mast', 'az')]; o = max((np.abs(np.gradient(np.asarray(k[c], float).reshape(len(k['t']), -1), k['t'], axis=0)).max(1) for c in k if c.startswith('out')), key=lambda a: a.max(), default=np.zeros(len(k['t'])))
        R.append(np.interp(T, k['t'], o)); a = np.zeros(n)
        for q in R:
            if q.max() > 1e-3: a = np.maximum(a, np.clip(q / (q.max() * .5), 0, 1) ** .7)
        a = gaussian_filter1d(a[::48], 60).repeat(48)[:n]; a = np.pad(a, (0, n - len(a)), 'edge'); az = np.abs(k['az']).max() > 1 and np.ptp(k['az']) > 1
        y += .55 * play(gen, np.full(n, 1.)); y += play(hyd, (.90 + .12 * a) * (1.12 if az else 1.)) * (a * 1.15)[:, None]
    if view == 'rts': y = flt(y, 5200, 'low', 1) * .7
    y = flt(y, 35, 'high'); y *= .11 / np.sqrt((y ** 2).mean()); y = np.tanh(y * 1.1) / 1.1; f = int(.12 * SR)
    if not m.get('loop'): y[:f] *= np.linspace(0, 1, f)[:, None]; y[-f * 2:] *= np.linspace(1, 0, f * 2)[:, None]
    return y


if __name__ == '__main__':
    y = build(sys.argv[1], sys.argv[2], float(sys.argv[4]) if len(sys.argv) > 4 else 0.); sf.write(sys.argv[3], y.astype(np.float32), SR, subtype='PCM_16'); print(sys.argv[1], f'{len(y) / SR:.2f} с', 'пик %.2f' % np.abs(y).max())
