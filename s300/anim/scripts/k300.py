"""С-300ПС: числа пуска. Все времена и скорости сняты по кадрам ролика Минобороны РФ (CC BY 4.0, 25 к/с), см. s300/anim/REPORT.md.
Оси модели: X вперёд, Y влево, Z вверх, метры. Время t = 0: ракета тронулась в контейнере."""
import os, sys, math
os.environ['VARIANT'] = 's300'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'anim', 'scripts'))
import numpy as np
from common import *

# --- ракета: только внешний вид -----------------------------------------------------
MISSILE, MISSILE_LEN, MISSILE_R = 'Missile_5V55R', 7.25, .254
NOSE_L, BLACK_L = 1.28, 1.06          # длина оживала и чёрной окраски носа, по фото и кадрам
TUBES = {1: (-5.91, 1.05), 2: (-5.91, -1.05), 3: (-6.89, .66), 4: (-6.89, -.66)}      # оси труб в боевом положении
Z_TOP, Z_CAP, Z_NOSE = 7.715, 7.81, 7.70      # срез трубы, верх крышки, нос до пуска
BORE = .425

# --- движение -------------------------------------------------------------------------
ACC, V0 = 114., 29.                   # разгон катапультой и скорость на выходе
T_EJ = V0 / ACC                       # 0,254 с: конец разгона, из трубы бьёт чёрный дым
T_OPEN = .034                         # крышка разлетается
T_IGN = .955                          # двигатель загорается, хвост в 14 м над трубой
ACC2, T_RISE = 72., .05               # разгон двигателем, за сколько выходит на тягу
T_TILT, TILT_DUR, TILT = .20, 1.75, math.radians(66)      # через сколько после зажигания наклон, сколько длится, до какого угла от вертикали
AZ = math.radians(float(os.environ.get('AZ', 205)))       # куда уходит ракета, угол от оси X
G = 9.81; WIND = (-3.1, -2.3, 0.)
FPS = 60

S_EJ = .5 * ACC * T_EJ ** 2; S_IGN = S_EJ + V0 * (T_IGN - T_EJ) - .5 * G * (T_IGN - T_EJ) ** 2; V_IGN = V0 - G * (T_IGN - T_EJ)


def _track(dur=9., hz=2400):
    """Путь центра масс (условно середины ракеты) и угол корпуса. До зажигания строго вверх."""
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


T_NOSE = float(np.interp(Z_TOP - Z_NOSE + .10, _S[:, 0], _T)); T_TAIL = float(np.interp(Z_TOP - (Z_NOSE - MISSILE_LEN), _S[:, 0], _T))      # нос над крышкой, хвост вышел из трубы

X_HINGE, R_HINGE = 6.93, .39; FIN_OPEN = (T_TAIL - .015, .085)      # петля складного киля на корпусе; когда начинает раскрываться и за сколько


def fin_angle(t):
    """Сколько киль ещё сложен, радианы: в трубе прижат, на выходе щёлкает."""
    q = np.clip((np.asarray(t, float) - FIN_OPEN[0]) / FIN_OPEN[1], 0, 1); return math.radians(100) * (1 - q * q * (3 - 2 * q))


def profile(x):
    """Радиус на расстоянии x от носа."""
    x = np.asarray(x, float); rho = (MISSILE_R ** 2 + NOSE_L ** 2) / (2 * MISSILE_R); q = np.clip(x, 0, NOSE_L); return np.maximum(np.sqrt(np.maximum(rho ** 2 - (NOSE_L - q) ** 2, 0)) + MISSILE_R - rho, 0)


if __name__ == '__main__':
    print(f'нос вышел {T_NOSE:.3f}  хвост вышел {T_TAIL:.3f}  зажигание {T_IGN}  хвост в этот момент над трубой {tail(1, T_IGN)[2] - Z_TOP:.1f} м, над землёй {tail(1, T_IGN)[2]:.1f}')
    # сверка с кадрами 1254..1269 фрагмента 5: 27,5 точки на метр, срез трубы на строке 418, t = (кадр - 1251,65) / 25
    P = {1255: 392, 1256: 372, 1257: 347, 1258: 315, 1259: 284, 1260: 254, 1261: 223, 1262: 195, 1263: 165, 1264: 140, 1265: 111, 1266: 83, 1267: 57, 1268: 29, 1269: 2}
    e = [float(nose(1, (f - 1251.65) / 25)[2] - Z_TOP - (418 - y) / 27.5) for f, y in P.items()]; print('расхождение с видео, м:', np.round(e, 2), 'наибольшее', round(max(map(abs, e)), 2))
