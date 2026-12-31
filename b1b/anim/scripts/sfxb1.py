"""Звуки B-1B из настоящих записей: python sfxb1.py [папка для wav роликов] [звук,звук...]  ->  b1b/anim/sounds/*.ogg
Двигатели только с роликов B-1B ВВС США на DVIDS, общественное достояние, ссылки в docs/B1B_REFERENCES.md. REFB1: папка с wav этих роликов (вне репозитория), имя файла = номер ролика.
543783  2-20 холостой ход перед носом самолёта; 126-143 и 146-162 рулит вплотную к камере; 226-250 взлёт на форсаже мимо камеры; 340-365 посадка
774011  10,9-47 взлёт и уход вдаль; 543037  9-16 форсаж приближается
Чужие куски, потому что отдельно у B-1B их никто не записал: 1010471 низкий гул и 978160 ровный тон (M-SHORAD) для гидравлики, 958164 удар стальной аппарели «Брэдли» для упоров и замков, 897660 скрежет резины по бетону для касания."""
import sys, soundfile as sf
OUTW = sys.argv[1] if __name__ == '__main__' and len(sys.argv) > 1 else None; ONLY = sys.argv[2].split(',') if __name__ == '__main__' and len(sys.argv) > 2 else None; sys.argv = sys.argv[:1]
from kb1 import *
os.environ['REF400'] = os.environ['REFB1']
import sfx400 as A
from sfx400 import SR, src, edge, rms, loop, play, put, chain, master, flt, seamless, fades, gaussian_filter1d
OUT = os.path.join(ANIM, 'sounds'); os.makedirs(OUT, exist_ok=True); A.OUT = OUT
sm = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1))


def even(x, w=.35):
    """Громкость куска ровная: самолёт в записи то ближе, то дальше."""
    k = 480; m = len(x) // k; e = gaussian_filter1d((x[:m * k] ** 2).reshape(m, -1).mean(1), w * SR / k); return x / (np.sqrt(np.interp(np.arange(len(x)), (np.arange(m) + .5) * k, e))[:, None] + 1e-4)


_L = {}
def L(n):
    """Петли, из которых собрано всё остальное."""
    if n not in _L: _L[n] = dict(idle=lambda: loop(even(src('543783', 2.5, 19.5), .8), 1.), taxi=lambda: loop(chain([even(src('543783', 128., 142.5)), even(src('543783', 146., 158.))]), 1.), ab=lambda: loop(chain([even(src('774011', 11.2, 17.2), .5), even(src('543037', 10.5, 15.9), .5), even(src('543783', 240.5, 246.5), .5)], .8), 1.), far=lambda: loop(chain([even(src('774011', 18., 27.), .7), even(src('543037', 1., 8.5), .7)], .8), 1.), hyd=lambda: loop(flt(src('1010471', 14., 26.), 420, 'low'), .6), tone=lambda: loop(flt(flt(src('978160', 48., 52.), 1100, 'high', 4), 1600, 'low', 4), .5), wind=lambda: loop(flt(even(src('774011', 19., 30.), .5), 1100, 'high', 2), .8))[n]()
    return _L[n]


def clank(a, b, lo=60, hi=0): x = flt(src('958164', a, b), lo, 'high'); x = flt(x, hi, 'low') if hi else x; x = x[max(0, int(np.argmax(np.abs(x).max(1) > .5 * np.abs(x).max())) - 240):]; return edge(x / np.abs(x).max(), .002, .25)
LOCK = lambda: clank(70.2, 71.1); THUD = lambda: clank(48.2, 49., 45, 1400)
def axis(T): return np.arange(int(T * SR)) / SR
def g(v): return np.asarray(v)[:, None]


def hydro(T, t, act):
    """Гул привода слышен, пока что-то поворачивается, и растёт со скоростью."""
    a = gaussian_filter1d(np.interp(T, t, act)[::48], 45).repeat(48); a = np.pad(a, (0, max(0, len(T) - len(a))), 'edge')[:len(T)]; return .62 * play(L('hyd'), .84 + .34 * a) * g(a ** .8) + .20 * play(L('tone'), .40 + .28 * a) * g(a)


def act(k, W): t = k['t']; o = np.zeros(len(t)); [o.__iadd__(w * np.clip(np.abs(np.gradient(k[q], t)) / top, 0, 1)) for q, w, top in W]; return np.clip(o, 0, 1.2)
MOVE = (('sweep', .9, 9.), ('gear', .8, .11), ('flaps', .5, .4), ('slats', .3, .4), ('bay1', .5, .6), ('bay2', .5, .6), ('bay3', .5, .6), ('drum1', .25, 45.), ('drum2', .25, 45.), ('drum3', .25, 45.))


def clip(name, tail=0.):
    import clipsb1 as K
    k, m = K.get(name); t = k['t']; T = axis(float(t[-1]) + tail); f = lambda v: np.interp(T, t, v); n = len(T)
    if name in ('idle', 'controls_check'): y = play(L('idle'), np.ones(n)) + .8 * hydro(T, t, act(k, MOVE + (('stab', .4, 14.), ('rudder', .3, 20.), ('roll', .3, 12.), ('spL', .3, 1.), ('spR', .3, 1.))))
    elif name.startswith('taxi') or name == 'brake_stop': v = np.clip(f(k['v']) / K.C.V0D, 0, 1); y = play(L('idle'), .98 + .10 * v) * g(.75 - .2 * v) + .85 * play(L('taxi'), .90 + .10 * v) * g(.12 + .88 * v)
    elif name == 'takeoff':
        th = sm((T - .8) / 2.6); ab = sm((T - 2.6) / 1.1); cut = 1 - sm((T - 26.) / 4.); y = play(L('idle'), 1 + .42 * th) * g((1 - .8 * ab) * (1 + .5 * th)) + play(L('taxi'), .92 + .25 * th) * g(th * (1 - .75 * ab)) + 2.3 * play(L('ab'), .92 + .10 * ab + .03 * np.sin(T * .7)) * g(ab * (.18 + .82 * cut) * (1 - .22 * sm((T - 17) / 6))) + .9 * play(L('far'), np.ones(n)) * g(1 - cut)
        put(y, edge(src('774011', 11., 12.4), .02, .8) / .3, 2.62, 1.2); y += .7 * hydro(T, t, act(k, MOVE)); q = float(K.TO['gear']); put(y, LOCK(), q + 7.1, 2.0); put(y, LOCK(), q + 9.9, 2.2)
    elif name == 'approach': y = .9 * play(L('far'), .97 + .02 * np.sin(T)) + .30 * play(L('wind'), np.ones(n)) * g(.4 + .6 * f(k['gear'])) + 1.1 * hydro(T, t, act(k, MOVE)); put(y, THUD(), 2.0, 2.4); put(y, LOCK(), 10.9, 2.6); put(y, LOCK(), 11.15, 2.0)
    elif name == 'landing':
        d = K.LD['down']; v = f(k['v']) / 82; on = sm((T - d) / .15); stop = sm(v * 8); y = .85 * play(L('far'), np.ones(n)) * g(1 - .75 * sm((T - d + 1) / 3)) + .55 * play(L('idle'), 1 + .05 * v) * g(.3 + .7 * sm((T - d) / 4)) + .9 * play(flt(L('taxi'), 500, 'low'), .55 + .55 * v) * g(on * v ** .8) + .35 * play(L('wind'), .8 + .3 * v) * g(np.minimum(1, v * 1.2) * (.5 + .5 * sm((T - d - .5) / .7)))
        s = flt(even(src('897660', 34., 35.3), .2), 700, 'high'); [put(y, edge(s, .01, .5), d + q, a) for q, a in ((0., 1.5), (.12, 1.1), (K.LD['nose'] + 2.75 - d, .6))]; put(y, THUD(), d + .03, 3.2); put(y, THUD(), K.LD['nose'] + 2.8, 1.6); y += .5 * hydro(T, t, act(k, MOVE))
    else:
        fast = name in ('flight_fast', 'turn_fast_left', 'turn_fast_right'); r = np.abs(f(k['lean'])) / 60; b = 'ab' if fast else 'far'; sw = f(k['sweep']); y = play(L('ab' if fast else 'far'), 1 + .03 * r) * g(1 + .35 * r) + (.35 + .25 * fast) * play(L('wind'), .95 + .1 * r) * g(.6 + 1.1 * r)
        if name.startswith('sweep'): q = (sw - 25) / 42.5; y = play(L('far'), np.ones(n)) * g(1 - .55 * q) + 1.0 * play(L('ab'), np.ones(n)) * g(q) + .4 * play(L('wind'), np.ones(n)) * g(.5 + .5 * q)
        y += 1.0 * hydro(T, t, act(k, MOVE))
        if k['drop']:
            put(y, THUD(), .2, 1.8); put(y, LOCK(), 2.25, 1.6); put(y, LOCK(), float(t[-1]) - .35, 2.2)
            for t0, *_ in k['drop']: put(y, LOCK(), t0, 2.6); put(y, THUD(), t0 + .01, 2.2)
    return y, m


def missile():
    """Двигатель ракеты: маленький турбореактивный, собран из записи двигателей B-1B с повышенной высотой. Раскрытие крыльев, запуск, ход."""
    T = axis(6.); q = sm((T - 1.5) / 1.3); y = .9 * play(flt(L('taxi'), 900, 'high'), .7 + .95 * q) * g(q) + .7 * play(L('wind'), 1.05 + .15 * q) * g(.25 + .75 * q); put(y, clank(70.2, 70.6, 300), .55, 1.6); return y


if __name__ == '__main__':
    def W(name, y):
        if ONLY and name.replace('_rts', '') not in ONLY: return
        y = y.astype(np.float32); sf.write(os.path.join(OUT, name + '.ogg'), y, SR, format='OGG', subtype='VORBIS')
        if OUTW: os.makedirs(OUTW, exist_ok=True); sf.write(os.path.join(OUTW, 'b1_' + name + '.wav'), y, SR, subtype='PCM_16')
        print(f'{name:24s} {len(y) / SR:5.2f} с  пик {np.abs(y).max():.2f}  громкость {20 * math.log10(rms(y)):.1f} дБ  шов {np.abs(y[0] - y[-1]).max():.3f}', flush=True)
    import clipsb1 as K; X = lambda n: not ONLY or n in ONLY
    LEV = dict(takeoff=.17, flight_fast=.14, turn_fast=.14)
    for n in K.NAMES:
        m = n.replace('_left', '')
        if n.endswith('_right') or not X(m): continue
        lp = n in ('idle', 'taxi_loop', 'flight', 'flight_fast'); y, _ = clip(n, (6.8 - K.get(n)[0]['t'][-1]) if lp else 0.)
        for v in ('near', 'rts'): q = master(y, v, LEV.get(m, .11)); W(m + '_rts' * (v == 'rts'), seamless(q) if lp else fades(q))
    if X('afterburner'):
        for v in ('near', 'rts'): W('afterburner' + '_rts' * (v == 'rts'), seamless(master(play(L('ab'), np.ones(int(8 * SR))), v, .15)))
    if X('missile'):
        for v in ('near', 'rts'): W('missile' + '_rts' * (v == 'rts'), fades(master(missile(), v)))
    if X('flyby'):      # настоящий пролёт одним куском, как записан
        y = src('774011', 10.9, 34.); W('flyby', fades(master(y, 'near', .12))); W('flyby_rts', fades(master(y, 'rts', .12)))
