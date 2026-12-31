"""ADATS: общие настройки движения машины. Оси модели: X вперёд, Y влево, Z вверх, метры. В роликах машина сдвинута вперёд на X0.
Общие скрипты С-300 и С-400 берут настройки отсюда: модуль отвечает на имена k300 и k400. Пуска ракет в этой папке нет."""
import os, sys, math
os.environ['VARIANT'] = 'ada'; os.environ['CAR'] = 'ad'
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
for q in (os.path.join(REPO, 'anim', 'scripts'), os.path.join(REPO, 's300', 'anim', 'scripts'), os.path.join(REPO, 's400', 'anim', 'scripts'), HERE):
    if q in sys.path: sys.path.remove(q)
    sys.path.insert(0, q)
sys.modules['k300'] = sys.modules['k400'] = sys.modules['kad'] = sys.modules[__name__]
import numpy as np, common
from common import *

MODEL_BLEND = os.path.join(os.environ.get('ADA_MODELS', os.path.join(ROOT, 'models')), 'ADATS_Roblox.blend'); SRC_BLEND = os.path.join(CACHE, 'ad_scene.blend')
X0 = 3.0; FPS = 60; WIND = (-1.6, 1.1, 0.)
GUN = dict(rpm=214., recoil=.022)      # 25-мм пушка «Брэдли»: между выстрелами 0,28 с, снято со звука роликов DVIDS 843087 и 992384; откат ствола на глаз
