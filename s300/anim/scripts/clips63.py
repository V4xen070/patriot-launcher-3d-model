"""Движение 5Н63С: матрицы всех деталей по кадрам, 30 к/с. python clips63.py poses | (без аргументов: проверка крайних поз и плавности).
Шасси то же, что у 5П85С, поэтому езда берётся из clips300. Шарниры антенны, подкосов и мачты те же, что в s300/scripts/n63.py.
Поворот станции 12°/с снят с видео (docs/S300_REFERENCES.md). Темп подъёма антенны и мачты на видео не найден: он игровой."""
import sys
from clips300 import *
import clips300 as C3

XC = .18; PIV = np.array((1.83, 0., 3.606)); UP = 58.; FT, TP = np.array((.10, 1.47, 3.395)), np.array((2.33, 1.475, -.055)); SF, ST = np.array((-1.82, 1.34, 3.465)), np.array((.82, 1.43, -.045))
NEST = (3.47, 3.54, 3.62, 3.70, 3.70); MAST = ['Mast_1', 'Mast_2', 'Mast_3', 'Mast_4', 'Mast_Whip']; MZ = (4.66, 5.92, 7.21, 8.59, 8.59); LIDS = ['Lid_1', 'Lid_2']; SLEW = 12.
TURN = ['Radar_Cabin', 'Radar_Array', 'Feed', 'Duct_L', 'Duct_R'] + [f'{a}_{s}' for a in ('Strut', 'Strut_Rod1', 'Strut_Rod2', 'Stay_Post', 'Stay_Bar') for s in 'LR']
EPS = 1e-3      # спрятанная деталь сжата в точку: в игре вместо этого прозрачность


def still(T, on=0.):
    """on 0: походное положение, 1: боевое."""
    k = blank(T); n = len(k['t']); [k.__setitem__(a, np.full(n, float(on))) for a in ('ant', 'mast', 'lid', 'feed', 'crown', 'steps', 'duct')]; k['out'][:] = on; k['az'] = np.zeros(n); return k


def clip_deploy_game():
    k = still(10.); t = k['t']
    for i, a in enumerate((.3, .3, .8, .8)): k['out'][:, i] = ramp(t, a, a + 1.4)
    k['steps'] = smooth((t - .2) / .35); k['duct'] = smooth((t - 1.9) / .35); k['lid'] = smooth((t - 1.2) / .7); k['ant'] = ramp(t, 2.2, 6.0); k['feed'] = ramp(t, 4.6, 6.2); k['crown'] = smooth((t - 5.7) / .35); k['mast'] = ramp(t, 6.1, 9.3); return k, dict(loop=False)


def clip_stow_game():
    k = clip_deploy_game()[0]; [k.__setitem__(a, k[a][::-1].copy()) for a in ('out', 'steps', 'duct', 'lid', 'ant', 'feed', 'crown', 'mast')]; return k, dict(loop=False, note='deploy_game в обратную сторону')


def slew(t, a, d, w=SLEW, r=.6):
    """Поворот на d градусов: разгон r с, ровные w °/с, торможение r с."""
    T = abs(d) / w + r; u = np.clip(t - a, 0, T); s = np.where(u < r, u * u / (2 * r), np.where(u < T - r, u - r / 2, T - r - (T - u) ** 2 / (2 * r))); return math.copysign(w, d) * s


def turn90(sign): k = still(90 / SLEW + .6 + .8, 1); k['az'] = slew(k['t'], .4, sign * 90.); return k, dict(loop=False, speed=SLEW)
def clip_turn_left(): return turn90(1)
def clip_turn_right(): return turn90(-1)


def clip_search():
    """Петля: антенна водит по сектору ±45°."""
    a = 90 / SLEW + .6; k = still(round(2 * (a + .4) * FPSC) / FPSC, 1); t = k['t']; k['az'] = -45 + slew(t, .2, 90.) + slew(t, .6 + a, -90.); return k, dict(loop=True, speed=SLEW)


def clip_idle(): k = C3.clip_idle()[0]; q = still(4., 1); [q.__setitem__(a, k[a]) for a in ('z', 'pitch', 'lean')]; return q, dict(loop=True)


def road(n): k, m = C3.get(n); q = still(k['t'][-1]); q.update(k); return q, m


NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'deploy_game', 'stow_game', 'turn_left', 'turn_right', 'search', 'idle']
def get(n): return globals()['clip_' + n]() if 'clip_' + n in OWN else road(n)
OWN = ['clip_deploy_game', 'clip_stow_game', 'clip_turn_left', 'clip_turn_right', 'clip_search', 'clip_idle']


def aim(d):
    """Наименьший поворот оси Z в направление d."""
    d = d / np.linalg.norm(d, axis=1, keepdims=True); x, y, z = d.T; q = 1 / (1 + z); return np.stack((1 - x * x * q, -x * y * q, x, -x * y * q, 1 - y * y * q, y, -x, -y, z), -1).reshape(-1, 3, 3)


def put(R, p): M = np.zeros((len(R), 4, 4)); M[:, 3, 3] = 1; M[:, :3, :3] = R; M[:, :3, 3] = p; return M


def matrices(k, P):
    n = len(k['t']); D2 = math.pi / 180; I = np.repeat(np.eye(3)[None], n, 0); root = about(rot('z', k['yaw'] * D2), np.zeros(3), np.stack((k['x'], k['y'], np.zeros(n)), -1)); body = about(rot('y', k['pitch'] * D2) @ rot('x', k['lean'] * D2), CG, np.stack((np.zeros(n), np.zeros(n), k['z']), -1)); G = wheel_steer(k.get('curv', np.zeros(n)))
    al = k['ant'] * UP * D2; RA = rot('y', al); on = lambda v: np.einsum('nij,j->ni', RA, np.asarray(v, float)) + PIV; B = dict(Radar_Array=put(RA, np.repeat(PIV[None], n, 0)))
    for s, q in ((1, 'L'), (-1, 'R')):
        f = np.array((XC + FT[0], s * FT[1], FT[2])); v = on((-TP[0], s * TP[1], TP[2])) - f; L = np.linalg.norm(v, axis=1); d = v / L[:, None]; Q = aim(v); b2 = L - .88; b1 = np.maximum(b2, 0) * .5; B['Strut_' + q] = put(Q, np.repeat(f[None], n, 0)); B['Strut_Rod1_' + q] = put(Q, f + d * b1[:, None]); B['Strut_Rod2_' + q] = put(Q, f + d * b2[:, None])
        a = np.array((XC + SF[0], s * SF[1], SF[2])); e = on((-ST[0], s * ST[1], ST[2])); r, bar = .455, 3.07; D = e - a; l = np.hypot(D[:, 0], D[:, 2]); g = np.arctan2(D[:, 2], D[:, 0]) + np.arccos(np.clip((r * r + l * l - bar * bar) / (2 * r * l), -1, 1)); h = a + np.stack((r * np.cos(g), np.zeros(n), r * np.sin(g)), -1); w = e - h
        B['Stay_Post_' + q] = put(rot('y', math.pi / 2 - g), np.repeat(a[None], n, 0)); B['Stay_Bar_' + q] = put(rot('y', -np.arctan2(w[:, 2], w[:, 0])), h)
    RT = about(rot('z', k['az'] * D2), np.array((XC, 0., 0.))); A = {}; hide = dict(Mast_Whip=k['crown'], Steps=k['steps'], Duct_L=1 - k['duct'], Duct_R=1 - k['duct'])
    for o, M in P.items():
        L = np.repeat(M[None], n, 0)
        if o in WHEELS: j = WHEELS.index(o); c = M[:3, 3]; A[o] = root @ about(rot('z', G[:, j]) @ rot('y', k['roll'][:, j]), c) @ L; continue
        if o in B: L = B[o]
        elif o == 'Feed': L[:, 2, 3] += .80 * k['feed']
        elif o in MAST: i = MAST.index(o); L[:, 2, 3] = NEST[i] + (MZ[i] - NEST[i]) * k['mast']
        elif o in LIDS: L = put(rot('x', 118 * D2 * k['lid']), L[:, :3, 3])
        elif o in JACKS: L[:, 2, 3] -= JACK * k['out'][:, JACKS.index(o)]
        if o in hide: L = L.copy(); L[:, :3, :3] *= (EPS + (1 - EPS) * hide[o])[:, None, None]
        A[o] = root @ body @ (RT @ L if o in TURN else L)
    return A


def poses():
    import bpy
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'models', '5N63S_Roblox.blend')); J = {}
    for s in ('Travel', 'Deployed'): sc = bpy.data.scenes[s]; sc.view_layers[0].update(); J[s] = {o.name.split('.')[0]: [list(r) for r in o.matrix_world] for o in sc.objects if o.type == 'MESH'}; J[s + '_hidden'] = [o.name.split('.')[0] for o in sc.objects if o.hide_render]
    for s, q in (('Travel', 'Deployed'), ('Deployed', 'Travel')): [J[s].__setitem__(o, J[q][o]) for o in J[s + '_hidden']]      # у выключенных деталей матрица в файле пустая
    json.dump(J, open(os.path.join(CACHE, 'poses63.json'), 'w')); print({k: len(v) for k, v in J.items()}, J['Travel_hidden'], J['Deployed_hidden'])


if __name__ == '__main__' and sys.argv[1:] == ['poses']: poses()
elif __name__ == '__main__':
    J = json.load(open(os.path.join(CACHE, 'poses63.json'))); P, Q = [{o: np.array(m) for o, m in J[s].items()} for s in ('Travel', 'Deployed')]; bad = 0
    for nm, pose, hid, i in (('deploy_game', P, J['Travel_hidden'], 0), ('deploy_game', Q, J['Deployed_hidden'], -1), ('stow_game', Q, J['Deployed_hidden'], 0), ('stow_game', P, J['Travel_hidden'], -1), ('idle', Q, J['Deployed_hidden'], 0)):
        A = matrices(get(nm)[0], P); e = max((float(np.abs(A[o][i] - pose[o])[:3].max()) * 1000, o) for o in P if o not in hid); gone = max(np.linalg.norm(A[o][i][:3, 0]) for o in hid); bad += e[0] > 2 or gone > .01; print(f'{nm:12s} кадр {i:3d}: до {e[0]:.3f} мм или тысячных поворота, хуже всех {e[1]}; спрятанные детали {gone:.3f}')
    for nm in NAMES:
        k, info = get(nm); A = matrices(k, P); jump = max((np.abs(np.diff(A[o][:, :3, 3], 2, axis=0)).max() * FPSC ** 2, o) for o in P if o not in WHEELS); loop = max(np.abs(A[o][0] - A[o][-1]).max() for o in P if o not in WHEELS) if info['loop'] else 0; w = np.abs(np.diff(k['az'])).max() * FPSC; print(f'{nm:18s} {k["t"][-1]:6.2f} с  наибольшее ускорение {jump[0]:.1f} м/с² ({jump[1]})  шов цикла {loop * 1000:.2f} мм  поворот до {w:.1f}°/с'); bad += loop > .001 or jump[0] > 12
    print('ОК' if not bad else 'ЕСТЬ ОШИБКИ'); sys.exit(bool(bad))
