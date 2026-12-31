"""Бук: общие вещи для анимаций. Перёд машины -Y, левый борт +X, вверх +Z, метры, градусы, 30 кадров в секунду.
Что где вращается, описано в vehicle.json, сами детали берутся из облегчённой модели (папка lite)."""
import os, sys, json, math, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); VEH = os.environ.get('VEH') or os.path.join(HERE, '..'); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CFG = json.load(open(os.path.join(VEH, 'vehicle.json'))); CFG['glb'] = os.environ.get('VEH_GLB') or CFG['glb']; PRE = CFG['prefix']; FPS = 30
def own(*p): f = os.path.join(VEH, *p); return f if os.path.exists(f) else os.path.join(HERE, *p)      # свой файл машины, а если его нет, то общий
CACHE = os.environ.get('BUK_CACHE') or os.path.join(ROOT, 'anim', '_cache', os.path.basename(os.path.abspath(VEH))); os.makedirs(CACHE, exist_ok=True)


def glb_read(p):
    d = open(p, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; return json.loads(d[20:20 + n]), bytearray(d[20 + n + 8:])


def T(v): m = np.eye(4); m[:3, 3] = v; return m
def rot(ax, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); m = np.eye(4); i, j = {'X': (1, 2), 'Y': (2, 0), 'Z': (0, 1)}[ax]; m[i, i] = m[j, j] = c; m[i, j] = -s; m[j, i] = s; return m
def quat_m(q):
    x, y, z, w = q; m = np.eye(4); m[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]; return m


# glTF хранит оси Y вверх: (x, y, z) модели = (x, z, -y) файла
YUP = np.array(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)), float); ZUP = YUP.T
G, BIN = glb_read(os.path.join(ROOT, CFG['glb'])); NODES = {n['name']: i for i, n in enumerate(G['nodes'])}
def _loc(n): return T(n.get('translation', (0, 0, 0))) @ quat_m(n.get('rotation', (0, 0, 0, 1))) @ np.diag([*n.get('scale', (1, 1, 1)), 1.])
PARENT = {G['nodes'][c]['name']: n['name'] for n in G['nodes'] for c in n.get('children', [])}
REST = {n['name']: ZUP @ _loc(n) @ YUP for n in G['nodes']}      # покой = походное положение, в осях родителя
NAMES = [n['name'] for n in G['nodes'] if 'mesh' in n or n['name'] == PRE + 'Root']
def _box(n): c = G['accessors'][G['meshes'][n['mesh']]['primitives'][0]['attributes']['POSITION']]; q = np.array((c['min'], c['max']), float) @ YUP[:3, :3]; return q.min(0), q.max(0)
BOX = {n['name']: _box(n) for n in G['nodes'] if 'mesh' in n}      # габарит детали в её осях
_tab = {k: np.array(v['pins']) for k, v in CFG.get('track', {}).items()}; PITCH = CFG.get('pitch', 1.); NL = CFG.get('links', 0)      # у неподвижных установок гусениц нет
HOOK = []      # свои правила движения машины: функции (каналы, положения деталей), добавляются из clips_own.py


def links(side, dist):
    """Пальцы звеньев на пути, dist: сколько прошла гусеница, м, вперёд плюс. Звенья одинаковые, поэтому хватает хода внутри одного шага. -> (N,3): y, z, наклон, рад"""
    t = _tab[side]; K = len(t) - 1; f = (dist / PITCH) % 1. * K; i = min(int(f), K - 1); p = t[i] + (t[i + 1] - t[i]) * (f - i); d = np.roll(p, -1, 0) - p
    return np.c_[p, np.arctan2(d[:, 1], d[:, 0])]


def link_m(side, dist):
    if not NL: return np.zeros((0, 4, 4))
    p = links(side, dist); c, s = np.cos(p[:, 2]), np.sin(p[:, 2]); m = np.zeros((len(p), 4, 4)); m[:, 0, 0] = m[:, 3, 3] = 1; m[:, 1, 1] = c; m[:, 1, 2] = -s; m[:, 2, 1] = s; m[:, 2, 2] = c; m[:, 0, 3] = CFG['track'][side]['x']; m[:, 1, 3] = p[:, 0]; m[:, 2, 3] = p[:, 1]; return m


TAB = {k: (v['chan'], v['lo'], v['step'], np.array(v['m'])) for k, v in CFG.get('tables', {}).items()}      # детали, которые ходят по таблице: канал, начало, шаг, матрицы
def tab(k, c):
    ch, lo, st, m = TAB[k]; x = min(max((c[ch] - lo) / st, 0.), len(m) - 1); i = min(int(x), len(m) - 2); o = np.eye(4); o[:3] = m[i] + (m[i + 1] - m[i]) * (x - i); q, r = np.linalg.qr(o[:3, :3]); o[:3, :3] = q * np.sign(np.diag(r)); return o
LIFT = np.array(CFG['lift']['table']) if 'lift' in CFG else None
def lift(k, el): i = min(int(el), len(LIFT) - 2); a, b = LIFT[i, k], LIFT[i + 1, k]; m = np.eye(4); m[:3] = a + (b - a) * (el - i); q, r = np.linalg.qr(m[:3, :3]); m[:3, :3] = q * np.sign(np.diag(r)); return m


def local(c):
    """Положение каждой подвижной детали в осях родителя. c: значения каналов на один момент (см. clips_buk.py)"""
    o = {PRE + 'Root': T((c['x'], c['y'], 0)) @ rot('Z', c['yaw'])}; R = CFG.get('roll', {})
    for n in NAMES:
        s = n[len(PRE):]; k = s.split('_')[0]
        if k in R: a = math.degrees((c['dl'] if s.split('_')[1][0] == 'L' else c['dr']) / R[k] * c.get('k_' + k, 1.)); M = REST[n].copy(); M[:3, :3] = rot('X', a)[:3, :3] @ M[:3, :3]; o[n] = M
    def turn(n, ax, a): o[PRE + n] = REST[PRE + n] @ rot(ax, a)
    if PRE + CFG['turret'].get('part', 'Turret') in REST: turn(CFG['turret'].get('part', 'Turret'), 'Z', c['az'] - CFG['turret']['travel'])
    if PRE + 'Launcher' in REST: turn('Launcher', 'X', -c['el'])
    for k in TAB: o[PRE + k] = tab(k, c)
    for k, v in CFG.get('spins', {}).items(): turn(k, v['axis'], v['sign'] * c[v['chan']])      # детали, которые крутятся без остановки
    if PRE + 'Mast' in REST: turn('Mast', CFG['mast']['axis'], CFG['mast']['sign'] * CFG['mast']['up'] * c['mast'])
    if PRE + 'TravelPost' in REST: turn('TravelPost', CFG['post']['axis'], CFG['post']['sign'] * CFG['post']['down'] * c['post'])
    if LIFT is not None:
        for k in range(LIFT.shape[1]): o[f'{PRE}Lift_{k}'] = lift(k, c['el'])
    for i in range(1, 9):
        n = f'{PRE}Missile_{i}'
        if n in REST: o[n] = REST[n] @ T((0, -float(c['m'][i - 1]), 0))
    for f in HOOK: f(c, o)
    return o


def world(c):
    """Все детали в осях мира"""
    L = local(c); W = {}
    def w(n):
        if n not in W: M = L.get(n, REST[n]); p = PARENT.get(n); W[n] = w(p) @ M if p else M
        return W[n]
    for n in NAMES: w(n)
    return W
