"""Звуки машины M-SHORAD из настоящих записей: python sfxms.py [папка для wav роликов] [клип,клип...]  ->  mshorad/anim/sounds/*.ogg
Все куски из роликов армии США на DVIDS, общественное достояние, ссылки в docs/MSHORAD_REFERENCES.md. REFMS: папка с wav этих роликов (вне репозитория).
109454632 (ролик 873196)  17,8-21,8 и 46,6-51,9 мотор «Страйкера» на холостых; 55-63 проходит мимо камеры
102821925 (ролик 429636)  5-15, 21,2-27,8 и 39-52 «Страйкеры» едут
111767586 (ролик 1010471) 14-26 низкий гул мотора вблизи
111318557 (ролик 978160)  48-52 ровный тон 1336 Гц, слышен рядом с M-SHORAD; что именно гудит, на записи не видно
p         (ролик 586378)  выпуск воздуха из тормозов
Отдельной записи привода башни на свободных роликах нет: вместо него этот тон, его высота меняется вместе со скоростью башни."""
import sys, soundfile as sf
OUTW = sys.argv[1] if __name__ == '__main__' and len(sys.argv) > 1 else None
from kms import *
os.environ['REF400'] = os.environ['REFMS']
import sfx400 as A
from sfx400 import SR, src, edge, rms, loop, play, put, chain, master, flt, seamless, fades, gaussian_filter1d
OUT = os.path.join(ANIM, 'sounds'); os.makedirs(OUT, exist_ok=True); A.OUT = OUT; M1, M2, M3, M4 = 'DOD_111318557', 'DOD_109454632', 'DOD_111767586', 'DOD_102821925'


def even(x, w=.35):
    """Громкость куска ровная: машина в записи то ближе, то дальше."""
    k = 480; m = len(x) // k; e = gaussian_filter1d((x[:m * k] ** 2).reshape(m, -1).mean(1), w * SR / k); return x / (np.sqrt(np.interp(np.arange(len(x)), (np.arange(m) + .5) * k, e))[:, None] + 1e-4)



def engine(): return loop(chain((src(M2, 46.7, 51.8), src(M2, 17.9, 21.7))))
def drive(name, tail=0.):
    import clipsms as C
    k, m = C.get(name); t = k['t']; n = int((float(t[-1]) + tail) * SR); T = np.arange(n) / SR; v = np.hypot(np.gradient(k['x'], t), np.gradient(k['y'], t)) if name != 'drive_loop' else np.full(len(t), C.C.V0D); q = np.interp(T, t, gaussian_filter1d(v, 3)); q = q / max(q.max(), 1e-3)
    road = loop(chain([even(src(M4, *q)) for q in ((5., 15.), (21.2, 27.8), (39., 52.))])); by = loop(even(src(M2, 55., 63.)))
    y = play(engine(), .92 + .34 * q) * (.55 + .45 * q)[:, None] + .80 * play(road, .70 + .30 * q) * (.05 + .95 * q)[:, None] + .55 * play(by, .68 + .32 * q) * (q ** 1.2)[:, None]
    if name == 'brake_stop': a = flt(src('p', 20.35, 21.4, os.environ['REF_AUDIO']), 900, 'high'); put(y, edge(a / np.abs(a).max(), .015, .35), t[np.argmax(v < .06)] + .10, 2.2)
    return y, m


def moving(name, tail=0.):
    """Мотор на холостых всё время; гул привода слышен, пока что-то поворачивается, и растёт со скоростью."""
    import clipsms as C
    k, m = C.get(name); t = k['t']; n = int((float(t[-1]) + tail) * SR); T = np.arange(n) / SR; a = np.zeros(len(t))
    for c, g, top in (('taz', 1., C.YAW_V), ('gun', .55, C.EL_V), ('pod', .55, C.EL_V), ('hell', .55, C.EL_V), ('hatch', .35, 1.), ('driver', .35, 1.), ('ramp', .8, .45)): a = np.maximum(a, g * np.clip(np.abs(np.gradient(k[c], t)) / top, 0, 1))
    a = gaussian_filter1d(np.interp(T, t, a)[::48], 40).repeat(48); a = np.pad(a, (0, max(0, n - len(a))), 'edge')[:n]; x = src(M1, 48., 52.); tone = loop(flt(flt(x, 1100, 'high', 4), 1600, 'low', 4), .5); low = loop(flt(src(M3, 14., 26.), 420, 'low'), .6)
    y = play(engine(), np.full(n, 1.)) * .75 + .62 * play(tone, .42 + .62 * a) * (a ** .8)[:, None] + .50 * play(low, .8 + .5 * a) * (a ** 1.1)[:, None]; th = src('p', 20.35, 20.50, os.environ['REF_AUDIO']); th = flt(edge(th / np.abs(th).max(), .002, .10), 700, 'low')
    for c, g in (('ramp', 2.4), ('driver', 1.3), ('hatch', 1.3)):
        d = np.abs(np.gradient(k[c], t)) > .004
        if d.any(): put(y, th / np.abs(th).max(), float(t[np.nonzero(d)[0][-1]]), g)      # люк или аппарель дошли до упора
    return y, m


def gun():
    """Очереди клипа fire_gun: выстрелы из ролика 978160, 67,8-69,6 с, расставлены по времени отката ствола."""
    import clipsms as C
    x = flt(src(M1, 67.80, 69.80), 45, 'high'); e = gaussian_filter1d(np.abs(x).mean(1), 60); i = int(np.argmax(e > .45 * e.max())); one = edge(x[max(0, i - 90):i + int(.27 * SR)], .001, .06); last = int(np.nonzero(e > .45 * e.max())[0][-1]); a = np.abs(one).max(); tail = x[max(0, last - int(.10 * SR)):]; n = int((float(C.get('fire_gun')[0]['t'][-1])) * SR); y = play(engine(), np.full(n, 1.)) * .05
    for q in C.SHOTS: put(y, one / a, q - 90 / SR, .8)
    for q in (C.SHOTS[4], C.SHOTS[-1]): put(y, edge(flt(tail, 900, 'low'), .05, .6) / a, q + .12, .5)
    return np.tanh(y * 1.2) * .8


if __name__ == '__main__':
    def W(name, y):
        y = y.astype(np.float32); sf.write(os.path.join(OUT, name + '.ogg'), y, SR, format='OGG', subtype='VORBIS')
        if OUTW: os.makedirs(OUTW, exist_ok=True); sf.write(os.path.join(OUTW, 'ms_' + name + '.wav'), y, SR, subtype='PCM_16')
        print(f'{name:24s} {len(y) / SR:5.2f} с  пик {np.abs(y).max():.2f}  громкость {20 * math.log10(rms(y)):.1f} дБ', flush=True)
    if len(sys.argv) < 3 or 'drive_loop' in sys.argv[2]: W('engine_idle', seamless(master(play(engine(), np.full(6 * SR, 1.)))))
    import clipsms as C; ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else C.NAMES
    if 'fire_gun' in ONLY: y = gun(); W('gun_burst', fades(y)); W('gun_burst_rts', fades(flt(y, 5200, 'low', 1) * .8))
    for n in C.NAMES:
        if n in ('idle', 'drive_turn_right', 'turret_right', 'fire_gun') or n not in ONLY: continue
        mv = n.startswith(('drive', 'brake')); lp = n in ('drive_loop', 'search'); ext = (4. - C.get(n)[0]['t'][-1] + .8 if n == 'drive_loop' else .8) if lp else 0.; y, _ = drive(n, ext) if mv else moving(n, ext)
        for v in ('near', 'rts'): q = master(y, v); W(n.replace('_left', '') + ('_rts' if v == 'rts' else ''), seamless(q) if lp else fades(q))
