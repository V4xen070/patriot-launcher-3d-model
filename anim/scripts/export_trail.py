"""Полёт и дымовой след числами для Roblox: те же дуга и волны, что в ролике flight_ground.  python export_trail.py  ->  anim/roblox/trail_reference.json"""
import json
from flight import *
k = 1 / .28; R3 = lambda v: [round(float(v[0]) * k, 3), round(float(v[2]) * k, 3), round(-float(v[1]) * k, 3)]      # метры Blender -> studs Roblox
s = np.arange(0., 1500., 1.); P, d = path(1, s); fine = np.arange(4., 1500., .55); Pf, _ = path(1, fine); cn = curl_noise(64, 9); N = cn.shape[0]
w = cn[tuple(np.floor(Pf[:, c] / 1.6 + 7 * c).astype(int) % N for c in range(3))]; w = np.stack([gaussian_filter(w[:, c], 9.) for c in range(3)], -1); w /= w[:640].std() + 1e-6; w = np.stack([np.interp(s, fine, w[:, c]) for c in range(3)], -1)      # тот же масштаб, что у следа до перехвата
t = np.arange(0, 3.0001, .05); sn = np.maximum(travel(t), 0.); p, a = path(1, sn)
q = [f'{x:.3f}' for x in ()]
J = dict(единицы='studs и секунды, 1 stud = 0,28 м; оси Roblox, машина в нуле, перёд машины +Z, вверх +Y', ракета=dict(длина=round(MISSILE_LEN * k, 2), ускорение=round(ACC * k, 1), старт=T0, что='путь носа s(t) = ускорение/2·(t − старт)²', перехват=T_HIT, путь=[[round(float(x), 2), *R3(b), *[round(float(c), 4) for c in (e[0], e[2], -e[1])]] for x, b, e in zip(t, p, a)], столбцы='t, x, y, z носа, направление x, y, z'),
         след=dict(что='клуб рождается в точке, где только что прошло сопло; g = возраст клуба, с', ветер=R3(WIND), множитель_ветра='0.55 + 0.45·clamp(высота/214 studs, 0, 1)', положение='P(g) = P0 + ветер·множитель·g + волна[s]·(1.96·(1 − exp(−g/0.7)) + 1.07·g)', радиус='R(g) = 3.75 + 6.07·(1 − exp(−g/0.55)) + 1.96·g', плотность='(3.75/R)^1.05 · exp(−0.10·g)', мелкие_клубы='по 3 на каждый большой: сдвиг 0,55–0,95 R в случайную сторону, радиус 0,34–0,62 R', начало='первые 50 studs от пусковой след не нужен: там стартовое облако',
                   волна_шаг=round(5 * k, 3), волна_что='смещение по длине пути s, оси Roblox, безразмерное; умножается на скобку из формулы положения. Шаг в studs, между точками интерполяция', волна=[[round(float(c), 3) for c in (x[0], x[2], -x[1])] for x in w[::5]]))
o = os.path.join(ANIM, 'roblox', 'trail_reference.json'); json.dump(J, open(o, 'w'), ensure_ascii=False, separators=(',', ':')); print(o, os.path.getsize(o) // 1024, 'КБ', 'ветер', J['след']['ветер'], 'старт', T0, 'размах волны', np.abs(w[:360]).max(0), J['ракета']['путь'][::10])
