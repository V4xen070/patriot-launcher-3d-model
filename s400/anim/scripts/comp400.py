"""Цвета дыма С-400 по кадрам: выброс из контейнера тёмно-серый, через 0,3 с уже серый, к 0,8 с серо-бежевый; дым двигателя кремово-белый, у земли смешан с песочной пылью."""
from scene400 import *
import comp300 as C, compose as K
C.TAN, C.DARK = (.58, .47, .335), (.060, .054, .050)


def colours(t, second=False):
    k, m = float(C.SM((t - .12) / .30)), float(C.SM((t - .40) / .60)); return (*C.TAN, *[(a * (1 - k) + b * k) * (1 - m) + c * m for a, b, c in zip(C.DARK, (.33, .295, .265), (.50, .45, .40))], 3.0, 1.2)


def plume(v, t):
    """Факел: шар огня при зажигании, через 0,1 с только язык у сопла, остальное закрыто дымом."""
    q = t - T_IGN
    if q <= 0: return []
    n, ax = v.noz(t); r = min(1., q / .035); k = max(0., 1 - max(0., q - .07) / .10); return [(n, -ax, 1.5 + (4.5 + 5.5 * k) * r, 13. * min(1., q / .02), 1.35, .10)]


L0 = C.Vol300.fire_levels
def fire_levels(v, T, t): k = .30 + .70 * max(0., 1 - max(0., t - T_IGN - .08) / .12); return [a * (k if i < 4 else 1.) for i, a in enumerate(L0(v, T, t))]


C.Vol300.plume, C.Vol300.fire_levels = plume, fire_levels


K.dust_rgb = C.colours = colours
