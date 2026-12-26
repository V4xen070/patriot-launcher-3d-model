# Клипы радара «Купол-М1». Файл подключается из clips_buk.py, езда берётся оттуда же.
# th    наклон антенны: 0 лежит на корме, 111,1 рабочее положение
# fold  верхняя панель: 1 сложена, 0 раскрыта;  lid  крышки на правом борту: 0 закрыты, 1 открыты
# r, up мачта: r 0 лежит, 1 стоит; up 0 сдвинута, 1 выдвинута
WORK = 111.1                  # рабочий наклон, снят с фотографий
TURN_T = 6.; OM = 360 / TURN_T      # один оборот за 6 с (в источниках 4,5-6 с), по часовой стрелке, если смотреть сверху


def unfold(k, f=1.):
    """Подъём со скоростью 2,8 градуса в секунду (по времени съёмки серии фотографий), затем раскрывается верхняя панель. f ускоряет"""
    t = k['t'] * f; k['lid'] = move(t, .5, 6., .3); k['th'] = WORK * move(t, 1.2, 42.4, .06); k['fold'] = 1 - move(t, 42.6, 51.6, .2); return k
def c_up_real(sub=1): return unfold(clip(52., sub))
def c_up_game(sub=1): return unfold(clip(13., sub), 4.)
def c_down_real(sub=1): return back(c_up_real(sub))
def c_down_game(sub=1): return back(c_up_game(sub))
def work(k): k['th'] += WORK; k['fold'] *= 0; k['lid'] += 1; return k
def spin(x, T=4.): x = np.asarray(x, float); q = np.clip(x / T, 0, 1); return OM * (T * (q ** 6 - 3 * q ** 5 + 2.5 * q ** 4) + np.maximum(0, x - T))      # угол при плавном разгоне за T секунд
def c_spin(sub=1): k = work(clip(TURN_T, sub)); k['az'] = TRAVEL - OM * k['t']; return k
def c_spin_start(sub=1): k = work(clip(8., sub)); k['az'] = TRAVEL - spin(k['t']); return k
def c_spin_stop(sub=1): k = work(clip(8., sub)); k['az'] = TRAVEL - 360 + spin(8 - k['t']); return k
def c_mast_up(sub=1): k = clip(10., sub); k['r'] = move(k['t'], .2, 6.); k['up'] = move(k['t'], 6., 9.8); return k      # в клипе только мачта, его можно играть поверх остальных
def c_mast_down(sub=1): return back(c_mast_up(sub))
_D = {n: v for n, v in CLIPS.items() if n in ('drive_loop', 'start_move', 'brake_stop', 'drive_turn_left', 'drive_turn_right', 'turn_in_place_left', 'turn_in_place_right')}
CLIPS = dict(_D, deploy_game=(c_up_game, False), deploy_real=(c_up_real, False), stow_game=(c_down_game, False), stow_real=(c_down_real, False), radar_start=(c_spin_start, False), radar_spin=(c_spin, True), radar_stop=(c_spin_stop, False), mast_raise=(c_mast_up, False), mast_lower=(c_mast_down, False))
LAUNCH = {}
