"""Звуки XM975 Roland: M109_WAV=<звук ролика DVIDS 795698, 48 кГц> python sounds_xm975.py   ->  anim/xm975/sounds
Двигатель и езда: настоящая M109, ролик армии США «M109 Paladin Howitzer B-roll», https://www.dvidshub.net/video/795698, общественное достояние, 7th Army Training Command, Польша, май 2021.
Пуск и приводы: настоящие записи Patriot из anim/sounds (тоже DVIDS). Записи самого Roland в открытом доступе не нашлось."""
import os, sys, numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); AN = os.path.abspath(os.path.join(HERE, '..', '..')); sys.path[:0] = [os.path.join(AN, 'nike_ajax', 'scripts')]
import sounds_nike as S
from sounds_nike import SR, flt, rms, loop, flat, read, play, rd, clunk, edge, seam, drive, save, clip_speed
from scipy.signal import resample_poly
D = 'xm975'; ONLY = 'reload' in sys.argv; X = None if ONLY else sf.read(os.environ['M109_WAV'], always_2d=True)[0]; cut = lambda a, b: X[int(a * SR):int(b * SR)]


def launch(dur, x0, low=None, up=1.2):
    """рёв Patriot, пересчитанный под маленькую ракету: горит 1,7 с, разгон 250 м/с2, звук выше тоном в 1,2 раза"""
    S.BURN = 1.7 * up; S.A0 = 250. / up ** 2; y = S.launch(dur * up, x0, low); return resample_poly(y, 10, int(round(10 * up)), axis=0)


def ride(v, idle, run):
    """двигатель и гусеницы по скорости 0..1: обороты и громкость растут вместе с ней"""
    v = np.clip(v, 0, 1); g = np.clip(v / .35, 0, 1) ** .7; return play(idle, .92 + .22 * v) * (1 - .55 * g)[:, None] + play(run, .80 + .20 * v) * (g * (.55 + .45 * v))[:, None]


def reload():
    """перезарядка: привод створок, рычагов и контейнеров по скоростям клипа, стук на упорах"""
    az = rd('azimuth_near'); serv = loop(flat(az[int(.8 * SR):-int(.8 * SR)]), .5); gen = loop(rd('generator_idle'), .6); n = 0; P = []
    for ch, lo, hi, g in ((['arm'], .85, .55, .5), (['door'], 1.05, .35, .35), (['swing'], .70, .50, 1.), (['drop'], .95, .30, .45)): v = clip_speed(D, 'reload', ch); P.append(drive(v / v.max(), serv, gen, lo, hi, g))
    y = sum(P); y = y / rms(y)
    for t0, a, M in ((.32, .5, (180, 420, 960, 2100)), (1.38, .45, (120, 290, 700)), (3.24, 1.0, (70, 160, 390, 900)), (4.18, .8, (85, 200, 470, 1100)), (4.62, .6, (110, 260, 640)), (5.46, 1.0, (75, 175, 420, 1000)), (7.55, .7, (90, 210, 500)), (8.36, .7, (150, 340, 800, 1700)), (8.76, .4, (96, 220, 510))): y += clunk(len(y), t0, a, M, 34., int(t0 * 10))
    save(D, 'reload', edge(y, .03, .2), -20)


if __name__ == '__main__':
    reload()
    if ONLY: sys.exit()
    idle = loop(flat(cut(138.6, 146.0)), .8); run = loop(flat(cut(126.4, 134.4)), 1.0)
    n = 8 * SR; save(D, 'engine_idle', seam(play(idle, np.full(int(8.6 * SR), 1.))), -21, True); save(D, 'engine_drive', seam(ride(np.ones(int(8.6 * SR)), idle, run)), -18, True)
    for nm, f in (('start_move', lambda t: S_(t, .3, 3.6)), ('brake_stop', lambda t: 1 - S_(t, .6, 3.3))):
        S_ = lambda t, a, b: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(np.clip((t - a) / (b - a), 0, 1)); t = np.arange(int((4. if nm == 'start_move' else 4.2) * SR)) / SR; y = ride(f(t), idle, run); y = y / rms(y) * (.6 + .4 * np.clip(f(t) / .5, 0, 1))[:, None]
        if nm == 'brake_stop': y += clunk(len(y), 3.22, .9, (55, 128, 290, 640), 20.)
        save(D, nm, edge(y, .03, .12), -19)
    az = rd('azimuth_near'); serv = loop(flat(az[int(.8 * SR):-int(.8 * SR)]), .5); gen = loop(rd('generator_idle'), .6)
    for nm, ch, out in (('turret_180', ['az'], 'turret_180'), ('turret_left', ['az'], 'turret_90'), ('arms_up', ['arm'], 'arms')): v = clip_speed(D, nm, ch); y = drive(v / v.max(), serv, gen, .85, .55, 1.); y = y / rms(y) + clunk(len(y), len(y) / SR - .42, .7, (96, 220, 510, 1150), 38.); save(D, out, edge(y, .03, .2), -22 if ch == ['az'] else -24)
    save(D, 'turret_loop', seam(play(serv, np.full(int(3.6 * SR), 1.4))), -22, True)
    n = 4 * SR; t = np.arange(n + int(.6 * SR)) / SR; sw = .55 + .45 * np.cos(2 * np.pi * t) ** 2; air = flt(np.random.default_rng(9).normal(size=(len(t), 2)), 520) * sw[:, None]; y = seam(air / rms(air) + .8 * play(gen, np.full(len(t), 1.3)) + .25 * play(serv, np.full(len(t), .7))); save(D, 'antenna_loop', y, -27, True)      # один оборот в секунду, два взмаха за оборот
    save(D, 'launch_near', launch(5.5, 12.), -15); save(D, 'launch_rts', launch(5.5, 42., 4600), -18); save(D, 'launch_far', launch(5.5, 300., 1600), -21)
