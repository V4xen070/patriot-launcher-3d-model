"""Звуки M109A6: M109_SHOT=<звук ролика DVIDS 912344> python sounds_m109.py [fire]   ->  anim/m109a6/sounds   (48 кГц)
Двигатель и езда: настоящая M109, https://www.dvidshub.net/video/795698, общественное достояние, Польша, май 2021. Файлы берутся готовыми у XM975 Roland (anim/xm975/scripts/sounds_xm975.py): шасси и двигатель те же.
Выстрел: настоящие выстрелы M109A6, https://www.dvidshub.net/video/912344, общественное достояние, Польша, февраль 2024.
Приводы башни и ствола: записи «Патриота» из anim/sounds (тоже DVIDS)."""
import os, sys, shutil, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.abspath(os.path.join(HERE, '..', '..')); sys.path[:0] = [os.path.join(AN, 'nike_ajax', 'scripts')]
from sounds_nike import SR, flt, rms, loop, flat, play, rd, clunk, edge, seam, drive, save, clip_speed
from scipy.signal import resample_poly, butter, sosfilt
D = 'm109a6'; FIRE = 'fire' in sys.argv; Y = sf.read(os.environ['M109_SHOT'], always_2d=True)[0]
lp = lambda y, f, o=2: sosfilt(butter(o, f, 'low', fs=SR, output='sos'), y, axis=0); hp = lambda y, f: sosfilt(butter(2, f, 'high', fs=SR, output='sos'), y, axis=0)


def blow(t0, dur=4.):
    """один выстрел с записи, начало точно по скачку. Автомат громкости камеры поднимал фон после удара, поэтому спад возвращён: быстрый удар, потом затихающий раскат"""
    i = int((t0 - .15) * SR); w = np.abs(Y[i:i + int(.3 * SR)]).max(1); i += int(np.argmax(w > .45 * w.max())) - int(.004 * SR); y = Y[i:i + int(dur * SR)].copy(); y = np.r_[y, np.zeros((max(0, int(dur * SR) - len(y)), 2))]; t = np.arange(len(y)) / SR; return hp(y, 28) * (np.minimum(1, t / .003) * (np.exp(-(t / .16) ** 1.6) + .30 * np.exp(-t / .55) + .07 * np.exp(-t / 1.5)))[:, None]


def shot(cut=None, low=1., crack=1., tail=0.):
    """три настоящих выстрела, сведённые в один удар; низ: тот же удар, пересчитанный на октаву ниже"""
    a, b, c = blow(29.40, 3.2), blow(9.96, 2.7), blow(36.28, 3.2); n = int(4. * SR); y = np.zeros((n, 2))
    for q, g in ((a, 1.), (b, .55)): y[:len(q)] += g * crack * q
    d = lp(resample_poly(c, 2, 1, axis=0), 170)[:n]; y[:len(d)] += low * 1.5 * d
    if tail: k = lp(resample_poly(a, 3, 1, axis=0), 240)[:n]; o = int(.35 * SR); y[o:] += tail * k[:n - o]      # раскат, который возвращается от леса
    return lp(y, cut) if cut else y


def gun():
    """подъём ствола и стопор по скоростям клипа"""
    az = rd('azimuth_near'); serv = loop(flat(az[int(.8 * SR):-int(.8 * SR)]), .5); gen = loop(rd('generator_idle'), .6); v = clip_speed(D, 'gun_up', ['gun']); y = drive(v / v.max(), serv, gen, .95, .40, 1.); y = y / rms(y) + clunk(len(y), len(y) / SR - .42, .6, (110, 250, 600), 36.); save(D, 'gun_up', edge(y, .03, .2), -23)
    v, w = clip_speed(D, 'gun_deploy', ['gun']), clip_speed(D, 'gun_deploy', ['lock']); y = drive(v / v.max(), serv, gen, .95, .40, 1.) + drive(w / w.max(), serv, gen, .60, .25, .35); y = y / rms(y); t1 = 3.68
    for t0, a, M in ((1.50, .8, (160, 380, 900, 1900)), (t1, 1.1, (90, 210, 520, 1300)), (t1 + .12, .5, (130, 330, 840))): y += clunk(len(y), t0, a, M, 32., int(t0 * 10))
    save(D, 'gun_deploy', edge(y, .03, .2), -21)


if __name__ == '__main__':
    save(D, 'fire_near', edge(shot(None, 1.1, 1., .20), .001, .8), -17); save(D, 'fire_rts', edge(shot(5200, 1.0, .9, .30), .001, .8), -19); save(D, 'fire_far', edge(shot(1100, .8, .8, .9), .002, .8), -22)
    if FIRE: sys.exit()
    gun(); [shutil.copy(os.path.join(AN, 'xm975', 'sounds', n + '.ogg'), os.path.join(AN, D, 'sounds')) for n in ('engine_idle', 'engine_drive', 'start_move', 'brake_stop')]
    az = rd('azimuth_near'); serv = loop(flat(az[int(.8 * SR):-int(.8 * SR)]), .5); gen = loop(rd('generator_idle'), .6)
    for nm, out in (('turret_180', 'turret_180'), ('turret_left', 'turret_90')): v = clip_speed(D, nm, ['az']); y = drive(v / v.max(), serv, gen, .75, .40, 1.); y = y / rms(y) + clunk(len(y), len(y) / SR - .42, .7, (80, 190, 440, 1000), 34.); save(D, out, edge(y, .03, .2), -22)
    save(D, 'turret_loop', seam(play(serv, np.full(int(3.6 * SR), 1.15))), -22, True)
