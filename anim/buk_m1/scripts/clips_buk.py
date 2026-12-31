"""Клипы Бука: значения каналов по времени, чистый numpy. python clips_buk.py печатает сводку и проверяет плавность.
x, y, yaw   положение и курс машины, м и градусы, налево плюс
dl, dr      сколько прошли левая и правая гусеницы, м, вперёд плюс
az, el      башня (0 смотрит вперёд, 180 походное положение) и балки, градусы
mast, post  мачта на башне 0..1 (1 поднята) и походная стойка 0..1 (1 откинута)
m           сход каждой ракеты с балки вдоль неё, м
red, head   задние огни и фары 0..1"""
from common_buk import *
B2 = CFG.get('gauge', 2.) / 2; TURN = CFG.get('teeth', 15) * PITCH      # путь за оборот ведущего колеса
LOOP = 27; V0 = LOOP * TURN / 10.                     # цикл езды: 27 оборотов ведущего колеса за 10 с, 5,06 м/с
EL = 45.; TRAVEL = CFG['turret']['travel']


def ss(x): x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)
def ramp(t, a, b): return ss((t - a) / (b - a))
def move(t, a, b, soft=.18):
    """0..1 с ровной серединой: привод разгоняется, идёт с постоянной скоростью и тормозит"""
    x = np.clip((t - a) / (b - a), 0, 1); v = 1 / (1 - soft); g = lambda u: u - np.sin(np.pi * u / soft) * soft / np.pi
    return np.where(x < soft, v / 2 * g(x), np.where(x > 1 - soft, 1 - v / 2 * g(1 - x), v * (x - soft / 2)))


def clip(Tm, sub=1):
    n = int(round(Tm * FPS * sub)) + 1; t = np.arange(n) / FPS / sub; z = np.zeros(n); k = {a: z.copy() for a in ('x', 'y', 'yaw', 'dl', 'dr', 'el', 'mast', 'post', 'red', 'head')}; k.update({a: z + v['rest'] for a, v in CFG.get('channels', {}).items()}); k.update(t=t, az=z + TRAVEL, m=np.zeros((n, 8))); return k


def drive(k, v, w, sub=1):
    """Гусеничная машина: v м/с и угловая скорость w град/с заданы по времени, гусеницы получают разницу хода"""
    n = 16; dt = 1 / FPS / sub / n; t0 = k['t'][:-1, None] + (np.arange(n) + .5) * dt; V, Wd = v(t0), np.radians(w(t0)); yaw = np.r_[0, np.cumsum(Wd.ravel()) * dt]; mid = yaw[:-1] + Wd.ravel() * dt / 2
    c = lambda q: np.r_[0, np.cumsum(q.ravel()) * dt][::n]; k['x'] = c(V.ravel() * np.sin(mid)); k['y'] = -c(V.ravel() * np.cos(mid)); k['yaw'] = np.degrees(yaw[::n]); k['dl'] = c(V - Wd * B2); k['dr'] = c(V + Wd * B2); return k


def c_drive_loop(sub=1):
    k = clip(10., sub); k['dl'] = k['dr'] = k['t'] * V0; L = V0 * 10; k['k_Wheel'] = round(L / 2 / math.pi / CFG['roll']['Wheel']) * 2 * math.pi * CFG['roll']['Wheel'] / L; k['k_Idler'] = round(L / 2 / math.pi / CFG['roll']['Idler']) * 2 * math.pi * CFG['roll']['Idler'] / L; k['red'] += .35; return k
def turn(s, sub, R=11., v=4.6, a=.9, tr=1.3):
    w = math.degrees(v / R); hold = 90 / w - tr; b = a + tr + hold; k = clip(math.ceil((b + tr + 1.1) * 10) / 10, sub); k['red'] += .35; return drive(k, lambda t: v + 0 * t, lambda t: s * w * (ramp(t, a, a + tr) - ramp(t, b, b + tr)), sub)
def c_drive_turn_left(sub=1): return turn(1, sub)
def c_drive_turn_right(sub=1): return turn(-1, sub)
def place(s, sub, w=30., a=.3, tr=.7): b = a + 90 / w; k = clip(b + tr + .4, sub); k['red'] += .35; return drive(k, lambda t: 0 * t, lambda t: s * w * (ramp(t, a, a + tr) - ramp(t, b, b + tr)), sub)
def c_turn_in_place_left(sub=1): return place(1, sub)
def c_turn_in_place_right(sub=1): return place(-1, sub)
def c_start_move(sub=1): k = clip(4., sub); k['red'] += .35; return drive(k, lambda t: V0 * ramp(t, .3, 3.6), lambda t: 0 * t, sub)
def c_brake_stop(sub=1): k = clip(4.2, sub); k['red'] = .35 + .65 * ramp(k['t'], .55, .62); return drive(k, lambda t: V0 * (1 - ramp(t, .6, 3.3)), lambda t: 0 * t, sub)


def deploy(k, f=1., a=0.):
    """Перевод в боевое положение за 20 с (справочное время готовности после смены позиции), f ускоряет"""
    t = (k['t'] - a) * f; k['post'] = move(t, .4, 4.); k['mast'] = move(t, 3., 8.); k['az'] = TRAVEL - TRAVEL * move(t, 4.2, 15.); k['el'] = EL * move(t, 12.5, 19.6); return k
def c_deploy_real(sub=1): return deploy(clip(20., sub))
def c_deploy_game(sub=1): return deploy(clip(20 / 3, sub), 3.)
def back(k): return {a: (v[::-1].copy() if a not in ('t',) else v) for a, v in k.items()}
def c_stow_real(sub=1): return back(c_deploy_real(sub))
def c_stow_game(sub=1): return back(c_deploy_game(sub))
def ready(k): k['post'] += 1; k['mast'] += 1; k['az'] = 0 * k['t']; k['el'] += EL; return k
def c_turret_left(sub=1): k = ready(clip(3., sub)); k['az'] = 90 * move(k['t'], .15, 2.85, .25); return k
def c_turret_right(sub=1): k = c_turret_left(sub); k['az'] = -k['az']; return k


def c_track_target(sub=1, wm=45., am=70.):
    """Башня доворачивается к пролетающей цели и ведёт её. Скорость и ускорение ограничены, рывков нет"""
    k = ready(clip(9., sub)); g = lambda t: math.degrees(math.atan2(70 - 21 * t, 52 + 1.5 * t)); h = lambda t: 30 + 22 * math.exp(-((t - 3.6) / 2.6) ** 2); dt = 1 / 480; a = w = 0.; e = EL; o = []; n = 480 // FPS // sub
    for i in range(len(k['t'])):
        o.append((a, e))
        for q in range(n):
            t = k['t'][i] + q * dt; d = g(t) - a; want = np.clip((g(t + dt) - g(t)) / dt + math.copysign(min(math.sqrt(1.3 * am * abs(d)), 3. * abs(d)), d), -wm, wm); w += float(np.clip(want - w, -am * dt, am * dt)); a += w * dt; e += float(np.clip(1.8 * (h(t) - e), -16, 16)) * min(1, t / .5) * dt
    k['az'], k['el'] = np.array(o).T; return k


A0 = 115.      # разгон ракеты в кадре, м/с2: подобран на глаз под игру
def fly(k, i, t0): t = np.maximum(0, k['t'] - t0); k['m'][:, i - 1] = A0 / 2 * t * t; return k
GAP, ORDER = CFG.get('gap', 1.8), CFG.get('order', (1, 4, 2, 3))      # секунд между пусками и порядок схода
LAUNCH = dict(fire=[(1, .2)], salvo=[(i, round(.2 + GAP * q, 3)) for q, i in enumerate(ORDER)])      # какая ракета и когда сходит
def c_fire(sub=1): return fly(ready(clip(2.2, sub)), *LAUNCH['fire'][0])
def c_salvo(sub=1):
    k = ready(clip(round(LAUNCH['salvo'][-1][1] + 2., 3), sub))
    for i, t0 in LAUNCH['salvo']: fly(k, i, t0)
    return k


CLIPS = dict(drive_loop=(c_drive_loop, True), start_move=(c_start_move, False), brake_stop=(c_brake_stop, False), drive_turn_left=(c_drive_turn_left, False), drive_turn_right=(c_drive_turn_right, False), turn_in_place_left=(c_turn_in_place_left, False), turn_in_place_right=(c_turn_in_place_right, False), deploy_game=(c_deploy_game, False), deploy_real=(c_deploy_real, False), stow_game=(c_stow_game, False), stow_real=(c_stow_real, False), turret_left=(c_turret_left, False), turret_right=(c_turret_right, False), track_target=(c_track_target, False), fire=(c_fire, False), salvo=(c_salvo, False))
if os.path.exists(os.path.join(VEH, 'clips_own.py')): exec(compile(open(os.path.join(VEH, 'clips_own.py')).read(), 'clips_own.py', 'exec'))      # у машины свои клипы
def at(k, i): return {a: (v[i] if isinstance(v, np.ndarray) else v) for a, v in k.items()}


if __name__ == '__main__':
    for n, (f, lp) in CLIPS.items():
        k = f(); v = lambda a: np.abs(np.diff(k[a])).max() * FPS; j = lambda a: np.abs(np.diff(k[a], 2)).max() * FPS * FPS
        print(f"{n:20s}{k['t'][-1]:6.2f} с{'  цикл' if lp else ''}  путь {math.hypot(k['x'][-1], k['y'][-1]):5.1f} м  курс {k['yaw'][-1]:6.1f}  гусеницы {k['dl'][-1]:6.2f} {k['dr'][-1]:6.2f}  башня {k['az'][0]:.0f}->{k['az'][-1]:.0f} до {v('az'):.0f}/с уск {j('az'):.0f}  балки {k['el'][0]:.0f}->{k['el'][-1]:.0f} до {v('el'):.0f}/с")
