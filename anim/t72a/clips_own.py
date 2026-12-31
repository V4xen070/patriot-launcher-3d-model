# Клипы Т-72А. Файл подключается из clips_buk.py, езда берётся оттуда же.
# az    башня, 0 вперёд, плюс налево
# gun   наклон пушки: 0 горизонтально, плюс вверх, от -6 до 14
# rec   откат ствола назад, м
# cup, mg   командирская башенка и пулемёт на ней
# Темп по описаниям танка: башня до 18 градусов в секунду (стабилизатор 2Э28М), пушка 3,5 градуса в секунду, откат 270-320 мм,
# цикл автомата заряжания 7-8 с, на это время пушка сама встаёт на угол заряжания, в источниках от 2,5 до 3,5 градуса, здесь 3.
# Допущения: разгон и торможение башни, время отката и наката, скорость командирской башенки (её крутят руками), паузы внутри цикла заряжания.
WMAX, RISE, FALL = 18., .7, .6             # привод башни
VG, LOAD_A, CYCLE = 3.5, 3., 7.6           # скорость пушки, угол заряжания, выстрел за выстрелом
REC, T_BACK, T_HOLD, T_OUT = .30, .07, .05, .62      # откат: назад, пауза, накат


def swing(t, deg):
    """угол башни: разгон, ровный ход 18 градусов в секунду, торможение. -> угол и сколько это длится"""
    hold = deg / WMAX - (RISE + FALL) / 2; T = RISE + hold + FALL; t = np.clip(t, 0, T); a = np.minimum(t, RISE); c = np.clip(t - RISE - hold, 0, FALL); return WMAX * (a * a / 2 / RISE + np.clip(t - RISE, 0, hold) + c - c * c / 2 / FALL), T
def lay(t, t0, a, b):
    """пушка идёт от угла a к углу b, начало и конец мягкие, в середине не быстрее VG"""
    T = max(abs(b - a) / VG * 1.389, .3); return a + (b - a) * move(t, t0, t0 + T, .28), t0 + T


def quarter(s, sub): T = swing(0., 90.)[1]; k = clip(math.ceil((T + .5) * 10) / 10, sub); k['az'] = s * swing(k['t'] - .2, 90.)[0]; return k
def c_left(sub=1): return quarter(1, sub)
def c_right(sub=1): return quarter(-1, sub)
def c_half(sub=1): T = swing(0., 180.)[1]; k = clip(math.ceil((T + .5) * 10) / 10, sub); k['az'] = swing(k['t'] - .2, 180.)[0]; return k
def c_back(sub=1): k = c_half(sub); k['az'] = 180. - k['az']; return k
def c_up(sub=1): k = clip(5.9, sub); k['gun'] = lay(k['t'], .15, 0., 13.8)[0]; return k
def c_up_back(sub=1): return back(c_up(sub))
def c_low(sub=1): k = clip(2.9, sub); k['gun'] = lay(k['t'], .15, 0., -6.2)[0]; return k
def c_low_back(sub=1): return back(c_low(sub))
def c_cup(sub=1): k = clip(6., sub); t = k['t']; k['cup'] = 55 * move(t, .2, 1.7, .35) - 110 * move(t, 2.3, 4.6, .3) + 55 * move(t, 4.9, 5.9, .4); k['mg'] = 18 * (move(t, .5, 1.6, .4) - move(t, 4.7, 5.8, .4)); return k


def kick(t, t0):
    """откат ствола: рывок назад и плавный накат"""
    x = t - t0; b = np.clip(x / T_BACK, 0, 1); return np.where(x <= 0, 0., REC * np.where(x < T_BACK + T_HOLD, np.sin(b * np.pi / 2), 1 - ss((x - T_BACK - T_HOLD) / T_OUT)))
def shot(t, t0):
    """выстрел: откат и короткий кивок пушки, стабилизатор возвращает её на место"""
    x = np.clip(t - t0, 0, None); return kick(t, t0), .45 * np.sin(np.clip(x / .5, 0, 1) * np.pi) * np.exp(-3 * x)
def c_fire(sub=1): k = clip(1.4, sub); k['rec'], k['gun'] = shot(k['t'], .1); return k
def c_load(sub=1):
    """цикл заряжания: пушка встаёт на угол заряжания, ждёт и возвращается на прежнее место"""
    k = clip(CYCLE - .8, sub); t = k['t']; k['gun'] = lay(t, .1, 0., LOAD_A)[0] - (LOAD_A - lay(t, 5.5, LOAD_A, 0.)[0]); return k
def c_series(sub=1):
    """три выстрела с настоящей скорострельностью"""
    n = 3; k = clip(CYCLE * (n - 1) + 2.4, sub); t = k['t']
    for i in range(n):
        r, g = shot(t, .3 + CYCLE * i); k['rec'] += r; k['gun'] += g
        if i < n - 1: a = .3 + CYCLE * i + .8; k['gun'] += lay(t, a, 0., LOAD_A)[0] - (LOAD_A - lay(t, a + 5.4, LOAD_A, 0.)[0])
    return k
LAUNCH = dict(fire=[(dict(part='Barrel', gun=1), .1)], fire_series=[(dict(part='Barrel', gun=1), round(.3 + CYCLE * i, 3)) for i in range(3)])      # только вспышка и дым у среза ствола, снаряда в модели нет


def c_track(sub=1, am=26., br=30.):
    """Башня догоняет машину, которая едет мимо, и ведёт её: скорость и разгон не больше настоящих"""
    k = clip(9., sub); g = lambda t: math.degrees(math.atan2(62 - 13.5 * t, 74 + 1.5 * t)); dt = 1 / 480; a = w = 0.; o = []; n = 480 // FPS // sub
    for i in range(len(k['t'])):
        o.append(a)
        for q in range(n): t = k['t'][i] + q * dt; d = g(t) - a; want = np.clip((g(t + dt) - g(t)) / dt + math.copysign(min(math.sqrt(1.2 * am * abs(d)), 2.6 * abs(d)), d), -WMAX, WMAX); dw = want - w; lim = (br if dw * w < 0 else am) * dt; w += float(np.clip(dw, -lim, lim)); a += w * dt
    k['az'] = np.array(o); k['gun'] = 1.6 * ramp(k['t'], .6, 1.6) - 1.0 * ramp(k['t'], 4., 7.); return k


_D = {n: v for n, v in CLIPS.items() if n in ('drive_loop', 'start_move', 'brake_stop', 'drive_turn_left', 'drive_turn_right', 'turn_in_place_left', 'turn_in_place_right')}
CLIPS = dict(_D, turret_left=(c_left, False), turret_right=(c_right, False), turret_180=(c_half, False), turret_180_back=(c_back, False), track_target=(c_track, False), gun_up=(c_up, False), gun_up_back=(c_up_back, False), gun_down=(c_low, False), gun_down_back=(c_low_back, False), fire=(c_fire, False), reload=(c_load, False), fire_series=(c_series, False), cupola_look=(c_cup, False))


def c_view(sub=1): k = clip(7.5, sub); k['rec'], k['gun'] = shot(k['t'], .8); g = lay(k['t'], 1.6, 0., LOAD_A)[0]; k['gun'] += g; return k      # для ролика: выстрел, дым и начало заряжания
STILL = dict(fire_view=(c_view, False)); LAUNCH['fire_view'] = [(dict(part='Barrel', gun=1), .8)]
