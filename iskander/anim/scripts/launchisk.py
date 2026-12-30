"""Пуск «Искандера» для Roblox: CAR=m|k python launchisk.py [check]
-> iskander/anim/glb/<машина>/launch_1.glb (левая), launch_2.glb (правая), launch_pair.glb; roblox/launch_assets_<машина>.glb, roblox/launch_reference_<машина>.json. Координаты машины. Общий код с С-300 (export300.py)."""
import sys
from kisk import *
import kisk, debrisisk as D, export300 as X
WHO = '9P78' if MM else '9P701'; OFF = np.array((X0, 0., 0.)); GAP = 3.; X.KEYS, X.GAP, X.SALVO = ('Missile', 'Band'), GAP, [(1, 0., '_1'), (2, GAP, '_2')]; X.RB = os.path.join(ANIM, 'roblox'); X.GL = X.X.OUT = os.path.join(ANIM, 'glb', WHO); os.makedirs(X.GL, exist_ok=True); X.TUBES = {1: 0, 2: 0}; X.PAIR = 'launch_pair'; X.ASSETS = f'launch_assets_{WHO}.glb'
def build(*a, **k):
    R = D.build(*a, **k)
    for d in R: d['P'] = d['P'] - OFF
    return R
X.build = build


def reference():
    R3 = X.R3; K = X.K; t = np.arange(0, 4.0001, .05); P, a = nose(1, t) - OFF, axis(t); ev = dict(зажигание=0., дым_у_земли=.04, ракета_тронулась=T_GO, хомуты_лопаются=T_BAND) if MM else dict(крышка_открыта_до_пуска='клип cap_open', зажигание=0., дым_у_земли=.04, нос_вышел=round(T_NOSE, 3), хвост_вышел=round(T_TAIL, 3), разгон_сильнее=list(T_ACC2)); ev['наклон'] = [T_TILT, round(T_TILT + TILT_DUR, 3)]
    J = dict(единицы='studs и секунды, 1 stud = 0,28 м; оси Roblox: машина в нуле, перёд +X, вверх +Y', события=ev, хвост_до_пуска={str(c): R3(tail(c, 0.) - OFF) for c in TUBES}, место_струи_на_земле={str(c): R3(np.array((*TUBES[c], 0.)) - OFF) for c in TUBES}, пауза_в_паре=GAP,
             ракета=dict(длина=round(MISSILE_LEN * K, 2), столбцы='t, x, y, z носа, направление x, y, z; для левой ракеты, у правой сдвинуть на разницу хвостов', путь=[[round(float(x), 2), *R3(p), *[round(float(c), 4) for c in (e[0], e[2], -e[1])]] for x, p, e in zip(t, P, a)]),
             след=dict(что='клуб рождается в точке, где только что прошло сопло; g = возраст клуба, с', радиус='R(g) = 4.8 + 7.9·(1 − exp(−g/0.5)) + 2.2·g', плотность='(4.8/R)^0.95 · exp(−0.08·g)', ветер=R3(WIND)),
             облако_у_земли=dict(что='полуширина облака от точки струи в обе стороны, studs, по кадрам ролика', путь=[[a_, round(b / .28, 1)] for a_, b in ((.06, 4.7), (.10, 6.6), (.14, 8.), (.25, 11.), (.33, 13.), (.41, 15.), (.49, 16.5))] if MM else [[a_, round(b / .28, 1)] for a_, b in ((.04, 2.5), (.2, 6.), (.4, 8.), (.6, 10.), (1.2, 14.))], высота='20-25 studs' if MM else '15-20 studs'))
    X.json.dump(J, open(os.path.join(X.RB, f'launch_reference_{WHO}.json'), 'w'), ensure_ascii=False, separators=(',', ':'))


X.reference = reference
if __name__ == '__main__': X.main()
