# Клипы пусковой Nike Ajax. Файл подключается из anim/buk_m1/scripts/clips_buk.py.
# beam   балка с направляющей: 0 лежит, 87,5 пуск. Цилиндр и шток идут за ней сами (см. pose_own)
# fly    путь ракеты от её места, м;  bst  то же для ускорителя: до отделения они равны
# btilt  ускоритель после отделения отстаёт и кувыркается;  mroll  ракета доворачивается вокруг оси
# Подтверждено источниками (docs/SOURCES.md): пуск почти вертикальный (85-90 градусов), ускоритель горит 3 с, тяга 246 кН, потом отделяется, подъём около 30 с.
# Разгон 215 м/с2 посчитан из тяги и веса. Допущения: плавность начала и конца подъёма, торможение и кувырок ускорителя, доворот ракеты.
import common_buk as _cb
UP = 87.5; A0 = 215.; BURN = 3.; G0 = 9.81; SUS = 14.      # SUS разгон ракеты на своём двигателе после отделения
_pf, _ph = CFG['crank']['pin']; _cx, _cz = CFG['crank']['cyl']; _L0 = math.hypot(_pf - _cx, _ph - _cz); _A0 = math.atan2(_ph - _cz, _cx - _pf)


def pose_own(c, o):
    """Балка, цилиндр под ней, ракета и ускоритель"""
    b = c['beam']; a = math.radians(b); o[PRE + 'Beam'] = REST[PRE + 'Beam'] @ rot('X', -b)
    f, h = _pf * math.cos(a) - _ph * math.sin(a), _pf * math.sin(a) + _ph * math.cos(a); o[PRE + 'Cylinder'] = REST[PRE + 'Cylinder'] @ rot('X', math.degrees(math.atan2(h - _cz, _cx - f) - _A0)); k = math.hypot(f - _cx, h - _cz) / _L0
    m = REST[PRE + 'Rod'].copy(); m[:3, 3] *= k; o[PRE + 'Rod'] = m
    o[PRE + 'Missile'] = REST[PRE + 'Missile'] @ T((0, -float(c['fly']), 0)) @ rot('Y', c['mroll']); o[PRE + 'Booster'] = REST[PRE + 'Booster'] @ T((0, -float(c['bst']), 0)) @ rot('X', c['btilt'])


_cb.HOOK.append(pose_own)
def c_raise_real(sub=1): k = clip(30., sub); k['beam'] = UP * move(k['t'], .4, 29.6, .10); return k
def c_raise_game(sub=1): k = clip(6., sub); k['beam'] = UP * move(k['t'], .15, 5.85, .16); return k
def c_lower_real(sub=1): return back(c_raise_real(sub))
def c_lower_game(sub=1): return back(c_raise_game(sub))


def flight(k, t0, burn, Tb=None):
    """Старт с ускорителем, отделение после burn секунд, дальше ракета идёт сама, ускоритель тормозит о воздух и кувыркается"""
    t = np.maximum(0, k['t'] - t0); b = np.minimum(t, burn); r = t - b; s1 = A0 / 2 * b * b; v = A0 * burn; k['beam'] += UP; k['fly'] = s1 + v * r + (SUS - G0) / 2 * r * r
    kd = .55; k['bst'] = s1 + (v / kd) * (1 - np.exp(-kd * r)) - G0 / 2 * r * r; q = np.maximum(0, r - .12); k['btilt'] = 130. * q * q / (q + .9); k['mroll'] = 90 * ss((r - .5) / 1.2); return k
def c_fire(sub=1): return flight(clip(5., sub), .2, BURN)
def c_fire_game(sub=1): return flight(clip(3.6, sub), .2, 1.1)      # то же, но ускоритель отделяется раньше: на 130 м вместо 970, чтобы это было видно в игре


CLIPS = dict(raise_game=(c_raise_game, False), raise_real=(c_raise_real, False), lower_game=(c_lower_game, False), lower_real=(c_lower_real, False), fire=(c_fire, False), fire_game=(c_fire_game, False))
LAUNCH = dict(fire=[('Booster', .2, BURN)], fire_game=[('Booster', .2, 1.1)])
