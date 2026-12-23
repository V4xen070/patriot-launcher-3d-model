"""Общие константы и помощники. Все тайминги сняты с видео, источники в docs/SOURCES.md."""
import os, sys, math
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC_BLEND = os.path.join(ROOT, 'models', 'Patriot_AAA.blend')
ANIM = os.path.join(ROOT, 'anim')
TEX = os.path.join(ANIM, 'textures')
# тяжёлые промежуточные файлы (симуляция, проходы рендера) живут вне репозитория
CACHE = os.environ.get('PATRIOT_CACHE', os.path.join(ANIM, '_cache'))

FPS = 60

# --- ракета: только внешний вид, пропорции сняты с фото и видео -------------------
MISSILE_LEN = 5.31
MISSILE_R = 0.205
NOSE_X0 = -2.55              # нос в контейнере до пуска, локальный X контейнера
AXIS_Z = 0.397               # ось контейнера, локальный Z

# --- движение: подобрано по кадрам (нос наружу 0,11 с, хвост наружу 0,39 с) --------
T0 = 0.02
ACC = 80.0


def travel(t):
    """Путь ракеты вдоль оси, м, через t секунд после вспышки."""
    t = np.maximum(np.asarray(t, float) - T0, 0.0)
    return 0.5 * ACC * t * t


def speed(t):
    return ACC * np.maximum(np.asarray(t, float) - T0, 0.0)


def t_of_travel(s):
    return T0 + math.sqrt(2 * s / ACC)


COVER_X = -2.849
REAR_X = 2.845                # плита в проёме задней рамы
T_NOSE = t_of_travel(NOSE_X0 - COVER_X)
T_TAIL = t_of_travel(NOSE_X0 - COVER_X + MISSILE_LEN)


def missile_radius(x_from_nose):
    """Радиус корпуса на расстоянии x от кончика носа (оживальный обтекатель)."""
    x = np.asarray(x_from_nose, float)
    ln = 0.175 * MISSILE_LEN
    rho = (MISSILE_R ** 2 + ln ** 2) / (2 * MISSILE_R)
    xx = np.clip(x, 0, ln)
    r = np.sqrt(np.maximum(rho ** 2 - (ln - xx) ** 2, 0)) + MISSILE_R - rho
    return np.where(x >= MISSILE_LEN, 0, np.maximum(r, 0))
