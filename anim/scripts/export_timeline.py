"""anim/timeline.json: всё, что нужно игре, числами. python export_timeline.py
Углы в градусах, путь в метрах, 30 кадров в секунду. Оси модели: перёд -Y, вверх +Z, левый борт +X. Roblox: (X, Y, Z) = (x, z, -y) * масштаб игры."""
import json, math, os
import numpy as np
from common import *
import clips
from rig import ackermann, outrigger, STEER_MAX

r3 = lambda a, n=3: np.round(np.asarray(a, float), n).tolist()
OUT = {'единицы': 'градусы, метры, секунды', 'fps': 30, 'оси': 'перёд -Y, вверх +Z, левый борт +X; в Roblox (X, Y, Z) = (x, z, -y)', 'пивоты': {
    'Drive': dict(p=[0, clips.REAR, 0], ось='Z', что='вся машина, точка между задними осями тягача'), 'Hitch': dict(p=[0, -1.56, 1.6], ось='Z', что='прицеп относительно тягача'), 'Azimuth': dict(p=[0, 6.58, 1.7], ось='Z', что='Turntable, Launcher, Canister_1-4, Mast, Cyl_*, Hoses'),
    'Elevation': dict(p=[0, 7.40, 2.10], ось='X', что='Launcher, Canister_1-4, Mast; угол со знаком минус'), 'Mast': dict(p=[1.35, 6.07, 2.05], ось='X', что='мачта относительно пусковой'), 'Колёса': dict(радиус=clips.WR, x=1.085, y={str(k): v for k, v in clips.WY.items()}, ось='X')}}
e = np.linspace(0, clips.ELEV, 13); cy = []
for a in e:
    b = np.array((5.52, 1.755)); t = np.array((3.35 - 7.4, 2.06 - 2.1)); s, c = math.sin(-math.radians(a)), math.cos(-math.radians(a)); p = np.array((7.4 + t[0] * c - t[1] * s, 2.1 + t[0] * s + t[1] * c)); d = p - b; cy.append([float(a), math.degrees(math.atan2(-d[0], d[1])), float(np.hypot(*d))])
OUT['цилиндры_подъёма'] = dict(что='[угол подъёма, наклон цилиндра от вертикали вперёд, расстояние от нижнего шарнира до верхнего]', таблица=r3(cy))
q = [outrigger(t) for t in np.linspace(0, 1, 11)]; OUT['опоры'] = dict(что='деталь -> [вынос наружу от оси машины, высота, угол] при раскладывании 0..1 через 0,1', **{k: [[round(a[k][0], 4), round(a[k][1], 4), round(math.degrees(a[k][2]), 2)] for a in q] for k in q[0]})
st = np.arange(-23, 24); OUT['углы_рулевых_колёс'] = dict(что='для общего угла руля от -23 до 23: Wheel_01, 02, 03, 04', таблица=[r3([math.degrees(ackermann(math.radians(a), clips.REAR - clips.WY[i], (1 if i % 2 else -1) * 1.085)) for i in (1, 2, 3, 4)], 2) for a in st])
C = {}
for n in clips.NAMES:
    k, m = clips.get(n); s = 1 if len(k['t']) < 1000 else 15; d = dict(длительность=float(k['t'][-1]), шаг_кадров=s, **{a: v for a, v in m.items()})
    for a, nm in (('x', 'x'), ('y', 'y'), ('yaw', 'курс'), ('steer', 'руль'), ('hitch', 'сцепка'), ('az', 'азимут'), ('elev', 'подъём'), ('mast', 'мачта'), ('brake', 'стоп'), ('mark', 'габариты'), ('head', 'фары')):
        if np.ptp(k[a]) > 1e-9: d[nm] = r3(k[a][::s])
        elif abs(k[a][0]) > 1e-9: d[nm] = round(float(k[a][0]), 3)
    if np.ptp(k['out']) > 0: d['опоры_FL_FR_RL_RR'] = r3(k['out'][::s])
    if np.ptp(k['roll']) > 0: d['качение_колёс_1_12'] = r3(np.degrees(k['roll'][::s]), 1)
    C[n] = d
OUT['клипы'] = C
import launch_anim as LA
t = np.arange(0, 3.01, 1 / 30); J = {}
for can in ([b * 10 + k for b in (1, 2, 3, 4) for k in (1, 2, 3, 4)] if PAC3 else (1, 2, 3, 4)):
    I = LA.build(can, 6.0); big = [a for a in I if a['kind'] in ('petal', 'free') and not (PAC3 and a['mesh'].startswith(('Chip', 'Rock')))]; nb = 0; fr = np.arange(0, 181) / 30
    for a in big:
        if a['mesh'] == 'Block_1': nb += 1; a['mesh'] = f'Block_{nb}'
    J[f'launch_{can}'] = dict(ракета=dict(старт_середины=r3(I[0]['P'][0]), направление=r3(LA.AX, 5)), куски_крышек={a['mesh']: dict(отрыв=round(float(a['tr']), 3), p=r3([a['P'][int(i * LA.HZ)] for i in fr if i <= 6], 2), q_wxyz=r3([a['Q'][int(i * LA.HZ)] for i in fr if i <= 6], 3)) for a in big})
EV3 = {'0.000': 'вспышка у заднего торца, задняя крышка вылетает', f'{T_OPEN:.3f}': 'передняя крышка улетает целой, кувыркаясь', f'{T_NOSE:.3f}': 'нос вышел из трубы', '0.210': 'первые четыре колодки отделились у торца', f'{T_TAIL:.3f}': 'хвост вышел, огненный шар у переднего торца, вторые четыре колодки', '0.420': 'боковые вспышки у носа: 0,420 0,438 0,454 0,470 0,488 0,504', '0.750': 'догорает пламя в трубе'}
OUT['пуск'] = dict(события=EV3 if PAC3 else {'0.000': 'вспышка у заднего торца, разрыв задней крышки', f'{T_NOSE:.3f}': 'нос рвёт переднюю крышку', f'{T_TAIL:.3f}': 'хвост вышел, огненный шар у переднего торца', '0.750': 'догорает пламя в контейнере', '4.000': 'пусковая снова видна из дыма', '5.000': 'дым ушёл по ветру'}, путь_ракеты=dict(шаг='1/30 с', s=r3(travel(t), 2)), контейнеры=J)
p = os.path.join(ANIM, 'timeline.json'); json.dump(OUT, open(p, 'w'), ensure_ascii=False, separators=(',', ':')); print(os.path.getsize(p) // 1024, 'KB', list(C))
print('цилиндр', cy[0], cy[-1])
