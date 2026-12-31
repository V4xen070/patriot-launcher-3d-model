"""Ролики движения M-SHORAD: машина рисуется в браузере (three.js) с картами модели, фон и свет из Cycles. Общий код с С-300 и С-400.
python webms.py prep | dump | bg <камера> <W> <сэмплы> | shot <план> <W> [a:b] | look <W> <файл> [план ...]   Нужны THREE и OUTFPS (30 или 60)."""
import sys
ARG = sys.argv[1:]; sys.argv = ['x']
from kms import *
import clipsms as K, clips400 as C, scenems
C.NAMES, C.get, C.matrices = K.NAMES, K.get, K.matrices; sys.modules['scene400'] = scenems; sys.argv = ['x', 'none']
import web400 as Q
W = Q.W; P = C.rest(); W.SELF = os.path.abspath(__file__); W.AX, W.WYY, W.V0 = K.AX4, C.YWF, C.V0D
W.MODEL = MODEL_BLEND[:-6] + '_travel_2K.glb'; Q.MID = -2.0; W.CAMX.update(half=13, blobs=[['Hull', 2.3, 6.4, float(-2.0 - P['Hull'][0, 3])]])
W.SHOTS = dict(ms_brake=('brake_stop', 'drive', 0, 151), ms_turn=('drive_turn_left', 'turn', 0, 172), ms_turn_top=('drive_turn_left', 'turnrts', 0, 190), ms_track=('track', 'turret', 0, 330), ms_search=('search', 'rtsd', 0, 288), ms_hatches=('hatches', 'hatch', 0, 132))
if __name__ == '__main__':
    if ARG[0] == 'prep': import prep400
    else: Q.main(ARG)
