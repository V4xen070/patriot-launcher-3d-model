"""Искандер: числа пуска. CAR=m (9П78-1, ракета с открытой стрелы) или CAR=k (9П701, крылатая ракета из контейнера).
Времена, высоты и ширина облаков сняты по кадрам роликов Минобороны РФ (CC BY 4.0), см. iskander/anim/REPORT.md. Время t = 0: загорелся двигатель.
Оси модели: X вперёд, Y влево, Z вверх, метры. Сцена роликов: машина сдвинута вперёд на X0, чтобы стоящая ракета была там же, где контейнеры С-300.
Общие скрипты С-300 (scene300, sim300, comp300...) берут числа отсюда: модуль отвечает на имена k300 и k400."""
import os, sys, math
os.environ['VARIANT'] = 'isk'; os.environ.setdefault('CAR', 'm')
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
for q in (os.path.join(REPO, 'anim', 'scripts'), os.path.join(REPO, 's300', 'anim', 'scripts'), os.path.join(REPO, 's400', 'anim', 'scripts'), HERE):
    if q in sys.path: sys.path.remove(q)
    sys.path.insert(0, q)
sys.modules['k300'] = sys.modules['k400'] = sys.modules['kisk'] = sys.modules[__name__]
import numpy as np, common
common.CACHE += '_' + common.CAR; common.TEX = os.path.join(common.ANIM, 'textures', common.CAR)      # у каждой машины свои кадры, дым и карты ракеты
from common import *

MM = CAR == 'm'; MODEL_BLEND = os.path.join(os.environ.get('ISK_MODELS', os.path.join(ROOT, 'models')), os.path.basename(SRC_BLEND)); SRC_BLEND = os.path.join(CACHE, CAR + '_scene.blend')
X0 = 4.80                                # где стоит начало координат модели в сцене ролика
YA_, XA_ = .57, -10.70                   # ось поднятого груза в координатах модели

# --- ракета: только внешний вид ---------------------------------------------------------
if MM: MISSILE, MISSILE_LEN, MISSILE_R, Z_TAIL = 'Missile_9M723', 7.25, .46, 2.225
else: MISSILE, MISSILE_LEN, MISSILE_R, Z_TAIL = 'Missile_9M728', 6.30, .255, 2.40
BANDS = {(j, k): u for j, u in ((1, 1.06), (2, 3.40)) for k in 'UD'} if MM else {}      # половины хомутов: высота над хвостом
TUBES = {1: (X0 + XA_, YA_), 2: (X0 + XA_, -YA_)}      # левая и правая ракета
Z_TOP = 0. if MM else 1.83 + .25 + 7.30 - .30          # срез контейнера; у М контейнера нет
Z_NOSE = Z_TAIL + MISSILE_LEN; BORE = .46 if MM else .285

if not MM:                               # внешний вид ракеты К: светлая, тёмный нос, складные кили у ускорителя (assets300 и debris300 берут числа отсюда)
    NOSE_L, BLACK_L, BODY_RGB = .82, .20, (186, 188, 184); X_HINGE, R_HINGE = MISSILE_LEN - .32, .39


    def profile(x): x = np.asarray(x, float); rho = (MISSILE_R ** 2 + NOSE_L ** 2) / (2 * MISSILE_R); q = np.clip(x, 0, NOSE_L); return np.maximum(np.sqrt(np.maximum(rho ** 2 - (NOSE_L - q) ** 2, 0)) + MISSILE_R - rho, 0)


    def fin_angle(t): q = np.clip((np.asarray(t, float) - T_TAIL + .02) / .16, 0, 1); return math.radians(100) * (1 - q * q * (3 - 2 * q))
# --- движение ---------------------------------------------------------------------------
# М: ролик Сары-Шагана 19.09.2019, 50 к/с: трогается через 0,08 с, путь 1,2 м к 0,30 с, 2,7 к 0,42, 5,6 к 0,58. К: ролик Р-500, 25 к/с: нос над срезом 2,0 м к 0,72 с, 4,5 к 1,04, 9,0 к 1,52, 13,2 к 1,80
T_GO, ACC = (.08, 45.) if MM else (-.06, 7.8)
T_BAND = .28                             # хомуты ракеты М лопаются
T_IGN = 0.; ACC2 = 45. if MM else 34.; T_ACC2 = (9., 9.) if MM else (1.45, 2.6)      # когда К начинает разгоняться сильнее: прямой опоры в ролике нет, камера теряет ракету
T_TILT, TILT_DUR, TILT = (1.15, 2.3, math.radians(52)) if MM else (1.75, 3.2, math.radians(80))
AZ = math.radians(float(os.environ.get('AZ', 205))); G = 9.81; WIND = (-3.1, -2.3, 0.); FPS = 60


def _track(dur=9., hz=2400):
    """Путь середины ракеты и угол корпуса. Сначала строго вверх."""
    n = int(dur * hz) + 1; t = np.arange(n) / hz; x = np.clip((t - T_TILT) / TILT_DUR, 0, 1); th = TILT * (x * x * x * (x * (6 * x - 15) + 10))
    a = np.where(t > max(T_GO, 0.), ACC + (ACC2 - ACC) * np.clip((t - T_ACC2[0]) / (T_ACC2[1] - T_ACC2[0] + 1e-9), 0, 1), 0.); v = np.cumsum(a) / hz + (0. if MM else -ACC * T_GO); lag = np.interp(t - .10, t, th); s = np.zeros((n, 2)); s[1:, 0] = np.cumsum((v * np.cos(lag))[:-1]) / hz; s[1:, 1] = np.cumsum((v * np.sin(lag))[:-1]) / hz
    if not MM: v = v * np.clip(t / .06, 0, 1)
    return t, s, th, v


_T, _S, _TH, _V = _track(); _AZ = np.array((math.cos(AZ), math.sin(AZ), 0.)); _UP = np.array((0., 0, 1.))
def axis(t): a = np.interp(t, _T, _TH); return np.multiply.outer(np.cos(a), _UP) + np.multiply.outer(np.sin(a), _AZ)
def center(c, t): z = np.interp(t, _T, _S[:, 0]); h = np.interp(t, _T, _S[:, 1]); return np.array((*TUBES[c], Z_TAIL + MISSILE_LEN / 2)) + np.multiply.outer(z, _UP) + np.multiply.outer(h, _AZ)
def nose(c, t): return center(c, t) + axis(t) * (MISSILE_LEN / 2)
def tail(c, t): return center(c, t) - axis(t) * (MISSILE_LEN / 2)
def speed300(t): return np.interp(t, _T, _V)
def mouth(c, dz=0.): return np.array((*TUBES[c], Z_TOP + dz))
T_NOSE = 0. if MM else float(np.interp(Z_TOP - Z_NOSE, _S[:, 0], _T)); T_TAIL = float(np.interp(max(Z_TOP - Z_TAIL, .05), _S[:, 0], _T)); T_OPEN = 0.; Z_CAP = Z_TOP + .10
BOXES = [(X0 - 10.1, X0 - .8, -1.49, 1.49, .9, 3.2), (X0 - .8, X0 + 2.6, -1.55, 1.55, .9, 3.05), (X0 - 10., X0 + 2., -1.3, 1.3, .5, 1.3), (X0 - 11.2, X0 - 10.1, -.9, .9, 1.7, 2.3)]

if __name__ == '__main__':
    P = {.30: 1.2, .42: 2.7, .50: 4.1, .58: 5.6} if MM else {.72: 2.0, .88: 3.2, 1.04: 4.5, 1.36: 7.2, 1.52: 9.0, 1.80: 13.2}; o = 0. if MM else Z_TOP - Z_NOSE
    e = [float(np.interp(t, _T, _S[:, 0]) - o - s) for t, s in P.items()]; print(CAR, 'нос над землёй', round(Z_NOSE, 2), 'срез', round(Z_TOP, 2), 'нос вышел', round(T_NOSE, 2), 'хвост', round(T_TAIL, 2), 'расхождение с видео, м:', np.round(e, 2), 'высота в 3 с', round(float(center(1, 3.)[2]), 1))
