# Клипы радара 9С18М3 «Купол». Файл подключается из clips_buk.py, езда берётся оттуда же.
# th    наклон антенны: 0 лежит на корме, 111,1 рабочее положение
# fold  верхняя панель: 1 сложена, 0 раскрыта
# r, up мачта: r 0 лежит, 1 стоит; up 0 сдвинута, 1 выдвинута до конца
WORK, UP = 111.1, .65         # рабочий наклон антенны и высота мачты, сняты с картинок
TURN_T = 4.5; OM = 360 / TURN_T      # один оборот за 4,5 с, по часовой стрелке, если смотреть сверху


def unfold(k, f=1.):
    """Мачта встаёт первой: её пруты лежат рядом с поворотной опорой. Антенна поднимается со скоростью 2,8 градуса в секунду, затем раскрывается верхняя панель. f ускоряет антенну"""
    q = k['t']; t = q * f; k['r'] = move(q, .2, 6.); k['up'] = UP * move(q, 6., 9.8); k['th'] = WORK * move(t, 1.2, 42.4, .06); k['fold'] = 1 - move(t, 42.6, 51.6, .2); return k
def c_up_real(sub=1): return unfold(clip(52., sub))
def c_up_game(sub=1): return unfold(clip(13., sub), 4.)
def c_down_real(sub=1): return back(c_up_real(sub))
def c_down_game(sub=1): return back(c_up_game(sub))
def work(k): k['th'] += WORK; k['fold'] *= 0; k['r'] += 1; k['up'] += UP; return k
def spin(x, T=4.): x = np.asarray(x, float); q = np.clip(x / T, 0, 1); return OM * (T * (q ** 6 - 3 * q ** 5 + 2.5 * q ** 4) + np.maximum(0, x - T))      # угол при плавном разгоне за T секунд
START = 6.5                   # 4 с разгон (пол-оборота времени), дальше ровно: всего один полный оборот
def c_spin(sub=1): k = work(clip(TURN_T, sub)); k['az'] = TRAVEL - OM * k['t']; return k
def c_spin_start(sub=1): k = work(clip(START, sub)); k['az'] = TRAVEL - spin(k['t']); return k
def c_spin_stop(sub=1): k = work(clip(START, sub)); k['az'] = TRAVEL - 360 + spin(START - k['t']); return k
_D = {n: v for n, v in CLIPS.items() if n in ('drive_loop', 'start_move', 'brake_stop', 'drive_turn_left', 'drive_turn_right', 'turn_in_place_left', 'turn_in_place_right')}
CLIPS = dict(_D, deploy_game=(c_up_game, False), deploy_real=(c_up_real, False), stow_game=(c_down_game, False), stow_real=(c_down_real, False), radar_start=(c_spin_start, False), radar_spin=(c_spin, True), radar_stop=(c_spin_stop, False))
LAUNCH = {}
