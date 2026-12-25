"""timeline.json и TIMELINE.md: время событий, смена деталей, движение крана и контейнеров числами. python export_timeline_reload.py"""
import sys, os, json, numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import clips_reload as C
CA = os.environ.get('RELOAD_CACHE', os.path.join(HERE, '..', 'cache')); OUT = os.environ.get('RELOAD_OUT', os.path.join(HERE, '..')); r3 = lambda a, n=3: (np.round(np.asarray(a, float), n) + 0.).tolist()
WHERE = dict(L='левый', R='правый', U='верхний', ); SEAT = dict(LU='левое верхнее', RU='правое верхнее', LL='левое нижнее', RL='правое нижнее'); NM = dict(LU='левый верхний', RU='правый верхний', LL='левый нижний', RL='правый нижний')
VIS = ('M985_Spreader', 'M985_Spreader_Free', 'M985_Hoses_A', 'M985_Hoses_B', 'M985_Hoses_C', 'GMT_Ladder_L', 'GMT_Ladder_R')


def nodes():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(CA, 'pac2_lite.blend')); D = bpy.data.objects; o = []
    for n, t in (('GMT_Crane_Slew', 'поворот вокруг Z на угол «поворот»'), ('GMT_Crane_Main', 'поворот вокруг Y на минус «стрела»'), ('GMT_Crane_Outer', 'поворот вокруг Y на минус «колено»'), ('GMT_Crane_Tele', 'сдвиг по X на «выдвижение»')):
        b = D[n].matrix_basis.translation; o.append(dict(узел=n, родитель=D[n].parent.name, место=[0. if n == 'GMT_Crane_Tele' and i == 0 else round(float(q), 3) for i, q in enumerate(b)], движение=t))
    return o + [dict(узел='GMT_Crane_Hook', родитель='GMT_Crane_Tele', место=None, движение='блок с крюком, всегда висит отвесно под концом стрелы на длину «трос»'), dict(узел='GMT_Crane_Spreader', родитель='GMT_Crane_Hook', место=None, движение='траверса, всегда вдоль контейнера')]


def one(kind):
    k = C.full(kind); R = C.ranges(k); Z = np.load(os.path.join(CA, f'{kind}_lite.npz'), allow_pickle=True); A = Z['M']; N = [str(n) for n in Z['names']]; d = dict(длительность=float(k['t'][-1]), клипы={n: dict(кадры=[a, b], секунды=r3([a / 30, b / 30], 2)) for n, (a, b) in R.items()}); v = {}
    for n in [n for n in N if n in VIS or n.endswith(('Cables_On', 'Cables_Off'))]: on = np.abs(A[:, N.index(n), :3, :3]).max((1, 2)) > 1e-6; i = np.r_[0, np.nonzero(np.diff(on.astype(int)))[0] + 1]; v[n] = [[int(q), int(on[q])] for q in i]
    d['видимость'] = dict(что='[кадр, 1 видна / 0 спрятана], действует до следующей записи', **v); d['кран'] = dict(поворот=r3(k['az'], 2), стрела=r3(k['a1'], 2), колено=r3(k['a2'], 2), выдвижение=r3(k['e']), трос=r3(k['h']), борта=r3(k['side']), вынос_опор=r3(k['out']), лапы=r3(k['leg'])); c = {}
    for i in range(0, len(k['events']), 2):
        (t0, _, n), (t1, _, _) = k['events'][i:i + 2]; a, b = int(round(float(t0) * 30)), int(round(float(t1) * 30)); p = n.capitalize()[:4] + n[4:]; j = next(q for q, x in enumerate(N) if x.startswith(p + '_')); M = A[:, j].astype(float); M = M[max(a - 1, 0):min(b + 2, len(M))]; c[p] = dict(зацеплен=[a, round(a / 30, 2)], отцеплен=[b, round(b / 30, 2)], откуда=r3(M[0, :3, 3]), куда=r3(M[-1, :3, 3]), путь_с_кадра=max(a - 1, 0), путь=[r3([*q[:3, 3], np.degrees(np.arctan2(q[1, 0], q[0, 0]))]) for q in M])
    d['контейнеры'] = c; return d, k, R, A, N


if __name__ == '__main__':
    O = {'единицы': 'метры, градусы, секунды', 'fps': 30, 'оси': 'ноль в середине M985 GMT на земле; перёд -Y, левый борт +X, вверх +Z. В Roblox (X, Y, Z) = (x, z, -y)', 'расстановка': dict(M985_GMT=[0, 0, 0], пусковая=[C.GAP, round(C.OX - 5.655 + 8.8, 3), 0], что='обе машины смотрят в одну сторону, пусковая слева от грузовика; точка пусковой это ноль файлов models/Patriot_*.glb'), 'узлы_крана': dict(что='место в осях родителя: X назад вдоль машины, Y вправо, Z вверх', список=nodes())}; T = ['# Тайминги перезарядки', '', 'Числа для игры. Покадрово всё лежит в `timeline.json`, готовое движение деталей в `glb/`. 30 кадров в секунду, единицы: метры, секунды, градусы. Перёд машин −Y, вверх +Z, левый борт +X; в Roblox (X, Y, Z) = (x, z, −y).', '', f'Ноль стоит в середине M985. Пусковая стоит слева, носом в ту же сторону. Ноль модели пусковой в Roblox: `Vector3.new({C.GAP:.2f}, 0, {5.655 - C.OX - 8.8:.2f})` в метрах, без поворота.']
    for kind, nm in (('pac2', 'PAC-2'), ('pac3', 'PAC-3')):
        d, k, R, A, N = one(kind); O[kind] = d; ev = k['events']; T += ['', f'## {nm}: {k["t"][-1]:.1f} с', '', '| Клип | Длина | В общем клипе | Что происходит | Крюк зацеплен | Контейнер отпущен | Кран, до °/с | Контейнер, до м/с |', '|---|---|---|---|---|---|---|---|']; sp = np.abs(np.gradient(k['az'], k['t']))
        for i, (n, (a, b)) in enumerate(R.items()):
            if n == 'full': continue
            if n[:4] in ('unlo', 'load'):
                e, f = ev[(i - 1) * 2], ev[(i - 1) * 2 + 1]; q = e[2]; P = k['cont'][q][a:b + 1]; v = np.linalg.norm(np.diff(P, axis=0), axis=1).max() * 30; dst = k['cont'][q][-1]
                if n[0] == 'u': s = f'пустой {NM[q[-2:]]} на землю'
                else: j = min(C.UNLOAD, key=lambda u: np.linalg.norm(np.array(C.Build(kind).rail[u]) - dst)); s = f'полный {NM[q[-2:]]} с грузовика на {SEAT[j]} место пусковой'
                x = [f'{float(e[0]) - a / 30:.2f}', f'{float(f[0]) - a / 30:.2f}', f'{sp[a:b + 1].max():.0f}', f'{v:.1f}']
            else: s = 'опоры, борта и кран из походного положения в рабочее' if n == 'unfold' else 'кран возвращается, складывается, борта и опоры убираются'; x = ['', '', f'{sp[a:b + 1].max():.0f}', '']
            T.append(f'| `{kind}_{n}` | {(b - a) / 30:.2f} с | {a / 30:.2f}–{b / 30:.2f} | {s} | ' + ' | '.join(x) + ' |')
        c = 'Launcher' if kind == 'pac2' else 'Launcher_PAC3'; g = k['t'][-1] - 8.4; T += ['', f'Кабели пусковой: подключены (`{c}_Cables_On`) до {8.4:.1f} с и после {g:.1f} с, между ними висят петлями (`{c}_Cables_Off`).']
    T += ['', '## Детали, которые меняются на ходу', '', '| Детали | Когда |', '|---|---|', '| `M985_Spreader` / `M985_Spreader_Free` | цепи заведены за проушины контейнера / цепи свободно висят. Меняются, когда крюк на 35 см выше места |', '| `M985_Hoses_A`, `_B`, `_C` | три формы шлангов у колонны крана: стрела выше 22°, от 22° до −28°, ниже −28° |', '| `GMT_Ladder_L`, `_R` | лестницы появляются, когда борта откинуты |', '| `Launcher_*_Cables_On` / `_Cables_Off` | кабели пусковой подключены / сняты |', '', 'В `glb/` спрятанная деталь сжата до 0,001 и переключается одним кадром, без перехода. Точные кадры лежат в `timeline.json`, раздел «видимость».', '', 'Клипы одного вида идут встык: последний кадр каждого совпадает с первым кадром следующего. Проигрывать их нужно по порядку. Скорость можно менять свободно, на движение это не влияет.', '']
    json.dump(O, open(os.path.join(OUT, 'timeline.json'), 'w'), ensure_ascii=False, separators=(',', ':')); s = '\n'.join(T); open(os.path.join(OUT, 'TIMELINE.md'), 'w').write(s); print(os.path.getsize(os.path.join(OUT, 'timeline.json')) // 1024, 'KB'); print(s); print(json.dumps(O['узлы_крана'], ensure_ascii=False)); print({a: b for a, b in O['pac2']['видимость'].items()})
