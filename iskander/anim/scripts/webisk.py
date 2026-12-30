"""Ролики движения «Искандера»: машина рисуется в браузере (three.js) с картами модели, фон и свет из Cycles. Общий код с С-300 и С-400.
CAR=m|k python webisk.py dump | bg <камера> <W> <сэмплы> | shot <план> <W> [a:b] | look <W> <файл> [план ...]   Нужны THREE и OUTFPS (30 или 60)."""
import sys
ARG = sys.argv[1:]; sys.argv = ['x']
from kisk import *
import clipsisk as K, clips400 as C, sceneisk
C.NAMES, C.get, C.matrices = K.NAMES, K.get, K.matrices; sys.modules['scene400'] = sceneisk; sys.argv = ['x', 'none']
import web400 as Q
W = Q.W; P = C.rest(); W.SELF = os.path.abspath(__file__); W.AX, W.WYY, W.V0 = tuple(C.AXF), C.YWF, C.V0D
W.MODEL = MODEL_BLEND[:-6] + '_travel_2K.glb'; Q.MID = -4.0; W.CAMX.update(half=13, blobs=[['Frame', 2.5, 10.8, float(-4.0 - P['Frame'][0, 3])]])
E_ = 311 if MM else 335; t = CAR + '_'
W.SHOTS = {t + 'brake': ('brake_stop', 'drive', 0, 156), t + 'turn': ('drive_turn_left', 'turn', 20, 290), t + 'deploy': ('deploy_game', 'deploy', 0, E_), t + 'stern': ('deploy_both', 'stern', 0, 330), t + 'top': ('deploy_both', 'rtsd', 0, E_ + 30), t + 'stow': ('stow_after', 'front', 0, 515)}
if __name__ == '__main__': Q.main(ARG)
