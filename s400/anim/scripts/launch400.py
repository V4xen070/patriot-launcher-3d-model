"""Пуск С-400 для Roblox: CAR=t2|p51 python launch400.py [check]
-> s400/anim/glb/<машина>/launch_1..4.glb, launch_salvo.glb (координаты машины), roblox/launch_reference_<машина>.json, общие roblox/launch_assets.glb. Общий код с С-300 (export300.py)."""
import sys
from k400 import *
import debris300 as D, export300 as X
WHO = dict(t2='5P85T2', p51='51P6')[CAR]; OFF = np.array((X0, 0., 0.)); B0 = D.build; P0, Q0 = nose, tail
def build(*a, **k):
    R = B0(*a, **k)
    for d in R: d['P'] = d['P'] - OFF
    return R
X.build, X.nose, X.tail, X.TUBES = build, lambda *a: P0(*a) - OFF, lambda *a: Q0(*a) - OFF, {c: (x - X0, y) for c, (x, y) in TUBES.items()}
X.GL = os.path.join(ANIM, 'glb', WHO); X.X.OUT = X.GL; os.makedirs(X.GL, exist_ok=True)
if __name__ == '__main__':
    X.main(); os.replace(os.path.join(X.RB, 'launch_reference.json'), os.path.join(X.RB, f'launch_reference_{WHO}.json'))
