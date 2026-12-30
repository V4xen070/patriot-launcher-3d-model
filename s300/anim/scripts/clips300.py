"""Движение 5П85С: матрицы всех деталей по кадрам, 30 к/с. python clips300.py проверяет крайние позы, качение и плавность (без Blender, по poses.json).
X вперёд, Y влево, Z вверх, метры, градусы. Темп подъёма снят с видео, см. docs/S300_REFERENCES.md."""
import json
from k300 import *

FPSC = 30; WR = .75; AX = (3.85, 1.65, -1.65, -3.85); WYY = 1.19; REAR = (AX[2] + AX[3]) / 2; HINGE = np.array((-5.16, 0., 1.55)); JACK = .50; CG = np.array((0., 0., .95))
V0 = 2 * math.pi * WR / .8            # оборот колеса за 0,8 с: 5,9 м/с, 21 км/ч
R_TURN = 15.                          # радиус поворота по середине задней тележки
RAISE = 41.                           # с, подъём на 90° при 2,2 градуса в секунду
WHEELS = [f'Wheel_{i:02d}' for i in range(1, 9)]; JACKS = ['Jack_FL', 'Jack_FR', 'Jack_RL', 'Jack_RR']; BOOM = ['Boom', 'Boom_Rig'] + [f'Tube_{i}{s}' for i in (1, 2, 3, 4) for s in ('', '_Cap')]


def smooth(x): x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


def ramp(t, a, b, soft=.12):
    """Ход гидравлики: короткий разгон, ровная скорость, мягкая остановка. 0..1"""
    s = min(soft * (b - a), .5 * (b - a)); T = b - a - s; u = np.clip(t - a, 0, b - a); v = 1 / T
    return np.where(u < s, .5 * v * u * u / s, np.where(u < b - a - s, v * (u - s / 2), 1 - .5 * v * np.maximum(b - a - u, 0) ** 2 / s))


def blank(T): n = int(round(T * FPSC)) + 1; return dict(t=np.arange(n) / FPSC, x=np.zeros(n), y=np.zeros(n), yaw=np.zeros(n), steer=np.zeros(n), roll=np.zeros((n, 8)), out=np.zeros((n, 4)), boom=np.zeros(n), pitch=np.zeros(n), lean=np.zeros(n), z=np.zeros(n), slide=np.zeros(n))


def spring(f, dt, hz=1.25, damp=.32):
    """Кузов на подвеске догоняет перегрузку с лёгким качком."""
    w = 2 * math.pi * hz; x = v = 0.; o = np.empty(len(f))
    for i, a in enumerate(f):
        for _ in range(8): v += (w * w * (a - x) - 2 * damp * w * v) * dt / 8; x += v * dt / 8
        o[i] = x
    return o


def wheel_steer(k_curv):
    """Угол каждого рулевого колеса при кривизне пути 1/R середины задней тележки: оси колёс сходятся в центре поворота."""
    g = np.zeros((len(k_curv), 8))
    for j in range(4): l = AX[j // 2] - REAR; Y = WYY if j % 2 == 0 else -WYY; g[:, j] = np.arctan2(l * k_curv, 1 - Y * k_curv)
    return g


def drive(T, v, curv, sub=40):
    """Качение без проскальзывания. v(t) м/с, curv(t) 1/м, плюс влево. x, y: сдвиг середины машины."""
    k = blank(T); n = len(k['t']); px, py, a = REAR, 0., 0.; roll = np.zeros(8); dt = 1 / FPSC / sub; acc, lat, C = np.zeros(n), np.zeros(n), np.zeros(n)
    for i in range(n):
        t = k['t'][i]; k['x'][i], k['y'][i], k['yaw'][i] = px - REAR * math.cos(a), py - REAR * math.sin(a), math.degrees(a); k['roll'][i] = roll; C[i] = curv(t); acc[i] = (v(t + .01) - v(t - .01)) / .02; lat[i] = v(t) ** 2 * C[i]
        for q in range(sub):
            s = t + (q + .5) * dt; V, c = float(v(s)), float(curv(s)); w = V * c; g = wheel_steer(np.array([c]))[0]
            for j in range(8): l = AX[j // 2] - REAR; Y = WYY if j % 2 == 0 else -WYY; roll[j] += ((V - w * Y) * math.cos(g[j]) + w * l * math.sin(g[j])) * dt / WR
            px += V * math.cos(a + w * dt / 2) * dt; py += V * math.sin(a + w * dt / 2) * dt; a += w * dt
    k['curv'] = C; k['steer'] = np.degrees(wheel_steer(C)[:, 0]); k['pitch'] = spring(-acc * .21, 1 / FPSC); k['lean'] = spring(lat * .50, 1 / FPSC); return k      # градусы: клевок при торможении, крен наружу


def clip_drive_loop():
    k = blank(.8); a = 2 * math.pi * k['t'] / .8; k['roll'] = np.repeat((k['t'] * V0 / WR)[:, None], 8, 1); k['z'] = .006 * np.sin(a) + .003 * np.sin(2 * a + 1); k['pitch'] = .10 * np.sin(a + .8); k['lean'] = .07 * np.sin(a + 2.1); return k, dict(loop=True, speed=V0, note='машина стоит в нуле, игра двигает её сама; скорость проигрывания = скорость машины / 5,89')


def turn(sign):
    v = 4.5; ts = 1.7; hold = math.pi / 2 * R_TURN / v - ts; a, b = 1., 1. + ts; c = b + hold; T = c + ts + 2.; return drive(T, lambda t: v, lambda t: sign / R_TURN * (smooth((t - a) / ts) - smooth((t - c) / ts))), dict(loop=False, speed=v, radius=R_TURN)


def clip_drive_turn_left(): return turn(1)
def clip_drive_turn_right(): return turn(-1)


def clip_brake_stop():
    a, t0 = 2.8, 1.; T = V0 / a; f = lambda t: V0 - a * T * (lambda u: u + (math.sin(2 * math.pi * u) / (2 * math.pi)) * -.0)(min(1., max(0., (t - t0) / T))); return drive(t0 + T + 2.2, f, lambda t: 0.), dict(loop=False, speed=V0, decel=a)


SLIDE = .25                           # м, ход труб по стреле: у вертикали дно висит над землёй, потом трубы съезжают вниз до упора
R1 = RAISE * 1.05                     # с, подъём вместе с разгоном и остановкой


def carry(boom):
    """Пока стрела идёт от 35 до 75 градусов, трубы плавно уходят вверх по ней. В какой момент это происходит на самом деле, на видео не видно."""
    return SLIDE * smooth((boom - 35) / 40)


def deploy_real():
    k = blank(66.5); t = k['t']
    for i, (a, b) in enumerate(((1, 11), (1, 11), (5, 15), (5, 15))): k['out'][:, i] = ramp(t, a, b)
    k['boom'] = 90 * ramp(t, 17, 17 + R1, .05); k['slide'] = carry(k['boom']) * (1 - ramp(t, 61, 64.4, .15)); return k


def stow_real():
    k = blank(68); t = k['t']; k['boom'] = 90 * (1 - ramp(t, 6, 6 + R1, .05)); k['slide'] = carry(k['boom']) * ramp(t, 1.5, 4.9, .15)
    for i, (a, b) in enumerate(((55, 65), (55, 65), (51, 61), (51, 61))): k['out'][:, i] = 1 - ramp(t, a, b)
    return k


FAST = 7.
def warp(k, real, game):
    """То же движение на другой шкале времени: real и game, соответствующие моменты в секундах. Стыки стоят на паузах, поэтому рывков нет."""
    n = int(round(game[-1] * FPSC)) + 1; t = np.arange(n) / FPSC; T = np.interp(t, game, real); return dict(t=t, **{a: np.stack([np.interp(T, k['t'], q) for q in v.T], -1) if v.ndim > 1 else np.interp(T, k['t'], v) for a, v in k.items() if a != 't'})


def clip_deploy_real(): return deploy_real(), dict(loop=False)
def clip_stow_real(): return stow_real(), dict(loop=False)
def clip_deploy_game(): return warp(deploy_real(), (0, 61, 64.4, 66.5), (0, 61 / FAST, 61 / FAST + 1.2, 61 / FAST + 1.7)), dict(loop=False, note='deploy_real: опоры и подъём ускорены в 7 раз, доводка труб до земли почти в 3 раза')
def clip_stow_game(): return warp(stow_real(), (0, 1.5, 4.9, 68), (0, .25, 4 / 3 + .9 / FAST, 4 / 3 + 64 / FAST)), dict(loop=False, note='stow_real: отрыв труб от земли ускорен почти в 3 раза, остальное в 7 раз')


def clip_idle():
    """Дизель на холостых: дрожь до миллиметра. Боевое положение."""
    k = blank(4.); t = k['t']; w = 2 * math.pi / 4; k['boom'][:] = 90; k['out'][:] = 1; k['z'] = .0006 * np.sin(w * 37 * t) + .0003 * np.sin(w * 23 * t + 1); k['pitch'] = .010 * np.sin(w * 29 * t + .5); k['lean'] = .016 * np.sin(w * 31 * t); return k, dict(loop=True)


NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'deploy_real', 'deploy_game', 'stow_real', 'stow_game', 'idle']
def get(n): return globals()['clip_' + n]()


# --- матрицы -----------------------------------------------------------------------------
def rot(ax, a):
    """n поворотов вокруг оси мира, радианы."""
    a = np.atleast_1d(a); c, s, o, l = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a); M = dict(x=(l, o, o, o, c, -s, o, s, c), y=(c, o, s, o, l, o, -s, o, c), z=(c, -s, o, s, c, o, o, o, l))[ax]; return np.stack(M, -1).reshape(-1, 3, 3)


def about(R, p, d=0.):
    """Поворот R вокруг точки p, затем сдвиг d."""
    M = np.zeros((len(R), 4, 4)); M[:, 3, 3] = 1; M[:, :3, :3] = R; M[:, :3, 3] = p - np.einsum('nij,j->ni', R, np.asarray(p, float)) + d; return M


def lift(th):
    """Направление и конец цилиндра подъёма при угле стрелы th (рад): основание на раме, конец на стреле."""
    b = np.array((-2.02, 0., 1.5)); r = np.array((-4.26, 0., 2.01)) - HINGE; T = HINGE + np.einsum('nij,j->ni', rot('y', -th), r); d = T - b; return b, T, np.arctan2(d[:, 2], -d[:, 0])


def matrices(k, P):
    """P: походные матрицы {деталь: 4×4}. Возвращает {деталь: n×4×4} в мире."""
    n = len(k['t']); D2 = math.pi / 180; root = about(rot('z', k['yaw'] * D2), np.zeros(3), np.stack((k['x'], k['y'], np.zeros(n)), -1)); body = about(rot('y', k['pitch'] * D2) @ rot('x', k['lean'] * D2), CG, np.stack((np.zeros(n), np.zeros(n), k['z']), -1)); th = k['boom'] * D2; G = wheel_steer(k.get('curv', np.zeros(n))); A = {}
    b, T0, a0 = lift(np.zeros(1)); _, T, a = lift(th); q = rot('y', a - a0)
    for o, M in P.items():
        L = np.repeat(M[None], n, 0)
        if o in WHEELS: j = WHEELS.index(o); c = M[:3, 3]; L = about(rot('z', G[:, j]) @ rot('y', k['roll'][:, j]), c) @ L; A[o] = root @ L; continue
        if o in JACKS: L[:, 2, 3] -= JACK * k['out'][:, JACKS.index(o)]; L = L if k['out'].max() == 0 else L
        elif o in BOOM:
            if o.startswith('Tube'): L[:, 0, 3] += k.get('slide', 0.)
            L = about(rot('y', -th), HINGE) @ L
        elif o == 'Lift_Cyl': L = about(q, b) @ L
        elif o == 'Lift_Rod': L[:, :3, :3] = q @ L[:, :3, :3]; L[:, :3, 3] = T + (M[:3, 3] - T0[0])
        A[o] = root @ body @ L
    return A


if __name__ == '__main__':
    J = json.load(open(os.path.join(CACHE, 'poses.json'))); P, Q = [{o: np.array(m) for o, m in J[s].items()} for s in ('Travel', 'Deployed')]; bad = 0
    for nm, pose, i in (('deploy_real', P, 0), ('deploy_real', Q, -1), ('deploy_game', Q, -1), ('stow_real', Q, 0), ('stow_real', P, -1), ('stow_game', P, -1), ('drive_loop', P, None)):
        if i is None: continue
        A = matrices(get(nm)[0], P); e = max((float(np.abs(A[o][i][:3, 3] - pose[o][:3, 3]).max()) * 1000, float(np.degrees(np.arccos(np.clip((np.trace(A[o][i][:3, :3].T @ pose[o][:3, :3]) - 1) / 2, -1, 1)))), o) for o in P); bad += e[0] > 1 or e[1] > .1; print(f'{nm:14s} кадр {i:3d}: до {e[0]:.3f} мм, {e[1]:.3f}°, хуже всех {e[2]}')
    for nm in NAMES:
        k, info = get(nm); A = matrices(k, P); n = len(k['t']); slip = 0.
        if nm.startswith(('drive_t', 'brake')):      # точка касания не должна скользить: путь центра колеса вдоль его плоскости = угол × радиус
            for j, w in enumerate(WHEELS): c = A[w][:, :3, 3]; d = np.diff(c, axis=0); h = np.radians(k['yaw']) + wheel_steer(k['curv'])[:, j]; h = (h[1:] + h[:-1]) / 2; s = d[:, 0] * np.cos(h) + d[:, 1] * np.sin(h); side = np.abs(-d[:, 0] * np.sin(h) + d[:, 1] * np.cos(h)).max(); slip = max(slip, np.abs(s - np.diff(k['roll'][:, j]) * WR).max() * 1000, side * 1000 if j < 4 else 0)      # задние оси не рулят и в вираже подтираются вбок, как у настоящего 8x8
        jump = max(np.abs(np.diff(A[o][:, :3, 3], 2, axis=0)).max() for o in P if o not in WHEELS) * FPSC ** 2; loop = max(np.abs(A[o][0] - A[o][-1]).max() for o in P if o not in WHEELS) if info['loop'] else 0
        low = min(float(A[o][:, 2, 3].min()) for o in JACKS); print(f'{nm:18s} {k["t"][-1]:6.2f} с  скольжение колёс до {slip:.2f} мм за кадр  наибольшее ускорение {jump:.1f} м/с²  шов цикла {loop * 1000:.2f} мм  опора низко {low:.2f}  крен {np.abs(k["lean"]).max():.2f}° клевок {np.abs(k["pitch"]).max():.2f}°'); bad += slip > 2 or loop > .001
    print('ОК' if not bad else 'ЕСТЬ ОШИБКИ'); sys.exit(bool(bad))
