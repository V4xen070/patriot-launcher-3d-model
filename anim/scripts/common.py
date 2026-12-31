"""Общие константы и помощники. Все тайминги сняты с видео, источники в docs/SOURCES.md."""
import os, sys, math
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
# VARIANT=pac3 переключает весь конвейер на модель PAC-3 CRI, всё готовое ложится в anim/pac3; s300 на С-300ПС, s400 на С-400, isk на Искандер, msh на M-SHORAD, ada на ADATS: свои скрипты и результат в s300/anim, s400/anim, iskander/anim, mshorad/anim, adats/anim
VARIANT = os.environ.get('VARIANT', 'pac2'); PAC3 = VARIANT == 'pac3'; S300 = VARIANT == 's300'; S400 = VARIANT == 's400'; ISK = VARIANT == 'isk'; MSH = VARIANT == 'msh'; ADA = VARIANT == 'ada'; CAR = os.environ.get('CAR', 't2')      # С-400: t2 = 5П85Т2, p51 = 51П6, r92 = 92Н6
SRC_BLEND = os.path.join(ROOT, 'models', {'t2': 'S400_5P85T2_Roblox.blend', 'p51': 'S400_51P6_Roblox.blend', 'r92': 'S400_92N6_Roblox.blend'}.get(CAR, '') if S400 else f'Iskander_{CAR.upper()}_Roblox.blend' if ISK else 'MSHORAD_Roblox.blend' if MSH else 'ADATS_Roblox.blend' if ADA else 'S300PS_Roblox.blend' if S300 else 'Patriot_PAC3_CRI.blend' if PAC3 else 'Patriot_AAA.blend')
ANIM = os.path.join(ROOT, 's400', 'anim') if S400 else os.path.join(ROOT, 'iskander', 'anim') if ISK else os.path.join(ROOT, 'mshorad', 'anim') if MSH else os.path.join(ROOT, 'adats', 'anim') if ADA else os.path.join(ROOT, 's300', 'anim') if S300 else os.path.join(ROOT, 'anim', 'pac3') if PAC3 else os.path.join(ROOT, 'anim')
TEX = os.path.join(ANIM, 'textures')
# тяжёлые промежуточные файлы (симуляция, проходы рендера) живут вне репозитория
CACHE = os.environ.get('PATRIOT_CACHE', os.path.join(ROOT, 'anim', '_cache'))
if VARIANT != 'pac2': CACHE = os.path.join(CACHE, VARIANT)

FPS = 60

# --- ракета: только внешний вид, пропорции сняты с фото и видео -------------------
MISSILE_LEN = 5.31
MISSILE_R = 0.205
NOSE_X0 = -2.55              # нос в контейнере до пуска, локальный X контейнера
AXIS_Z = 0.397               # ось контейнера, локальный Z
NOSE_F = 0.175               # доля длины под обтекатель
COVER_X = -2.849
REAR_X, REAR_Z = 2.845, .486  # плита в проёме задней рамы
PLUME = (1., 0.)              # толщина факела и насколько он шире с каждым метром

# --- движение: подобрано по кадрам (нос наружу 0,11 с, хвост наружу 0,39 с) --------
T0 = 0.02
ACC = 80.0

if PAC3:     # DVIDS 782607, замедленный план: нос +0,08 с, хвост +0,33 с, разгон по кадрам 125 м/с2. Ось здесь - ось отдельной трубы
    MISSILE_LEN, MISSILE_R, NOSE_X0, AXIS_Z, NOSE_F = 5.20, .1275, -2.60, 0., .20
    COVER_X, REAR_X, REAR_Z, PLUME, T0, ACC = -2.652, 2.70, 0., (.66, .030), .042, 125.
TUBE_YZ = {1: (-.1865, .1835), 2: (.1865, .1835), 3: (-.1865, -.1855), 4: (.1865, -.1855)}      # центры четырёх труб блока PAC-3, локальные Y и Z


def travel(t):
    """Путь ракеты вдоль оси, м, через t секунд после вспышки."""
    t = np.maximum(np.asarray(t, float) - T0, 0.0)
    return 0.5 * ACC * t * t


def speed(t):
    return ACC * np.maximum(np.asarray(t, float) - T0, 0.0)


def t_of_travel(s):
    return T0 + math.sqrt(2 * s / ACC)


T_NOSE = t_of_travel(NOSE_X0 - COVER_X)
T_TAIL = t_of_travel(NOSE_X0 - COVER_X + MISSILE_LEN)
T_OPEN = .022 if PAC3 else T_NOSE      # когда передняя крышка уходит с места: у PAC-3 её выбивает целиком раньше, чем подходит нос


def missile_radius(x_from_nose):
    """Радиус корпуса на расстоянии x от кончика носа (оживальный обтекатель)."""
    x = np.asarray(x_from_nose, float)
    ln = NOSE_F * MISSILE_LEN
    rho = (MISSILE_R ** 2 + ln ** 2) / (2 * MISSILE_R)
    xx = np.clip(x, 0, ln)
    r = np.sqrt(np.maximum(rho ** 2 - (ln - xx) ** 2, 0)) + MISSILE_R - rho
    return np.where(x >= MISSILE_LEN, 0, np.maximum(r, 0))
