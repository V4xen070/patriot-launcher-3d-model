"""Движение машин С-400: матрицы всех деталей по кадрам, 30 к/с. CAR=t2 | p51 | r92.
python clips400.py bake   -> CACHE/clips/<машина>_<клип>.npz (нужен Blender: позы берутся из самих модулей модели, поэтому шарниры точно те же)
python clips400.py        -> проверка: крайние позы, качение без проскальзывания, плавность, швы циклов
Источники темпа: docs/S400_REFERENCES.md. Конец подъёма снят с ролика Минобороны 15.09.2020 (12,1-16,7 с): последние 4,4 градуса со скоростью 1,7°/с, пауза 1,2 с, потом контейнеры опускаются на 0,15-0,2 м за 0,8 с и встают на землю.
Весь подъём целиком на свободных видео не найден: средний темп взят у С-300ПС, 2,2 градуса в секунду. Подъём антенны и мачты 92Н6 игровой, поворот станции 12°/с как у 5Н63С."""
import json
from k400 import *

FPSC = 30; T2 = CAR == 't2'; R92 = CAR == 'r92'; D2 = math.pi / 180
AXF, YWF, RF = ((0, -4.22, -5.67), 1.025, .655) if T2 else ((0, -2.31, -6.33, -8.57), 1.165, .712)      # оси, колея, радиус качения
STEER = 1 if T2 else 2                # сколько передних осей рулит
REAR = (AXF[-1] + AXF[-2]) / 2; CG = np.array((-2.6, 0., 1.0)) if T2 else np.array((-4.3, 0., 1.05))
KP = np.array((-5.25, 0., 1.70)); AXT, YWT, RT_ = (-10.56, -12.04), 1.07, .578; XTR = sum(AXT) / 2; LT = KP[0] - XTR      # шкворень и прицеп
AX = np.array([a for a in AXF for _ in (0, 1)] + ([a for a in AXT for _ in (0, 1)] if T2 else [])); SY = np.array([1, -1] * (len(AX) // 2)); NW = len(AX); NF = 2 * len(AXF); WR = np.array([RF] * NF + [RT_] * (NW - NF)); WY = SY * np.array([YWF] * NF + [YWT] * (NW - NF))
WHEELS = [f'Wheel_{i:02d}' for i in range(1, NW + 1)]; LAP = .8; V0D = 2 * math.pi * RF / LAP      # оборот переднего колеса за 0,8 с: 18-20 км/ч
R_TURN = 15.; RAISE = 41.; SLIDE = .17; DROP = dict(t2=.057, p51=.025).get(CAR, 0.); TRUCK = ('T_', 'Spare', 'Lamp_Glass')
OUT = os.path.join(CACHE, 'clips'); os.makedirs(OUT, exist_ok=True)


def smooth(x): x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


def ramp(t, a, b, soft=.12):
    """Ход гидравлики: короткий разгон, ровная скорость, мягкая остановка. 0..1"""
    s = min(soft * (b - a), .5 * (b - a)); T = b - a - s; u = np.clip(t - a, 0, b - a); v = 1 / T
    return np.where(u < s, .5 * v * u * u / s, np.where(u < b - a - s, v * (u - s / 2), 1 - .5 * v * np.maximum(b - a - u, 0) ** 2 / s))


def blank(T, on=0.):
    """on 0: походное положение, 1: боевое."""
    n = int(round(T * FPSC)) + 1; k = dict(t=np.arange(n) / FPSC, roll=np.zeros((n, NW)), steer=np.zeros((n, NW)), jack=np.full((n, 4), float(on))); k.update({a: np.zeros(n) for a in ('x', 'y', 'yaw', 'fold', 'pitch', 'lean', 'z', 'slide', 'az')}); k.update({a: np.full(n, float(on)) for a in ('up', 'mast')}); return k


def spring(f, dt, hz=1.2, damp=.32):
    """Кузов на подвеске догоняет перегрузку с лёгким качком."""
    w = 2 * math.pi * hz; x = v = 0.; o = np.empty(len(f))
    for i, a in enumerate(f):
        for _ in range(8): v += (w * w * (a - x) - 2 * damp * w * v) * dt / 8; x += v * dt / 8
        o[i] = x
    return o


def wheel_steer(c):
    """Углы рулевых колёс при кривизне пути c середины задней тележки: оси сходятся в центре поворота."""
    g = np.zeros(NW); q = slice(0, 2 * STEER); g[q] = np.arctan2((AX[q] - REAR) * c, 1 - WY[q] * c); return g


def drive(T, v, curv, sub=40):
    """Качение без проскальзывания. v(t) м/с, curv(t) 1/м, плюс влево. Прицеп идёт за шкворнем: его тележка вбок не едет."""
    k = blank(T); n = len(k['t']); px, py, a = REAR, 0., 0.; b = 0.; roll = np.zeros(NW); dt = 1 / FPSC / sub; acc, lat, C = np.zeros(n), np.zeros(n), np.zeros(n)
    for i in range(n):
        t = k['t'][i]; k['x'][i], k['y'][i], k['yaw'][i], k['fold'][i] = px - REAR * math.cos(a), py - REAR * math.sin(a), a / D2, (b - a) / D2 * T2; k['roll'][i] = roll; C[i] = curv(t); k['steer'][i] = wheel_steer(C[i]); acc[i] = (v(t + .01) - v(t - .01)) / .02; lat[i] = v(t) ** 2 * C[i]
        for q in range(sub):
            s = t + (q + .5) * dt; V, c = float(v(s)), float(curv(s)); w = V * c; g = wheel_steer(c); f = slice(0, NF); roll[f] += ((V - w * WY[f]) * np.cos(g[f]) + w * (AX[f] - REAR) * np.sin(g[f])) * dt / WR[f]
            if T2:
                h = KP[0] - REAR; vx, vy = V, w * h; d = a - b; vl, vt = vx * math.cos(d) - vy * math.sin(d), vx * math.sin(d) + vy * math.cos(d); wb = vt / LT; r = slice(NF, NW); roll[r] += (vl - wb * WY[r]) * dt / WR[r]; b += wb * dt      # скорость шкворня в осях прицепа
            px += V * math.cos(a + w * dt / 2) * dt; py += V * math.sin(a + w * dt / 2) * dt; a += w * dt
    k['curv'] = C; k['pitch'] = spring(-acc * .20, 1 / FPSC); k['lean'] = spring(lat * .45, 1 / FPSC); return k


def clip_drive_loop():
    """Колёса тягача и прицепа разного размера: петля длится целое число оборотов переднего колеса, колесо прицепа за это же время проходит угол, кратный шагу протектора."""
    n = 4 if T2 else 1; k = blank(LAP * n); a = 2 * math.pi * k['t'] / LAP; k['roll'] = k['t'][:, None] * V0D / WR[None]
    if T2: p = k['roll'][-1, NF]; q = 2 * math.pi / 18; k['roll'][:, NF:] *= round(p / q) * q / p
    k['z'] = .006 * np.sin(a) + .003 * np.sin(2 * a + 1); k['pitch'] = .10 * np.sin(a + .8); k['lean'] = .07 * np.sin(a + 2.1); return k, dict(loop=True, speed=round(V0D, 3), note=f'машина стоит в нуле, игра двигает её сама; скорость проигрывания = скорость машины / {V0D:.2f}')


def turn(sign):
    v = 4.5; ts = 1.7; hold = math.pi / 2 * R_TURN / v - ts; a, b = 1., 1. + ts; c = b + hold; T = c + ts + (3.4 if T2 else 2.); return drive(T, lambda t: v, lambda t: sign / R_TURN * (smooth((t - a) / ts) - smooth((t - c) / ts))), dict(loop=False, speed=v, radius=R_TURN)


def clip_drive_turn_left(): return turn(1)
def clip_drive_turn_right(): return turn(-1)
def clip_brake_stop(): a, t0 = 2.8, 1.; T = V0D / a; return drive(t0 + T + 2.2, lambda t: V0D * (1 - min(1., max(0., (t - t0) / T))), lambda t: 0.), dict(loop=False, speed=round(V0D, 3), decel=a)


def carry(u): return SLIDE * smooth((u * 90 - 35) / 40)      # пока стрела идёт от 35 до 75 градусов, контейнеры чуть уходят вверх по ней, в конце опускаются на землю


R1 = RAISE * 1.05
def deploy_real():
    k = blank(66.5); t = k['t']
    for i, (a, b) in enumerate(((1, 11), (1, 11), (5, 15), (5, 15))): k['jack'][:, i] = ramp(t, a, b)
    k['up'] = ramp(t, 17, 17 + R1, .05); k['slide'] = (lambda r: carry(k['up']) * (1 - r) - DROP * r)(ramp(t, 61.25, 62.05, .3)); return k


def stow_real():
    k = blank(68); t = k['t']; k['up'] = 1 - ramp(t, 6, 6 + R1, .05); k['slide'] = (lambda r: carry(k['up']) * r - DROP * (1 - r))(ramp(t, 1.5, 2.3, .3))
    for i, (a, b) in enumerate(((55, 65), (55, 65), (51, 61), (51, 61))): k['jack'][:, i] = 1 - ramp(t, a, b)
    return k


FAST = 7.
def warp(k, real, game):
    """То же движение на другой шкале времени. Стыки стоят на паузах, поэтому рывков нет."""
    n = int(round(game[-1] * FPSC)) + 1; t = np.arange(n) / FPSC; T = np.interp(t, game, real); return dict(t=t, **{a: np.stack([np.interp(T, k['t'], q) for q in v.T], -1) if v.ndim > 1 else np.interp(T, k['t'], v) for a, v in k.items() if a != 't'})


def deploy_radar():
    k = blank(11.); t = k['t']
    for i, a in enumerate((.3, .3, .8, .8)): k['jack'][:, i] = ramp(t, a, a + 1.4)
    k['up'] = ramp(t, 2.0, 6.2); k['mast'] = ramp(t, 5.8, 10.6, .10); return k


def clip_deploy_game():
    if R92: return deploy_radar(), dict(loop=False, note='опоры, антенна, потом мачта')
    return warp(deploy_real(), (0, 60.05, 61.25, 62.05, 66.5), (0, 60.05 / FAST, 60.05 / FAST + .25, 60.05 / FAST + 1.05, 60.05 / FAST + 1.6)), dict(loop=False, note='опоры и подъём ускорены в 7 раз, пауза 0,25 с, контейнеры опускаются на землю со скоростью из видео')


def clip_stow_game():
    if R92: k = deploy_radar(); return dict(t=k['t'], **{a: v[::-1].copy() for a, v in k.items() if a != 't'}), dict(loop=False, note='deploy_game в обратную сторону')
    return warp(stow_real(), (0, 1.5, 2.3, 6., 68), (0, .25, 1.05, 1.35, 1.35 + 62 / FAST)), dict(loop=False, note='контейнеры отрываются от земли с настоящей скоростью, остальное в 7 раз быстрее')


def clip_idle():
    """Дизель на холостых: дрожь до миллиметра. Боевое положение."""
    k = blank(4., 1); t = k['t']; w = 2 * math.pi / 4; k['z'] = .0006 * np.sin(w * 37 * t) + .0003 * np.sin(w * 23 * t + 1); k['pitch'] = .008 * np.sin(w * 29 * t + .5); k['lean'] = .014 * np.sin(w * 31 * t); k['slide'][:] = -DROP; return k, dict(loop=True)


SLEW = 12.
def slew(t, a, d, w=SLEW, r=.6): T = abs(d) / w + r; u = np.clip(t - a, 0, T); s = np.where(u < r, u * u / (2 * r), np.where(u < T - r, u - r / 2, T - r - (T - u) ** 2 / (2 * r))); return math.copysign(w, d) * s
def turn90(sign): k = blank(90 / SLEW + .6 + .8, 1); k['az'] = slew(k['t'], .4, sign * 90.); return k, dict(loop=False, speed=SLEW)
def clip_turn_left(): return turn90(1)
def clip_turn_right(): return turn90(-1)


def clip_search():
    """Петля: станция водит по сектору ±45°."""
    a = 90 / SLEW + .6; k = blank(round(2 * (a + .4) * FPSC) / FPSC, 1); t = k['t']; k['az'] = -45 + slew(t, .2, 90.) + slew(t, .6 + a, -90.); return k, dict(loop=True, speed=SLEW)


NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'deploy_game', 'stow_game', 'idle'] + (['turn_left', 'turn_right', 'search'] if R92 else [])
def get(n): return globals()['clip_' + n]()


# --- матрицы -----------------------------------------------------------------------------
def rot(ax, a): a = np.atleast_1d(a); c, s, o, l = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a); M = dict(x=(l, o, o, o, c, -s, o, s, c), y=(c, o, s, o, l, o, -s, o, c), z=(c, -s, o, s, c, o, o, o, l))[ax]; return np.stack(M, -1).reshape(-1, 3, 3)
def about(R, p, d=0.): M = np.zeros((len(R), 4, 4)); M[:, 3, 3] = 1; M[:, :3, :3] = R; M[:, :3, 3] = p - np.einsum('nij,j->ni', R, np.asarray(p, float)) + d; return M


class Rig:
    """Детали модели без сеток: модуль машины ставит их в позу, отсюда читаются матрицы."""
    def __init__(s):
        sys.path[:0] = [os.path.join(ROOT, 's400', 'scripts'), os.path.join(ROOT, 's300', 'scripts')]; import bpy, lib, importlib; bpy.ops.wm.read_factory_settings(use_empty=True); lib.PARTS.clear(); lib.LITE = True; s.m = importlib.import_module(CAR); s.m.build(); o = lib.finish()
        if T2: s.m.assemble(o); s.m.pose(o, 0., 0.)
        else: __import__('mzkt').wheels(o); s.m.pose(o, 0., j=0.)
        bpy.context.view_layer.update(); s.P = {n: np.array(x.matrix_world) for n, x in o.items()}; s.o = {n: type('D', (), {})() for n in o}; from mathutils import Matrix
        for n, x in s.o.items(): x.matrix_world = Matrix(s.P[n].tolist())

    def at(s, up, jack, az=0., mast=0.):
        kw = dict(yaw=az, mst=mast) if R92 else {}; s.m.pose(s.o, up, j=0., **kw); L = {n: np.array(x.matrix_world) for n, x in s.o.items()}
        for i, q in enumerate(('FL', 'FR', 'RL', 'RR')):                       # у каждой опоры свой ход
            s.m.pose(s.o, up, j=float(jack[i]), **kw)
            for p in ('Jack_', 'Pad_', 'Leg_'):
                if p + q in L: L[p + q] = np.array(s.o[p + q].matrix_world)
        return L


def matrices(k, rig):
    """{деталь: n×4×4} в мире, начало координат модели на земле под передней осью."""
    n = len(k['t']); key = np.round(np.column_stack([k['up'], k['jack'], k['az'], k['mast']]), 7); U, ix = np.unique(key, axis=0, return_inverse=True); ix = ix.ravel(); F = [rig.at(u[0], u[1:5], u[5] * D2, u[6]) for u in U]; L = {o: np.stack([f[o] for f in F])[ix] for o in rig.P}
    root = about(rot('z', k['yaw'] * D2), np.zeros(3), np.stack((k['x'], k['y'], np.zeros(n)), -1)); S = rot('y', k['pitch'] * D2) @ rot('x', k['lean'] * D2); body = about(S, CG, np.stack((np.zeros(n), np.zeros(n), k['z']), -1)); A = {}
    if T2:      # прицеп: складывание вокруг шкворня, качок передаётся через шкворень
        fold = about(rot('z', k['fold'] * D2), KP); dz = (body @ np.append(KP, 1))[:, 2] - KP[2]; sway = about(rot('y', -dz / LT) @ rot('x', k['lean'] * .8 * D2), np.array((XTR, 0., .9))); trail = fold @ sway
    for o, M in L.items():
        if o in WHEELS:
            j = WHEELS.index(o); c = rig.P[o][:3, 3]; W = about(rot('z', k['steer'][:, j]) @ rot('y', k['roll'][:, j]), c) @ rig.P[o]; A[o] = root @ (fold @ W if j >= NF else W); continue
        if o.startswith('Tube') and k['slide'].any(): B = L['Boom'][:, :3, 0]; M = M.copy(); M[:, :3, 3] += B * k['slide'][:, None]
        A[o] = root @ ((trail if not o.startswith(TRUCK) else body) if T2 else body) @ M
    return A


def bake():
    rig = Rig(); np.savez(os.path.join(OUT, CAR + '_rest.npz'), **rig.P)
    for n in NAMES: k, i = get(n); A = matrices(k, rig); np.savez(os.path.join(OUT, f'{CAR}_{n}.npz'), **{'M:' + o: m.astype(np.float32) for o, m in A.items()}); print(CAR, n, len(k['t']), 'кадров', flush=True)


def load(n): z = np.load(os.path.join(OUT, f'{CAR}_{n}.npz')); return {o[2:]: z[o].astype(float) for o in z.files}
def rest(): z = np.load(os.path.join(OUT, CAR + '_rest.npz')); return {o: z[o] for o in z.files}


def check():
    P = rest(); bad = 0
    for nm in NAMES:
        k, info = get(nm); A = load(nm); slip = side = 0.; n = len(k['t'])
        if nm.startswith(('drive_t', 'brake')):
            for j, w in enumerate(WHEELS):
                c = A[w][:, :3, 3]; d = np.diff(c, axis=0); h = (k['yaw'] + (k['fold'] if j >= NF else 0)) * D2 + k['steer'][:, j]; h = (h[1:] + h[:-1]) / 2; s = d[:, 0] * np.cos(h) + d[:, 1] * np.sin(h); e = np.abs(-d[:, 0] * np.sin(h) + d[:, 1] * np.cos(h)).max(); slip = max(slip, np.abs(s - np.diff(k['roll'][:, j]) * WR[j]).max() * 1000); side = max(side, e * 1000 if j < 2 * STEER else 0)
        jump = max((np.abs(np.diff(A[o][:, :3, 3], 2, axis=0)).max() * FPSC ** 2, o) for o in P if o not in WHEELS); loop = max(np.abs(A[o][0] - A[o][-1]).max() for o in P if o not in WHEELS) if info['loop'] else 0; low = min(float(A[o][:, 2, 3].min()) for o in P if o.startswith('Tube') and 'Cap' not in o) if not R92 else 9.
        e0 = max(np.abs(A[o][0] - P[o]).max() for o in P if o not in WHEELS) if nm in ('deploy_game', 'brake_stop') else max(np.abs(A[o][-1] - P[o]).max() for o in P) if nm == 'stow_game' else 0.; ok = slip < 2 and side < 2 and loop < 1e-3 and e0 < 2e-3 and jump[0] < 14; bad += not ok
        print('ОК ' if ok else 'НЕТ', f'{nm:17s}{k["t"][-1]:6.2f} с  скольжение до {slip:.2f} / вбок {side:.2f} мм  ускорение до {jump[0]:.1f} м/с² ({jump[1]})  шов {loop * 1000:.2f} мм  край {e0 * 1000:.2f}  низ контейнеров {low:.3f}  складывание до {np.abs(k["fold"]).max():.1f}°')
    return bad


if __name__ == '__main__': bake() if sys.argv[1:] == ['bake'] else sys.exit(bool(check()))
