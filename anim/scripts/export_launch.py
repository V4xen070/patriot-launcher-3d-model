"""Ракета и крышки для игры: python export_launch.py
anim/glb/launch_<контейнер>.glb, launch_pair.glb: ракета и крупные куски крышек с движением, координаты установки в боевом положении при азимуте 0.
anim/roblox/launch_assets.glb: те же детали, вскрытый контейнер, клочья и камни с текстурами, каждая в своём нуле, без анимации."""
import bpy, os, json, struct, sys
import numpy as np
from common import *
import launch_anim as LA, export_glb as X
FPS = 60.; DUR = 6.
MOVE = ('Cover_P', 'RearCover_P', 'Missile', 'Block_')      # что улетает и имеет свою дорожку
SHOTS = [b * 10 + k for b in (1, 2, 3, 4) for k in (1, 2, 3, 4)] if PAC3 else [1, 2, 3, 4]; PAIR = (31, 42) if PAC3 else (1, 4); GAP = 3.7


def q_mat(q):      # wxyz -> матрицы
    w, x, y, z = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0); return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1), np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1), np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def load(names=None):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(CACHE, 'Launch_Assets.blend')); O = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in O:
        if o.name not in bpy.context.scene.collection.all_objects: bpy.context.scene.collection.objects.link(o)
        o.parent = None; o.matrix_world = o.matrix_world.Identity(4)
    for o in O:
        if names and o.name not in names: bpy.data.objects.remove(o)
    return O


def blocks(obs, col):
    """PAC-3: восемь одинаковых колодок, каждой свой объект и своя дорожка."""
    if 'Block_1' in obs:
        for i in range(2, 9): q = obs['Block_1'].copy(); q.name = f'Block_{i}'; col.objects.link(q); obs[q.name] = q


def tracks(shots):
    """{имя: матрицы} на DUR секунд после последнего пуска. shots = [(контейнер, момент, суффикс)]"""
    n = int((DUR + max(t for _, t, _ in shots)) * FPS) + 1; A = {}
    for can, t0, suf in shots:
        nb_ = 0
        for a in LA.build(can, DUR + 1.):
            if a['kind'] not in ('missile', 'petal', 'free') or a['mesh'].startswith(('Chip', 'Rock')): continue
            t = np.clip(np.arange(n) / FPS - t0, 0, (DUR if a['kind'] != 'missile' else 2.)); i = np.round(t * LA.HZ).astype(int); M = np.tile(np.eye(4), (n, 1, 1)); M[:, :3, :3] = q_mat(a['Q'][i].astype(float)); M[:, :3, 3] = a['P'][i]; nm = a['mesh']
            if nm == 'Block_1': nb_ += 1; nm = f'Block_{nb_}'
            A[nm + suf] = M
    return A, n


if __name__ == '__main__':
    names = [str(n) for n in np.load(os.path.join(CACHE, 'geo.npz'))['names'] if str(n).startswith(MOVE)]; col = lambda: bpy.context.scene.collection
    def geo(ks):      # у PAC-3 с трубой улетают только её две крышки, остальные в файл не кладём
        load([n for n in names if not (PAC3 and 'Cover_Piece' in n) or int(n[-2:]) in ks]); blocks({o.name: o for o in bpy.data.objects}, col())
        return [o for o in bpy.data.objects if o.type == 'MESH']
    for k in ((1, 2, 3, 4) if PAC3 else (0,)):
        geo((k,)); J, B = X.geometry(os.path.join(CACHE, '_geo.glb'))
        for c in [c for c in SHOTS if not PAC3 or c % 10 == k]: A, n = tracks([(c, 0., '')]); assert len(A) == len(J['nodes']), (len(A), len(J['nodes'])); X.write(f'launch_{c}', J, B, A, np.zeros(n), FPS); print('   крышка до пуска, центр', np.round(np.mean([m[0, :3, 3] for q, m in A.items() if q.startswith('Cover')], 0), 2))
    O = geo([c % 10 for c in PAIR]); A, n = tracks([(PAIR[0], 0., ''), (PAIR[1], GAP, '_2')])
    for o in O:
        q = bpy.data.objects.new(o.name + '_2', o.data); col().objects.link(q)
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in A]: bpy.data.objects.remove(o)
    J, B = X.geometry(os.path.join(CACHE, '_geo.glb')); assert len(A) == len(J['nodes']), (len(A), len(J['nodes'])); X.write('launch_pair', J, B, A, np.zeros(n), FPS)
    load(); os.makedirs(os.path.join(ANIM, 'roblox'), exist_ok=True); p = os.path.join(ANIM, 'roblox', 'launch_assets.glb')
    for im in bpy.data.images:
        if im.size[0] > 2048: im.scale(2048, 2048 * im.size[1] // im.size[0])
    for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
    bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_image_format='JPEG', export_image_quality=88, export_animations=False); print(p, round(os.path.getsize(p) / 1e6, 1), 'МБ')
