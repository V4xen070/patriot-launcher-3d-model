"""Клипы радара: значения всех CTRL по кадрам, чистый numpy. python clips_radar.py проверяет плавность.
Углы в градусах, путь в метрах, 30 кадров в секунду. Источники темпа: docs/SOURCES.md, раздел про радар."""
from common_radar import *
from clips import smooth, ramp

FPSC = 30; R_ = np.array([w[3] for w in WHEELS]); X_ = np.array([w[1] for w in WHEELS]); Y_ = np.array([w[2] for w in WHEELS]); NW = len(WHEELS)
V0 = 2 * math.pi * .63 / .8            # один оборот колеса тягача за 24 кадра: 4,95 м/с, около 18 км/ч
W_ELEV = 1.6                           # град/с, снято с ролика 1002160 (3:06-3:15), наклон камеры вычтен
W_AZ, FA = 7.5, 4.                     # поворот: как у пусковой, для радара съёмки нет
FD = 9.                                # во столько раз ускорены deploy_game и stow_game


def blank(T): n = int(round(T * FPSC)) + 1; z = lambda *s: np.zeros((n, *s)); return dict(t=np.arange(n) / FPSC, x=z(), y=z(), yaw=z(), steer=z(), hitch=z(), az=z(), elev=z(), out=z(4), roll=z(NW), brake=z(), head=z(), mark=z())


def drive(T, v, steer, sub=40):
    """Тягач с прицепом без проскальзывания. v(t) м/с, steer(t) град, + руль налево (к +X). Точка отсчёта: середина задней тележки."""
    k = blank(T); x = y = yaw = psi = 0.; roll = np.zeros(NW); dt = 1 / FPSC / sub; a = REAR - HITCH[1]; F = np.arange(NW) < 4
    for i in range(len(k['t'])):
        k['x'][i], k['y'][i], k['yaw'][i], k['steer'][i], k['hitch'][i], k['roll'][i] = x, y, math.degrees(yaw), float(steer(k['t'][i])), math.degrees(psi - yaw), roll
        for q in range(sub):
            t = k['t'][i] + (q + .5) * dt; V = float(v(t)); d = math.radians(float(steer(t))); w = V * math.tan(d) / LT
            f = np.array((math.sin(yaw), -math.cos(yaw))); vh = V * f + w * a * np.array((math.cos(yaw), math.sin(yaw))); fp = np.array((math.sin(psi), -math.cos(psi))); lp = np.array((math.cos(psi), math.sin(psi))); wt = float(vh @ lp) / LTR; Vt = float(vh @ fp)
            g = np.arctan((REAR - Y_) / (LT / math.tan(d) - X_)) * F if abs(d) > 1e-7 else np.zeros(NW)
            roll = roll + np.where(np.arange(NW) < 8, (V - w * X_) * np.cos(g) + w * (REAR - Y_) * np.sin(g), Vt - wt * X_) * dt / R_
            x += V * f[0] * dt; y += V * f[1] * dt; yaw += w * dt; psi += wt * dt
    return k


def clip_drive_loop():
    k = blank(16.); k['roll'] = (k['t'] * V0)[:, None] / R_; k['mark'] += 1; return k, dict(loop=True, speed=V0, note='машина стоит в нуле, игра двигает её сама; скорость клипа = скорость / 4,95. За 16 с колёса тягача делают 20 оборотов, колёса прицепа 21, поэтому шва нет')


def turn(sign, ang=90., st=17.):
    R = LT / math.tan(math.radians(st)); v = 4.; ts = 1.6; hold = ang * math.pi / 180 * R / v - ts; a = 1.; c = a + ts + hold; T = c + ts + 3.6
    k = drive(T, lambda t: v, lambda t: sign * st * (smooth((t - a) / ts) - smooth((t - c) / ts))); k['mark'] += 1; return k, dict(loop=False, speed=v, steer=st, radius=R)


def clip_drive_turn_left(): return turn(1)
def clip_drive_turn_right(): return turn(-1)


def clip_brake_stop():
    a, t0 = 2.6, 1.; T = V0 / a; v = lambda t: V0 if t < t0 else max(0., V0 - a * (t - t0)); k = drive(t0 + T + 1.6, v, lambda t: 0.); k['brake'] = np.where(k['t'] >= t0 - .08, 1., 0.); k['mark'] += 1; return k, dict(loop=False, decel=a, speed=V0)


def raise_time(soft): return ELEV / W_ELEV / (1 - soft)      # ровная часть хода идёт с измеренной скоростью


def deploy_real():
    e0 = 39.; e1 = e0 + raise_time(.06); k = blank(round(e1 + 3)); t = k['t']
    for i, (a, b) in enumerate(((2, 24), (2, 24), (14, 36), (14, 36))): k['out'][:, i] = ramp(t, a, b)
    k['elev'] = ELEV * ramp(t, e0, e1, .06); return k


def stow_real():
    e0 = 2.; e1 = e0 + raise_time(.06); b = e1 + 3; k = blank(round(b + 36)); t = k['t']; k['elev'] = ELEV * (1 - ramp(t, e0, e1, .06))
    for i, (p, q) in enumerate(((b + 12, b + 34), (b + 12, b + 34), (b, b + 22), (b, b + 22))): k['out'][:, i] = 1 - ramp(t, p, q)
    return k


def squeeze(k, f):
    """Равномерное ускорение в f раз."""
    n = int(round(k['t'][-1] / f * FPSC)) + 1; t = np.linspace(0, k['t'][-1], n); o = dict(t=np.arange(n) / FPSC)
    for a, v in k.items():
        if a != 't': o[a] = np.stack([np.interp(t, k['t'], q) for q in v.T], -1) if v.ndim > 1 else np.interp(t, k['t'], v)
    return o


def clip_deploy_real(): return deploy_real(), dict(loop=False, factor=1)
def clip_deploy_game(): return squeeze(deploy_real(), FD), dict(loop=False, factor=FD)
def clip_stow_real(): return stow_real(), dict(loop=False, factor=1)
def clip_stow_game(): return squeeze(stow_real(), FD), dict(loop=False, factor=FD)
def deployed(k): k['elev'] += ELEV; k['out'] += 1; return k


def azimuth(sign, ang=90., w=W_AZ, ac=6.):
    ta = w / ac; T = ang / w + ta; k = deployed(blank(T + 1.2)); t = np.clip(k['t'] - .4, 0, T); k['az'] = sign * np.where(t < ta, .5 * ac * t * t, np.where(t < T - ta, w * (t - ta / 2), ang - .5 * ac * (T - t) ** 2)); return k, dict(loop=False, speed_deg=w, factor=1)


def clip_azimuth_left_real(): return azimuth(1)
def clip_azimuth_right_real(): return azimuth(-1)
def clip_azimuth_left_game(): return squeeze(azimuth(1)[0], FA), dict(loop=False, factor=FA, speed_deg=W_AZ * FA)
def clip_azimuth_right_game(): return squeeze(azimuth(-1)[0], FA), dict(loop=False, factor=FA, speed_deg=W_AZ * FA)


def clip_track_target(T=12., wmax=30., amax=40., dt=1 / 240):
    """Кунг разворачивается к цели и ведёт её: ограничены скорость и ускорение, без рывков и перелёта."""
    g = lambda t: math.degrees(math.atan2(180 - 26 * t, 150 - 6 * t)); k = deployed(blank(T)); a = w = 0.; out = []
    for i in range(len(k['t'])):
        out.append(a)
        for q in range(int(round(1 / FPSC / dt))): t = k['t'][i] + q * dt; e = g(t) - a; want = (g(t + dt) - g(t)) / dt + math.copysign(min(math.sqrt(2 * amax * .7 * abs(e)), 3.2 * abs(e)), e); want = max(-wmax, min(wmax, want)); w += max(-amax * dt, min(amax * dt, want - w)); a += w * dt
    k['az'] = np.array(out); return k, dict(loop=False, note='поворот всего кунга вслед за целью; наклон антенны в боевом положении постоянный')


NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'deploy_real', 'deploy_game', 'stow_real', 'stow_game', 'azimuth_left_real', 'azimuth_left_game', 'azimuth_right_real', 'azimuth_right_game', 'track_target']
def get(n): return globals()['clip_' + n]()


if __name__ == '__main__':
    for n in NAMES:
        k, m = get(n); d = {a: np.abs(np.diff(k[a], 2, axis=0)).max() for a in ('x', 'y', 'yaw', 'hitch', 'steer', 'az', 'elev')}
        print(f"{n:17s} {k['t'][-1]:6.2f} с  сцепка до {np.abs(k['hitch']).max():5.1f}°  курс {k['yaw'][-1]:6.1f}°  азимут {k['az'].min():.0f}..{k['az'].max():.0f}  антенна {k['elev'][0]:.1f}->{k['elev'][-1]:.1f} до {np.abs(np.diff(k['elev'])).max() * 30:.2f}°/с  наибольший излом {max(d, key=d.get)} {max(d.values()):.3f}")
