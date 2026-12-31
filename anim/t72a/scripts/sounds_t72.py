"""Звуки Т-72А и Т-72Б для Roblox: python sounds_t72.py [папка] [имя,имя]. Всё считается по формулам, чужих записей внутри нет.
Строение звука взято из заметки разработчиков War Thunder о звуке (обновление 1.77): выстрел сложен из слоёв, у него резкая атака и долгий хвост отражений,
сверхнизкий гул лежит отдельным слоем, внутри слышны затвор, механизм заряжания и падение поддона. Сами файлы игры не использовались.
Файлы *_worn это тот же мотор без ухода: пропуски вспышек, дребезг, визг сухих пальцев гусеницы. Они для танка повстанцев."""
import os, sys, subprocess, tempfile, numpy as np
from scipy import signal
from scipy.io import wavfile
SR = 44100; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'sounds'); ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else None; os.makedirs(OUT, exist_ok=True)
PITCH = .137; V0 = 5.17; WM = 18.; IDLE, CRUISE = 800., 1900.      # шаг звена, м; скорость клипов, м/с; башня, градусов в секунду; обороты
N_ = lambda T: int(round(T * SR)); T_ = lambda T: np.arange(N_(T)) / SR; db = lambda x: 10 ** (np.asarray(x, float) / 20)
ss = lambda x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(np.clip(x, 0, 1)); ramp = lambda t, a, b: ss((t - a) / (b - a)); rms = lambda x: np.sqrt((np.asarray(x) ** 2).mean())
R = np.random.default_rng


def filt(x, kind, f, order=2, loop=False):
    s = signal.butter(order, f, kind, fs=SR, output='sos')
    if not loop: return signal.sosfilt(s, x)
    n = len(x); k = max(1, int(np.ceil(1.5 * SR / n))); return signal.sosfilt(s, np.tile(x, k + 1))[-n:]
def band(x, lo, hi, loop=False, order=2): return filt(x, 'band', (lo, hi), order, loop)
def white(n, seed): return R(seed).normal(size=n)
def norm(x): return x / (rms(x) + 1e-12)
def ir(T, tau, lo, hi, seed, early=()):
    """отклик места: россыпь отражений с затуханием, высокие гаснут раньше"""
    t = T_(T); w = white(len(t), seed); a = band(w, lo, hi) * np.exp(-t / tau); b = band(w, hi, min(hi * 3.2, 15000)) * np.exp(-t / (tau * .38)) * .55; h = a + b; h = h / np.sqrt((h ** 2).sum())
    for d, g in early: h[int(d * SR)] += g
    return h
def conv(x, h, loop=False):
    n = len(x); y = signal.fftconvolve(x, h)
    if not loop: return y[:n]
    y = np.r_[y, np.zeros(-len(y) % n)]; return y.reshape(-1, n).sum(0)
def modes(M, D, G, T, seed):
    """удар по железу: набор затухающих тонов"""
    r = R(seed); t = T_(T); return sum(g * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t / d) for f, d, g in zip(M, D, G)) * np.minimum(1, t / .0004)
def add(y, x, t0, g=1.):
    i = int(t0 * SR); m = min(len(x), len(y) - i)
    if m > 0: y[i:i + m] += g * x[:m]
def clunk(seed, size=1., ring=1., body=1.):
    """тяжёлый удар стали: глухой толчок, щелчок касания, звон"""
    r = R(seed); T = .9; t = T_(T); j = lambda n: 1 + r.normal(0, .06, n); th = np.sin(2 * np.pi * (95 / size * t + 6 * np.exp(-t / .012) * .25)) * np.exp(-t / (.055 * size)); tk = band(r.normal(size=len(t)), 700, 5200) * np.exp(-t / .0055) * 1.1
    M = np.array([212, 347, 521, 794, 1180, 1730, 2540, 3420]) / size ** .7 * j(8); rn = modes(M, np.array([.10, .12, .10, .085, .07, .055, .04, .03]) * (.6 + .7 * ring), np.array([.5, .55, .6, .5, .42, .3, .22, .15]), T, seed + 1); return body * 1.25 * th + tk + .42 * ring * rn


# ---------------------------------------------------------------- двигатель
CYL = np.array([1.10, .50, .88, .64, 1.28, .44, 1.02, .78, .52, 1.20, .60, .92]); ORD = np.array([0, 6, 4, 10, 2, 8, 5, 11, 1, 7, 3, 9])      # двенадцать цилиндров звучат по-разному, отсюда рокот ниже частоты вспышек
def bursts(turns, loop, worn, seed=1):
    """толчки выхлопа: 6 вспышек на оборот, у каждой своё время, сила и длина"""
    n = len(turns); r = R(seed); k = np.arange(int(np.floor(turns[-1] * 6 + (.5 if loop else 0)))); tt = np.arange(n + 1) / SR; at = np.interp(k / 6, np.r_[turns, turns[-1] + (turns[-1] - turns[-2])], tt); rep = k % 12
    a = CYL[ORD[rep]] * (1 + r.normal(0, .10, len(k))); at = at + r.normal(0, .0008, len(k)) + np.where(rep % 2, .0019, 0)
    if worn: miss = (rep == 5) & (r.random(len(k)) < .72) | (rep == 8) & (r.random(len(k)) < .28); a = np.where(miss, a * .10, a * (1 + r.normal(0, .14, len(k)))); at += r.normal(0, .0009, len(k))
    return at, np.clip(a, .03, 2)
def train(at, a, n, loop):
    x = np.zeros(n + 2); i = np.floor(at * SR).astype(int); f = at * SR - i
    if loop: i %= n
    ok = (i >= 0) & (i < n); np.add.at(x, i[ok], a[ok] * (1 - f[ok])); np.add.at(x, i[ok] + 1, a[ok] * f[ok]); x[0] += x[n] if loop else 0; return x[:n]
def pipe(x, ms, g, damp, loop):
    """труба выхлопа: волна бегает туда-обратно, поэтому рык, а не жужжание"""
    d = int(ms * SR / 1000); h = np.zeros(d * 9 + 400); b = signal.firwin(33, damp, fs=SR); e = np.array([1.])
    for k in range(9): h[k * d:k * d + len(e)] += e[:len(h) - k * d]; e = np.convolve(e, b) * -g
    return conv(x, h, loop)
def engine(turns, load, loop=False, worn=False, seed=1):
    """V12: выхлоп через трубу с насыщением, сверхнизкий гул, жёсткий стук дизеля, шум впуска, вой вентилятора и шестерён. load 0..1 это нагрузка"""
    n = len(turns); load = np.broadcast_to(np.asarray(load, float), (n,)); at, a = bursts(turns, loop, worn, seed); x = train(at, a, n, loop); rp = np.gradient(turns) * SR; q = np.clip((rp * 60 - IDLE) / (CRUISE - IDLE), 0, 1.15)
    t = np.arange(int(.05 * SR)) / SR; p = conv(x, (t / .0016) * np.exp(1 - t / .0016) - .42 * (t / .0052) * np.exp(1 - t / .0052), loop); p2_ = band(p, 95, 2600, loop); ex = .55 * norm(pipe(p2_, 6.7, .66, 1300, loop)) + .60 * norm(pipe(p2_, 3.6, .60, 2400, loop)) + .30 * norm(p); ex = ex * (.95 + .75 * load); ex = np.tanh(1.7 * ex + .30) - np.tanh(.30)      # насыщение даёт хрип
    env = conv(x, np.exp(-t / .0042), loop); env = np.maximum(env / env.mean(), 0); w = white(n, seed + 11); his = norm(band(w, 260, 2300, loop) * env ** 1.35) * (.30 + .34 * load) + norm(band(white(n, seed + 12), 1600, 6500, loop) * env ** 1.1) * (.075 + .11 * load); bre = norm(band(white(n, seed + 14), 1.2, 7., loop)); ex = ex * (1 + .10 * np.clip(bre, -2.5, 2.5))
    sub = norm(filt(p, 'low', 92, 3, loop)); sub = np.tanh(1.2 * sub) * .26; low = np.tanh(1.8 * norm(band(p, 34, 230, loop))) * .34
    r = R(seed + 5); kn = np.zeros(n); lib = [modes([1130 * j, 1690 * j, 2480 * j, 3350 * j], [.0042, .0034, .0026, .0018], [1, .8, .55, .30], .03, 70 + i) for i, j in enumerate(np.linspace(.92, 1.09, 12))]      # стук сгорания: звонкие короткие удары по блоку
    for i in range(12): m = (np.arange(len(at)) % 12) == i; kn += conv(train(at[m] + .0007, a[m] * r.lognormal(0, .30, int(m.sum())), n, loop), lib[i], loop)
    kn = norm(kn) * (.30 - .08 * load)
    ph = 2 * np.pi * turns; am = 1 + .20 * np.sin(ph * .5 + 1); fan = sum(g * np.sin(k * ph + i) for i, (k, g) in enumerate(((24., 1.), (48., .42), (72., .18), (21., .30)))) * am; fan = fan * (.020 + .060 * q ** 1.6); fnz = norm(band(white(n, seed + 13), 500, 3800, loop)) * (.05 + .10 * q ** 1.5); gear = .030 * q ** 1.3 * (np.sin(37 * ph) + .5 * np.sin(74 * ph + .4))      # вентилятор системы охлаждения и гитара
    y = ex + his + sub + low + kn + fan + fnz + gear
    if worn: rt = np.zeros(n); s = train(at, a * (r.random(len(at)) < .5), n, loop); rt = conv(s, modes([610, 1020, 1840, 2900, 4300], [.020, .016, .010, .007, .004], [1, .9, .7, .5, .3], .12, 91), loop); y = y + norm(rt) * .22 * (1 + .5 * np.sin(ph * .5)) + norm(band(white(n, seed + 21), 900, 7000, loop) * env ** 2) * .16      # дребезг кожуха, прорыв газов
    out = ir(.35, .07, 120, 1500, 5); y = y + .22 * norm(conv(y, out, loop)); return norm(np.tanh(.75 * norm(y)))


# ---------------------------------------------------------------- гусеницы
def tracks(s, loop=False, worn=False, seed=3):
    """s: путь в метрах. Лязг звеньев о катки и звёздочку, скрип пальцев, грохот по грунту, низкий ход подвески"""
    n = len(s); v = np.gradient(s) * SR; tt = np.arange(n) / SR; q = np.clip(v / V0, 0, 1.6); y = np.zeros(n); r = R(seed); L = s[-1] + (s[-1] - s[-2]); vq = lambda at: np.interp(at, tt, q)
    def rows(step, phase): k = np.arange(int(np.floor(L / step - phase + (1e-6 if loop else 0)))); return np.interp((k + phase) * step, s, tt), k
    bank = [clunk(200 + i, .52 + .06 * (i % 5), .9, .55) for i in range(14)]
    for side in range(2):
        at, k = rows(PITCH, .13 + .41 * side); at = at + r.normal(0, .0035, len(at)); a = r.lognormal(-.75, .95, len(at)) * vq(at) ** 1.1      # каждый трак ложится со своей силой
        m_ = r.integers(0, 14, len(at))
        for i in range(14): y += .30 * conv(train(at[m_ == i], a[m_ == i], n, loop), bank[i], loop)
        at, k = rows(PITCH, .60 + .3 * side); x = train(at, vq(at) * r.lognormal(0, .25, len(at)), n, loop); y += .16 * conv(x, modes([1480, 2210, 3170, 4480, 6100], [.012, .010, .007, .005, .003], [1, .9, .8, .5, .3], .08, 300 + side), loop)      # зубья звёздочки
    e = signal.sosfiltfilt(signal.butter(1, 30, fs=SR, output='sos'), np.abs(np.tile(y, 3)))[n:2 * n] if loop else signal.sosfiltfilt(signal.butter(1, 30, fs=SR, output='sos'), np.abs(y)); y = norm(y) if rms(y) > 1e-6 else y
    sq = np.zeros(n); at, k = rows(PITCH * (4 if worn else 7), .37)      # скрип: короткие «и-и», высота ползёт
    for t0 in at:
        if r.random() > (.92 if worn else .74): continue
        T = r.uniform(.07, .24 if worn else .17); t = T_(T); f = r.choice([870, 1040, 1290, 1560, 1930, 2380]) * r.uniform(.96, 1.05); fm = f * (1 + .05 * np.sin(np.pi * t / T) + .012 * np.sin(2 * np.pi * r.uniform(24, 46) * t)); p = 2 * np.pi * np.cumsum(fm) / SR; g = np.sin(np.pi * t / T) ** .7 * (.55 + .45 * np.sin(2 * np.pi * r.uniform(28, 60) * t)); u = g * (np.sin(p) + .55 * np.sin(2 * p + .3) + .35 * np.sin(3 * p + 1) + .2 * np.sin(4 * p)) * r.lognormal(-.3, .5) * np.interp(t0, tt, q) ** 1.2; i = int(t0 * SR); ix = (i + np.arange(len(u))); ix = ix % n if loop else ix[ix < n]; np.add.at(sq, ix, u[:len(ix)])
    gr = norm(band(white(n, 41), 55, 420, loop)) * (.7 + .6 * e / (e.mean() + 1e-9)) * q ** .8; hi = norm(band(white(n, 42), 1500, 6500, loop)) * (e / (e.mean() + 1e-9)) ** 1.4 * q; sb = norm(band(white(n, 43), 24, 70, loop)) * q
    sq = sq / (np.abs(sq).max() + 1e-9); y = y * 1. + sq * (3.6 if worn else 2.1) + gr * .30 + hi * .13 + sb * .22; return np.tanh(.42 * y) / .42


# ---------------------------------------------------------------- башня и пушка
def drive(w, wm, gear, hum, seed, loop=False):
    """привод: мотор разгоняется с воем, зубья погона рокочут, преобразователь ровно гудит, всё слышно через стальной корпус"""
    n = len(w); q = np.clip(np.abs(w) / wm, 0, 1); T = n / SR; t = np.arange(n) / SR; r = R(seed); on = np.ones(n) if loop else np.clip(signal.sosfiltfilt(signal.butter(1, 5, fs=SR, output='sos'), (q > .004).astype(float)), 0, 1)
    per = (lambda f: np.round(f * T) / T) if loop else (lambda f: f); j = np.zeros(n) if loop else signal.sosfiltfilt(signal.butter(2, 9, fs=SR, output='sos'), r.normal(size=n)); j = j / (j.std() + 1e-12) * .003 if not loop else j
    cu = lambda f: 2 * np.pi * np.cumsum(per(f) * q ** .85 * (1 + j)) / SR; p1, p2 = cu(gear), cu(gear * .1137); mot = np.tanh(1.6 * (np.sin(p1) + .6 * np.sin(2 * p1 + .5) + .45 * np.sin(3 * p1 + 1.1) + .30 * np.sin(5 * p1 + 2) + .16 * np.sin(8 * p1))) * q ** .6; tooth = np.maximum(0, np.sin(p2)) ** 6; mesh = norm(band(white(n, seed + 1), 350, 2600, loop)) * (.35 + 1.7 * tooth) * q ** .8      # погон: шорох с частотой зубьев
    ph = 2 * np.pi * per(hum) * t; hm = np.tanh(1.4 * (np.sin(ph) + .7 * np.sin(2 * ph + 1) + .5 * np.sin(3 * ph) + .25 * np.sin(6 * ph + 2))) * on; lowr = norm(band(white(n, seed + 2), 40, 190, loop)) * q
    y = .30 * mot * (1 + .16 * np.sin(p2)) + .20 * mesh + .13 * hm + .30 * lowr + .05 * norm(band(white(n, seed + 3), 200, 5000, loop)) * on; return y + .45 * norm(conv(y, ir(.40, .060, 160, 1700, 6, ((.004, .3), (.007, .2))), loop)) * rms(y)
def swing(deg, rise=.7, fall=.6):
    """скорость башни, как в клипах: разгон 0,7 с, 18 градусов в секунду, торможение 0,6 с, начало на 0,2 с"""
    hold = deg / WM - (rise + fall) / 2; T = rise + hold + fall; t = T_(np.ceil((T + .5) * 10) / 10) - .2; return WM * np.clip(np.minimum(t / rise, (T - t) / fall), 0, 1), .2 + T
def turret(deg):
    w, e = swing(deg); y = drive(w, WM, 690., 200., 31); add(y, clunk(32, .75, .7, .8), .165, .30); add(y, clunk(33, 1.25, .8, 1.), e - .05, .62); add(y, clunk(34, .8, .6, .4), e + .06, .20); return y


# ---------------------------------------------------------------- выстрел
def blast(n, seed, bright=1.):
    """слои выстрела: треск ударной волны, плотное тело, падающий толчок, сверхнизкий слой"""
    t = np.arange(n) / SR; r = R(seed); w = r.normal(size=n); on = np.minimum(1, t / .00025)
    crack = 2.6 * np.where(t < .0075, 1 - t / .0032, 0) * np.minimum(1, t / .00008) + bright * 1.5 * band(w, 1300, 12000) * np.exp(-t / .011) * on + bright * .9 * band(w, 500, 6500) * np.exp(-t / .034) * on
    body = (3.0 * band(w, 150, 1100) * np.exp(-t / .13) + 1.1 * band(w, 700, 2600) * np.exp(-t / .075)) * on + 3.0 * band(w, 70, 360) * np.exp(-t / .23) * on * (1 + .35 * np.sin(2 * np.pi * 11 * t)); f = 46 * np.exp(-t / .050) + 58 * np.exp(-t / .22) + 29; kick = 1.7 * np.sin(2 * np.pi * np.cumsum(f) / SR + .4) * np.exp(-t / .26) * np.minimum(1, t / .0008); ulf = 1.1 * np.sin(2 * np.pi * np.cumsum(33 - 7 * np.clip(t / 1.2, 0, 1)) / SR) * np.exp(-t / .55) * np.minimum(1, t / .03)
    return np.tanh(1.7 * (crack + body + kick)) + .45 * ulf
def tail(T, seed, far=0.):
    """хвост: первые отражения от земли и строений, потом долгий раскат, который дышит"""
    t = T_(T); n = len(t); h = np.zeros(n); r = R(seed); w = r.normal(size=n)
    for lo, hi, g, tau in ((35, 160, .80, 1.2), (120, 520, 1.15, 1.35), (420, 1700, .72, .95), (1500, 5200, .22, .36)): x = band(w, lo, hi); h += g * x / x.std() * np.exp(-t / tau)
    br = sum(a * np.exp(-.5 * ((t - c) / d) ** 2) for c, a, d in ((.10, 1., .07), (.31, .85, .09), (.62, .62, .13), (1.02, .55, .18), (1.65, .42, .27), (2.5, .28, .40))); return h * (.16 + br) * np.minimum(1, t / (.02 + far))
def settle(rv, low, high):
    """хвост в двух полосах: низ для больших колонок, середина от 150 Гц для планшета и ноутбука. Уровни по отрезку 0,35-1,2 с"""
    lo, hi = filt(rv, 'low', 150, 2), filt(rv, 'high', 150, 2); g = lambda x, a: x * db(a) / rms(x[N_(.35):N_(1.2)]); return g(lo, low) + g(hi, high)
def fire(T=6.):
    n = N_(T); t = T_(T); b = blast(n, 125); short = b[:N_(.5)] * np.exp(-T_(.5) / .16); rv = conv(np.r_[short, np.zeros(n - len(short))], tail(4.8, 77)); rv = settle(rv, -11., -4.); y = 1.15 * b + rv
    for d, g, c in ((.082, .30, 2400), (.196, .22, 1500), (.43, .20, 900), (.88, .13, 520)): add(y, filt(b[:N_(.7)], 'low', c), d, g)      # отдельные отзвуки
    y += .34 * norm(band(white(n, 9), 900, 6000)) * np.exp(-((t - .20) / .17) ** 2) * .35      # выброс пыли и воздуха
    add(y, clunk(51, 1.7, .9, 1.4), .085, .16); add(y, clunk(52, 1.2, 1.2, .8), .52, .10); add(y, modes([640, 1015, 1530, 2290, 3180, 4420], [.26, .22, .17, .12, .08, .05], [1, .8, .7, .5, .35, .2], 1.1, 53), 1.02, .035)      # откат, возврат, звон поддона
    y = np.tanh(1.12 * y / np.abs(y[:N_(.2)]).max() * 1.5) ; return y * ramp(T - t, 0, 1.3)
def fire_far(T=6.5):
    """тот же выстрел издалека: треска почти нет, толчок и длинный раскат"""
    n = N_(T); t = T_(T); b = filt(blast(n, 126, .25), 'low', 700); short = b[:N_(.6)] * np.exp(-T_(.6) / .2); rv = conv(np.r_[short, np.zeros(n - len(short))], tail(5.4, 78, .05)); rv = filt(settle(rv, -9., -6.), 'low', 1100); y = .55 * b + 1.0 * rv; return np.tanh(1.1 * y / np.abs(y).max()) * ramp(T - t, 0, 1.6)


# ---------------------------------------------------------------- автомат заряжания
def loader(T=6.8):
    """слышно изнутри через броню: карусель, подъём кассеты, два хода досылателя с трещоткой цепи, клин затвора, поддон. Моменты движения пушки как в клипе reload"""
    n = N_(T); t = T_(T); y = np.zeros(n); seg = lambda a, b, k=.10: ramp(t, a, a + k) * ramp(-t, -b, -b + k)
    y += .55 * drive(3.5 * seg(.1, 1.3, .3), 3.5, 440., 200., 41) + .55 * drive(3.5 * seg(5.5, 6.7, .3), 3.5, 440., 200., 43)
    for a, b, f, g, ch in ((.25, 2.0, 310, .85, 9.), (2.25, 3.0, 520, .65, 0), (3.15, 3.7, 760, .75, 34.), (3.9, 4.15, 540, .45, 0), (4.3, 4.85, 790, .75, 34.), (4.95, 5.25, 470, .45, 0)):      # моторы: карусель, подъём, досылка, второй ярус, досылка, вниз
        q = seg(a, b); p = 2 * np.pi * np.cumsum(f * (.35 + .65 * q)) / SR; m = np.tanh(1.8 * (np.sin(p) + .6 * np.sin(2 * p + 1) + .4 * np.sin(3 * p) + .2 * np.sin(7 * p))); y += g * q * (.16 * m + .10 * norm(band(white(n, int(f)), 300, 3200)))
        if ch:
            r = R(int(f)); at = np.arange(a + .06, b - .04, 1 / ch); at = at + r.normal(0, .002, len(at)); c = clunk(int(f) + 1, .42 if ch > 20 else .8, 1.1, .35); y += conv(train(at, r.lognormal(0, .3, len(at)) * (.20 if ch > 20 else .30), n, False), c)      # звенья цепи, ролики карусели
    for t0, g, sz, rg, sd in ((2.0, .62, 1.3, .9, 45), (3.0, .45, .9, .9, 46), (3.68, .95, 1.25, 1.2, 47), (4.15, .40, .9, .8, 48), (4.83, .95, 1.25, 1.2, 49), (5.28, 1.35, 1.6, 1.5, 50)): add(y, clunk(sd, sz, rg, 1.2), t0, g)
    add(y, modes([590, 940, 1490, 2130, 3020, 4210], [.30, .26, .20, .14, .09, .06], [1, .85, .7, .5, .35, .2], 1.2, 61), 5.31, .16); y = y + .60 * norm(conv(y, ir(.55, .085, 170, 2100, 8, ((.0035, .35), (.0062, .25), (.011, .2))))) * rms(y); return np.tanh(1.1 * filt(y, 'low', 5200, 1))


# ---------------------------------------------------------------- пулемёт на башне
def mg(rounds=8, rate=11.7):
    T = rounds / rate + 1.1; n = N_(T); y = np.zeros(n); r = R(71); m = N_(.45); tt = T_(.45)
    for k in range(rounds):
        w = r.normal(size=m); s = np.where(tt < .0035, 1 - tt / .0015, 0) * 1.8 + 1.9 * band(w, 700, 9000) * np.exp(-tt / .014) + 2.3 * band(w, 160, 1100) * np.exp(-tt / .036) + .7 * np.sin(2 * np.pi * np.cumsum(62 * np.exp(-tt / .03) + 74) / SR) * np.exp(-tt / .045); add(y, np.tanh(1.5 * s) * r.uniform(.88, 1.), .004 + k / rate + r.normal(0, .0012)); add(y, clunk(400 + k, .42, 1., .2), .004 + (k + .42) / rate, .10)
    h = tail(1.4, 79) * np.exp(-T_(1.4) / .30); rv = conv(y, h); return np.tanh(1.1 * (y + .42 * rv / np.abs(rv).max())) * ramp(T - np.arange(n) / SR, 0, .5)


# ---------------------------------------------------------------- езда одним файлом, запуск
LV = dict(idle=db(-19.), drive=db(-15.5), tracks=db(-19.))      # громкость общая с циклами, чтобы стыки не прыгали
def ride(T, v, rpm, load, worn=False):
    t = T_(T); r = rpm(t); q = np.clip((r - IDLE) / (CRUISE - IDLE), 0, 1); e = engine(np.cumsum(r / 60) / SR, load(t), False, worn); s = np.cumsum(v(t)) / SR; k = tracks(s, False, worn); m = np.clip(v(t) / V0, 0, 1); return e * (LV['idle'] * (1 - q) + LV['drive'] * q) * (1 + .22 * load(t)) + k / rms(k[m > .6]) * LV['tracks']
def rpm_go(t): return IDLE + 1250 * ramp(t, .02, .95) - 620 * ramp(t, 1.28, 1.62) + 560 * ramp(t, 1.70, 2.60) - 460 * ramp(t, 2.72, 3.02) + (CRUISE - IDLE - 730) * ramp(t, 3.05, 3.95)      # разгон с двумя переключениями
def load_go(t): return np.clip(.25 + .75 * ramp(t, .05, .4) - .75 * ramp(t, 1.24, 1.36) + .75 * ramp(t, 1.62, 1.8) - .75 * ramp(t, 2.68, 2.80) + .75 * ramp(t, 3.0, 3.15) - .40 * ramp(t, 3.5, 4.), 0, 1)
def rpm_stop(t): return CRUISE - 500 * ramp(t, .35, 1.3) + 330 * ramp(t, 1.38, 1.62) - (CRUISE - IDLE - 170) * ramp(t, 1.75, 3.2)      # сброс газа, перегазовка, холостые
def go(e): save('start_move' + e, ride(4., lambda t: V0 * ramp(t, .3, 3.6), rpm_go, load_go, bool(e)), fade=True)
def halt(e): save('brake_stop' + e, ride(4.2, lambda t: V0 * (1 - ramp(t, .6, 3.3)), rpm_stop, lambda t: .5 * (1 - ramp(t, .3, .5)) + .3 * np.exp(-((t - 1.5) / .15) ** 2) + .1, bool(e)), fade=True)
def start(T=5.2):
    """запуск: стартер, первые вспышки, провал, выход на холостые"""
    t = T_(T); n = len(t); c = 170 * ramp(t, .12, .55) * (1 + .09 * np.sin(2 * np.pi * 8.5 * t)); r_ = np.where(t < 1.25, np.maximum(c, 1), 170 + (IDLE - 170 + 420 * np.exp(-((t - 2.15) / .42) ** 2)) * ramp(t, 1.25, 2.1)); tu = np.cumsum(r_ / 60) / SR; e = engine(tu, .15 + .7 * np.exp(-((t - 1.9) / .45) ** 2), False) * (.05 + .95 * ramp(t, 1.2, 1.75)); p = 2 * np.pi * np.cumsum(c / 170 * 415 * (t < 1.55)) / SR; g = ramp(t, .10, .30) * ramp(-t, -1.52, -1.38); w = np.tanh(1.6 * (np.sin(p) + .6 * np.sin(2 * p) + .4 * np.sin(3 * p + 1) + .2 * np.sin(6 * p))) * g * (.75 + .35 * np.sin(2 * np.pi * np.cumsum(c / 60 * 3) / SR)); y = 1.15 * e * LV['idle'] + .055 * w + .030 * norm(band(white(n, 3), 500, 4500)) * g; add(y, clunk(5, .8, .8, .8), .08, .11); add(y, clunk(6, .7, .7, .5), 1.45, .06); return y


def save(name, x, level=None, peak=.95, fade=False):
    x = np.asarray(x, float); x = filt(x, 'high', 24, 1, not fade); x = x * (level / rms(x)) if level else x; p = np.abs(x).max()
    if p > peak: k = peak * .72; x = np.where(np.abs(x) > k, np.sign(x) * (k + (peak - k) * np.tanh((np.abs(x) - k) / (peak - k))), x)
    if fade: m = int(.003 * SR); x[:m] *= np.linspace(0, 1, m) if name not in ('fire', 'mg_burst') else 1; x[-m * 6:] *= np.linspace(1, 0, m * 6)
    with tempfile.TemporaryDirectory() as d: w = os.path.join(d, 'a.wav'); wavfile.write(w, SR, (np.clip(x, -1, 1) * 32767).astype('<i2')); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'libvorbis', '-q:a', '7', '-map_metadata', '-1', '-bitexact', os.path.join(OUT, name + '.ogg')], check=True)
    print(f'{name:20s}{len(x) / SR:6.2f} с  rms {20 * np.log10(rms(x)):6.1f} дБ  пик {np.abs(x).max():.2f}' + ('' if fade else '  цикл'), flush=True)


def loops(worn):
    e = '_worn' if worn else ''; T = 8.; n = N_(T); w = np.arange(1, n + 1) / n; idle, cr = round(IDLE / 60 * T / 2) * 2, round(CRUISE / 60 * T / 2) * 2; wob = .10 * np.sin(2 * np.pi * w) + .06 * np.sin(4 * np.pi * w + 1) + (.16 * np.sin(6 * np.pi * w) if worn else 0); want = lambda x: not ONLY or x in ONLY      # холостые чуть плавают
    if want('engine_idle' + e): save('engine_idle' + e, engine(idle * w + wob - wob[-1], .12, True, worn), LV['idle'])
    if want('engine_drive' + e): save('engine_drive' + e, engine(cr * w + wob - wob[-1], .62, True, worn), LV['drive'])
    if want('tracks_loop' + e): K = 28 * round(10. * V0 / PITCH / 28); T = K * PITCH / V0; n = N_(T); save('tracks_loop' + e, tracks(np.arange(1, n + 1) * K * PITCH / n, True, worn), LV['tracks'])
JOBS = dict(
    loops=lambda: loops(False), loops_worn=lambda: loops(True),
    start_move=lambda: go(''), brake_stop=lambda: halt(''), start_move_worn=lambda: go('_worn'), brake_stop_worn=lambda: halt('_worn'),
    engine_start=lambda: save('engine_start', start(), fade=True), turret_90=lambda: save('turret_90', turret(90.), db(-20), fade=True), turret_180=lambda: save('turret_180', turret(180.), db(-20), fade=True), turret_loop=lambda: save('turret_loop', drive(np.full(N_(3.), WM), WM, 690., 200., 35, True), db(-20)),
    gun_move=lambda: (lambda g: (add(g, clunk(37, .8, .7, .7), .12, .25), add(g, clunk(38, 1.1, .8, .9), 5.55, .45), save('gun_move', g, db(-22), fade=True)))(drive(3.5 * ramp(T_(5.9), .15, 1.6) * ramp(-T_(5.9), -5.65, -4.2), 3.5, 440., 200., 37)),
    fire=lambda: save('fire', fire(), None, .97, fade=True), fire_far=lambda: save('fire_far', fire_far(), None, .80, fade=True), reload=lambda: save('reload', loader(), db(-20), fade=True), mg_burst=lambda: save('mg_burst', mg(), None, .92, fade=True))
if __name__ == '__main__':
    import multiprocessing as mp
    todo = [k for k in JOBS if not ONLY or k in ONLY or k.startswith('loops') and any(x.startswith(('engine_', 'tracks_')) and x != 'engine_start' for x in ONLY)]
    ps = []
    for k in todo:
        while sum(q.is_alive() for q in ps) >= 3: [q.join(.05) for q in ps]
        q = mp.get_context('fork').Process(target=JOBS[k]); q.start(); ps.append(q)
    [q.join() for q in ps]; sys.exit(any(q.exitcode for q in ps))
