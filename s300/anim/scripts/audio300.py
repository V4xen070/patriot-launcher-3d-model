"""Звук пуска С-300 из настоящей записи: python audio300.py [все файлы]
Источник: звуковая дорожка ролика «С-300 - Всеармейский этап конкурса «Ключи от неба»», Минобороны РФ (Mil.ru), CC BY 4.0.
Хлопок крышки и второй удар: 17,42-18,30 с записи. Рёв двигателя: 55,80-65,60 с. Между хлопком и рёвом в записи 0,955 с, как и в ролике по кадрам.
Запись лежит вне репозитория: REF_AUDIO/b.wav (моно, 48 кГц)."""
import soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from k300 import *
SR = 48000; OUT = os.path.join(ANIM, 'sounds'); flt = lambda x, f, kind, o=2: sosfilt(butter(o, f, kind, fs=SR, output='sos'), x)


def src(a, b): x = sf.read(os.path.join(os.environ['REF_AUDIO'], 'b.wav'), start=int(a * SR), stop=int(b * SR))[0]; return x if x.ndim == 1 else x[:, 0]


def fade(x, a, b): n, m = int(a * SR), int(b * SR); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[len(x) - m:] *= np.linspace(1, 0, m) ** 1.5; return x


def eject():
    """Хлопок крышки (0,034 с) и удар поршня (0,29 с)."""
    x = flt(fade(src(17.42, 18.30), .008, .45), 45, 'high'); x = x / np.abs(x).max(); return np.tanh(1.5 * x) * .62, 17.461 - 17.42


def engine(dur=8.5):
    """Рёв с резким началом: ракета уходит, верхние частоты гаснут первыми."""
    x = fade(src(55.795, 55.795 + min(dur, 9.8)), .002, 1.6); x = x / np.sqrt((x[:SR] ** 2).mean()); t = np.arange(len(x)) / SR; lo = flt(x, 900, 'low'); k = np.exp(-t / 2.2); y = lo * (.35 + .65 * np.exp(-t / 3.4)) + (x - lo) * k; low = flt(x, 130, 'low') * 1.3 * np.exp(-t / .9); y = (y + low) * np.exp(-t / 5.5); return np.tanh(y * .24 * 1.25) * .78


def launch(dur, shots=((0., 1.),), view='near'):
    y = np.zeros(int((dur + 12) * SR)); e, lead = eject(); r = engine()
    for t0, g in shots:
        i = int((t0 + T_OPEN - lead) * SR); j = max(0, -i); y[i + j:i + len(e)] += e[j:] * g; i = int((t0 + T_IGN) * SR); y[i:i + len(r)] += r * g
    y = flt(y, 5200, 'low', 1) * .8 if view == 'rts' else y; y = np.tanh(y * 1.05) / 1.05; n = int(dur * SR); y = y[:n]; m = int(min(.5, dur / 5) * SR); y[-m:] *= np.linspace(1, 0, m); d = int(.011 * SR); s = np.stack((y, np.concatenate((np.zeros(d), y[:-d])) * .92), 1) if view != 'mono' else y; return s.astype(np.float32)


def slowmo(dur, rate=5):
    """Замедление в 5 раз: та же запись, растянутая вместе с картинкой."""
    y = launch(dur / rate + .6, view='mono'); y = np.interp(np.arange(int(dur * SR)) / rate, np.arange(len(y)), y); y = np.tanh(y * 1.9) * .75; m = int(.4 * SR); y[-m:] *= np.linspace(1, 0, m); return np.repeat(y[:, None], 2, 1).astype(np.float32)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); W = lambda n, y: (sf.write(os.path.join(OUT, n), y, SR), print(n, round(len(y) / SR, 2), 'с, пик', round(float(np.abs(y).max()), 2)))
    e, _ = eject(); W('launch_eject.ogg', e.astype(np.float32)); W('launch_engine.ogg', engine().astype(np.float32)); W('launch_near.ogg', launch(8.)); W('launch_rts.ogg', launch(8., view='rts')); W('launch_slow.ogg', slowmo(6.))
