"""Радар AN/MPQ-53 с тягачом: пути и размеры для анимаций. Общие помощники берутся из anim/scripts."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(1, os.path.join(HERE, '..', '..', 'scripts'))
from common import *
import numpy as np

SRC_RADAR = os.path.join(ROOT, 'models', 'Radar_MPQ53.blend')
OUTR = os.path.join(ROOT, 'anim', 'radar')
RC = os.path.join(CACHE, 'radar'); os.makedirs(RC, exist_ok=True)
RIGR = os.path.join(RC, 'Radar_Anim.blend')

# --- оси, перёд машины -Y, вверх +Z, левый борт +X, метры ---
HITCH, AZ, ELV = (0, -1.56, 1.6), (0, 4.322, 1.466), (0, 2.007, 3.430)
ELEV = 67.5                                  # полный ход антенны, градусы
# колёса: имя, x, y, радиус. 1-8 тягач, R1-R4 прицеп радара
WHEELS = [(f'{i:02d}', (1 if i % 2 else -1) * 1.085, y, .63) for i, y in zip(range(1, 9), (-6.85, -6.85, -5.33, -5.33, -2.11, -2.11, -.645, -.645))] + [(f'R{i}', (1 if i % 2 else -1) * 1.288, y, .60) for i, y in zip(range(1, 5), (5.698, 5.698, 7.094, 7.094))]
REAR = (-2.11 - .645) / 2; FRONT = (-6.85 - 5.33) / 2; TRL = (5.698 + 7.094) / 2; LT = REAR - FRONT; LTR = TRL - HITCH[1]
OUTS = ('FL', 'FR', 'RL', 'RR'); PARTS = ('Arm', 'Fork', 'Cyl', 'Rod', 'Leg', 'Pad')

# --- опора: плоский шарнирный механизм, координаты (наружу от оси машины, высота) ---
_HP, _KP, _CP = np.array((.810, 1.350)), np.array((1.050, .885)), np.array((.952, .772)); _LA, _LF = 1.913, 1.864
_LC, _PP, _RP = (.126, -.715), (.122, -.929), (1.480, -.114); _AD, _AT = math.radians(-9.456), math.radians(80.89)


def _rot(a, p): c, s = math.cos(a), math.sin(a); return np.array((c * p[0] - s * p[1], s * p[0] + c * p[1]))
def smooth5(x): x = min(1., max(0., x)); return x * x * x * (x * (6 * x - 15) + 10)


def outrigger(t):
    """t: 0 сложена, 1 на земле. Деталь -> (наружу, высота, угол в радианах). Тарелка висит на пальце свободно и держится ровно, как на съёмке 1002280 (3:57-4:04)."""
    a = _AT + (_AD - _AT) * t; tip = _HP + _rot(a, (_LA, 0)); g = lambda q: np.linalg.norm(tip + _rot(q, _LC) - _KP) - _LF
    want = (a - _AD) / (_AT - _AD) * math.radians(28.6); x = np.linspace(want - .45, want + .45, 361); v = np.array([g(q) for q in x]); r = [x[i] - v[i] * (x[i + 1] - x[i]) / (v[i + 1] - v[i]) for i in range(360) if v[i] * v[i + 1] <= 0]; leg = min(r, key=lambda q: abs(q - want)) if r else x[np.abs(v).argmin()]
    for _ in range(4): d = 1e-5; leg -= g(leg) * 2 * d / (g(leg + d) - g(leg - d)) if abs(g(leg + d) - g(leg - d)) > 1e-12 else 0
    e = tip + _rot(leg, _LC) - _KP; lug = _HP + _rot(a, _RP); c = lug - _CP; ca = math.atan2(c[1], c[0]); pad = tip + _rot(leg, _PP)
    return dict(Arm=(*_HP, a), Fork=(*_KP, math.atan2(e[1], e[0])), Cyl=(*_CP, ca), Rod=(*lug, ca), Leg=(*tip, leg), Pad=(*pad, math.radians(90) * (1 - smooth5(t / .42))))


# --- цилиндр антенны: корпус на кунге, шток на антенне ---
_B, _E, _L = np.array((1.966, 3.193)), np.array(ELV[1:]), np.array((.769, 3.388))
def lift(e):
    """e: подъём антенны в градусах, 0..67,5 -> (y, z пальца штока, наклон цилиндра относительно походного, рад)."""
    p = _E + _rot(math.radians(e), _L - _E); d, d0 = p - _B, _L - _B; return (*p, (math.atan2(d[1], d[0]) - math.atan2(d0[1], d0[0]) + math.pi) % (2 * math.pi) - math.pi)
