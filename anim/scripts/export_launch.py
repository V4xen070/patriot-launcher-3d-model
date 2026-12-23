"""Ракета и крышки для игры: python export_launch.py
anim/glb/launch_1..4.glb, launch_pair.glb: ракета и крупные куски крышек с движением, координаты установки в боевом положении при азимуте 0.
anim/roblox/launch_assets.glb: те же детали, вскрытый контейнер, клочья и камни с текстурами, каждая в своём нуле, без анимации."""
import bpy, os, json, struct, sys
import numpy as np
from common import *
import launch_anim as LA, export_glb as X
FPS = 60.; DUR = 6.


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


def tracks(shots):
    """{имя: матрицы} на DUR секунд после последнего пуска. shots = [(контейнер, момент, суффикс)]"""
    n = int((DUR + max(t for _, t, _ in shots)) * FPS) + 1; A = {}
    for can, t0, suf in shots:
        for a in LA.build(can, DUR + 1.):
            if a['kind'] not in ('missile', 'petal', 'free') or a['mesh'].startswith(('Chip', 'Rock')): continue
            t = np.clip(np.arange(n) / FPS - t0, 0, (DUR if a['kind'] != 'missile' else 2.)); i = np.round(t * LA.HZ).astype(int); M = np.tile(np.eye(4), (n, 1, 1)); M[:, :3, :3] = q_mat(a['Q'][i].astype(float)); M[:, :3, 3] = a['P'][i]; A[a['mesh'] + suf] = M
    return A, n


if __name__ == '__main__':
    names = [str(n) for n in np.load(os.path.join(CACHE, 'geo.npz'))['names'] if str(n).startswith(('Cover_P', 'RearCover_P', 'Missile'))]
    load(names); J, B = X.geometry(os.path.join(CACHE, '_geo.glb'))
    for c in (1, 2, 3, 4): A, n = tracks([(c, 0., '')]); X.write(f'launch_{c}', J, B, A, np.zeros(n), FPS); lo = np.min([m[0, :3, 3] for k, m in A.items() if k.startswith('Cover')], 0); print('   крышка до пуска, центр', np.round(np.mean([m[0, :3, 3] for k, m in A.items() if k.startswith('Cover')], 0), 2))
    for o in [o for o in bpy.data.objects if o.type == 'MESH']: q = bpy.data.objects.new(o.name + '_2', o.data); bpy.context.scene.collection.objects.link(q)
    J, B = X.geometry(os.path.join(CACHE, '_geo.glb')); A, n = tracks([(1, 0., ''), (4, 3.7, '_2')]); X.write('launch_pair', J, B, A, np.zeros(n), FPS)
    load(); os.makedirs(os.path.join(ANIM, 'roblox'), exist_ok=True); p = os.path.join(ANIM, 'roblox', 'launch_assets.glb')
    for im in bpy.data.images:
        if im.size[0] > 2048: im.scale(2048, 2048 * im.size[1] // im.size[0])
    for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
    bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_image_format='JPEG', export_image_quality=88, export_animations=False); print(p, round(os.path.getsize(p) / 1e6, 1), 'МБ')
