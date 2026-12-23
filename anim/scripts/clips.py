"""Клипы рига: значения всех CTRL по кадрам. Чистый numpy, без Blender: python clips.py проверяет плавность и качение.
Углы в градусах, путь в метрах. Источники темпа: docs/SOURCES.md."""
import math, json, numpy as np
from common import *

FPSC = 30; WR = .63; WY = {1: -6.85, 2: -6.85, 3: -5.33, 4: -5.33, 5: -2.11, 6: -2.11, 7: -.645, 8: -.645, 9: 5.594, 10: 5.594, 11: 7.061, 12: 7.061}
REAR = (-2.11 - .645) / 2; FRONT = (-6.85 - 5.33) / 2; HY = -1.56; TRL = (5.594 + 7.061) / 2; LT = REAR - FRONT; LTR = TRL - HY; ELEV = 35.5; MAST = 39.5
V0 = 2 * math.pi * WR / .8            # один оборот колеса за 24 кадра: 4,95 м/с, около 18 км/ч


def smooth(x): x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


def ramp(t, a, b, soft=.12):
    """Ход гидравлики: короткий разгон, ровная скорость, мягкая остановка. 0..1"""
    s = min(soft * (b - a), .5 * (b - a)); T = b - a - s; u = np.clip(t - a, 0, b - a); v = 1 / T
    return np.where(u < s, .5 * v * u * u / s, np.where(u < b - a - s, v * (u - s / 2), 1 - .5 * v * np.maximum(b - a - u, 0) ** 2 / s))


def blank(T): n = int(round(T * FPSC)) + 1; return dict(t=np.arange(n) / FPSC, x=np.zeros(n), y=np.zeros(n), yaw=np.zeros(n), steer=np.zeros(n), hitch=np.zeros(n), az=np.zeros(n), elev=np.zeros(n), mast=np.zeros(n), out=np.zeros((n, 4)), roll=np.zeros((n, 12)), brake=np.zeros(n), head=np.zeros(n), mark=np.zeros(n))


def drive(T, v, steer, sub=40):
    """Кинематика тягача с прицепом без проскальзывания. v(t) м/с, steer(t) град. Точка отсчёта: середина задней тележки."""
    k = blank(T); n = len(k['t']); x, y, yaw, h = 0., 0., 0., 0.; roll = np.zeros(12); dt = 1 / FPSC / sub; psi = 0.
    for i in range(n):
        d = math.radians(float(steer(k['t'][i]))); k['x'][i], k['y'][i], k['yaw'][i], k['steer'][i], k['hitch'][i] = x, y, math.degrees(yaw), math.degrees(d), math.degrees(psi - yaw); k['roll'][i] = roll
        for q in range(sub):
            t = k['t'][i] + (q + .5) * dt; V = float(v(t)); d = math.radians(float(steer(t))); w = V * math.tan(d) / LT         # + рулём = налево, к +X
            f = np.array((math.sin(yaw), -math.cos(yaw)))                                                                          # вперёд = -Y при yaw=0
            a = REAR - HY      # седло впереди середины тележки
            vh = V * f + w * a * np.array((math.cos(yaw), math.sin(yaw))); fp = np.array((math.sin(psi), -math.cos(psi))); lp = np.array((math.cos(psi), math.sin(psi))); wt = float(vh @ lp) / LTR; Vt = float(vh @ fp)
            for j in range(12):
                s = 1 if j % 2 == 0 else -1; X = s * 1.085
                if j < 8:
                    l = REAR - WY[j + 1]; vx, vf = w * l, V - w * X           # скорость центра колеса: вбок и вперёд
                    g = 0.
                    if j < 4 and abs(d) > 1e-7: g = math.atan(l / (LT / math.tan(d) - X))
                    roll[j] += (vf * math.cos(g) + vx * math.sin(g)) * dt / WR
                else: roll[j] += (Vt - wt * X) * dt / WR
            x += V * f[0] * dt; y += V * f[1] * dt; yaw += w * dt; psi += wt * dt
    return k


def clip_drive_loop(): k = blank(.8); k['roll'] = np.repeat((k['t'] * V0 / WR)[:, None], 12, 1); k['mark'] += 1; return k, dict(loop=True, speed=V0, note='машина стоит в нуле, игра двигает её сама; скорость проигрывания = скорость / 4,95')


def turn(sign, ang=90., st=17.):
    R = LT / math.tan(math.radians(st)); v = 4.; ts = 1.6; hold = ang * math.pi / 180 * R / v - ts; a, b = 1., 1. + ts; c = b + hold; T = c + ts + 3.6
    f = lambda t: sign * st * (smooth((t - a) / ts) - smooth((t - c) / ts)); return drive(T, lambda t: v, f), dict(loop=False, speed=v, steer=st, radius=R)


def clip_drive_turn_left(): return turn(1)
def clip_drive_turn_right(): return turn(-1)


def clip_brake_stop():
    a, t0 = 2.6, 1.; T = V0 / a; v = lambda t: V0 if t < t0 else max(0., V0 - a * (t - t0) + .0) if t < t0 + T else 0.
    k = drive(t0 + T + 1.6, v, lambda t: 0.); k['brake'] = np.where(k['t'] >= t0 - .08, 1., 0.); k['mark'] += 1; return k, dict(loop=False, decel=a, speed=V0)


def deploy_real():
    k = blank(150); t = k['t']
    for i, (a, b) in enumerate(((2, 24), (2, 24), (14, 36), (14, 36))): k['out'][:, i] = ramp(t, a, b)
    k['elev'] = ELEV * ramp(t, 42, 112, .04); k['mast'] = MAST * ramp(t, 114, 142, .06); return k


def stow_real():
    k = blank(160); t = k['t']; k['mast'] = MAST * (1 - ramp(t, 4, 33, .06)); k['elev'] = ELEV * (1 - ramp(t, 23, 103, .04))
    for i, (a, b) in enumerate(((120, 142), (120, 142), (108, 130), (108, 130))): k['out'][:, i] = 1 - ramp(t, a, b)
    return k


def squeeze(k, f):
    """Равномерное ускорение в f раз."""
    n = int(round(k['t'][-1] / f * FPSC)) + 1; t = np.arange(n) / FPSC; o = dict(t=t)
    for a, v in k.items():
        if a != 't': o[a] = np.stack([np.interp(t * f, k['t'], q) for q in np.atleast_2d(v.T)], -1).squeeze() if v.ndim > 1 else np.interp(t * f, k['t'], v)
    return o


FD = 15.
def clip_deploy_real(): return deploy_real(), dict(loop=False, factor=1)
def clip_deploy_game(): return squeeze(deploy_real(), FD), dict(loop=False, factor=FD)
def clip_stow_real(): return stow_real(), dict(loop=False, factor=1)
def clip_stow_game(): return squeeze(stow_real(), FD), dict(loop=False, factor=FD)


def deployed(k): k['elev'] += ELEV; k['mast'] += MAST; k['out'] += 1; return k


def azimuth(sign, ang=90., w=7.5, ac=6.):
    """Разгон, ровное вращение, остановка. Скорость 7,5 град/с выведена из роликов DVIDS 670621 и 874523."""
    ta = w / ac; T = ang / w + ta; k = deployed(blank(T + 1.2)); t = np.clip(k['t'] - .4, 0, T); s = np.where(t < ta, .5 * ac * t * t, np.where(t < T - ta, w * (t - ta / 2), ang - .5 * ac * (T - t) ** 2)); k['az'] = sign * s; return k, dict(loop=False, speed_deg=w, factor=1)


FA = 4.
def clip_azimuth_left_real(): return azimuth(1)
def clip_azimuth_right_real(): return azimuth(-1)
def clip_azimuth_left_game(): return squeeze(azimuth(1)[0], FA), dict(loop=False, factor=FA, speed_deg=7.5 * FA)
def clip_azimuth_right_game(): return squeeze(azimuth(-1)[0], FA), dict(loop=False, factor=FA, speed_deg=7.5 * FA)


def track(target, wmax=30., amax=40., dt=1 / 240, lead=.0):
    """Слежение за целью: ограничены скорость и ускорение, без рывков и перелёта. target(t) = азимут цели, град."""
    def run(T, a0=0.):
        k = deployed(blank(T)); a, w = a0, 0.; out = []; m = int(round(1 / FPSC / dt))
        for i in range(len(k['t'])):
            out.append(a)
            for q in range(m):
                t = k['t'][i] + q * dt; g = target(t); gv = (target(t + dt) - g) / dt; e = g - a; want = gv + math.copysign(min(math.sqrt(2 * amax * .7 * abs(e)), 3.2 * abs(e)), e); want = max(-wmax, min(wmax, want)); w += max(-amax * dt, min(amax * dt, want - w)); a += w * dt
        k['az'] = np.clip(np.array(out), -110, 110); return k
    return run


def clip_track_target():
    p = lambda t: (180 - 26 * t, -150 + 6 * t)          # цель летит по прямой: x (влево +), y (вперёд -), м
    tg = lambda t: math.degrees(math.atan2(p(t)[0], -p(t)[1])); return track(tg)(12., 0.), dict(loop=False, note='пусковая разворачивается к цели и ведёт её; подъём у Patriot постоянный')


def clip_idle():
    k = deployed(blank(4.)); r = np.random.default_rng(2); f = lambda a: a * sum(np.sin(2 * np.pi * (m / 4 * k['t'] + r.random())) / 2 for m in (23, 29, 37, 43)); k['gen'] = np.column_stack((f(.0005), f(.0006), f(.035)))      # целое число периодов на 4 с, поэтому без шва
    return k, dict(loop=True, note='установка развёрнута, кузов неподвижен; дрожит только генератор: до 1 мм вбок и вверх, до 0,05 градуса')


NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'deploy_real', 'deploy_game', 'stow_real', 'stow_game', 'azimuth_left_real', 'azimuth_left_game', 'azimuth_right_real', 'azimuth_right_game', 'track_target', 'idle']
def get(n): return globals()['clip_' + n]()


if __name__ == '__main__':
    for n in NAMES:
        k, m = get(n); d = {a: np.abs(np.diff(k[a], 2, axis=0)).max() if len(k['t']) > 2 else 0 for a in ('x', 'y', 'yaw', 'hitch', 'steer', 'az', 'elev', 'mast')}
        print(f"{n:17s} {k['t'][-1]:6.2f} с  сцепка до {np.abs(k['hitch']).max():5.1f}°  курс {k['yaw'][-1]:6.1f}°  азимут {k['az'].min():.0f}..{k['az'].max():.0f}  наибольший излом {max(d, key=d.get)} {max(d.values()):.3f}")
