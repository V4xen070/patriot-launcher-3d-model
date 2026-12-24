"""anim/radar/timeline.json и anim/radar/TIMELINE.md: всё, что нужно игре, числами. python export_timeline_radar.py"""
import json
from common_radar import *
import clips_radar as clips
r3 = lambda a, n=3: np.round(np.asarray(a, float), n).tolist()


def ackermann(a, l, x): return 0. if abs(a) < 1e-6 else math.atan(l / (LT / math.tan(a) - x))


def data():
    O = {'единицы': 'градусы, метры, секунды', 'fps': 30, 'оси': 'перёд -Y, вверх +Z, левый борт +X; в Roblox (X, Y, Z) = (x, z, -y)', 'пивоты': {
        'Drive': dict(p=[0, REAR, 0], ось='Z', что='вся машина, точка между задними осями тягача'), 'Hitch': dict(p=list(HITCH), ось='Z', что='прицеп с радаром относительно тягача: все Radar_*, RadarOut_*, Shelter_*, Antenna_*, Lift_*'),
        'Azimuth': dict(p=list(AZ), ось='Z', что='кунг с антенной: Shelter_*, Antenna_*, Lift_*'), 'Elevation': dict(p=list(ELV), ось='X', что='антенна: Antenna_*; 0 лежит на крыше, 67.5 боевое положение, угол со знаком плюс'),
        'Колёса': {w[0]: dict(центр=[w[1], w[2], w[3]], радиус=w[3]) for w in WHEELS}}}
    e = np.linspace(0, ELEV, 16); O['цилиндры_антенны'] = dict(что='[угол антенны, y и z пальца штока, наклон цилиндра относительно походного]; корпус качается вокруг (±x, 1.966, 3.193)', таблица=[r3([a, *lift(a)[:2], math.degrees(lift(a)[2])]) for a in e])
    q = [outrigger(t) for t in np.linspace(0, 1, 21)]; O['опоры'] = dict(что='деталь -> [вынос наружу от оси машины, высота, угол] при раскладывании 0..1 через 0,05', **{k: [[round(float(a[k][0]), 4), round(float(a[k][1]), 4), round(math.degrees(a[k][2]), 2)] for a in q] for k in q[0]})
    st = np.arange(-23, 24); O['углы_рулевых_колёс'] = dict(что='для общего угла руля от -23 до 23: Wheel_01, 02, 03, 04', таблица=[r3([math.degrees(ackermann(math.radians(a), REAR - w[2], w[1])) for w in WHEELS[:4]], 2) for a in st]); C = {}
    for n in clips.NAMES:
        k, m = clips.get(n); s = 1 if len(k['t']) < 1000 else 15; d = dict(длительность=float(k['t'][-1]), шаг_кадров=s, **m)
        for a, nm in (('x', 'x'), ('y', 'y'), ('yaw', 'курс'), ('steer', 'руль'), ('hitch', 'сцепка'), ('az', 'азимут'), ('elev', 'антенна'), ('brake', 'стоп'), ('mark', 'габариты')):
            if np.ptp(k[a]) > 1e-9: d[nm] = r3(k[a][::s])
            elif abs(k[a][0]) > 1e-9: d[nm] = round(float(k[a][0]), 3)
        if np.ptp(k['out']) > 0: d['опоры_FL_FR_RL_RR'] = r3(k['out'][::s])
        if np.ptp(k['roll']) > 0: d['качение_колёс_01_08_R1_R4'] = r3(np.degrees(k['roll'][::s]), 1)
        C[n] = d
    O['клипы'] = C; return O


NM = dict(x='сдвиг X, м', y='путь Y, м', yaw='курс, °', steer='руль, °', hitch='сцепка, °', az='азимут кунга, °', elev='антенна, °', brake='стоп-сигналы')
def hod(a, b, v):
    f = lambda x: f'{x + 0.:.1f}'.replace('-0.0', '0.0').replace('.0', ''); m = v[np.argmax(np.abs(v))]; return f'{f(a)} → {f(b)}' + (f', по пути до {f(m)}' if abs(m) > max(abs(a), abs(b)) * 1.02 + .05 else '')


def table():
    L = ['# Тайминги радара', '', 'Числа для игры. Покадрово всё лежит в `timeline.json`, готовое движение деталей в `glb/`. Перёд машины −Y, вверх +Z, левый борт +X; в Roblox (X, Y, Z) = (x, z, −y). Единицы: метры, секунды, градусы.', '',
         f'Клипы с `_real` идут с настоящей скоростью. Клипы с `_game` это то же движение, равномерно ускоренное: развёртывание и сворачивание в {clips.FD:.0f} раз, поворот кунга в {clips.FA:.0f} раза.', '', '| Клип | Длина | Что движется | Начало | Конец | Ход | Наибольшая скорость в секунду |', '|---|---|---|---|---|---|---|']
    for n in clips.NAMES:
        k, m = clips.get(n); t = k['t']; first = True
        for nm, v in [(NM[a], k[a]) for a in NM] + [(f'опора {q}', k['out'][:, i]) for i, q in enumerate(OUTS)]:
            d = np.abs(np.diff(v))
            if d.max() < 1e-6: continue
            i = np.nonzero(d > d.max() * .002)[0]; L.append(f"| {'`' + n + '`' if first else ''} | {f'{t[-1]:.2f} с' if first else ''} | {nm} | {t[i[0]]:.2f} | {t[i[-1] + 1]:.2f} | {hod(v[i[0]], v[i[-1] + 1], v)} | {d.max() / (t[1] - t[0]):.3g} |"); first = False
        if first: L.append(f'| `{n}` | {t[-1]:.2f} с, цикл | крутятся колёса | 0 | {t[-1]:.2f} | 20 оборотов тягача, 21 оборот прицепа | скорость машины / 4,95 = скорость клипа |')
    L += ['', 'Кривые не линейные: разгон и остановка сглажены, у поворота кунга ускорение 6°/с². Рулевые колёса поворачиваются на разные углы, таблица `углы_рулевых_колёс` в `timeline.json`. Опора это плоский рычажный механизм, её детали движутся по таблице `опоры`.', '',
          '## Огни', '', '| Что | Детали и материал | Когда |', '|---|---|---|', '| Стоп-сигналы прицепа | `Radar_Trailer_Stoplights`, отдельная деталь | `brake_stop`: загораются на 0,9 с и горят до конца |', '| Стоп-сигналы и габариты тягача | материал `M_lamp_red` | вместе с прицепом |', '| Габариты прицепа | `Radar_Trailer_Markers`, отдельная деталь | всё время в пути |', '| Габариты тягача | материал `M_lamp_amber` | всё время в пути |', '| Фары | материал `M_lamp_clear` | ночью |', '| Отражатели | `Radar_Trailer_Reflectors` | сами не светятся |', '']
    return '\n'.join(L)


if __name__ == '__main__':
    p = os.path.join(OUTR, 'timeline.json'); json.dump(data(), open(p, 'w'), ensure_ascii=False, separators=(',', ':')); s = table(); open(os.path.join(OUTR, 'TIMELINE.md'), 'w').write(s); print(os.path.getsize(p) // 1024, 'KB'); print(s)
