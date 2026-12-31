# Клипы XM975 Roland. Файл подключается из anim/buk_m1/scripts/clips_buk.py, езда берётся оттуда же.
# az    башня, 0 вперёд, налево плюс;  arm  балки с контейнерами;  drum  антенна слежения;  ant  антенна обзора, минус по часовой стрелке, если смотреть сверху
# shot_l, shot_r  путь ракеты от её места, м;  tl, tr  сколько секунд прошло с пуска (крышки контейнера, крылья)
# Из источников (docs/SOURCES.md): скорость ракеты около 550 м/с, длина 2,4 м, подъём балок от -10 до 80 градусов.
# Допущения: оборот антенны обзора за секунду, скорость башни и балок, разгон ракеты, раскрытие крыльев и разлёт крышек, путь и время перезарядки. Точных чисел в открытых источниках не нашлось.
import common_buk as _cb
# Скорость езды подобрана так, чтобы движение было видно. За кадр (1/30 с) гусеница проходит 0,37 звена. На прежних 4,53 м/с выходило 0,99 звена:
# каждое звено вставало на место соседнего, и гусеница с катками казались неподвижными
LOOP = 10; V0 = LOOP * TURN / 10.      # 10 оборотов ведущего колеса за 10 с, 1,68 м/с
SPIN = 1.; OM = 360. / SPIN; WM, AM = 80., 110.; WE, AE = 45., 90.; READY = 22.; A0 = 250.; _WK = CFG.get('wing_rest', 1.)


def swing(t, deg, w=WM, a=AM):
    """разгон, ровный ход и торможение. -> угол и сколько это длится"""
    r = min(w / a, math.sqrt(deg / a)); v = a * r; h = max(0., deg / v - r); t = np.clip(t, 0, 2 * r + h); q = np.minimum(t, r); c = np.clip(t - r - h, 0, r); return a * q * q / 2 + v * np.clip(t - r, 0, h) + v * c - a * c * c / 2, 2 * r + h


def pose_own(c, o):
    """Ракета выходит из контейнера, крышки разлетаются, крылья раскрываются. Балки и антенны крутит общий код"""
    for s, q, sg in (('L', 'l', 1), ('R', 'r', -1)):
        d, t = float(c['shot_' + q]), float(c.get('t' + q, 0.)); g = min(1., max(0., (t - .13) / .06)); k = 1 + (1 / _WK - 1) * g * g * (3 - 2 * g)
        o[PRE + 'Missile_' + s] = REST[PRE + 'Missile_' + s] @ T((0, -d, 0)) @ rot('Y', 200. * max(0., t - .10)); o[PRE + 'Wings_' + s] = REST[PRE + 'Wings_' + s] @ np.diag((k, 1., k, 1.))
        e = min(t, 1.3); el = math.radians(c['arm'])
        for n, y in (('Cap_', -1), ('CapRear_', 1)):      # мировая тяжесть в осях контейнера, который поднят на угол el
            f = 4.9 * e * e; M = REST[PRE + n + s].copy(); M[:3, 3] += (sg * .9 * e, y * 7. * e + f * math.sin(el), -f * math.cos(el)); o[PRE + n + s] = M @ rot('X', y * 520. * e)
        if c['swing'] > 0:      # рычаг уносит балку назад и вниз, она остаётся ровной
            a = -math.radians(c['swing']); hy, hz = R_['hub']; g = min(1., c['swing'] / 25.); M = o[PRE + 'Arm_' + s].copy(); M[:3, 3] += (sg * R_['out'] * g * g * (3 - 2 * g), hy * math.cos(a) - hz * math.sin(a) - hy, hy * math.sin(a) + hz * math.cos(a) - hz); o[PRE + 'Arm_' + s] = M
        o[PRE + 'Tube_' + s] = T((0, 0, -R_['drop'] * c['drop'])) @ REST[PRE + 'Tube_' + s]
        if c['load'] < .5:      # пустой контейнер: ракета и крышки уже улетели
            for n in ('Missile_', 'Cap_', 'CapRear_'): o[PRE + n + s] = REST[PRE + n + s] @ np.diag((1e-4, 1e-4, 1e-4, 1.))


R_ = CFG['reload']
_cb.HOOK.append(pose_own)
def zero(k): k['tl'] = 0 * k['t']; k['tr'] = 0 * k['t']; return k
def ready(k): k['arm'] = k['arm'] * 0 + READY; k['drum'] = k['drum'] * 0 + READY; return k
def slew(deg, s, sub): T_ = swing(np.zeros(1), deg)[1]; k = zero(clip(math.ceil((T_ + .3) * 10) / 10, sub)); k['az'] = s * swing(k['t'] - .15, deg)[0]; return k
def c_left(sub=1): return slew(90., 1, sub)
def c_right(sub=1): return slew(90., -1, sub)
def c_half(sub=1): return slew(180., 1, sub)
def c_up(sub=1): k = zero(clip(1.4, sub)); k['arm'] = swing(k['t'] - .15, READY, WE, AE)[0]; k['drum'] = swing(k['t'] - .15, READY, WE, AE)[0]; return k
def c_down(sub=1): return back(c_up(sub))
def spin(x, T_=3.): x = np.asarray(x, float); q = np.clip(x / T_, 0, 1); return OM * (T_ * (q ** 6 - 3 * q ** 5 + 2.5 * q ** 4) + np.maximum(0, x - T_))      # угол при плавном разгоне за T_ секунд
def c_spin(sub=1): k = zero(clip(SPIN, sub)); k['ant'] = -OM * k['t']; return k
def c_spin_start(sub=1): k = zero(clip(5.5, sub)); k['ant'] = -spin(k['t']); return k      # ровно четыре оборота с разгоном, дальше search_spin
def c_spin_stop(sub=1): k = c_spin_start(sub); a = k['ant']; k['ant'] = a[-1] - a[::-1]; return k


def c_track(sub=1):
    """башня, балки и антенна слежения доворачиваются на пролетающую цель и ведут её: скорость и разгон ограничены, рывков нет"""
    k = zero(clip(9., sub)); g = lambda t: math.degrees(math.atan2(70 - 21 * t, 52 + 1.5 * t)); h = lambda t: 16 + 26 * math.exp(-((t - 3.6) / 2.6) ** 2); dt = 1 / 480; a = w = u = 0.; e = 0.; o = []; n = 480 // FPS // sub
    for i in range(len(k['t'])):
        o.append((a, e))
        for q in range(n):
            t = k['t'][i] + q * dt; d = g(t) - a; want = np.clip((g(t + dt) - g(t)) / dt + math.copysign(min(math.sqrt(1.2 * AM * abs(d)), 3. * abs(d)), d), -WM, WM); w += float(np.clip(want - w, -AM * dt, AM * dt)); a += w * dt
            d = h(t) - e; want = np.clip((h(t + dt) - h(t)) / dt + math.copysign(min(math.sqrt(1.2 * AE * abs(d)), 3. * abs(d)), d), -WE, WE); u += float(np.clip(want - u, -AE * dt, AE * dt)); e += u * dt
    k['az'], k['arm'] = np.array(o).T; k['drum'] = k['arm'].copy(); k['ant'] = -OM * k['t']; return k


BURN = 1.7; VMAX = 550.; SUS = 40.      # разгонный двигатель, потом маршевый до наибольшей скорости
def go(k, s, t0):
    t = np.maximum(0, k['t'] - t0); b = np.minimum(t, BURN); r = t - b; q = np.minimum(r, (VMAX - A0 * BURN) / SUS); k['shot_' + s] = A0 / 2 * b * b + A0 * BURN * r + SUS / 2 * q * q + SUS * q * (r - q); k['t' + s] = t; return k
def c_fire_l(sub=1): return go(ready(zero(clip(2.6, sub))), 'l', .2)
def c_fire_r(sub=1): return go(ready(zero(clip(2.6, sub))), 'r', .2)
def c_salvo(sub=1): k = ready(zero(clip(5., sub))); k['ant'] = -OM * k['t']; return go(go(k, 'l', .2), 'r', 2.4)



def ramp(t, a, b): u = np.clip((t - a) / (b - a), 0, 1); return u * u * u * (u * (6 * u - 15) + 10)
def c_reload(sub=1):
    """после двух пусков: балки ложатся на крышу, пустые контейнеры уходят вниз, поднимаются новые. Начало и конец в боевом положении, башня прямо"""
    k = ready(zero(clip(9., sub))); t = k['t']; k['arm'] = READY * (1 - ramp(t, .1, 1.2) + ramp(t, 7.7, 8.8)); k['door'] = 115. * (ramp(t, .3, 1.4) - ramp(t, 7.3, 8.4)); k['swing'] = 180. * (ramp(t, 1.2, 3.3) - ramp(t, 5.5, 7.6)); k['drop'] = ramp(t, 3.3, 4.2) - ramp(t, 4.6, 5.5)
    k['load'] = np.where(t < 4.4, 0., 1.); k['ant'] = -OM * t; return k


def c_dl(sub=1): return turn(1, sub, 6., V0)
def c_dr(sub=1): return turn(-1, sub, 6., V0)
CLIPS.update(drive_turn_left=(c_dl, False), drive_turn_right=(c_dr, False))
_D = {n: v for n, v in CLIPS.items() if n in ('drive_loop', 'start_move', 'brake_stop', 'drive_turn_left', 'drive_turn_right', 'turn_in_place_left', 'turn_in_place_right')}
CLIPS = dict(_D, turret_left=(c_left, False), turret_right=(c_right, False), turret_180=(c_half, False), arms_up=(c_up, False), arms_down=(c_down, False), search_start=(c_spin_start, False), search_spin=(c_spin, True), search_stop=(c_spin_stop, False), track_target=(c_track, False), fire_left=(c_fire_l, False), fire_right=(c_fire_r, False), salvo=(c_salvo, False), reload=(c_reload, False))
LAUNCH = dict(fire_left=[('Missile_L', .2, BURN)], fire_right=[('Missile_R', .2, BURN)], salvo=[('Missile_L', .2, BURN), ('Missile_R', 2.4, BURN)])
