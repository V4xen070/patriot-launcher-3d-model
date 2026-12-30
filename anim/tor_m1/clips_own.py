# Клипы «Тор-М1». Файл подключается из clips_buk.py, езда берётся оттуда же.
# az    башня: 180 походное положение (передняя антенна смотрит назад), 0 вперёд
# rad   наклон передней антенны: 0 прямо, 10 отклонена назад
# fold  колонна верхней антенны: 1 сложена, 0 поднята;  ant  её вращение, минус по часовой стрелке, если смотреть сверху
# lids  две створки на крыше башни, 0 закрыты, 92 открыты
# Темп снят с видео настоящих машин: разворот башни на 180 градусов 5,05 с (разгон 1,7 с, ровно 48 градусов в секунду, торможение 0,9 с),
# оборот верхней антенны 1,96 с, створки около 1,3 с. Складывание колонны на видео не показано, 6 секунд это допущение.
SPIN = 59 / FPS; OM = 360 / SPIN              # 1,967 с на оборот: ближайшее целое число кадров к 1,96
RISE, FALL, WMAX = 1.7, .9, 48.               # привод башни
FOLD_T, LID, LID_T = 6., 92., 1.3


def swing(t, deg):
    """угол башни: разгон, ровный ход и торможение настоящего привода. -> угол и сколько это длится"""
    hold = deg / WMAX - (RISE + FALL) / 2; T = RISE + hold + FALL; t = np.clip(t, 0, T); a = np.minimum(t, RISE); c = np.clip(t - RISE - hold, 0, FALL); return WMAX * (a * a / 2 / RISE + np.clip(t - RISE, 0, hold) + c - c * c / 2 / FALL), T


def ready(k): k['fold'] = 0 * k['t']; k['az'] = 0 * k['t']; return k
def unfold(k, f=1.):
    """Сначала встаёт колонна, потом башня поворачивается вперёд. Порядок это допущение, на видео его нет"""
    t = k['t'] * f; k['fold'] = 1 - move(t, .3, .3 + FOLD_T, .2); k['az'] = TRAVEL - swing(t - 6.5, 180.)[0]; return k
def c_up_real(sub=1): return unfold(clip(12., sub))
def c_up_game(sub=1): return unfold(clip(6., sub), 2.)
def fold_up(k, f=1.):
    """Обратно: башня поворачивается передней антенной назад, потом складывается колонна. Разгон и торможение башни те же, поэтому это не проигранный назад подъём"""
    t = k['t'] * f; k['az'] = swing(t - .3, 180.)[0]; k['fold'] = move(t, 5.6, 5.6 + FOLD_T, .2); return k
def c_down_real(sub=1): return fold_up(clip(12., sub))
def c_down_game(sub=1): return fold_up(clip(6., sub), 2.)
def c_left(sub=1): k = ready(clip(3.2, sub)); k['az'] = swing(k['t'], 90.)[0]; return k
def c_right(sub=1): k = c_left(sub); k['az'] = -k['az']; return k
def c_half(sub=1): k = ready(clip(5.1, sub)); k['az'] = swing(k['t'], 180.)[0]; return k


def spin(x, T=3.): x = np.asarray(x, float); q = np.clip(x / T, 0, 1); return OM * (T * (q ** 6 - 3 * q ** 5 + 2.5 * q ** 4) + np.maximum(0, x - T))      # угол при плавном разгоне за T секунд
def c_spin(sub=1): k = ready(clip(SPIN, sub)); k['ant'] = -OM * k['t']; return k
def c_spin_start(sub=1): T = 3 * SPIN + 1.5; k = ready(clip(T, sub)); k['ant'] = -spin(k['t']); return k      # ровно три оборота с разгоном, дальше search_spin
def c_spin_stop(sub=1): k = c_spin_start(sub); a = k['ant']; k['ant'] = a[-1] - a[::-1]; return k


def c_lids_open(sub=1): k = ready(clip(1.4, sub)); k['lids'] = LID * move(k['t'], .03, LID_T, .22); return k
def c_lids_close(sub=1): return back(c_lids_open(sub))


def c_track(sub=1, am=28., br=53.):
    """Башня догоняет цель, которая пролетает мимо, и ведёт её: скорость и разгон не больше настоящих. Верхняя антенна делает за клип ровно пять оборотов"""
    k = ready(clip(5 * SPIN, sub)); g = lambda t: math.degrees(math.atan2(70 - 21 * t, 52 + 1.5 * t)); dt = 1 / 480; a = w = 0.; o = []; n = 480 // FPS // sub
    for i in range(len(k['t'])):
        o.append(a)
        for q in range(n): t = k['t'][i] + q * dt; d = g(t) - a; want = np.clip((g(t + dt) - g(t)) / dt + math.copysign(min(math.sqrt(1.2 * am * abs(d)), 2.6 * abs(d)), d), -WMAX, WMAX); dw = want - w; lim = (br if dw * w < 0 else am) * dt; w += float(np.clip(dw, -lim, lim)); a += w * dt
    k['az'] = np.array(o); k['rad'] = 10 * (ramp(k['t'], .6, 3.4) - ramp(k['t'], 6.0, 9.4)); k['ant'] = -OM * k['t']; return k


_D = {n: v for n, v in CLIPS.items() if n in ('drive_loop', 'start_move', 'brake_stop', 'drive_turn_left', 'drive_turn_right', 'turn_in_place_left', 'turn_in_place_right')}
CLIPS = dict(_D, deploy_game=(c_up_game, False), deploy_real=(c_up_real, False), stow_game=(c_down_game, False), stow_real=(c_down_real, False), turret_left=(c_left, False), turret_right=(c_right, False), turret_180=(c_half, False), track_target=(c_track, False), search_start=(c_spin_start, False), search_spin=(c_spin, True), search_stop=(c_spin_stop, False), lids_open=(c_lids_open, False), lids_close=(c_lids_close, False))
LAUNCH = {}
