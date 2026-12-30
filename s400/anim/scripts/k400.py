"""С-400: числа пуска. Времена и скорости сняты по кадрам ролика Минобороны РФ «С-400 2-й дивизии ПВО, Ашулук» (CC BY 4.0, 29,97 к/с), см. s400/anim/REPORT.md.
Оси модели: X вперёд, Y влево, Z вверх, метры. Время t = 0: ракета тронулась в контейнере.
Сцена роликов: машина сдвинута вперёд на X0, чтобы контейнеры обеих пусковых стояли в одном месте. Общие скрипты С-300 (scene300, sim300, comp300...) берут числа отсюда: модуль отвечает на имя k300."""
import os, sys, math
os.environ['VARIANT'] = 's400'
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
for q in (os.path.join(REPO, 'anim', 'scripts'), os.path.join(REPO, 's300', 'anim', 'scripts'), HERE):
    if q in sys.path: sys.path.remove(q)
    sys.path.insert(0, q)
sys.modules['k300'] = sys.modules['k400'] = sys.modules[__name__]
import numpy as np
from common import *

MODEL_BLEND = os.path.join(os.environ.get('S400_MODELS', os.path.join(ROOT, 'models')), os.path.basename(SRC_BLEND)); SRC_BLEND = os.path.join(CACHE, CAR + '_scene.blend')      # сцена ролика: та же модель, сдвинутая на X0
X0 = dict(t2=7.47, p51=4.34, r92=3.82)[CAR]      # где стоит начало координат модели в сцене ролика

# --- ракета 48Н6: только внешний вид ------------------------------------------------
MISSILE, MISSILE_LEN, MISSILE_R = 'Missile_48N6', 7.50, .26
NOSE_L, BLACK_L = 1.34, 1.10          # длина оживала и чёрной окраски носа, по кадрам ролика
BODY_RGB = (168, 172, 172)
TUBES = {1: (-5.91, 1.04), 2: (-5.91, -1.04), 3: (-6.91, .66), 4: (-6.91, -.66)}      # оси контейнеров в боевом положении, координаты сцены
Z_TOP, Z_CAP, Z_NOSE = 7.905, 8.17, 7.76      # срез контейнера, верх крышки, нос до пуска
BORE = .432
# крышка и вскрытый контейнер (assets300 берёт эти числа вместо своих): профиль купола, цвет снаружи, рыжая масса внутри, целый круглый диск в середине. Всё по кадрам разрыва
CAP_X, CAP_PROFILE = 8.163, ((0, 0), (.055, -.002), (.150, -.020), (.262, -.063), (.365, -.123), (.440, -.183), (.470, -.218), (.515, -.224)); CAP_RGB, CAP_FOAM, CAP_DISC = (128, 134, 124), (.60, .33, .17), .235
OPEN_R, OPEN_X, BORE_R, BORE_X = .4585, 7.6, .4495, 7.862

# --- движение -------------------------------------------------------------------------
ACC, V0 = 114., 24.                   # разгон катапультой и скорость на выходе
T_EJ = V0 / ACC                       # 0,21 с: конец разгона, вокруг ракеты вырывается тёмно-серый дым
T_OPEN = .034                         # крышка разлетается
T_IGN = .913                          # двигатель загорается, хвост в 9 м над контейнером
ACC2, T_RISE = 72., .05               # разгон двигателем, за сколько выходит на тягу
T_TILT, TILT_DUR, TILT = .20, 1.75, math.radians(66)      # через сколько после зажигания наклон, сколько длится, до какого угла от вертикали
AZ = math.radians(float(os.environ.get('AZ', 205)))       # куда уходит ракета, угол от оси X
G = 9.81; WIND = (-3.1, -2.3, 0.)
FPS = 60

S_EJ = .5 * ACC * T_EJ ** 2; S_IGN = S_EJ + V0 * (T_IGN - T_EJ) - .5 * G * (T_IGN - T_EJ) ** 2; V_IGN = V0 - G * (T_IGN - T_EJ)


def _track(dur=9., hz=2400):
    """Путь середины ракеты и угол корпуса. До зажигания строго вверх."""
    n = int(dur * hz) + 1; t = np.arange(n) / hz; q = t - T_IGN
    x = np.clip((q - T_TILT) / TILT_DUR, 0, 1); th = TILT * (x * x * x * (x * (6 * x - 15) + 10))
    v = np.where(t < T_EJ, ACC * t, np.where(q < 0, V0 - G * (t - T_EJ), V_IGN + ACC2 * np.where(q < T_RISE, np.maximum(q, 0) ** 2 / (2 * T_RISE), q - T_RISE / 2)))
    lag = np.interp(t - .10, t, th)                      # путь поворачивает чуть позже корпуса
    s = np.zeros((n, 2)); s[1:, 0] = np.cumsum((v * np.cos(lag))[:-1]) / hz; s[1:, 1] = np.cumsum((v * np.sin(lag))[:-1]) / hz
    return t, s, th, v


_T, _S, _TH, _V = _track()
_AZ = np.array((math.cos(AZ), math.sin(AZ), 0.)); _UP = np.array((0., 0, 1.))


def axis(t):
    """Куда смотрит нос."""
    a = np.interp(t, _T, _TH); return np.multiply.outer(np.cos(a), _UP) + np.multiply.outer(np.sin(a), _AZ)


def center(c, t):
    z = np.interp(t, _T, _S[:, 0]); h = np.interp(t, _T, _S[:, 1]); o = np.array((*TUBES[c], Z_NOSE - MISSILE_LEN / 2)); return o + np.multiply.outer(z, _UP) + np.multiply.outer(h, _AZ)


def nose(c, t): return center(c, t) + axis(t) * (MISSILE_LEN / 2)
def tail(c, t): return center(c, t) - axis(t) * (MISSILE_LEN / 2)
def speed300(t): return np.interp(t, _T, _V)
def mouth(c, dz=0.): return np.array((*TUBES[c], Z_TOP + dz))


T_NOSE = float(np.interp(Z_TOP - Z_NOSE + .10, _S[:, 0], _T)); T_TAIL = float(np.interp(Z_TOP - (Z_NOSE - MISSILE_LEN), _S[:, 0], _T))
X_HINGE, R_HINGE = MISSILE_LEN - .32, .40; FIN_OPEN = (T_TAIL - .015, .20)      # на кадрах кили раскрываются дольше, чем у 5В55Р: видны ещё полусложенными


def fin_angle(t):
    """Сколько киль ещё сложен, радианы."""
    q = np.clip((np.asarray(t, float) - FIN_OPEN[0]) / FIN_OPEN[1], 0, 1); return math.radians(100) * (1 - q * q * (3 - 2 * q))


def profile(x):
    """Радиус на расстоянии x от носа."""
    x = np.asarray(x, float); rho = (MISSILE_R ** 2 + NOSE_L ** 2) / (2 * MISSILE_R); q = np.clip(x, 0, NOSE_L); return np.maximum(np.sqrt(np.maximum(rho ** 2 - (NOSE_L - q) ** 2, 0)) + MISSILE_R - rho, 0)


# --- движение деталей пуска -------------------------------------------------------------
BOXES = [(-5.0, 7.4, -1.3, 1.3, .5, 1.5), (3.6, 7.0, -1.45, 1.45, .9, 2.6), (-.4, 2.2, -1.4, 1.4, .6, 2.6), (-7.5, -5.3, -1.6, 1.6, 0., Z_TOP)] if CAR == 't2' else [(-5.4, 5., -1.3, 1.3, .5, 1.5), (2.6, 7.2, -1.6, 1.6, .9, 2.75), (.2, 2.6, -1.4, 1.4, .6, 2.9), (-7.5, -5.3, -1.6, 1.6, 0., Z_TOP)]


if __name__ == '__main__':
    print(f'нос вышел {T_NOSE:.3f}  хвост вышел {T_TAIL:.3f}  зажигание {T_IGN}  хвост в этот момент над контейнером {tail(1, T_IGN)[2] - Z_TOP:.1f} м, над землёй {tail(1, T_IGN)[2]:.1f}')
    # сверка с кадрами пуска 16,24 с ролика: путь ракеты, восстановленный по высоте на снимке; t = (кадр - 4,34) / 29,97
    P = {8: .85, 9: 1.40, 10: 2.05, 20: 9.75, 22: 11.15, 24: 12.38, 26: 13.5, 28: 14.9, 30: 16.1, 31.5: 16.6}
    e = [float(np.interp((f - 4.34) / 29.97, _T, _S[:, 0]) - s) for f, s in P.items()]; print('расхождение с видео, м:', np.round(e, 2), 'наибольшее', round(max(map(abs, e)), 2))
