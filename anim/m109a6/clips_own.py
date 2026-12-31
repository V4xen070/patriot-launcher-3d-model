# Клипы M109A6. Файл подключается из anim/buk_m1/scripts/clips_buk.py, езда берётся оттуда же (шасси то же, что у XM975 Roland).
# az    башня, 0 вперёд, налево плюс;  gun  подъём ствола, °;  rec  откат ствола, м;  lock  походный стопор, 0 держит ствол, 78 откинут назад и лежит над носом корпуса
# Из открытых справочников (docs/SOURCES.md, «M109A6»): подъём ствола от -3 до 75 градусов (для семейства M109), не больше 4 выстрелов в минуту.
# Допущения: скорость башни и ствола, длина и время отката, время работы стопора. Это показ на экране, а не расчёт.
import common_buk as _cb
G_ = CFG['gun']; MARCH = G_['rest']; READY = 20.; HIGH = 45.; CLEAR = 14.; WM, AM = 22., 30.; WE, AE = 12., 20.; REC = G_['recoil']; DOWN = 78.      # стопор ложится назад: видно на фото 8123756, 4850049 и 4850052 (docs/SOURCES.md)
# Скорость езды подобрана так, чтобы движение было видно. За кадр (1/30 с) гусеница проходит 0,37 звена. На прежних 4,53 м/с выходило 0,99 звена:
# каждое звено вставало на место соседнего, и гусеница с катками казались неподвижными
LOOP = 10; V0 = LOOP * TURN / 10.      # 10 оборотов ведущего колеса за 10 с, 1,68 м/с




def swing(t, deg, w=WM, a=AM):
    """разгон, ровный ход и торможение. -> угол и сколько это длится"""
    r = min(w / a, math.sqrt(deg / a)); v = a * r; h = max(0., deg / v - r); t = np.clip(t, 0, 2 * r + h); q = np.minimum(t, r); c = np.clip(t - r - h, 0, r); return a * q * q / 2 + v * np.clip(t - r, 0, h) + v * c - a * c * c / 2, 2 * r + h


def pose_own(c, o):
    """Ствол качается вокруг своей оси, откат идёт вдоль ствола. В файле модели ствол лежит под углом похода"""
    a = math.radians(MARCH); o[PRE + 'Gun'] = REST[PRE + 'Gun'] @ rot('X', MARCH - c['gun']); o[PRE + 'Barrel'] = REST[PRE + 'Barrel'] @ T((0, c['rec'] * math.cos(a), -c['rec'] * math.sin(a)))


_cb.HOOK.append(pose_own)
def ready(k, el=READY): k['gun'] = k['gun'] * 0 + el; k['lock'] = k['lock'] * 0 + DOWN; return k
def slew(deg, s, sub): T_ = swing(np.zeros(1), deg)[1]; k = ready(clip(math.ceil((T_ + .3) * 10) / 10, sub)); k['az'] = s * swing(k['t'] - .15, deg)[0]; return k
def c_left(sub=1): return slew(90., 1, sub)
def c_right(sub=1): return slew(90., -1, sub)
def c_half(sub=1): return slew(180., 1, sub)


def c_deploy(sub=1):
    """из похода к бою: ствол приподнимается, стопор откидывается назад, ствол встаёт на 20 градусов"""
    a, b = swing(np.zeros(1), CLEAR - MARCH, WE, AE)[1], swing(np.zeros(1), READY - CLEAR, WE, AE)[1]; k = clip(math.ceil((.2 + a + 2.2 + b + .2) * 10) / 10, sub); t = k['t']; k['lock'] = DOWN * ramp(t, .2 + a, .2 + a + 2.1); k['gun'] = MARCH + swing(t - .2, CLEAR - MARCH, WE, AE)[0] + swing(t - .2 - a - 2.2, READY - CLEAR, WE, AE)[0]; return k
def c_stow(sub=1): return back(c_deploy(sub))
def c_up(sub=1): T_ = swing(np.zeros(1), HIGH - READY, WE, AE)[1]; k = ready(clip(math.ceil((T_ + .3) * 10) / 10, sub)); k['gun'] = READY + swing(k['t'] - .15, HIGH - READY, WE, AE)[0]; return k
def c_down(sub=1): return back(c_up(sub))
def c_aim(sub=1):
    """башня доворачивается налево, ствол поднимается одновременно с ней"""
    T_ = swing(np.zeros(1), 55.)[1]; k = ready(clip(math.ceil((T_ + .5) * 10) / 10, sub)); k['az'] = swing(k['t'] - .2, 55.)[0]; k['gun'] = READY + swing(k['t'] - .7, 18., WE, AE)[0]; return k


BACK, RET = .11, 1.7      # откат и накат, с. На записи настоящей стрельбы ствол возвращается заметно дольше секунды
def kick(t): b = np.clip(t / BACK, 0, 1); f = np.clip((t - BACK - .04) / RET, 0, 1); return REC * np.sin(b * np.pi / 2) * (1 - f * f * (3 - 2 * f))
def shots(T_, at_, el, sub):
    k = ready(clip(T_, sub), el); k['rec'] = sum(kick(k['t'] - t0) * (k['t'] >= t0) for t0 in at_); return k
def c_fire(sub=1): return shots(3., (.2,), READY, sub)
def c_fire_high(sub=1): return shots(3., (.2,), HIGH, sub)
S3, S15 = (.2, 3.7, 7.2), (.2, 15.2, 30.2)
def c_salvo(sub=1): return shots(10., S3, READY, sub)
def c_salvo_real(sub=1): return shots(33., S15, READY, sub)


def c_dl(sub=1): return turn(1, sub, 6., V0)
def c_dr(sub=1): return turn(-1, sub, 6., V0)
CLIPS.update(drive_turn_left=(c_dl, False), drive_turn_right=(c_dr, False))
_D = {n: v for n, v in CLIPS.items() if n in ('drive_loop', 'start_move', 'brake_stop', 'drive_turn_left', 'drive_turn_right', 'turn_in_place_left', 'turn_in_place_right')}
CLIPS = dict(_D, gun_deploy=(c_deploy, False), gun_stow=(c_stow, False), turret_left=(c_left, False), turret_right=(c_right, False), turret_180=(c_half, False), gun_up=(c_up, False), gun_down=(c_down, False), aim=(c_aim, False), fire=(c_fire, False), fire_high=(c_fire_high, False), salvo_game=(c_salvo, False), salvo_real=(c_salvo_real, False))
_M = lambda t: (dict(gun='Barrel'), t)
LAUNCH = dict(fire=[_M(.2)], fire_high=[_M(.2)], salvo_game=[_M(t) for t in S3], salvo_real=[_M(t) for t in S15])
