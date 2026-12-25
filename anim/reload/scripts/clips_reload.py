"""Перезарядка пусковой краном M985 GMT: движения всех частей по кадрам, чистый numpy.  python clips_reload.py проверяет плавность и ходы.
Оси расчёта: X назад вдоль машин, Y вправо, Z вверх, метры; ноль у переднего бампера GMT. Пусковая стоит слева, параллельно, носом в ту же сторону.
Порядок работ снят с видео учений (docs/SOURCES.md, раздел про M985): опоры, борта, кран, пустые контейнеры за корму на землю, полные с грузовика на пусковую. Время сжато для игры."""
import math, numpy as np
FPS = 30
# --- кран (числа модели)
AXC, YAX = 10.56, .055; PV = (-.273, 3.615); L1 = 2.459; YO = .262; EMAX = 1.90; SHV = (2.442, -.406); RSH = .098; ANC = (2.198, -.462); SEAT = .500      # ось поворота, палец стрелы, колено, блок троса, седло крюка под блоком
# --- расстановка: ноль пусковой в осях GMT, контейнер пусковой в её осях
GAP = 4.80; ROW = 1.20; CX = 13.565; OX = AXC - ROW - CX                                             # расстояние между осями машин; на сколько колонна крана стоит позади середины контейнеров
KIND = dict(
    pac2=dict(y=.61, bed=(7.075, .61, 2.115, 1.010), rail=(2.26, 1.01), foot=.128, top=.883, eye=(.160, .815), post=3.30),       # грузовик: x, ±y, низ, шаг; пусковая: низ, шаг; ножки; точка подвеса
    pac3=dict(y=.557, bed=(7.135, .61, 2.505, .911), rail=(2.721, .911), foot=.540, top=.498, eye=(.0775, .470), post=0.))
CHAIN = .625                                                                                          # от седла крюка до зацепов цепей
SLACK = .35                                                                                          # насколько свободно висящие цепи длиннее натянутых по высоте: на этой высоте их цепляют и отцепляют
GROUND = dict(x=14.95, y=(2.95, 1.55, .15, -1.25))                                                   # места пустых контейнеров за кормой; левый ряд не достаёт до задней опоры пусковой


def rot(a, p): c, s = math.cos(a), math.sin(a); return p[0] * c - p[1] * s, p[0] * s + p[1] * c


def plane(a1, a2, e):
    """Плоскость крана: вылет отвеса троса, высота блока."""
    A1, T = math.radians(a1), math.radians(a1 + a2); k = rot(A1, (L1, 0)); k = PV[0] + k[0], PV[1] + k[1]; s = rot(T, (SHV[0] + e, SHV[1])); a = rot(T, (ANC[0] + .018 + e, ANC[1] + .018)); return k[0] + (s[0] + RSH + a[0]) / 2, k[1] + s[1]


# закон стрелы: одна ведущая величина, вылет растёт от упора до упора
LAW = np.array([(0., 74., -30., .55), (.18, 69., -25., 1.00), (.42, 59., -20., 1.32), (.70, 49., -14., 1.60), (1., 38., -8., 1.88)])
_s = np.linspace(0, 1, 401); _L = np.stack([np.interp(_s, LAW[:, 0], LAW[:, i]) for i in (1, 2, 3)], 1)
_k = np.exp(-np.linspace(-3, 3, 61) ** 2 / 2); _k /= _k.sum(); _L = np.stack([np.convolve(np.pad(c, 30, mode='reflect', reflect_type='odd'), _k, 'valid') for c in _L.T], 1)
_R = np.array([plane(*q) for q in _L]); assert (np.diff(_R[:, 0]) > 0).all()
def boom(r): r = np.clip(r, _R[0, 0], _R[-1, 0]); return np.stack([np.interp(r, _R[:, 0], c) for c in _L.T], -1), np.interp(r, _R[:, 0], _R[:, 1])


def smooth(x): x = np.clip(x, 0, 1); return x ** 3 * (x * (6 * x - 15) + 10)


class Track:
    """Величина, которая плавно переходит от одного значения к другому: go(начало, конец, цель)."""
    def __init__(s, v): s.v0 = v; s.m = []
    def go(s, a, b, v): s.m.append((a, b, v)); return s
    def last(s): return s.m[-1][2] if s.m else s.v0
    def at(s, t):
        y = np.full(len(t), float(s.v0)); v = s.v0
        for a, b, w in s.m: y += (w - v) * smooth((t - a) / (b - a)); v = w
        return y


def polar(x, y): dx, dy = x - AXC, y - YAX; r = math.hypot(dx, dy); return r, math.asin(max(-1, min(1, 0))) if r == 0 else math.atan2(dy, dx)
def aim(x, y, near):
    """Вылет и угол поворота, чтобы отвес троса (он смещён вбок на YO) встал над точкой."""
    d, th = math.hypot(x - AXC, y - YAX), math.atan2(y - YAX, x - AXC); r = math.sqrt(d * d - YO * YO); az = math.degrees(th - math.atan2(YO, r)); return r, az + 360 * round((near - az) / 360)


def spots(kind):
    """Места контейнеров: пусковая и грузовик (левый верх, правый верх, левый низ, правый низ), земля. Точка отсчёта контейнера, как у меша."""
    K = KIND[kind]; bx, by, bz, st = K['bed']; z, dz = K['rail']; rail = {}; bed = {}
    for n, s, h in (('LU', -1, 1), ('RU', 1, 1), ('LL', -1, 0), ('RL', 1, 0)): rail[n] = (OX + CX, -GAP + s * K['y'], z + h * dz); bed[n] = (bx, s * by, bz + h * st)
    return rail, bed, [(GROUND['x'], y, K['foot']) for y in GROUND['y']]


UNLOAD = ('RU', 'LU', 'RL', 'LL'); LOAD = (('LU', 'LL'), ('RU', 'RL'), ('LL', 'LU'), ('RL', 'RU'))      # снятие с пусковой; пара: откуда с грузовика, куда на пусковую
TRAVEL = dict(az=-80., a1=-51.5, a2=-157., e=0., h=.30)


class Build:
    """Собирает клип: кран, кузов, контейнеры. Кран едет по вылету и углу, крюк по высоте."""
    def __init__(s, kind):
        s.kind = kind; s.K = KIND[kind]; s.rail, s.bed, s.gr = spots(kind); s.t = 0.; s.C = {}; s.carry = []; s.ev = []
        for n in UNLOAD: s.C['old_' + n] = s.rail[n]; s.C['new_' + n] = s.bed[n]
        r, az = aim(s.rail['RU'][0] + s.K['eye'][0], s.rail['RU'][1], -105); s.r = Track(r); s.az = Track(az); s.z = Track(5.55); s.side = Track(1.); s.arm = Track(1.); s.out = Track(1.); s.leg = Track(1.); s.yaw = []; s.joint = None; s.beam = [(0., 1)]
    def seat(s, p): return p[0] + s.K['eye'][0], p[1], p[2] + s.K['eye'][1] + CHAIN
    def move(s, name, dst, lift, cross, fall=None, lead=False):
        """Один контейнер: подвести крюк сверху, зацепить, поднять на lift, перенести на высоте cross (седло крюка; fall: к концу поворота ниже), опустить, отцепить."""
        t = s.t; p = s.C[name]; X, Y, Z = s.seat(p); r, az = aim(X, Y, s.az.last()); far = abs(az - s.az.last()); go = max(1.3, .9 + far / 40); free = max(s.z.last(), Z + .62)
        if free > s.z.last() + .02: s.z.go(t - .35, t + .62 * go, free)                                   # пустой крюк сначала поднимается выше груза
        s.az.go(t, t + go, az); s.r.go(t, t + go, r); s.z.go(t + go - .35, t + go + .85, Z); a = t + go + .85 + .40
        X2, Y2, Z2 = s.seat(dst); r2, az2 = aim(X2, Y2, az); sw = max(1.9, 1.05 + abs(az2 - az) / 36); up = .45 + .62 * lift
        s.ev.append((round(float(a), 3), 'hook', name)); s.z.go(a, a + up, Z + lift)
        if lead:      # с грузовика: сперва вверх, потом вперёд от колонны крана, и только затем поворот
            s.r.go(a + .55 * up, a + .55 * up + 1.05, r + .32); b = a + up + .25; s.az.go(b, b + sw, az2); s.r.go(b + .10, b + sw, r2); s.z.go(b - .15, b + .50 * sw, cross)
        else:
            b = a + up * (.90 if lift > .8 else .72); s.az.go(b, b + sw, az2); s.r.go(b, b + sw, r2)
            if abs(cross - Z - lift) > .02: s.z.go(b + .10 * sw, b + .72 * sw, cross)
        low = cross
        if fall is not None: s.z.go(b + .30 * sw, b + .80 * sw, fall); low = fall
        c = b + sw - .30; down = .85 + .30 * abs(low - Z2); s.z.go(c, c + down, Z2); d = c + down
        s.yaw.append((b, b + sw, math.copysign(2.2, az - az2))); s.carry.append((name, a, d, dst)); s.ev.append((round(float(d), 3), 'release', name)); s.C[name] = dst; e = d + .35; s.z.go(e, e + .75, Z2 + .80); s.t = e + .60
    def arrays(s, T=None):
        T = T or s.t; n = int(round(T * FPS)) + 1; t = np.arange(n) / FPS; k = dict(t=t, az=s.az.at(t), r=s.r.at(t), seat=s.z.at(t)); J, zs = boom(k['r']); k['a1'], k['a2'], k['e'] = J.T; k['h'] = zs - k['seat'] - SEAT
        if s.joint: s.joint(k)
        for q in ('side', 'arm', 'out', 'leg'): k[q] = getattr(s, q).at(t)
        k['beam'] = np.zeros(n)
        for a, v in s.beam: k['beam'][t >= a - 1e-6] = v
        # покачивание груза: лёгкое запаздывание за стрелой, растяжки быстро его гасят
        T_ = np.radians(k['az'] + 0.); tip = np.stack([AXC + k['r'] * np.cos(T_) - YO * np.sin(T_), YAX + k['r'] * np.sin(T_) + YO * np.cos(T_)], 1); acc = np.gradient(np.gradient(tip, 1 / FPS, axis=0), 1 / FPS, axis=0); w, zt = 3.4, .42; d = np.zeros((n, 2)); v = np.zeros(2); x = np.zeros(2); hold = np.zeros(n)
        for _, a, b, _ in s.carry: hold = np.maximum(hold, smooth((t - a - .05) / .5) * smooth((b - t + .02) / .7))
        for i in range(n):
            for _ in range(8): dt = 1 / FPS / 8; A = -.055 * acc[i] - w * w * x - 2 * zt * w * v; v = v + A * dt; x = x + v * dt
            d[i] = x
        L = np.maximum(k['h'] + 1.6, 1.); ang = d / L[:, None]; lim = math.radians(1.6); m = np.maximum(np.linalg.norm(ang, axis=1) / lim, 1e-9); ang *= (np.tanh(m) / m)[:, None]; k['sway'] = ang * (.25 + .75 * hold)[:, None]; k['tip'] = np.c_[tip, zs if s.joint is None else k['tipz'] if 'tipz' in k else zs]
        # контейнеры: место по кадрам и поворот вокруг вертикали
        yaw = np.zeros(n)
        for a, b, v_ in s.yaw: q = np.clip((t - a) / (b - a), 0, 1); yaw += math.radians(v_) * np.sin(math.pi * smooth(q)) ** 2
        k['yaw'] = yaw; P = {}; C0 = dict([('old_' + q, s.rail[q]) for q in UNLOAD] + [('new_' + q, s.bed[q]) for q in UNLOAD])
        for name, p0 in C0.items(): P[name] = np.tile(np.array(p0, float), (n, 1))
        k['held'] = np.full(n, -1); names = list(P)
        for name, a, b, dst in s.carry:
            i = (t >= a) & (t <= b); P[name][t > b] = dst; ex, ez = s.K['eye']; P[name][i] = np.c_[tip[i, 0] - ex * np.cos(yaw[i]), tip[i, 1] - ex * np.sin(yaw[i]), k['seat'][i] - CHAIN - ez]; k['held'][i] = names.index(name)
        # цепи: 1 = заведены за проушины контейнера, 0 = свободно висят под траверсой
        k['taut'] = np.zeros(n)
        for _, a, b, _ in s.carry:
            i, j = int(round(a * FPS)), int(round(b * FPS)); u, v = i, j
            while u > 0 and k['seat'][u - 1] - k['seat'][i] < SLACK: u -= 1
            while v < n - 1 and k['seat'][v + 1] - k['seat'][j] < SLACK: v += 1
            k['taut'][u:v + 1] = 1
        k['cont'] = P; k['names'] = names; k['events'] = s.ev; return k


def over(K, level):
    """Высота седла крюка, при которой низ груза проходит над контейнером, лежащим на пусковой в ряду level."""
    z, dz = K['rail']; return z + level * dz + K['top'] + K['foot'] + .12 + K['eye'][1] + CHAIN


def unload(b, i):
    n = UNLOAD[i]; K = b.K; Z = b.seat(b.C['old_' + n])[2]; near = n[0] == 'R'      # ближний контейнер сначала поднимают выше соседа
    lift = max(K['top'] + K['foot'] + .14 if near else .60, K['post'] + K['foot'] + .10 - b.C['old_' + n][2]); b.move('old_' + n, b.gr[i], lift, Z + lift, min(Z + lift, 4.85))


def load(b, i):
    src, dst = LOAD[i]; K = b.K; Z = b.seat(b.C['new_' + src])[2]; need = max(over(K, 1 if dst == 'RU' else 0), 3.62 + .12 + K['foot'] + K['eye'][1] + CHAIN); lift = .55      # 3,62: верх генератора пусковой
    b.move('new_' + src, b.rail[dst], lift, max(Z + lift, need), lead=True)


def unfold(b, back=False):
    """Походное -> рабочее: рычаги, опоры, борта, затем кран поднимает стрелу и раскладывает её. back: обратный порядок."""
    T = 8.4; r0, az0 = b.r.v0, b.az.v0
    def ch(*seg):      # (t0, t1, value) для прямого хода; обратный получается отражением времени
        q = Track(seg[0]); [q.go(*m) for m in seg[1:]]; return q
    arm = ch(0., (.2, 1.5, 1.)); side = ch(0., (1.1, 3.0, 1.)); out = ch(0., (.3, 1.7, 1.)); leg = ch(0., (1.6, 2.5, 1.)); J, zs = boom(np.array([r0])); z0 = b.z.v0
    a1 = ch(TRAVEL['a1'], (2.3, 5.4, J[0, 0])); a2 = ch(TRAVEL['a2'], (4.1, 7.5, J[0, 1])); e = ch(TRAVEL['e'], (6.2, 8.2, J[0, 2])); az = ch(TRAVEL['az'], (5.6, 8.2, az0)); h = ch(TRAVEL['h'], (6.4, 8.3, float(zs[0] - z0 - SEAT)))
    t = np.arange(int(round(T * FPS)) + 1) / FPS; tt = T - t if back else t; k = dict(t=t, az=az.at(tt), a1=a1.at(tt), a2=a2.at(tt), e=e.at(tt), h=h.at(tt), arm=arm.at(tt), side=side.at(tt), out=out.at(tt), leg=leg.at(tt)); q = np.array([plane(*u) for u in zip(k['a1'], k['a2'], k['e'])]); k['r'] = q[:, 0]; k['seat'] = q[:, 1] - k['h'] - SEAT
    n = len(t); T_ = np.radians(k['az']); k['tip'] = np.c_[AXC + k['r'] * np.cos(T_) - YO * np.sin(T_), YAX + k['r'] * np.sin(T_) + YO * np.cos(T_), q[:, 1]]; k['sway'] = np.zeros((n, 2)); k['yaw'] = np.zeros(n); k['held'] = np.full(n, -1); k['beam'] = (tt >= 6.9).astype(float); k['taut'] = np.zeros(n); return k


def place(kind, state):
    """Где стоят контейнеры до клипа: state = сколько пустых уже снято, сколько полных уже поставлено."""
    b = Build(kind); u, l = state
    for i in range(u): b.C['old_' + UNLOAD[i]] = b.gr[i]
    for i in range(l): b.C['new_' + LOAD[i][0]] = b.rail[LOAD[i][1]]
    return b


def still(k, kind, state):
    b = place(kind, state); n = len(k['t']); k['names'] = ['old_' + q for q in UNLOAD] + ['new_' + q for q in UNLOAD]; k['cont'] = {m: np.tile(np.array(b.C[m], float), (n, 1)) for m in k['names']}; k['events'] = []; return k


def cat(a, b):
    """Клипы встык: последний кадр первого совпадает с первым кадром второго."""
    o = {}; T = a['t'][-1]
    for q in a:
        if q == 'cont': o[q] = {m: np.r_[a[q][m], b[q][m][1:]] for m in a[q]}
        elif q == 't': o[q] = np.r_[a[q], T + b[q][1:]]
        elif q == 'names': o[q] = a[q]
        elif q == 'events': o[q] = a[q] + [(round(T + e[0], 3), *e[1:]) for e in b[q]]
        else: o[q] = np.r_[a[q], b[q][1:]]
    return o


def full(kind):
    s = still(unfold(Build(kind)), kind, (0, 0)); b = Build(kind)
    M = [0.]
    for i in range(4): unload(b, i); M.append(b.t)
    for i in range(4): load(b, i); M.append(b.t)
    r0, az0, z0 = b.r.v0, b.az.v0, b.z.v0; t = b.t; b.az.go(t, t + 1.3, az0); b.r.go(t, t + 1.3, r0); b.z.go(t, t + 1.2, z0); b.t = t + 1.3; w = b.arrays(); e = still(unfold(Build(kind), True), kind, (4, 4)); T = float(s['t'][-1]); o = cat(cat(s, w), e); o['marks'] = [0.] + [round(T + m, 3) for m in M] + [float(o['t'][-1])]; return o      # границы частей: раскладка, 4 снятия, 4 установки, складывание


NAMES = ['unfold'] + [f'unload_{i}' for i in range(1, 5)] + [f'load_{i}' for i in range(1, 5)] + ['fold', 'full']
def ranges(k):
    """Клип -> первый и последний кадр в общем движении. Соседние клипы стыкуются кадр в кадр."""
    m = [int(round(x * FPS)) for x in k['marks']]; o = {n: (m[i], m[i + 1]) for i, n in enumerate(NAMES[:-1])}; o['full'] = (0, m[-1]); return o


if __name__ == '__main__':
    for kind in KIND:
        k = full(kind); print(kind, 'длительность %.1f с' % k['t'][-1], 'вылет %.2f..%.2f' % (k['r'].min(), k['r'].max()), 'выдвижение %.2f..%.2f' % (k['e'].min(), k['e'].max()), 'трос %.2f..%.2f' % (k['h'].min(), k['h'].max()), 'поворот %.0f..%.0f' % (k['az'].min(), k['az'].max()), 'раскачка до %.2f°' % np.degrees(np.linalg.norm(k['sway'], axis=1)).max())
        for q, u in (('az', '°/с'), ('a1', '°/с'), ('a2', '°/с'), ('e', 'м/с'), ('h', 'м/с')): v = np.gradient(k[q], 1 / FPS); print('   %-3s до %.1f %s, излом %.2f' % (q, np.abs(v).max(), u, np.abs(np.diff(v)).max()))
        print('  ', k['events'][:4], '...', k['events'][-2:])
        for m, p in k['cont'].items(): j = np.abs(np.diff(p, axis=0)).max(); print('   %-7s шаг за кадр до %.3f м, из %s в %s' % (m, j, np.round(p[0], 2), np.round(p[-1], 2)))
