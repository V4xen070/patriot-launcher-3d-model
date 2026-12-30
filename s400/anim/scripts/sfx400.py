"""Звуки С-400 из настоящих записей: python sfx400.py [папка для wav роликов]  ->  s400/anim/sounds/*.ogg
Все куски, кроме выпуска воздуха, взяты со звуковых дорожек роликов Минобороны РФ о С-400 (Mil.ru, CC BY 4.0, ссылки в docs/S400_REFERENCES.md). REF400: папка с v2013.wav, a0915.wav, kavkaz.wav (вне репозитория).
v2013   0,05-2,42 двигатель станции на МЗКТ проходит мимо; 4,85-7,30 гул под днищем на ходу; 7,40-9,70 колёса; 16,24-20,25 близкий пуск целиком, звук синхронный с кадром; 21,40-24,95 дальний рёв; 30,20-33,75 второй близкий пуск
a0915   0,95-2,95 пусковая с контейнерами проходит мимо; 8,95-12,05 работающий агрегат и гидравлика; 12,20-14,70 насос подъёма контейнеров; 15,00-15,30 стопор; 16,15-16,60 контейнеры встают на землю; 16,85-20,00 станция с вращающейся антенной
kavkaz  10,05-13,80 и 14,00-17,90 рёв издалека; 74,00-79,70 гул станции
Выпуск воздуха из тормозов: DVIDS 586378, общественное достояние (REF_AUDIO/p.wav, 20,35-21,4 с): в роликах С-400 его не слышно."""
import sys, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly
from scipy.ndimage import gaussian_filter1d
OUTW = sys.argv[1] if __name__ == '__main__' and len(sys.argv) > 1 else None
from k400 import *
SR = 48000; OUT = os.path.join(ANIM, 'sounds'); R4 = os.environ['REF400']; os.makedirs(OUT, exist_ok=True); flt = lambda x, f, kind, o=2: sosfilt(butter(o, f, kind, fs=SR, output='sos'), x, axis=0); _S = {}


def src(n, a, b, d=None):
    if n not in _S: x, r = sf.read(os.path.join(d or R4, n + '.wav'), always_2d=True); _S[n] = (resample_poly(x, SR, r, axis=0) if r != SR else x)[:, :2]; _S[n] = _S[n] if _S[n].shape[1] == 2 else np.repeat(_S[n], 2, 1)
    return _S[n][int(a * SR):int(b * SR)].copy()


def edge(x, a, b): n, m = max(1, int(a * SR)), max(1, int(b * SR)); x = x.copy(); x[:n] *= np.linspace(0, 1, n)[:, None]; x[len(x) - m:] *= (np.linspace(1, 0, m) ** 1.5)[:, None]; return x
def rms(x): return np.sqrt((x ** 2).mean()) + 1e-9
def loop(x, xf=.6): k = int(xf * SR); w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; y = x[:-k].copy(); y[:k] = y[:k] * w + x[-k:] * w[::-1]; return y / rms(y)
def play(l, rate): p = np.cumsum(rate) % (len(l) - 1); i = p.astype(int); f = (p - i)[:, None]; return l[i] * (1 - f) + l[(i + 1) % len(l)] * f
def put(y, x, t, g=1.): i = int(t * SR); a = max(0, -i); i = max(i, 0); m = min(len(x) - a, len(y) - i); y[i:i + m] += g * x[a:a + m] if m > 0 else 0


def chain(P, xf=.35):
    """Несколько кусков одного звука подряд с плавными стыками: петля длиннее и не так заметна."""
    k = int(xf * SR); w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; y = P[0] / rms(P[0])
    for p in P[1:]: p = p / rms(p); y = np.concatenate((y[:-k], y[-k:] * w[::-1] + p[:k] * w, p[k:]))
    return y


def master(y, view='near', level=.11):
    y = flt(y, 5200, 'low', 1) * .7 if view == 'rts' else y; y = flt(y, 32, 'high'); y = y * level / rms(y); y = np.tanh(y * 1.1) / 1.1; return y / max(1., np.abs(y).max() / .97)


# --- пуск ---------------------------------------------------------------------------------
CAP, SEG = 16.417, 16.24      # в записи крышка рвётся на 16,417 с ролика
def near():
    """Близкий пуск одним куском, как записан; дальше рёв уходит вдаль на соседних записях."""
    x = src('v2013', SEG, 20.25); L = .55; k = int(L * SR); w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; g = lambda q: q / rms(q[:SR]); a = rms(x[int(1.6 * SR):int(2.6 * SR)]); tail = np.concatenate([edge(g(src('kavkaz', 14.3, 17.9)), .0, 0.), ]); far = g(src('v2013', 21.5, 24.95))
    t = np.arange(len(tail)) / SR; tail = flt(tail, 2600, 'low', 1) * (a * .62 * np.exp(-t / 2.6))[:, None]; t = np.arange(len(far)) / SR; far = flt(far, 1500, 'low', 1) * (a * .30 * np.exp(-t / 1.7))[:, None]; k2 = int(1.2 * SR); w2 = np.sin(np.linspace(0, np.pi / 2, k2))[:, None]
    tail[:k] *= w; x[-k:] *= w[::-1]; y = np.zeros((len(x) + len(tail) + len(far), 2)); put(y, x, 0); tail[-k2:] *= w2[::-1]; put(y, tail, len(x) / SR - L); far[:k2] *= w2; put(y, far, (len(x) + len(tail)) / SR - L - 1.2); J = len(x) / SR - L
    q = flt(x[int(1.5 * SR):int(3.3 * SR)], 190, 'low', 3); lv = rms(q); q = loop(q, .5) * lv; m = len(y) - int(J * SR); t = np.arange(m) / SR; y[-m:] += play(q, np.linspace(1., .82, m)) * (np.minimum(t / L, 1.) ** .5 * np.exp(-t / 1.5))[:, None]      # у дальних записей нет низов: рокот из этой же записи затухает плавно
    y = y[:int(9.6 * SR)]; y[-SR:] *= (np.linspace(1, 0, SR) ** 1.5)[:, None]; return y


def launch(dur, shots=((0., 1.),), view='near'):
    """t = 0: ракета тронулась. Крышка в записи и в клипе в одно и то же время, зажигание тоже: пауза между ними в клипе снята с этого же ролика."""
    e = near(); y = np.zeros((int((dur + 10) * SR), 2))
    for t0, g in shots: put(y, e, t0 + T_OPEN - (CAP - SEG), g)
    y = y[:int(dur * SR)]; low = flt(y, 110, 'low') * .5; y = y + low
    if view == 'rts': y = flt(y, 5200, 'low', 1) * .8
    y = y * .30 / rms(e[int(1.3 * SR):int(2.3 * SR)]); y = np.tanh(y * 1.05) / 1.05; m = int(min(.5, dur / 5) * SR); y[-m:] *= np.linspace(1, 0, m)[:, None]; return y.astype(np.float32)


def slowmo(dur, rate=5):
    y = launch(dur / rate + .6); q = np.arange(int(dur * SR)) / rate; y = np.stack([np.interp(q, np.arange(len(y)), c) for c in y.T], 1); y = np.tanh(y * 1.8) * .75; m = int(.4 * SR); y[-m:] *= np.linspace(1, 0, m)[:, None]; return y.astype(np.float32)


# --- движение -----------------------------------------------------------------------------
def drive(name, tail=0.):
    import clips400 as C
    k, m = C.get(name); dur = float(k['t'][-1]) + tail; n = int(dur * SR); T = np.arange(n) / SR; v = np.hypot(np.gradient(k['x'], k['t']), np.gradient(k['y'], k['t'])) if name != 'drive_loop' else np.full(len(k['t']), C.V0D); q = np.interp(T, k['t'], gaussian_filter1d(v, 3)); q = q / max(q.max(), 1e-3)
    eng = loop(chain((src('v2013', .05, 2.42), src('a0915', .98, 2.95)))); low = loop(chain((src('v2013', 4.9, 7.28), src('v2013', 2.6, 4.7)))); whl = loop(flt(src('v2013', 7.42, 9.70), 160, 'high'))
    y = play(eng, .80 + .22 * q) * (.40 + .60 * q)[:, None] + .85 * play(low, .62 + .38 * q) * (.22 + .78 * q)[:, None] + .55 * play(whl, .45 + .55 * q) * (q ** 1.4)[:, None]
    if name == 'brake_stop':
        t0 = k['t'][np.argmax(v < .06)] + .10; a = flt(src('p', 20.35, 21.4, os.environ['REF_AUDIO']), 900, 'high'); a = edge(a / np.abs(a).max(), .015, .35); put(y, a, t0, 2.6)
    return y, m


def hydro(name, tail=0.):
    """Подъём: агрегат и гидравлика, насос слышен, пока что-то двигается; в конце стопор и удар контейнеров о землю."""
    import clips400 as C
    k, m = C.get(name); t = k['t']; n = int((float(t[-1]) + tail) * SR); T = np.arange(n) / SR; d = lambda a: gaussian_filter1d(np.abs(np.gradient(np.asarray(a, float).reshape(len(t), -1), t, axis=0)).max(1), 1.2); act = np.zeros(len(t))
    for c, g in (('up', 1.), ('jack', .75), ('mast', .6), ('az', .55), ('slide', .35)):
        q = d(k[c]); act = np.maximum(act, g * np.clip(q / max(q.max() * .4, 1e-6), 0, 1)) if q.max() > 1e-3 else act
    a = np.interp(T, t, act); a = gaussian_filter1d(a[::48], 45).repeat(48)[:n]; a = np.pad(a, (0, n - len(a)), 'edge'); gen = loop(src('a0915', 8.95, 12.05)); st = loop(chain((src('a0915', 16.9, 19.95), src('kavkaz', 74.2, 79.6)))) if CAR == 'r92' else None; pump = loop(flt(src('a0915', 12.2, 14.68), 1700, 'high'), .5)
    y = play(gen, .90 + .13 * a) * (.30 + .70 * a)[:, None] + .32 * play(pump, .92 + .10 * a) * (a ** 1.5)[:, None]
    if st is not None: y = .55 * y * (.35 + .65 * a)[:, None] + .75 * play(st, np.full(n, 1.))
    if CAR != 'r92' and name == 'deploy_game':
        up = float(t[np.argmax(k['up'] > .9995)]); dn = float(t[np.argmin(np.abs(k['slide'] + C.DROP * .97))]); c = edge(src('a0915', 15.0, 15.32), .004, .15); put(y, c / np.abs(c).max(), up, 2.2); th = src('a0915', 16.18, 16.62); lo = resample_poly(th, 3, 1, axis=0); [put(y, edge(q / np.abs(q).max(), .003, e), dn, g) for q, e, g in ((th, .2, 1.6), (flt(lo, 380, 'low'), .6, 3.4))]
    return y, m


def idle():
    n = 5 * SR; y = play(loop(src('a0915', 8.95, 12.05)), np.full(n, .94)) * .8 + .45 * play(loop(src('v2013', .05, 2.42)), np.full(n, .72)); return y


def seamless(y, w=.8): w = int(w * SR); r = np.sqrt(np.linspace(0, 1, w))[:, None]; q = y[:-w].copy(); q[:w] = q[:w] * r + y[-w:] * r[::-1]; return q


def fades(y, a=.12, b=.24): return edge(y, a, b)


if __name__ == '__main__':
    pre = {'t2': '', 'p51': '', 'r92': 'radar_'}[CAR]; done = []
    def W(name, y, wav=None):
        y = y.astype(np.float32); sf.write(os.path.join(OUT, name + '.ogg'), y, SR, format='OGG', subtype='VORBIS')
        if OUTW: os.makedirs(OUTW, exist_ok=True); sf.write(os.path.join(OUTW, (wav or name) + '.wav'), y, SR, subtype='PCM_16')
        print(f'{name:22s} {len(y) / SR:5.2f} с  пик {np.abs(y).max():.2f}  громкость {20 * math.log10(rms(y)):.1f} дБ')
    if CAR == 't2':
        e = near(); g = .30 / rms(e[int(1.3 * SR):int(2.3 * SR)]); cut = int((T_IGN - T_OPEN + CAP - SEG - .02) * SR); W('launch_eject', np.tanh(edge(e[:cut], .01, .10) * g * 1.6) * .88); W('launch_engine', np.tanh(edge(e[cut:], .004, .5) * g * 1.05) / 1.05); W('launch_near', launch(8.)); W('launch_rts', launch(8., view='rts')); W('launch_slow', slowmo(6.)); W('launch_salvo_rts', launch(16., [(i * 3., 1.) for i in range(4)], 'rts'))
        W('engine_idle', seamless(master(idle())))
    import clips400 as C
    for n in C.NAMES:
        if n == 'idle' or n == 'drive_turn_right' or n == 'turn_right': continue
        lp = n in ('drive_loop', 'search'); ext = (4. - C.get(n)[0]['t'][-1] + .8 if n == 'drive_loop' else .8) if lp else 0.; y, _ = drive(n, ext) if n.startswith(('drive', 'brake')) else hydro(n, ext)
        for v in ('near', 'rts'):
            q = master(y, v); q = seamless(q) if lp else fades(q); nm = (pre if n[:5] not in ('drive', 'brake') else {'t2': 'truck_', 'p51': 'mzkt_', 'r92': 'mzkt_'}[CAR]) + n.replace('_left', '')
            if CAR == 'r92' and nm.startswith('mzkt'):
                if OUTW: sf.write(os.path.join(OUTW, f'{CAR}_{n}_{v}.wav'), q, SR, subtype='PCM_16')
                continue
            if CAR == 'p51' and not nm.startswith('mzkt'):      # подъём у обеих пусковых звучит одинаково
                if OUTW: sf.write(os.path.join(OUTW, f'{CAR}_{n}_{v}.wav'), q, SR, subtype='PCM_16')
                continue
            if v == 'near' or n in ('deploy_game', 'drive_turn_left', 'drive_loop'): W(nm + ('_rts' if v == 'rts' else ''), q, f'{CAR}_{n}_{v}')
            elif OUTW: sf.write(os.path.join(OUTW, f'{CAR}_{n}_{v}.wav'), q, SR, subtype='PCM_16')
