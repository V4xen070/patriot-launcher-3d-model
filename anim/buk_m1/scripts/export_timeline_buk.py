"""timeline.json и TIMELINE.md: python export_timeline_buk.py    те же клипы, что в файле анимаций, значения по кадрам"""
from clips_buk import *
NM = dict(x='сдвиг X, м', y='путь Y, м', yaw='курс, °', dl='левая гусеница, м', dr='правая гусеница, м', az='башня, °', el='балки с ракетами, °', mast='мачта', post='походная стойка', red='задние огни', head='фары')
WH = dict(x='сдвиг машины, влево плюс', y='сдвиг машины, вперёд минус', yaw='поворот всей машины, налево плюс', dl='путь левой гусеницы, вперёд плюс', dr='путь правой гусеницы, вперёд плюс', az='0 смотрит вперёд, 180 походное положение, налево плюс', el='0 лежат', mast='0 сложена, 1 поднята', post='0 держит башню, 1 откинута', red='0,35 габариты, 1 стоп-сигнал', head='0 выключены, 1 включены', m='сход ракеты с балки вдоль неё, м'); num = lambda v: (lambda s: '0' if s in ('-0', '') else s)((f'{v:.0f}' if abs(v) >= 100 else f'{v:.2f}'.rstrip('0').rstrip('.'))).replace('.', ',')
OWN = CFG.get('channels', {}); NM.update({a: v['name'] for a, v in OWN.items()}); WH.update({a: v['what'] for a, v in OWN.items()})
if CFG['turret'].get('part', 'Turret') != 'Turret': NM['az'] = 'антенна, азимут, °'
if __name__ == '__main__':
    have = {'mast': PRE + 'Mast' in REST, 'post': PRE + 'TravelPost' in REST, 'el': PRE + 'Launcher' in REST}; WH = {a: v for a, v in WH.items() if not OWN or have.get(a, True) and (a != 'm' or have['el'])}; J = dict(fps=FPS, единицы='метры, секунды, градусы', оси='перёд -Y, вверх +Z, левый борт +X; в Roblox (X, Y, Z) = (x, z, -y)', каналы=WH, **({'ВАЖНО': CFG['rules']} if 'rules' in CFG else {}), клипы={}); R = []
    for n, (f, lp) in CLIPS.items():
        k = f(); C = {}; T = k['t'][-1]; first = True
        S = [(a, NM[a], k[a]) for a in NM if have.get(a, True)] + [(f'm{i + 1}', f'ракета {i + 1}, м', k['m'][:, i]) for i in range(8)]
        for a, ru, v in S:
            if np.ptp(v) < 1e-6:
                if a in ('az', 'el', 'mast', 'post', 'red', *OWN) and abs(v[0]) > 1e-9: C[a] = round(float(v[0]), 4)
                continue
            C[a] = [round(float(q), 4) for q in v]; mv = np.nonzero(np.abs(np.diff(v)) > 1e-5 * max(1, np.ptp(v)))[0]; a0, a1 = k['t'][mv[0]], k['t'][mv[-1] + 1]; R.append((f'`{n}`' if first else '', f"{num(T)} с{', цикл' if lp else ''}" if first else '', ru, num(a0), num(a1), f'{num(v[0])} → {num(v[-1])}' + (f', по пути до {num(v[np.argmax(np.abs(v))])}' if abs(v).max() > max(abs(v[0]), abs(v[-1])) * 1.02 + 1e-3 else ''), num(np.abs(np.diff(v)).max() * FPS))); first = False
        J['клипы'][n] = dict(длина=round(float(T), 4), кадров=len(k['t']), цикл=lp, каналы=C)
    json.dump(J, open(os.path.join(VEH, 'timeline.json'), 'w'), ensure_ascii=False, separators=(',', ':')); o = open(own('text', 'head.md')).read().rstrip() + '\n\n| Клип | Длина | Что движется | Начало, с | Конец, с | Ход | Наибольшая скорость в секунду |\n|---|---|---|---|---|---|---|\n' + ''.join('| ' + ' | '.join(r) + ' |\n' for r in R); tail = own('text', 'tail.md'); o += '\n' + open(tail).read() if os.path.exists(tail) else ''
    open(os.path.join(VEH, 'TIMELINE.md'), 'w').write(o); print(len(R), 'строк', os.path.getsize(os.path.join(VEH, 'timeline.json')) // 1024, 'КБ')
