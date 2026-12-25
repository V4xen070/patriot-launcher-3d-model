"""GLB на каждый клип, одна анимация на файл: python export_reload.py <pac2|pac3>  ->  glb/<вид>_<клип>.glb
Устроены как у пусковой и радара: плоский список деталей под узлом Root, у каждой своя дорожка 30 к/с, имена как в лёгкой модели M985. Текстуры не вложены.
<вид>_full.glb: обе машины целиком. Остальные файлы: только то, что движется, и восемь контейнеров.
Детали, которых сейчас нет в кадре (вторые кабели и шланги, траверса и лестницы в походном виде), сжаты в точку: масштаб 0,001, переключение ступенькой."""
import sys, os, json, math, struct, numpy as np, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import clips_reload as C
CA = os.environ.get('RELOAD_CACHE', os.path.join(HERE, '..', 'cache')); OUT = os.environ.get('RELOAD_OUT', os.path.join(HERE, '..')); TINY = 1e-3


def quats(M):
    from scipy.spatial.transform import Rotation as R
    q = R.from_matrix(M).as_quat()
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0: q[i] *= -1
    return q


def thin(t, v, tol):
    """Убирает ключи, которые и так лежат на прямой между соседями."""
    keep = [0]; n = len(t)
    if np.abs(v - v[0]).max() < tol: return np.array([0])
    i = 0
    while i < n - 1:
        j = min(i + 30, n - 1)
        while j > i + 1:
            k = ((t[i + 1:j] - t[i]) / (t[j] - t[i]))[:, None]
            if np.abs(v[i] * (1 - k) + v[j] * k - v[i + 1:j]).max() < tol: break
            j -= 1 if j - i < 6 else (j - i) // 3
        keep.append(j); i = j
    return np.array(keep)


def trs(M):
    """Матрицы детали по кадрам -> место, поворот, размер, видимость. Пока детали нет, место и поворот берутся с ближайшего кадра, где она есть."""
    sc = np.linalg.norm(M[:, :3, :3], axis=1); on = sc.max(1) > 1e-4; i = np.arange(len(M))
    if not on.any(): on = np.zeros(len(M), bool); return M[:, :3, 3], np.tile((0., 0, 0, 1), (len(M), 1)), np.ones((len(M), 3)), on
    j = np.maximum.accumulate(np.where(on, i, -1)); f = np.argmax(on); j = np.where(j < 0, f, j); return M[j, :3, 3], quats(M[j, :3, :3] / sc[j][:, None]), sc[j], on


def geometry(path, O):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in O]
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_image_format='NONE', export_animations=False, export_yup=False, export_apply=False); b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; os.remove(path); return json.loads(b[20:20 + n]), b[28 + n:28 + n + struct.unpack('<I', b[20 + n:24 + n])[0]]


def write(name, J0, B0, A, fps=30.):
    J = json.loads(json.dumps(J0)); B = bytearray(B0); B += b'\0' * (-len(B) % 4); N = {n.get('extras', {}).get('name', n['name']): i for i, n in enumerate(J['nodes'])}; S, K = [], []; L = len(next(iter(A.values()))); t = np.arange(L) / fps
    def acc(a, ty):
        a = np.ascontiguousarray(a, np.float32); J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes)); B.extend(a.tobytes()); d = dict(bufferView=len(J['bufferViews']) - 1, componentType=5126, count=len(a), type=ty)
        if ty == 'SCALAR': d.update(min=[float(a.min())], max=[float(a.max())])
        J['accessors'].append(d); return len(J['accessors']) - 1
    def key(i, path, x, v, ty, mode='LINEAR'): S.append(dict(input=acc(t[x], 'SCALAR'), output=acc(v[x], ty), interpolation=mode)); K.append(dict(sampler=len(S) - 1, target=dict(node=i, path=path)))
    for o, M in A.items():
        i = N[o]; nd = J['nodes'][i]; [nd.pop(k, None) for k in ('matrix', 'translation', 'rotation', 'scale')]; P, Q, Z, on = trs(M.astype(float)); Z = np.where(on[:, None], Z, TINY); nd.update(translation=P[0].tolist(), rotation=Q[0].tolist(), scale=Z[0].tolist())
        for v, path, ty, tol in ((P, 'translation', 'VEC3', 2e-4), (Q, 'rotation', 'VEC4', 5e-5)):
            k = thin(t, v, tol)
            if len(k) > 1: key(i, path, k, v, ty)
        if on.any() and not on.all(): k = np.r_[0, np.nonzero(np.diff(on.astype(int)))[0] + 1]; key(i, 'scale', k, Z, 'VEC3', 'STEP')      # появляется и исчезает сразу
        elif np.ptp(Z, axis=0).max() > 1e-4: key(i, 'scale', thin(t, Z, 2e-4), Z, 'VEC3')      # трос меняет длину
    J['nodes'].append(dict(name='Root', rotation=[-math.sqrt(.5), 0, 0, math.sqrt(.5)], children=J['scenes'][0]['nodes'])); J['scenes'][0]['nodes'] = [len(J['nodes']) - 1]; J['scenes'][0]['name'] = name; J['animations'] = [dict(name=name, samplers=S, channels=K)]; J['buffers'][0]['byteLength'] = len(B); j = json.dumps(J, ensure_ascii=False, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); os.makedirs(os.path.join(OUT, 'glb'), exist_ok=True); p = os.path.join(OUT, 'glb', name + '.glb')
    open(p, 'wb').write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(j) + len(B), len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + bytes(B)); print(f'{name:16s} деталей {len(A):3d}, дорожек {len(K):3d}, {t[-1]:.2f} с, {os.path.getsize(p) / 1e6:.1f} МБ', flush=True)


def flat():
    sc = bpy.context.scene; O = [o for o in sc.objects if o.type == 'MESH']
    for o in O: M = o.matrix_world.copy(); o.parent = None; o.matrix_world = M; o.hide_render = o.hide_viewport = False; o.hide_set(False)
    for o in list(sc.objects):
        if o.type != 'MESH': bpy.data.objects.remove(o)
    for o in O:
        for s in o.material_slots:
            m = s.material; b = m and m.name[-4:-3] == '.' and bpy.data.materials.get(m.name[:-4])
            if b: s.link = 'DATA'; s.material = b
    return O


if __name__ == '__main__':
    kind = sys.argv[1]; bpy.ops.wm.open_mainfile(filepath=os.path.join(CA, f'{kind}_lite.blend')); O = flat(); Z = np.load(os.path.join(CA, f'{kind}_lite.npz'), allow_pickle=True); M = Z['M']; names = [str(n) for n in Z['names']]; k = C.full(kind); R = C.ranges(k); assert set(names) == {o.name for o in O}
    move = [n for i, n in enumerate(names) if np.ptp(M[:, i], axis=0).max() > 1e-4 or n.startswith(('Old_', 'New_'))]; print(kind, 'движутся', len(move), 'из', len(names)); lost = [n for n in names if not np.abs(M[:, names.index(n), :3, :3]).max() > 0]; print('никогда не видны', lost)
    J, B = geometry(os.path.join(CA, f'_{kind}_a.glb'), O); write(f'{kind}_full', J, B, {n: M[:, i] for i, n in enumerate(names)}); J, B = geometry(os.path.join(CA, f'_{kind}_m.glb'), [o for o in O if o.name in move])
    for c, (a, b) in R.items():
        if c != 'full': write(f'{kind}_{c}', J, B, {n: M[a:b + 1, names.index(n)] for n in move})
