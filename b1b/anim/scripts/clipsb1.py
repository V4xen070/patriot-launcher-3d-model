"""Движение B-1B: матрицы всех деталей по кадрам, 30 к/с.
python clipsb1.py bake -> CACHE/clips/b1_<клип>.npz    python clipsb1.py -> проверка: края клипов, качение, плавность, швы петель
Самолёт в клипах стоит на месте: путь, скорость и высоту даёт игра (roblox/B1BFlight.lua, та же таблица что здесь в PATH). Внутри клипа только наклоны, руление на стоянке и всё, что двигается на самолёте.
Снято с видео ВВС США (https://www.dvidshub.net/video/543783 и /774011): подъём носа до отрыва около 5 с; колёса уходят за 7 с, створки между двигателями закрываются ещё около 3 с; крен до 75 градусов за 2,5 с;
ракеты падают свободно, соседние сбросы через 0,53 с, отсеки по очереди. Поворот крыла, закрылки и створки отсеков на свободных видео целиком не показаны: их скорость игровая."""
from kb1 import *
import clips400 as C
sys.path[:0] = [os.path.join(ROOT, q, 'scripts') for q in ('b1b', 'mshorad', 's400', 's300')]
import assembleb1 as ASM
import b1b, lib, types; from mathutils import Matrix as Mx, Vector as Ve
from clips400 import ramp, smooth, about, rot, D2, FPSC, spring
RM, RN = .585, .435; XM = 24 + b1b.bsys.MW[0]; XN = 24 + b1b.bsys.NW[0]; YM = b1b.bsys.MW[1]; BASE = XN - XM      # тележка, носовое колесо, полуколея
LAP = 40 / 30; C.LAP = LAP; C.V0D = 2 * math.pi * RM * 3 / LAP      # петля руления: 3 оборота основного колеса, 4 носового (меньше на 0,8 %)
CG = np.array((XM, 0., RM)); FALL = 9.3; PUSH = 2.0; STEP = .533; GEAR_T = 10.; KEYS = ('sweep', 'slats', 'flaps', 'spL', 'spR', 'gear', 'bay1', 'bay2', 'bay3', 'stab', 'roll', 'rudder', 'drum1', 'drum2', 'drum3', 'wN', 'wL', 'wR', 'steer', 'sqN', 'sqL', 'sqR', 'bog')
PARK = dict(sweep=15., gear=1.); FLY = dict(sweep=25., gear=0., sqN=-.12, sqL=-.30, sqR=-.30); FAST = dict(FLY, sweep=67.5); APPR = dict(FLY, sweep=15., gear=1., slats=1., flaps=1., bog=-6., stab=3.)
WCAP = 95. * D2 * FPSC * RM      # больше 95 градусов за кадр колесо не крутится: иначе в игре поедет назад


def blank(T, st=PARK, **v):
    n = int(round(T * FPSC)) + 1; k = dict(t=np.arange(n) / FPSC, drop=[]); k.update({a: np.zeros(n) for a in ('x', 'y', 'yaw', 'z', 'pitch', 'lean', 'v', 'h')}); k.update({q: np.full(n, float({**st, **v}.get(q, 0.))) for q in KEYS}); return k


def mv(k, q, a, b, to, soft=.2): k[q] = k[q] + (to - k[q][-1]) * ramp(k['t'], a, b, soft)
def noise(t, T, s, n=5): r = np.random.default_rng(s); return sum(r.uniform(.4, 1) / (1 + .25 * j) * np.sin(2 * math.pi * (j + 1) * t / T + r.uniform(0, 6.28)) for j in range(n)) / 2.2
def wheelrun(k): w = np.cumsum(np.minimum(k['v'], WCAP)) / FPSC; w -= w[0]; k['wL'] = k['wR'] = k['wN'] = w


def ground(k):
    """На земле колёса остаются на бетоне: клевок и крен корпуса выбирают амортизаторы."""
    p, l = k['pitch'] * D2, k['lean'] * D2; k['sqN'] = k['sqN'] - BASE * np.sin(p); k['sqL'] = k['sqL'] + YM * np.sin(l); k['sqR'] = k['sqR'] - YM * np.sin(l); return k


# ---------- земля ----------
def clip_idle(): k = blank(4.); t = k['t']; k['pitch'] = .012 * noise(t * 9, 4, 1); k['lean'] = .016 * noise(t * 7, 4, 2); return ground(k), dict(loop=True, note='двигатели работают, самолёт стоит')
def clip_taxi_loop(): k = blank(LAP); t = k['t']; k['v'][:] = C.V0D; k['wL'] = k['wR'] = t * C.V0D; k['wN'] = t / LAP * 4 * 2 * math.pi * RN; k['pitch'] = .045 * noise(t, LAP, 3, 3); k['lean'] = .035 * noise(t, LAP, 4, 3); return ground(k), dict(loop=True, speed=round(C.V0D, 3), note=f'самолёт стоит в нуле, игра двигает его сама; скорость клипа = скорость самолёта / {C.V0D:.2f}')


def drive(T, v, c, sub=40):
    """Руление: тележки вбок не едут, носовая стойка повёрнута по кривизне пути."""
    k = blank(T); n = len(k['t']); px, py, a, L, R, N = XM, 0., 0., 0., 0., 0.; dt = 1 / FPSC / sub; acc, lat = np.zeros(n), np.zeros(n)
    for i in range(n):
        t = k['t'][i]; k['x'][i], k['y'][i], k['yaw'][i], k['wL'][i], k['wR'][i], k['wN'][i], k['steer'][i], k['v'][i] = px - XM * math.cos(a), py - XM * math.sin(a), a / D2, L, R, N, math.degrees(math.atan(BASE * c(t))), v(t); acc[i] = (v(t + .01) - v(t - .01)) / .02; lat[i] = v(t) ** 2 * c(t)
        for q in range(sub): s = t + (q + .5) * dt; V_, w = float(v(s)), float(v(s) * c(s)); px += V_ * math.cos(a + w * dt / 2) * dt; py += V_ * math.sin(a + w * dt / 2) * dt; a += w * dt; L += (V_ - w * YM) * dt; R += (V_ + w * YM) * dt; N += math.hypot(V_, w * BASE) * dt
    k['pitch'] = spring(acc * .11, 1 / FPSC, .75, .35); k['lean'] = spring(-lat * .22, 1 / FPSC, .6, .35); return ground(k)


R_TURN = 26.
def taxi(sign): v = 6.; ts = 2.4; hold = math.pi / 2 * R_TURN / v - ts; a = .8; b = a + ts + hold; T = b + ts + 1.6; return drive(T, lambda t: v, lambda t: sign / R_TURN * (smooth((t - a) / ts) - smooth((t - b) / ts))), dict(loop=False, speed=v, radius=R_TURN, note='самолёт ведёт сам клип')
def clip_taxi_left(): return taxi(1)
def clip_taxi_right(): return taxi(-1)
def clip_brake_stop(): a, t0 = 2.0, .8; T = C.V0D / a; return drive(t0 + T + 3.2, lambda t: C.V0D * (1 - min(1., max(0., (t - t0) / T))), lambda t: 0.), dict(loop=False, speed=round(C.V0D, 3), decel=a, note='самолёт ведёт сам клип')


def clip_controls_check():
    """Проверка рулей на стоянке: стабилизатор, руль направления, интерцепторы, закрылки."""
    k = blank(15.); t = k['t']; P = lambda a, b, c, d: ramp(t, a, b, .3) - ramp(t, c, d, .3)
    k['stab'] = 14 * P(.5, 1.5, 1.8, 3.) - 14 * P(1.8, 3., 3.3, 4.2); k['roll'] = 9 * P(4.4, 5.1, 5.4, 6.4) - 9 * P(5.4, 6.4, 6.7, 7.4); k['spL'] = .8 * P(4.4, 5.1, 5.4, 6.1); k['spR'] = .8 * P(5.7, 6.4, 6.7, 7.4); k['rudder'] = 18 * P(7.5, 8.3, 8.6, 9.8) - 18 * P(8.6, 9.8, 10.1, 10.9)
    k['slats'] = P(9., 11., 13., 14.8); k['flaps'] = P(9.2, 11.8, 12.4, 14.8); return k, dict(loop=False, note='рули, интерцепторы, предкрылки и закрылки')


# ---------- взлёт и посадка ----------
def speed(t, P): return np.interp(t, *zip(*P))
TO = dict(run=3., rot=12.2, off=15.8, gear=17.8, T=31.); LD = dict(down=5., nose=6.2, T=26.)
def clip_takeoff():
    k = blank(TO['T']); t = k['t']; k['v'] = 7. * np.clip(t - TO['run'], 0, None) * (t < 15.) + (t >= 15.) * (84 + 5. * (t - 15.)); k['v'] = np.where(t < 15., k['v'], np.minimum(k['v'], 150.)); mv(k, 'slats', .2, 2.4, 1.); mv(k, 'flaps', .3, 2.9, .65)
    off = TO['off']; up = smooth((t - TO['rot']) / 3.8); k['stab'] = 9. * (smooth((t - TO['rot'] + .8) / 1.) - smooth((t - 14.6) / 1.6)) + 1.2 * noise(t, TO['T'], 8, 24) * smooth((t - 5) / 3) * (1 - smooth((t - 28) / 2)); air = smooth((t - off + .25) / 1.1)
    k['pitch'] = 7.5 * up + 1.5 * smooth((t - off) / 3) - 9. * smooth((t - 25.5) / 5.) - .25 * (smooth((t - .6) / 1.6) - smooth((t - 3.) / 1.)) + .05 * noise(t * 3, TO['T'], 9, 9) * smooth((t - 4) / 2) * (1 - smooth((t - off + 1) / 1)); k['lean'] = .5 * noise(t, TO['T'], 10, 9) * smooth((t - off) / 2) * (1 - smooth((t - 27) / 3)); k['roll'] = -k['lean'] * 3
    wheelrun(k); w = np.where(t < off, k['v'], 0); sp = np.minimum(np.maximum(w, 0), WCAP) + (t >= off) * WCAP * np.exp(-np.clip(t - off, 0, None) / .9) * (t < off + 6); w = np.cumsum(sp) / FPSC; k['wL'] = k['wR'] = k['wN'] = w - w[0]
    gr = 1 - smooth((t - TO['rot'] + .2) / .7); p = k['pitch'] * D2; k['sqN'] = -BASE * np.sin(np.clip(p, -.01, .006)) * gr - .12 * (1 - gr); k['sqL'] = k['sqR'] = -.30 * air; k['bog'] = k['pitch'] * (1 - air) - 6. * air
    g0 = TO['gear']; mv(k, 'gear', g0, g0 + GEAR_T, 0., .08); mv(k, 'bog', g0, g0 + 2., 0.); mv(k, 'flaps', 21.5, 26., 0.); mv(k, 'slats', 23.5, 27., 0.); mv(k, 'sweep', 27., 30.8, 25., .3); k['h'] = np.where(t < off, 0, 5.2 * np.clip(t - off, 0, None) ** 2 / (1 + .52 * np.clip(t - off, 0, None))) * 1.; return k, dict(loop=False, note='от стоянки до полёта: закрылки, форсаж, разбег, подъём носа, отрыв, уборка шасси')


def clip_approach(): k = blank(12., FLY); t = k['t']; k['v'] = 110 - 28 * smooth(t / 12); mv(k, 'sweep', .3, 3.6, 15., .3); mv(k, 'slats', 2.2, 5., 1.); mv(k, 'flaps', 2.6, 7.4, 1.); mv(k, 'gear', 1.5, 1.5 + GEAR_T, 1., .08); mv(k, 'bog', 8.5, 11., -6.); k['pitch'] = 4. * smooth((t - 3) / 7); k['stab'] = 3 * smooth((t - 3) / 7) + .8 * noise(t, 12, 11, 9) * smooth(t / 2) * (1 - smooth((t - 10) / 2)); k['lean'] = .5 * noise(t, 12, 12, 5) * smooth(t / 2) * (1 - smooth((t - 10) / 2)); return k, dict(loop=False, note='крыло вперёд, шасси, предкрылки, закрылки')


def clip_landing():
    k = blank(LD['T'], APPR); t = k['t']; d = LD['down']; k['v'] = np.where(t < d, 82 - 1.4 * t, np.maximum(0, 75 - 1.5 * np.clip(t - d, 0, 2) - 4.6 * np.clip(t - d - 2, 0, None))); nd = smooth((t - LD['nose']) / 3.0); on = smooth((t - d + .05) / .45)
    k['pitch'] = 4 + 3.5 * smooth((t - 1.5) / 3.) - 7.5 * nd - .22 * (smooth((t - 9.6) / .8) - smooth((t - 23.) / .9)) + .10 * np.exp(-np.clip(t - 23.4, 0, None) / .5) * np.sin((t - 23.4) * 5.2) * (t > 23.4); k['stab'] = 3 + 6 * smooth((t - 2) / 3) - 9 * smooth((t - 7) / 3) + 1.1 * noise(t, LD['T'], 13, 18) * smooth(t) * (1 - smooth((t - 7) / 3)); k['lean'] = .5 * noise(t, LD['T'], 14, 12) * smooth(t) * (1 - smooth((t - 4) / 1.))
    w = np.where(t < d + .06, 0, np.minimum(k['v'], WCAP)); w = np.cumsum(w) / FPSC; k['wL'] = k['wR'] = w; n0 = LD['nose'] + 2.75; w = np.cumsum(np.where(t < n0, 0, np.minimum(k['v'], WCAP))) / FPSC; k['wN'] = w
    bump = .07 * np.exp(-np.clip(t - d - .35, 0, None) / .45) * np.sin(np.clip(t - d - .35, 0, None) * 6.5); k['sqL'] = k['sqR'] = -.30 * (1 - on) + bump; k['bog'] = -6 * (1 - on) + k['pitch'] * on; gn = smooth((t - n0 + .1) / .4); k['sqN'] = -.12 * (1 - gn) - BASE * np.sin(np.clip(k['pitch'] * D2, -.01, .006)) * gn; sp = smooth((t - d - .5) / .7) - smooth((t - 21.5) / 1.5); k['spL'] = k['spR'] = sp; mv(k, 'flaps', 18.5, 24.5, 0.); mv(k, 'slats', 21., 25., 0.)
    k['h'] = np.where(t < d, 1.1 * (d - t) + .28 * (d - t) ** 2, 0) - 0.; return k, dict(loop=False, note='выравнивание, касание, интерцепторы, нос вниз, торможение до остановки')


# ---------- полёт ----------
def cruise(st, s): k = blank(6., st); t = k['t']; k['pitch'] = .22 * noise(t, 6, s, 3); k['lean'] = .45 * noise(t, 6, s + 1, 3); k['z'] = .10 * noise(t, 6, s + 2, 2); k['stab'] = .9 * noise(t, 6, s + 3, 5); k['roll'] = .7 * noise(t, 6, s + 4, 5); k['rudder'] = .8 * noise(t, 6, s + 5, 4); return k
def still(k, a=1.): t = k['t']; T = t[-1]; q = smooth(t / a) * (1 - smooth((t - T + a) / a)); return q
def clip_flight(): return cruise(FLY, 20), dict(loop=True, note='полёт, крыло 25°')
def clip_flight_fast(): return cruise(FAST, 30), dict(loop=True, note='полёт, крыло 67,5°')


def bank(st, sign, a):
    """Вираж: крен набирается за 2,3 с, как на видео. Курс ведёт игра. lean плюс: левое крыло вниз."""
    k = blank(8., st); t = k['t']; f = smooth((t - .3) / 2.3) - smooth((t - 5.2) / 2.3); r = np.gradient(f, t); r /= np.abs(r).max(); k['lean'] = sign * a * f + .5 * noise(t, 8, 40, 5) * still(k); k['pitch'] = 1.6 * f; k['roll'] = -sign * 7 * r + .5 * noise(t, 8, 41, 6) * still(k); k['stab'] = 4.2 * f + .5 * noise(t, 8, 42, 7) * still(k); k['rudder'] = sign * 5 * r
    s = .62 * np.clip(r * sign, 0, 1); q = .62 * np.clip(-r * sign, 0, 1); k['spL'], k['spR'] = (s, q) if st is not FAST else (s * 0, q * 0); return k, dict(loop=False, angle=a, note=f'крен {a:.0f}°, курс ведёт игра')


def clip_turn_left(): return bank(FLY, 1, 55.)
def clip_turn_right(): return bank(FLY, -1, 55.)
def clip_turn_fast_left(): return bank(FAST, 1, 70.)
def clip_turn_fast_right(): return bank(FAST, -1, 70.)
def clip_sweep_back(): k = blank(9., FLY); t = k['t']; mv(k, 'sweep', .4, 8.4, 67.5, .15); f = smooth((t - 1) / 3) - smooth((t - 5) / 3.5); k['stab'] = 1.8 * f; k['pitch'] = .5 * f; k['lean'] = .25 * noise(t, 9, 50, 4) * still(k); return k, dict(loop=False, note='крыло 25° → 67,5°')
def clip_sweep_forward(): k = blank(9., FAST); t = k['t']; mv(k, 'sweep', .4, 8.4, 25., .15); f = smooth((t - 1) / 3) - smooth((t - 5) / 3.5); k['stab'] = -1.6 * f; k['pitch'] = -.4 * f; k['lean'] = .25 * noise(t, 9, 51, 4) * still(k); return k, dict(loop=False, note='крыло 67,5° → 25°')


# ---------- сброс ракет ----------
def release(order, T0=2.9):
    """order: номера отсеков по очереди. Створки открываются, ракеты падают через STEP секунд, барабан каждого отсека за это время подаёт следующую."""
    T = T0 + STEP * (len(order) - 1) + 2.5 + 2.7; k = blank(math.ceil(T * FPSC) / FPSC, FLY); t = k['t']; used = {}
    for i, b in enumerate(order):
        j = used.get(b, 0); used[b] = j + 1; t0 = round((T0 + STEP * i) * FPSC) / FPSC; k['drop'].append((t0, b, j)); k['z'] = k['z'] + .035 * np.exp(-np.clip(t - t0, 0, None) / .5) * np.sin(np.clip(t - t0, 0, None) * 4.5) * (t > t0)
        if len(order) > 3: k[f'drum{b}'] = k[f'drum{b}'] - 45 * ramp(t, t0 + .28, t0 + .28 + min(1.15, STEP * 3 - .40), .3)
    for b in used: k[f'bay{b}'] = ramp(t, .2, 2.3, .25) - ramp(t, k['t'][-1] - 2.4, k['t'][-1] - .3, .25)
    k['stab'] = .7 * noise(t, t[-1], 60, 9) * still(k); k['lean'] = .35 * noise(t, t[-1], 61, 7) * still(k); k['z'] *= still(k, .5); return k, dict(loop=False, drop=k['drop'])


def clip_launch_one(): return release([2])
def clip_launch_three(): return release([1, 2, 3])
def clip_launch_salvo(): return release([1, 2, 3] * 8)


NAMES = [n[5:] for n in list(globals()) if n.startswith('clip_')]; START = dict(approach=FLY, landing=APPR, flight=FLY, turn_left=FLY, turn_right=FLY, sweep_back=FLY, flight_fast=FAST, turn_fast_left=FAST, turn_fast_right=FAST, sweep_forward=FAST, launch_one=FLY, launch_three=FLY, launch_salvo=FLY); END = {**START, 'takeoff': FLY, 'approach': APPR, 'landing': PARK, 'sweep_back': FAST, 'sweep_forward': FLY}
def get(n): return globals()['clip_' + n]()


class Rig:
    """Шарниры берутся из самой модели: b1b.bases, оси и родители из assembleb1.parts()."""
    def __init__(s):
        s.T = ASM.parts(); [lib.PARTS.__setitem__(n, types.SimpleNamespace(pivot=p, parent=a, name=n)) for n, (p, a) in s.T.items()]; s.order = []; seen = {None}
        while len(s.order) < len(s.T): s.order += [n for n, (p, a) in s.T.items() if a in seen and n not in seen]; seen |= set(s.order)
        s.P = s.at(dict(PARK))
    def at(s, st):
        g = lambda q: float(st.get(q, 0.)); B = b1b.bases(sweep=g('sweep'), slats=g('slats'), flaps=g('flaps'), spoil=(g('spL'), g('spR')), gear=g('gear'), bay1=g('bay1'), bay2=g('bay2'), bay3=g('bay3'), stab=g('stab'), roll=g('roll'), rudder=g('rudder'), drum1=g('drum1'), drum2=g('drum2'), drum3=g('drum3'), wheels=(g('wN'), g('wL'), g('wR')), steer=g('steer'), squat=(g('sqN'), g('sqL'), g('sqR')), bog=g('bog')); A = {}
        for n in s.order:
            p, a = s.T[n]; L = Mx.Translation(p) @ (B[n] if n in B else Mx.Rotation(2 * math.pi * int(n[-1]) / 8, 4, 'X') if n.startswith('Msl_') else Mx.Identity(4)); A[n] = A[a] @ Mx.Translation(-s.T[a][0]) @ L if a else L
        return {n: np.array(m) for n, m in A.items()}


def fall(t, i=0):
    """Свободное падение ракеты относительно самолёта: вниз, чуть назад, нос покачивается (по видео). Возвращает сдвиг и наклон."""
    t = np.clip(t, 0, None); q = np.clip(t - .42, 0, None); s = (1, -1)[i % 2]; return np.stack((-.45 * q * q, .12 * s * q, -(PUSH * t + .5 * FALL * t * t)), -1), 7. * np.sin(q * 2.6) * np.exp(-q * .35), 3. * s * np.sin(q * 1.9)


def root_body(k):
    n = len(k['t']); O = np.zeros(n); root = about(rot('z', k['yaw'] * D2), np.zeros(3), np.stack((k['x'], k['y'], O), -1)); c = CG if k['gear'][0] > .5 or k['gear'][-1] > .5 else np.array((0., 0., 3.0)); return root @ about(rot('y', -k['pitch'] * D2) @ rot('x', -k['lean'] * D2), c, np.stack((O, O, k['z']), -1))


FOLD, FINF, FINAX = 60., 123., (.990557, 0., .137154)      # как в b1b/scripts/bmsl.py: угол складывания крыльев, киля и ось киля
def missile(P, T=4.):
    """Отдельная ракета сразу после сброса: сначала встаёт киль (0,58–0,90 с), затем раскрываются крылья (0,70–1,25 с), нос опускается и поднимается. Путь и высоту даёт игра (B1BFlight.lua). P: положение деталей с раскрытыми крыльями."""
    t = np.arange(int(T * FPSC) + 1) / FPSC; o = np.zeros(len(t)); p = 7 * np.sin(np.clip(t - .42, 0, 9) * 2.6) * np.exp(-np.clip(t - .42, 0, 9) * .35) * (1 - smooth((t - 1.2) / 1.2)) + 12 * (smooth((t - .9) / .9) - smooth((t - 2.2) / 1.6)) * -1; Z = np.zeros(3); F = lambda r: about(r, Z, np.zeros((len(t), 3))); B = F(rot('y', p * D2) @ rot('x', 3 * np.sin(t * 1.9) * (1 - smooth((t - 1.4) / 1.4)) * D2)); A = {'Missile_Body': B @ P['Missile_Body']}
    for n, s in (('Missile_Wing_L', 1), ('Missile_Wing_R', -1)): f = 1 - ramp(t, .70 + .05 * (s < 0), 1.20 + .05 * (s < 0), .35); A[n] = B @ P[n] @ F(rot('z', s * FOLD * f * D2))
    a = -FINF * D2 * (1 - ramp(t, .58, .90, .35)); u = np.array(FINAX); K_ = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); R = np.tile(np.eye(4), (len(t), 1, 1)); R[:, :3, :3] += np.sin(a)[:, None, None] * K_ + (1 - np.cos(a))[:, None, None] * (K_ @ K_); A['Missile_Fin'] = B @ P['Missile_Fin'] @ R
    return A


HOLD = 2.3      # столько секунд ракета видна в клипе после сброса
def matrices(k, rig):
    U, ix = np.unique(np.round(np.column_stack([k[q] for q in KEYS]), 6), axis=0, return_inverse=True); ix = ix.ravel(); F = [rig.at(dict(zip(KEYS, u))) for u in U]; W = root_body(k); A = {o: W @ np.stack([f[o] for f in F])[ix] for o in rig.T}
    for t0, b, j in k['drop']:
        o = f'Msl_{b}{j}'; i0 = int(round(t0 * FPSC)); m = (k['t'] >= t0) & (k['t'] < t0 + HOLD); d, p, r = fall(k['t'][m] - t0, j + b); X = A[o][i0]; c = X[:3, 3]; Q = rot('y', p * D2) @ rot('x', r * D2); H = np.zeros((m.sum(), 4, 4)); H[:, 3, 3] = 1; H[:, :3, :3] = Q[:, :3, :3] @ X[:3, :3]; H[:, :3, 3] = c + d; A[o][m] = H
    return A


def bake():
    rig = Rig(); np.savez(os.path.join(C.OUT, 'b1_rest.npz'), **rig.P)
    for n in NAMES: k, i = get(n); A = matrices(k, rig); np.savez(os.path.join(C.OUT, f'b1_{n}.npz'), **{'M:' + o: m.astype(np.float32) for o, m in A.items()}); print('b1', n, len(k['t']), 'кадров', flush=True)


load, rest = C.load, C.rest


def check():
    P = rest(); rig = Rig(); bad = 0; Z = ('MainWheel_L1', 'MainWheel_L2', 'MainWheel_R1', 'MainWheel_R2', 'NoseWheel')
    for nm in NAMES:
        k, info = get(nm); A = load(nm); t = k['t']; free = {f'Msl_{b}{j}' for _, b, j in k['drop']}; rnd = [o for o in P if 'Wheel' not in o and o not in free]; acc = max((np.abs(np.diff(A[o][:, :3, 3], 2, axis=0)).max() * FPSC ** 2, o) for o in rnd)
        S = rig.at(START.get(nm, PARK)); E = rig.at(END.get(nm, PARK)); W0 = root_body(blank(.1, START.get(nm, PARK)))[0]; pe = root_body(k)[-1]; e0 = max(np.abs(A[o][0] - S[o]).max() for o in rnd) if nm not in ('idle', 'taxi_loop', 'flight', 'flight_fast', 'landing') else 0.; e1 = max(np.abs(np.linalg.inv(pe) @ A[o][-1] - E[o])[:3].max() for o in rnd) if nm not in ('idle', 'taxi_loop', 'flight', 'flight_fast') else 0.
        loop = max(np.abs(A[o][0] - A[o][-1]).max() for o in rnd + list(Z[:4])) if info['loop'] else 0.; on = k['gear'] > .99; fl = 0.
        if nm in ('idle', 'taxi_loop', 'taxi_left', 'taxi_right', 'brake_stop'): fl = max(np.abs(A[o][:, 2, 3] - (RN if o == 'NoseWheel' else RM)).max() for o in Z)
        if nm == 'takeoff': m = t < TO['rot'] - .3; fl = max(np.abs(A[o][m, 2, 3] - (RN if o == 'NoseWheel' else RM)).max() for o in Z); m = t < TO['off'] - .4; fl = max(fl, max(np.abs(A[o][m, 2, 3] - RM).max() for o in Z[:4]))
        if nm == 'landing': m = t > LD['down'] + 3.; fl = max(np.abs(A[o][m, 2, 3] - RM).max() for o in Z[:4]); m = t > LD['nose'] + 3.6; fl = max(fl, np.abs(A['NoseWheel'][m, 2, 3] - RN).max())
        slip = 0.
        if nm.startswith('taxi_') and nm != 'taxi_loop' or nm == 'brake_stop':
            h = np.radians(k['yaw']); h = (h[1:] + h[:-1]) / 2
            for o, q in (('Bogie_L', 'wL'), ('Bogie_R', 'wR')): d = np.diff(A[o][:, :2, 3], axis=0); slip = max(slip, np.abs(d[:, 0] * np.cos(h) + d[:, 1] * np.sin(h) - np.diff(k[q])).max() * 1000)
        ok = e0 < 2e-3 and e1 < 2e-3 and loop < 1e-3 and fl < .02 and slip < 3 and acc[0] < 30; bad += not ok; print('ОК ' if ok else 'НЕТ', f'{nm:16s}{t[-1]:6.2f} с  ускорение до {acc[0]:.1f} м/с² ({acc[1]})  края {e0 * 1000:.1f}/{e1 * 1000:.1f} мм  шов {loop * 1000:.2f} мм  колёса от земли до {fl * 1000:.0f} мм  проскальзывание {slip:.1f} мм', flush=True)
    return bad


if __name__ == '__main__': bake() if sys.argv[1:] == ['bake'] else sys.exit(bool(check()))
