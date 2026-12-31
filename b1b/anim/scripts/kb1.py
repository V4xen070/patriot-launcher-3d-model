"""B-1B: общие настройки движения. Оси модели: X вперёд, Y влево, Z вверх, метры; начало координат на земле под шарнирами крыла.
Общие скрипты С-300 и С-400 берут настройки отсюда: модуль отвечает на имена k300 и k400."""
import os, sys, math
os.environ['VARIANT'] = 'b1b'; os.environ['CAR'] = 'b1'
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
for q in (os.path.join(REPO, 'anim', 'scripts'), os.path.join(REPO, 's300', 'anim', 'scripts'), os.path.join(REPO, 's400', 'anim', 'scripts'), HERE):
    if q in sys.path: sys.path.remove(q)
    sys.path.insert(0, q)
sys.modules['k300'] = sys.modules['k400'] = sys.modules['kb1'] = sys.modules[__name__]
import numpy as np, common
from common import *

MODEL_BLEND = os.path.join(os.environ.get('B1B_MODELS', os.path.join(ROOT, 'models')), 'B1B_Roblox.blend'); SRC_BLEND = os.path.join(CACHE, 'b1_scene.blend')
X0 = 0.; FPS = 60; WIND = (-1.6, 1.1, 0.)
ANIM = common.ANIM = os.path.join(ROOT, 'b1b', 'anim')
