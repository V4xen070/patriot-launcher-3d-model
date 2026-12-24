"""Звук клипов радара из живых записей DVIDS (общественное достояние): python sfx_radar.py <клип> <near|rts> <out.wav> [хвост, с] | loops <папка>
Радар и генератор в работе: 1002160 (186,3-195,2 с, в это время антенну опускают). Насос: 1002280 (245-252 с, поднимают опору). Двигатель HEMTT и воздух тормозов: 586378, как у пусковой.
Записи лежат вне репозитория, в REF_AUDIO: 1002160.wav, 1002280.wav, p.wav."""
from common_radar import *
import soundfile as sf
from scipy.ndimage import gaussian_filter1d
import clips_radar as clips
from make_sfx import flt, loop, play, src, SR


def norm(y, rms=.11): y = flt(y, 35, 'high'); y = y * rms / np.sqrt((y ** 2).mean()); return np.tanh(y * 1.1) / 1.1


def generator(): return loop(src('1002160', 186.4, 195.1))
def pump(): return loop(src('1002280', 245.2, 251.8))
def engine(): return loop(src('p', 52.7, 63.8))


def build(name, view, tail=0.):
    k, m = clips.get(name); dur = float(k['t'][-1]) + tail; n = int(dur * SR); T = np.arange(n) / SR; g = lambda v: np.interp(T, k['t'], v); y = np.zeros((n, 2))
    if name.startswith(('drive', 'brake')):
        v = np.hypot(np.gradient(k['x'], k['t']), np.gradient(k['y'], k['t'])) if name != 'drive_loop' else np.full(len(k['t']), 4.); q = g(gaussian_filter1d(v, 3)); q = q / max(q.max(), 1e-3)
        y += play(engine(), .84 + .34 * q) * (.42 + .58 * q)[:, None]; y += 1.1 * play(flt(loop(src('p', 52.7, 63.8)[::-1]), 420, 'low'), .55 + .35 * q) * (q ** 1.5)[:, None]      # гул колёс: та же запись ниже тоном
        if name == 'brake_stop':
            t0 = k['t'][np.argmax(v < .06)] + .10; a = flt(src('p', 20.35, 21.4), 900, 'high'); a /= np.abs(a).max(); w = np.minimum(1, np.minimum(np.arange(len(a)) / 700, (len(a) - np.arange(len(a))) / (.35 * SR)))[:, None]; i = int(t0 * SR); e = min(n - i, len(a))
            if e > 0: y[i:i + e] += (a * w)[:e] * 4.
    else:
        d = lambda v: g(gaussian_filter1d(np.abs(np.gradient(v, k['t'])), 1.5)); R = [d(k['elev']), d(k['az'])] + [np.interp(T, k['t'], np.abs(np.gradient(k['out'], k['t'], axis=0)).max(1))]; a = np.zeros(n)
        for q in R:
            if q.max() > 1e-3: a = np.maximum(a, np.clip(q / (q.max() * .5), 0, 1) ** .7)
        a = gaussian_filter1d(a[::48], 60).repeat(48)[:n]; a = np.pad(a, (0, n - len(a)), 'edge'); az = np.ptp(k['az']) > 1
        y += .75 * play(generator(), np.ones(n)); y += play(pump(), (.90 + .12 * a) * (1.12 if az else 1.)) * (a * 1.1)[:, None]
    if view == 'rts': y = flt(y, 5200, 'low', 1) * .7
    y = norm(y); f = int(.12 * SR)
    if not m.get('loop'): y[:f] *= np.linspace(0, 1, f)[:, None]; y[-f * 2:] *= np.linspace(1, 0, f * 2)[:, None]
    return y


def save(p, y):
    if p.endswith('.ogg'): import subprocess; sf.write(p + '.wav', y.astype(np.float32), SR, subtype='PCM_16'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p + '.wav', '-c:a', 'libvorbis', '-q:a', '6', p], check=True); os.remove(p + '.wav')
    else: sf.write(p, y.astype(np.float32), SR, subtype='PCM_16')
    print(os.path.basename(p), f'{len(y) / SR:.2f} с, пик {np.abs(y).max():.2f}, громкость {20 * np.log10(np.sqrt((y ** 2).mean())):.1f} дБ', flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'loops':
        o = sys.argv[2]; os.makedirs(o, exist_ok=True); save(os.path.join(o, 'radar_idle.ogg'), norm(generator(), .09))
        for n, v in (('deploy_game', 'near'), ('stow_game', 'near'), ('azimuth_left_game', 'near'), ('azimuth_left_game', 'rts'), ('track_target', 'rts'), ('drive_turn_left', 'near'), ('drive_turn_left', 'rts'), ('brake_stop', 'near')): save(os.path.join(o, {'azimuth_left_game': 'azimuth', 'drive_turn_left': 'drive_turn'}.get(n, n) + ('_rts' if v == 'rts' else '') + '.ogg'), build(n, v))
    else: save(sys.argv[3], build(sys.argv[1], sys.argv[2], float(sys.argv[4]) if len(sys.argv) > 4 else 0.))
