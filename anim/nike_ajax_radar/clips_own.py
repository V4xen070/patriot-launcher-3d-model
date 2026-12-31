# Клипы радара слежения Nike Ajax. Файл подключается из anim/buk_m1/scripts/clips_buk.py.
# az    вилка с антенной, налево плюс;  elev  подъём антенны
# Из источников (docs/SOURCES.md): перевод по азимуту до 700 тысячных в секунду, это около 39 градусов в секунду. Допущения: разгон 60 градусов в секунду за секунду, скорость по подъёму и сектор поиска.
WM, AM = 39.4, 60.; WE, AE = 16., 30.


def swing(t, deg, w=WM, a=AM):
    """разгон, ровный ход и торможение. -> угол и сколько это длится"""
    r = min(w / a, math.sqrt(deg / a)); v = a * r; h = max(0., deg / v - r); t = np.clip(t, 0, 2 * r + h); q = np.minimum(t, r); c = np.clip(t - r - h, 0, r); return a * q * q / 2 + v * np.clip(t - r, 0, h) + v * c - a * c * c / 2, 2 * r + h
def slew(deg, s, sub): T_ = swing(np.zeros(1), deg)[1]; k = clip(math.ceil((T_ + .3) * 10) / 10, sub); k['az'] = s * swing(k['t'] - .15, deg)[0]; k['elev'] += 15.; return k
def c_left(sub=1): return slew(90., 1, sub)
def c_right(sub=1): return slew(90., -1, sub)
def c_half(sub=1): return slew(180., 1, sub)
def c_up(sub=1): k = clip(1.6, sub); k['elev'] = swing(k['t'] - .15, 15., WE, AE)[0]; return k
def c_down(sub=1): return back(c_up(sub))
def c_scan(sub=1):
    """поиск в секторе: антенна ходит влево и вправо и чуть меняет подъём, цикл без шва"""
    k = clip(12., sub); p = 2 * np.pi * k['t'] / 12.; k['az'] = 22. * np.sin(p); k['elev'] += 15. + 5. * np.sin(2 * p); return k


def c_track(sub=1):
    """антенна доворачивается на пролетающую цель и ведёт её: скорость и разгон ограничены, рывков нет"""
    k = clip(10., sub); g = lambda t: math.degrees(math.atan2(70 - 21 * t, 52 + 1.5 * t)); h = lambda t: 22 + 26 * math.exp(-((t - 3.6) / 2.6) ** 2); dt = 1 / 480; a = w = u = 0.; e = 15.; o = []; n = 480 // FPS // sub
    for i in range(len(k['t'])):
        o.append((a, e))
        for q in range(n):
            t = k['t'][i] + q * dt; d = g(t) - a; want = np.clip((g(t + dt) - g(t)) / dt + math.copysign(min(math.sqrt(1.2 * AM * abs(d)), 3. * abs(d)), d), -WM, WM); w += float(np.clip(want - w, -AM * dt, AM * dt)); a += w * dt
            d = h(t) - e; want = np.clip((h(t + dt) - h(t)) / dt + math.copysign(min(math.sqrt(1.2 * AE * abs(d)), 3. * abs(d)), d), -WE, WE); u += float(np.clip(want - u, -AE * dt, AE * dt)); e += u * dt
    k['az'], k['elev'] = np.array(o).T; return k


CLIPS = dict(antenna_up=(c_up, False), antenna_down=(c_down, False), slew_left=(c_left, False), slew_right=(c_right, False), slew_180=(c_half, False), search_scan=(c_scan, True), track_target=(c_track, False))
LAUNCH = {}
