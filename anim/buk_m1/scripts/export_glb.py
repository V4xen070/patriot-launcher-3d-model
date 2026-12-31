"""Все клипы одним файлом GLB: облегчённая модель с текстурами, гусеницы на костях (одно звено = одна кость).
python export_glb.py <link.npz>  ->  <машина>_anim.glb и фазы гусениц <машина>_track_phases.glb. link.npz: одно звено, оси и развёртка модели."""
from clips_buk import *
LK = np.load(sys.argv[1]) if NL else None; PH = 4; NAME = os.path.basename(CFG['glb']).replace('_lite.glb', '')
OUT = os.path.join(ROOT, 'anim', os.path.basename(os.path.abspath(VEH)))


class Bin:
    def __init__(s): s.b = bytearray(); s.v = []; s.a = []
    def view(s, data, target=None):
        s.b += b'\0' * (-len(s.b) % 4); v = dict(buffer=0, byteOffset=len(s.b), byteLength=len(data)); s.b += data
        if target: v['target'] = target
        s.v.append(v); return len(s.v) - 1
    def acc(s, a, typ, ct, target=None, norm=False, mm=False):
        a = np.ascontiguousarray(a); q = dict(bufferView=s.view(a.tobytes(), target), componentType=ct, count=len(a), type=typ)
        if norm: q['normalized'] = True
        if mm: f = a.reshape(len(a), -1); q['min'], q['max'] = [x.item() for x in f.min(0)], [x.item() for x in f.max(0)]
        s.a.append(q); return len(s.a) - 1


def quat(M):
    """Матрицы (n,3,3) -> кватернионы x, y, z, w без скачков знака"""
    from scipy.spatial.transform import Rotation as R
    q = R.from_matrix(M).as_quat(); s = np.where((q[1:] * q[:-1]).sum(1) < 0, -1., 1.); q[1:] *= np.cumprod(s)[:, None]; return q


def track(side, dist, skin):
    """Гусеница целиком: звенья на своих местах при ходе dist"""
    M = link_m(side, dist); p = np.einsum('nij,vj->nvi', M[:, :3, :3], LK['p']) + M[:, None, :3, 3]; n = np.einsum('nij,vj->nvi', M[:, :3, :3], LK['n']); nv = len(LK['p']); f = (LK['f'].astype(np.uint32)[None] + (np.arange(NL) * nv)[:, None, None]).reshape(-1)
    j = np.zeros((NL * nv, 4), np.uint8); j[:, 0] = np.repeat(np.arange(NL), nv); w = np.zeros_like(j); w[:, 0] = 255; return p.reshape(-1, 3), n.reshape(-1, 3), np.tile(LK['uv'], (NL, 1)), f, j if skin else None, w


Y3 = YUP[:3, :3]; yv = lambda a: (np.asarray(a) @ Y3.T).astype(np.float32)
def add_track(B, side, dist, skin):
    p, n, uv, f, j, w = track(side, dist, skin); at = dict(POSITION=B.acc(yv(p), 'VEC3', 5126, 34962, mm=True), NORMAL=B.acc(yv(n / np.linalg.norm(n, axis=1, keepdims=True)), 'VEC3', 5126, 34962), TEXCOORD_0=B.acc(np.c_[uv[:, 0], 1 - uv[:, 1]].astype(np.float32), 'VEC2', 5126, 34962))
    if skin: at.update(JOINTS_0=B.acc(j, 'VEC4', 5121, 34962), WEIGHTS_0=B.acc(w, 'VEC4', 5121, 34962, True))
    return dict(attributes=at, indices=B.acc(f.astype(np.uint16), 'SCALAR', 5123, 34963)), len(f) // 3


def disc(B, pts, r, d, m=20):
    """Стекло фонаря: круг, который зажигается поверх модели"""
    v, f = [], []
    for c in pts:
        k = len(v); v.append(c); v += [(c[0] + r * math.cos(2 * math.pi * i / m), c[1], c[2] + r * math.sin(2 * math.pi * i / m)) for i in range(m)]; f += [(k, k + 1 + (i + 1) % m, k + 1 + i) if d < 0 else (k, k + 1 + i, k + 1 + (i + 1) % m) for i in range(m)]
    f = np.array(f); v = np.array(v, float); nn = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]); f = f if nn[1] * d > 0 else f[:, ::-1]; return dict(attributes=dict(POSITION=B.acc(yv(v), 'VEC3', 5126, 34962, mm=True), NORMAL=B.acc(yv(np.tile((0, d, 0), (len(v), 1))), 'VEC3', 5126, 34962)), indices=B.acc(f.reshape(-1).astype(np.uint16), 'SCALAR', 5123, 34963))


def base(B, tex=True):
    """Копия модели без старых гусениц: только нужные данные"""
    g = json.loads(json.dumps(G)); C = dict(5120, ) if False else {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16); done = {}
    def cp(i):
        if i not in done: a = dict(g['accessors'][i]); v = G['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); L = a['count'] * C[a['componentType']] * NC[a['type']]; a['bufferView'] = B.view(bytes(BIN[o:o + L]), v.get('target')); a.pop('byteOffset', None); B.a.append(a); done[i] = len(B.a) - 1
        return done[i]
    for m in g['meshes']:
        if '_Track_' in m['name']: continue
        for p in m['primitives']: p['attributes'] = {k: cp(v) for k, v in p['attributes'].items()}; p['indices'] = cp(p['indices'])
    for im in g['images']:
        v = G['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0); x = bytes(BIN[o:o + v['byteLength']])
        if CFG.get('orm_q') and im['name'].endswith('ORM'):      # карта шероховатости и металла чуть плотнее, чтобы файл с клипами был меньше 20 МБ
            import io; from PIL import Image; b = io.BytesIO(); Image.open(io.BytesIO(x)).save(b, 'JPEG', quality=CFG['orm_q'], subsampling=2); x = b.getvalue()
        if CFG.get('nrm_q') and im['name'].endswith('Normal'):      # то же с рельефом, цвет без прореживания
            import io; from PIL import Image; b = io.BytesIO(); Image.open(io.BytesIO(x)).save(b, 'JPEG', quality=CFG['nrm_q'], subsampling=0); x = b.getvalue()
        im['bufferView'] = B.view(x)
    g['asset']['generator'] = 'export_glb.py'; return g


def write(g, B, p):
    g['accessors'], g['bufferViews'], g['buffers'] = B.a, B.v, [dict(byteLength=len(B.b))]; j = json.dumps(g, separators=(',', ':'), ensure_ascii=False).encode(); j += b' ' * (-len(j) % 4); b = bytes(B.b) + b'\0' * (-len(B.b) % 4)
    open(p, 'wb').write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(j) + 8 + len(b)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(b), b'BIN\0') + b); print(os.path.basename(p), round(os.path.getsize(p) / 1e6, 2), 'МБ')


def track_mat(): return next((i for i, m in enumerate(G['materials']) if m['name'] == CFG.get('track_material')), 0)      # у машины с несколькими наборами текстур гусеница берёт свой


def build():
    B = Bin(); g = base(B); N = g['nodes']; root = NODES[PRE + 'Root']; g['skins'] = []; nm = {n['name']: i for i, n in enumerate(N)}; J = {}
    def add(name, M=np.eye(4), parent=root, **k):
        m = YUP @ M @ ZUP; n = dict(name=name, **k); t = m[:3, 3]; q = quat(m[None, :3, :3])[0]
        if np.abs(t).max() > 1e-9: n['translation'] = [round(float(v), 6) for v in t]
        if abs(q[3]) < 1 - 1e-12: n['rotation'] = [float(v) for v in q]
        N.append(n); i = len(N) - 1; N[parent].setdefault('children', []).append(i); nm[name] = i; return i
    nt = 0
    for s in 'LR' if NL else '':
        pr, nt = add_track(B, s, 0., True); g['meshes'][next(i for i, m in enumerate(g['meshes']) if m['name'] == f'{PRE}Track_{s}')]['primitives'] = [dict(pr, material=track_mat())]; h = add(f'{PRE}Links_{s}'); M = link_m(s, 0.); J[s] = [add(f'{PRE}Link_{s}_{i:03d}', M[i], h) for i in range(NL)]
        ib = np.stack([(np.linalg.inv(YUP @ m @ ZUP)).T.ravel() for m in M]).astype(np.float32); g['skins'].append(dict(name=f'{PRE}Track_{s}', inverseBindMatrices=B.acc(ib, 'MAT4', 5126), joints=J[s], skeleton=h)); N[nm[f'{PRE}Track_{s}']]['skin'] = len(g['skins']) - 1
    if not g['skins']: del g['skins']
    L = CFG['lamps']; Z = (1e-4,) * 3
    for n, pts, r, d, col in (('LampsRed', L['red'], L['red_r'], 1, (1, .05, .03)), ('LampsHead', L['head'], L['head_r'], -1, (1, .94, .80))):
        if not pts: continue
        g['materials'].append(dict(name=PRE + n, pbrMetallicRoughness=dict(baseColorFactor=[*col, 1], metallicFactor=0, roughnessFactor=.4), emissiveFactor=list(col))); g['meshes'].append(dict(name=PRE + n, primitives=[dict(disc(B, pts, r, d), material=len(g['materials']) - 1)])); N[add(PRE + n, mesh=len(g['meshes']) - 1)]['scale'] = list(Z)
    g['animations'] = []; rep = []
    for cn, (fn, lp) in CLIPS.items():
        k = fn(); n = len(k['t']); W = [local(at(k, i)) for i in range(n)]; ta = B.acc(k['t'].astype(np.float32), 'SCALAR', 5126, mm=True); one = B.acc(np.zeros(1, np.float32), 'SCALAR', 5126, mm=True); A = dict(name=cn, channels=[], samplers=[])
        def ch(node, path, v, rest):
            v = np.asarray(v); d = np.abs(v - v[0]).max(); eps = 2e-6
            if d < eps and np.abs(v[0] - rest).max() < 2e-5: return
            still = d < eps; v = v[:1] if still else v; a = B.acc(np.round(v * 32767).astype(np.int16), 'VEC4', 5122, norm=True) if path == 'rotation' else B.acc(v.astype(np.float32), 'VEC3', 5126)
            A['samplers'].append(dict(input=one if still else ta, output=a, interpolation='LINEAR')); A['channels'].append(dict(sampler=len(A['samplers']) - 1, target=dict(node=node, path=path)))
        def put(node, M):
            M = np.einsum('ij,njk,kl->nil', YUP, M, ZUP); r = N[node]; z = np.linalg.norm(M[:, :3, :3], axis=1)
            if np.abs(z - 1).max() > 1e-4: M = M.copy(); M[:, :3, :3] /= z[:, None]; ch(node, 'scale', z, np.ones(3))      # деталь растёт: крылья ракеты после вылета
            q0 = np.array(r.get('rotation', (0, 0, 0, 1.))); q = quat(M[:, :3, :3]); q = q if q[0] @ q0 > 0 else -q; ch(node, 'translation', M[:, :3, 3], np.array(r.get('translation', (0, 0, 0)))); ch(node, 'rotation', q, q0)
        for x in W[0]: put(nm[x], np.stack([w[x] for w in W]))
        for s, d in (('L', k['dl']), ('R', k['dr'])):
            if np.abs(d).max() < 1e-9: continue
            # звено едет по пути само, без перескоков: место i-го пальца это место соседа, когда пройден целый шаг
            q = np.floor(d / PITCH).astype(int); F = np.stack([link_m(s, v) for v in d]); I = (np.arange(NL)[None] - q[:, None]) % NL
            for i in range(NL): put(J[s][i], F[np.arange(n), I[:, i]])
        for a, c in (('LampsRed', 'red'), ('LampsHead', 'head')):
            if k[c].max() > 0 and PRE + a in nm: ch(nm[PRE + a], 'scale', np.repeat(np.maximum(k[c], 1e-4)[:, None] ** .5, 3, 1), 9.)
        g['animations'].append(A); rep.append((cn, n, len(A['channels'])))
    write(g, B, os.path.join(OUT, NAME + '_anim.glb')); print('клипов', len(rep), 'треугольников в гусенице', nt)


def phases():
    """Гусеницы россыпью: PH положений внутри одного шага. В игре видно одно из них, остальные скрыты"""
    B = Bin(); g = dict(asset=dict(version='2.0', generator='export_glb.py'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[dict(name=G['materials'][track_mat()]['name'], pbrMetallicRoughness=dict(baseColorFactor=[.16, .14, .12, 1], metallicFactor=.5, roughnessFactor=.6))])
    for s in 'LR':
        for i in range(PH): pr, nt = add_track(B, s, PITCH * i / PH, False); n = f'{PRE}Track_{s}_{i}'; g['meshes'].append(dict(name=n, primitives=[dict(pr, material=0)])); g['nodes'].append(dict(name=n, mesh=len(g['meshes']) - 1)); g['scenes'][0]['nodes'].append(len(g['nodes']) - 1)
    write(g, B, os.path.join(OUT, NAME + '_track_phases.glb'))


if __name__ == '__main__':
    build()
    if NL: phases()
