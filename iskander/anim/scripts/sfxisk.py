"""Звуки «Искандера» из настоящих записей: CAR=m|k python sfxisk.py [папка для wav роликов]  ->  iskander/anim/sounds/*.ogg
Всё, кроме двух мелочей, взято со звуковых дорожек роликов Минобороны РФ (Mil.ru, CC BY 4.0, ссылки в iskander/anim/REPORT.md). REFISK: папка с sary.wav, donguz.wav, kapyar.wav, x2.wav (вне репозитория).
sary    35,08-38,05 близкий пуск М, снят с воздуха
donguz  18,1-21,3 подъём ракеты, камера стоит на машине; 21,5-28,6 работающий агрегат; 43,2-51 пуск М, рёв уходит вдаль
kapyar  4,7-14,9 езда; 18,6-40,5 подъём контейнера, ровный гул агрегата; 42,65-56 пуск К: первый удар и рёв
x2      6,3-13,4 машина выезжает из бокса; 33-37,2 проходит вплотную; 41-45 едет по снегу
Щелчок стопора: ролик о С-400 от 15.09.2020 (a0915.wav, REF400S). Выпуск воздуха из тормозов: DVIDS 586378, общественное достояние (p.wav, REF_AUDIO)."""
import sys, soundfile as sf
OUTW = sys.argv[1] if __name__ == '__main__' and len(sys.argv) > 1 else None
from kisk import *
os.environ['REF400'] = os.environ['REFISK']; os.environ.setdefault('REF400S', os.environ['REFISK'])
import sfx400 as A
from sfx400 import SR, src, edge, rms, loop, play, put, chain, master, flt, seamless, fades, gaussian_filter1d, resample_poly
OUT = os.path.join(ANIM, 'sounds'); os.makedirs(OUT, exist_ok=True); A.OUT = OUT


def join(parts, L=.6):
    """Куски подряд с плавным переходом равной мощности."""
    k = int(L * SR); w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; y = parts[0].copy()
    for p in parts[1:]: p = p.copy(); y = np.concatenate((y[:-k], y[-k:] * w[::-1] + p[:k] * w, p[k:]))
    return y


def fade_by(x, tau): return x * np.exp(-np.arange(len(x)) / SR / tau)[:, None]


def near():
    """t = 0 зажигание. М: удар и рёв вблизи, дальше тот же пуск издалека. К: первый удар глуше, рёв нарастает, когда ракета выходит из контейнера."""
    if MM:
        x = src('sary', 35.08, 38.03); a = rms(x[int(1. * SR):int(2.2 * SR)]); far = src('donguz', 43.35, 51.2); far = far / rms(far[:SR]) * a * .95; t2 = src('kapyar', 46.5, 55.5); t2 = t2 / rms(t2[:SR]) * a * .55; y = join([x, fade_by(far, 4.2)[:int(4.6 * SR)], fade_by(flt(t2, 1500, 'low', 1), 3.)], .7); return y[:int(9.8 * SR)]
    x = src('kapyar', 42.62, 55.8); n = len(x); t = np.arange(n) / SR; g = np.interp(t, (0, .25, 1.0, 1.6, 2.6, 9., 13.), (.95, .75, .62, 1., 1., .8, .3)); y = x * g[:, None] * np.exp(-np.maximum(t - 3., 0) / 4.5)[:, None]
    hit = src('sary', 35.08, 36.4); y[:len(hit)] += edge(flt(hit, 900, 'low'), .001, .9) / rms(hit) * rms(x[:SR]) * .55; return y[:int(9.8 * SR)]


def launch(dur, shots=((0., 1.),), view='near'):
    e = near(); y = np.zeros((int((dur + 10) * SR), 2)); [put(y, edge(e, .002, 1.2), t0, g) for t0, g in shots]; y = y[:int(dur * SR)]; y = y + flt(y, 110, 'low') * .45
    if view == 'rts': y = flt(y, 5200, 'low', 1) * .8
    y = y * .30 / rms(e[int(.6 * SR):int(2.2 * SR)]); y = np.tanh(y * 1.05) / 1.05; m = int(min(.5, dur / 5) * SR); y[-m:] *= np.linspace(1, 0, m)[:, None]; return y.astype(np.float32)


A.launch = launch; slowmo = A.slowmo


def drive(name, tail=0.):
    import clipsisk as C
    k, m = C.get(name); V0 = C.C.V0D; dur = float(k['t'][-1]) + tail; n = int(dur * SR); T = np.arange(n) / SR; v = np.hypot(np.gradient(k['x'], k['t']), np.gradient(k['y'], k['t'])) if name != 'drive_loop' else np.full(len(k['t']), V0); q = np.interp(T, k['t'], gaussian_filter1d(v, 3)); q = q / max(q.max(), 1e-3)
    eng = loop(chain((src('x2', 6.5, 9.9), src('x2', 10., 13.3)))); near_ = loop(chain((src('x2', 34.2, 37.1), src('x2', 41.2, 43.4)))); road = loop(flt(src('kapyar', 5., 14.6), 60, 'high'))
    y = play(eng, .84 + .20 * q) * (.42 + .58 * q)[:, None] + .70 * play(near_, .72 + .28 * q) * (.12 + .88 * q)[:, None] + .45 * play(road, .6 + .4 * q) * (q ** 1.3)[:, None]
    if name == 'brake_stop': t0 = k['t'][np.argmax(v < .06)] + .10; a = flt(src('p', 20.35, 21.4, os.environ['REF_AUDIO']), 900, 'high'); a = edge(a / np.abs(a).max(), .015, .35); put(y, a, t0, 2.4)
    return y, m


def hydro(name, tail=0.):
    """Агрегат гудит всё время, под нагрузкой громче; привод стрелы слышен, пока она идёт; створки и упоры в конце хода щёлкают."""
    import clipsisk as C
    k, m = C.get(name); t = k['t']; n = int((float(t[-1]) + tail) * SR); T = np.arange(n) / SR; act = np.zeros(len(t)); arm = np.zeros(len(t))
    for c in C.KEYS:
        q = np.abs(np.gradient(k[c], t))
        if q.max() < 1e-3: continue
        q = np.clip(q / q.max() * 1.6, 0, 1); act = np.maximum(act, q * dict(a=1., s=.8, r=.6, d=.6, l=.7, c=.4)[c[0]]); arm = np.maximum(arm, q if c[0] == 'a' else 0)
    S_ = lambda a: (lambda b: np.pad(b, (0, max(0, n - len(b))), 'edge')[:n])(gaussian_filter1d(np.interp(T, t, a)[::48], 60).repeat(48)); a, r = S_(act), S_(arm)
    gen = loop(chain((src('kapyar', 19., 28.), src('kapyar', 28., 36.8)))); unit = loop(src('donguz', 21.6, 28.5), .8); lift = loop(flt(src('donguz', 18.15, 21.3), 70, 'high'))
    y = play(gen, .94 + .09 * a) * (.40 + .60 * a)[:, None] + .40 * play(unit, .94 + .10 * a) * (.25 + .75 * a)[:, None] + .75 * play(lift, .92 + .12 * r) * (r ** 1.3)[:, None]; cl = src('a0915', 15.0, 15.32, os.environ['REF400S']); cl = edge(cl / np.abs(cl).max(), .004, .15); low = resample_poly(cl, 3, 2, axis=0)
    for c, g in (('aL', 2.), ('aR', 2.), ('roofL', 1.2), ('roofR', 1.2), ('doorL', .9), ('doorR', .9), ('sL', 1.5), ('sR', 1.5), ('cL', 1.)):
        d = np.abs(np.gradient(k[c], t)) > .004
        if d.any(): e = float(t[np.nonzero(d)[0][-1]]); put(y, low if c[0] in 'as' else cl, e, g * 1.9)
    return y, m


def idle(): n = 5 * SR; return play(loop(src('donguz', 21.6, 28.5), .8), np.full(n, .97)) * .5 + .8 * play(loop(src('kapyar', 19., 30.)), np.full(n, .97))


if __name__ == '__main__':
    pre = '9p78_' if MM else '9p701_'
    def W(name, y, ogg=True):
        y = y.astype(np.float32); ogg and sf.write(os.path.join(OUT, name + '.ogg'), y, SR, format='OGG', subtype='VORBIS')
        if OUTW: os.makedirs(OUTW, exist_ok=True); sf.write(os.path.join(OUTW, f'{CAR}_{name}.wav'), y, SR, subtype='PCM_16')
        print(f'{name:28s} {len(y) / SR:5.2f} с  пик {np.abs(y).max():.2f}  громкость {20 * math.log10(rms(y)):.1f} дБ{"" if ogg else "  (только для ролика)"}')
    W(pre + 'launch_near', launch(8.)); W(pre + 'launch_rts', launch(8., view='rts')); W(pre + 'launch_slow', slowmo(6.)); W(pre + 'launch_pair_rts', launch(12., ((0., 1.), (3., 1.)), 'rts'))
    if MM: W('engine_idle', seamless(master(idle())))
    import clipsisk as C
    for n in C.NAMES:
        if n in ('idle', 'drive_turn_right'): continue
        mv = n.startswith(('drive', 'brake')); lp = n == 'drive_loop'; ext = 4. - C.get(n)[0]['t'][-1] + .8 if lp else 0.; y, _ = drive(n, ext) if mv else hydro(n, ext)
        for v in ('near', 'rts'): q = master(y, v); q = seamless(q) if lp else fades(q); W(('truck_' if mv else pre) + n.replace('_left', '') + ('_rts' if v == 'rts' else ''), q, MM or not mv)
