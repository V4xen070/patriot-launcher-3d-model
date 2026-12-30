"""Движение «Искандера» в GLB: CAR=m|k python motionisk.py export | check | collide. Общий код с С-400 (motion400.py): детали плоским списком под Root, одна анимация на файл, 30 к/с, без текстур (они в модели)."""
import sys
MODE = sys.argv[1] if len(sys.argv) > 1 else 'export'
from kisk import *
import clipsisk as K, clips400 as C
C.NAMES, C.get, C.matrices, C.Rig, C.KIN = K.NAMES, K.get, K.matrices, K.Rig, True; sys.argv = ['x', MODE]
import motion400
