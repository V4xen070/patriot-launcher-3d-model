"""GLB на каждый клип, одна анимация на файл: python export_glb.py [tractor]  ->  anim/glb/<клип>.glb
Детали лежат плоским списком под узлом Root, у каждой своя дорожка (30 к/с), имена и материалы как в исходной модели. Текстуры не вложены: они уже есть в models/*.glb.
Клипы *_real не выгружаются: это те же движения в 15 (развёртывание) и 4 (азимут) раза медленнее, числа в timeline.json."""
import bpy, sys, os, json, struct, math
import numpy as np
from common import *
TR = 'tractor' in sys.argv; SRC = os.path.join(CACHE, 'Tractor_Anim.blend' if TR else 'Patriot_Anim.blend'); OUT = os.path.join(ANIM, 'glb'); os.makedirs(OUT, exist_ok=True)


def quats(M):
    """Матрицы n×3×3 -> кватернионы xyzw без скачков знака."""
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


def geometry(path):
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action: o.animation_data.action = None
    for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_image_format='NONE', export_animations=False, export_morph=True, export_morph_normal=False, export_yup=False, export_apply=False)
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:28 + n + struct.unpack('<I', b[20 + n:24 + n])[0]]


def write(name, J0, B0, A, hoses, fps=30.):
    J = json.loads(json.dumps(J0)); B = bytearray(B0); B += b'\0' * (-len(B) % 4); N = {n.get('extras', {}).get('name', n['name']): i for i, n in enumerate(J['nodes'])}; S, C = [], []; t = np.arange(len(hoses)) / fps
    def acc(a, ty):
        a = np.ascontiguousarray(a, np.float32); J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes)); B.extend(a.tobytes()); d = dict(bufferView=len(J['bufferViews']) - 1, componentType=5126, count=len(a), type=ty)
        if ty == 'SCALAR': d.update(min=[float(a.min())], max=[float(a.max())])
        J['accessors'].append(d); return len(J['accessors']) - 1
    for o, M in A.items():
        i = N[o]; nd = J['nodes'][i]; [nd.pop(k, None) for k in ('matrix', 'translation', 'rotation', 'scale')]; sc = np.linalg.norm(M[:, :3, :3], axis=1); P, Q = M[:, :3, 3], quats(M[:, :3, :3] / sc[:, None]); nd.update(translation=P[0].tolist(), rotation=Q[0].tolist(), scale=sc[0].tolist())
        for v, path, ty, tol in ((P, 'translation', 'VEC3', 2e-4), (Q, 'rotation', 'VEC4', 5e-5), (sc, 'scale', 'VEC3', 1e-3)):
            k = thin(t, v, tol)
            if len(k) > 1: S.append(dict(input=acc(t[k], 'SCALAR'), output=acc(v[k], ty), interpolation='LINEAR')); C.append(dict(sampler=len(S) - 1, target=dict(node=i, path=path)))
    if 'Hoses' in N and np.ptp(hoses) > 1e-4: S.append(dict(input=acc(t, 'SCALAR'), output=acc(hoses, 'SCALAR'), interpolation='LINEAR')); C.append(dict(sampler=len(S) - 1, target=dict(node=N['Hoses'], path='weights')))
    elif 'Hoses' in N: J['nodes'][N['Hoses']]['weights'] = [float(hoses[0])]
    J['nodes'].append(dict(name='Root', rotation=[-math.sqrt(.5), 0, 0, math.sqrt(.5)], children=J['scenes'][0]['nodes'])); J['scenes'][0]['nodes'] = [len(J['nodes']) - 1]; J['scenes'][0]['name'] = name; J['animations'] = [dict(name=name, samplers=S, channels=C)]; J['buffers'][0]['byteLength'] = len(B); j = json.dumps(J, ensure_ascii=False, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); p = os.path.join(OUT, name + '.glb')
    open(p, 'wb').write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(j) + len(B), len(j), 0x4E4F534A) + j + struct.pack('<II', len(B), 0x004E4942) + bytes(B)); print(f'{name:22s} {len(C):4d} дорожек  {len(t) / fps:.2f} с  {os.path.getsize(p) / 1e6:.1f} МБ', flush=True)


if __name__ == '__main__':
    import bake_clips
    bpy.ops.wm.open_mainfile(filepath=SRC); names = [a.name for a in bpy.data.actions if a.name.startswith('tractor_')] if TR else ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'deploy_game', 'stow_game', 'azimuth_left_game', 'azimuth_right_game', 'track_target', 'idle']; T = {}
    for n in names:
        bake_clips.assign(n); sc = bpy.context.scene; O = [o for o in sc.objects if o.type == 'MESH' and o.name != 'Ground']; L, h = {o.name: [] for o in O}, []
        for f in range(sc.frame_start, sc.frame_end + 1):
            sc.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); [L[o.name].append(np.array(o.evaluated_get(d).matrix_world)) for o in O]; hs = bpy.data.objects.get('Hoses'); h.append(hs.evaluated_get(d).data.shape_keys.key_blocks['Deployed'].value if hs else 0.)
        T[n] = ({k: np.array(v) for k, v in L.items()}, np.array(h))
    J, B = geometry(os.path.join(CACHE, '_geo.glb'))
    for n, (A, h) in T.items(): write(n, J, B, A, h)
