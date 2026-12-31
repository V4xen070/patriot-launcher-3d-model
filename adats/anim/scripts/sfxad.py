"""Звуки ADATS из настоящих записей «Брэдли»: python sfxad.py [папка для wav роликов] [клип,клип...]  ->  adats/anim/sounds/*.ogg
Все куски из роликов армии США на DVIDS, общественное достояние, ссылки в docs/ADATS_REFERENCES.md. REFAD: папка с wav этих роликов (вне репозитория), имя файла = номер ролика.
897660  22-29,4 мотор на холостых и подгазовка; 32,2-44 разворот на бетоне; 76-82 проходит мимо камеры
958164  114-128 едет, камера рядом с гусеницей; 48,25-49,0 аппарель упала на землю; 70,2-71,1 аппарель закрылась
992384  92,3-94,8 катки и гусеница вплотную
843087  38,35-40,1 одиночные выстрелы 25-мм пушки и эхо
978160  48-52 ровный тон 1336 Гц рядом с M-SHORAD, 1010471 14-26 низкий гул. Записи башни ADATS нет, привод башни собран из них: высота меняется вместе со скоростью башни."""
import sys, soundfile as sf
OUTW = sys.argv[1] if __name__ == '__main__' and len(sys.argv) > 1 else None
from kad import *
os.environ['REF400'] = os.environ['REFAD']
import sfx400 as A
from sfx400 import SR, src, edge, rms, loop, play, put, chain, master, flt, seamless, fades, gaussian_filter1d
OUT = os.path.join(ANIM, 'sounds'); os.makedirs(OUT, exist_ok=True); A.OUT = OUT


def even(x, w=.35):
    """Громкость куска ровная: машина в записи то ближе, то дальше."""
    k = 480; m = len(x) // k; e = gaussian_filter1d((x[:m * k] ** 2).reshape(m, -1).mean(1), w * SR / k); return x / (np.sqrt(np.interp(np.arange(len(x)), (np.arange(m) + .5) * k, e))[:, None] + 1e-4)


def engine(): return loop(even(src('897660', 22., 29.4), .8))
def clank(a, b, n='958164', lo=60): x = flt(src(n, a, b), lo, 'high'); x = x[max(0, int(np.argmax(np.abs(x).max(1) > .5 * np.abs(x).max())) - 240):]; return edge(x / np.abs(x).max(), .002, .25)


def drive(name, tail=0.):
    """Мотор тянется за скоростью, лязг гусеницы за скоростью бортов; на развороте на месте добавляется скрежет резины по твёрдому."""
    import clipsad as K
    k, m = K.get(name); t = k['t']; n = int((float(t[-1]) + tail) * SR); T = np.arange(n) / SR; v = (np.abs(np.gradient(k['left'], t)) + np.abs(np.gradient(k['right'], t))) / 2; w = np.abs(np.gradient(k['right'] - k['left'], t)) / 2
    f = lambda a: np.interp(T, t, gaussian_filter1d(a, 2.5)); q = np.clip(f(v) / K.C.V0D, 0, 1.2); s = np.clip(f(w) / 1.1, 0, 1); q = np.maximum(q, .45 * s) if name.startswith('pivot') else q; load = gaussian_filter1d(q[::48], 180).repeat(48)[:n]; load = np.pad(load, (0, n - len(load)), 'edge')
    road = loop(chain([even(src('958164', 114.2, 120.8)), even(src('958164', 121.2, 127.8))])); near = loop(flt(even(src('992384', 92.3, 94.8), .5), 180, 'high'), .5); by = loop(chain([even(src('897660', 76.2, 81.8)), even(src('897660', 50.5, 58.5))])); sc = loop(even(src('897660', 32.4, 43.6)))
    return play(engine(), .94 + .42 * load) * (.60 + .40 * load)[:, None] + .85 * play(road, .74 + .30 * q) * (np.minimum(q, 1) ** .9)[:, None] + .42 * play(near, .62 + .45 * q) * (np.minimum(q, 1) ** 1.1)[:, None] + .40 * play(by, .72 + .30 * q) * (q ** 1.2)[:, None] + (.95 if name.startswith('pivot') else .45) * play(sc, .92 + .12 * s) * (s ** .8)[:, None], m


def moving(name, tail=0.):
    """Мотор на холостых всё время; гул привода слышен, пока что-то поворачивается, и растёт со скоростью."""
    import clipsad as K
    k, m = K.get(name); t = k['t']; n = int((float(t[-1]) + tail) * SR); T = np.arange(n) / SR; a = np.zeros(len(t))
    for c, g, top in (('taz', 1., K.YAW_V), ('lift', .60, K.EL_V), ('gun', .40, K.EL_V), ('eye', .30, K.EL_V), ('radar', .16, K.RAD_V), ('driver', .25, 1.), ('ramp', .75, .34)): a = np.maximum(a, g * np.clip(np.abs(np.gradient(k[c], t)) / top, 0, 1))
    a = gaussian_filter1d(np.interp(T, t, a)[::48], 40).repeat(48); a = np.pad(a, (0, max(0, n - len(a))), 'edge')[:n]; tone = loop(flt(flt(src('978160', 48., 52.), 1100, 'high', 4), 1600, 'low', 4), .5); low = loop(flt(src('1010471', 14., 26.), 420, 'low'), .6)
    y = play(engine(), np.full(n, 1.)) * .75 + .50 * play(tone, .36 + .50 * a) * (a ** .8)[:, None] + .55 * play(low, .78 + .5 * a) * (a ** 1.1)[:, None]; shut = name.endswith('close')
    d = np.nonzero(np.abs(np.gradient(k['ramp'], t)) > .004)[0]
    if len(d): put(y, clank(70.2, 71.1) if shut else clank(48.2, 49.), float(t[d[-1]]) - .02, 3.4)      # аппарель дошла до упора
    d = np.nonzero(np.abs(np.gradient(k['driver'], t)) > .004)[0]
    if len(d): put(y, flt(clank(70.2, 70.5), 900, 'low'), float(t[d[-1]]), 1.1)
    return y, m


def gun():
    """Очереди клипа fire_gun: выстрелы из ролика 843087, расставлены по времени отката ствола. Эхо взято после четвёртого выстрела записи, он на 0,856 с позже первого."""
    import clipsad as K
    x = flt(src('843087', 38.33, 40.15), 40, 'high'); e = gaussian_filter1d(np.abs(x).mean(1), 60); i = int(np.argmax(e > .35 * e.max())); one = edge(x[max(0, i - 90):i + int(.272 * SR)], .001, .05); a = np.abs(one).max(); tail = x[i - 90 + int((.856 + .12) * SR):]; n = int(float(K.get('fire_gun')[0]['t'][-1]) * SR); y = play(engine(), np.full(n, 1.)) * .05
    for q in K.SHOTS: put(y, one / a, q - 90 / SR, .85)
    for q in (K.SHOTS[4], K.SHOTS[-1]): put(y, edge(tail, .03, .6) / a, q + .12, .8)
    return np.tanh(y * 1.2) * .8


if __name__ == '__main__':
    def W(name, y):
        y = y.astype(np.float32); sf.write(os.path.join(OUT, name + '.ogg'), y, SR, format='OGG', subtype='VORBIS')
        if OUTW: os.makedirs(OUTW, exist_ok=True); sf.write(os.path.join(OUTW, 'ad_' + name + '.wav'), y, SR, subtype='PCM_16')
        print(f'{name:24s} {len(y) / SR:5.2f} с  пик {np.abs(y).max():.2f}  громкость {20 * math.log10(rms(y)):.1f} дБ', flush=True)
    import clipsad as K; ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else K.NAMES
    if 'idle' in ONLY: W('engine_idle', seamless(master(play(engine(), np.full(6 * SR, 1.)))))
    if 'fire_gun' in ONLY: y = gun(); W('gun_burst', fades(y)); W('gun_burst_rts', fades(flt(y, 5200, 'low', 1) * .8))
    for n in K.NAMES:
        if n in ('idle', 'fire_gun') or n.endswith('_right') or n not in ONLY: continue
        mv = n.startswith(('drive', 'brake', 'pivot')); lp = n in ('drive_loop', 'search', 'radar'); ext = (4. - K.get(n)[0]['t'][-1] + .8 if n == 'drive_loop' else .8) if lp else 0.; y, _ = drive(n, ext) if mv else moving(n, ext)
        for v in ('near', 'rts'): q = master(y, v); W(n.replace('_left', '') + ('_rts' if v == 'rts' else ''), seamless(q) if lp else fades(q))
