"""Цвета дыма С-400 по кадрам: выброс из контейнера тёмно-серый, через полсекунды серо-бежевый; дым двигателя кремово-белый, у земли смешан с песочной пылью."""
from scene400 import *
import comp300 as C, compose as K
C.TAN, C.DARK = (.58, .47, .335), (.060, .054, .050)


def colours(t, second=False): k = float(C.SM((t - .22) / .75)); return (*C.TAN, *[a * (1 - k) + b * k for a, b in zip(C.DARK, (.40, .355, .315))], 3.0, 1.2)


K.dust_rgb = C.colours = colours
