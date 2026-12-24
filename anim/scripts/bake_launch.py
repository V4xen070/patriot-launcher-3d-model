"""Итоговый anim/Patriot_Anim.blend: риг, все клипы движения и пуски launch_<контейнер>, launch_pair отдельными Action. python bake_launch.py
Детали пуска лежат в коллекции Launch, вторая ракета для launch_pair в Launch_second. Обе выключены, чтобы не мешать клипам движения. Привязаны к CTRL_Azimuth: пуск работает при любом повороте пусковой."""
import bpy, os, shutil
import numpy as np
from mathutils import Matrix
from common import *
import export_launch as E, export_glb as X, bake_clips
OUT = os.path.join(ANIM, 'Patriot_Anim.blend')

if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=os.path.join(CACHE, 'Patriot_Anim.blend')); sc = bpy.context.scene
    with bpy.data.libraries.load(os.path.join(CACHE, 'Launch_Assets.blend')) as (a, b): b.objects = [n for n in a.objects if n.startswith(('Cover_P', 'RearCover_P', 'Missile', 'Block_', 'Canister_', 'Cover_Rim', 'RearCover_Rim'))]
    col = bpy.data.collections.new('Launch'); sc.collection.children.link(col); col2 = bpy.data.collections.new('Launch_second'); sc.collection.children.link(col2); az = bpy.data.objects['CTRL_Azimuth']; I = Matrix.Translation(az['rest']).inverted(); obs = {}
    for o in list(b.objects):
        col.objects.link(o); o.parent = az; o.matrix_parent_inverse = I; o.rotation_mode = 'QUATERNION'; obs[o.name] = o
    E.blocks(obs, col)
    for o in [o for k, o in obs.items() if k.startswith(E.MOVE)]: q = o.copy(); q.name = o.name + '_2'; col2.objects.link(q); obs[q.name] = q
    def bake(name, shots):
        A, n = E.tracks(shots); act = bpy.data.actions.new(name); act.use_fake_user = True; st = act.layers.new('Base').strips.new(type='KEYFRAME'); t = np.arange(n) / E.FPS
        for k, M in A.items():
            sl = act.slots.new('OBJECT', k); cb = st.channelbag(sl, ensure=True); q = X.quats(M[:, :3, :3])[:, [3, 0, 1, 2]]
            for path, v, tol in (('location', M[:, :3, 3], 2e-4), ('rotation_quaternion', q, 5e-5)):
                key = X.thin(t, v, tol)
                for i in range(v.shape[1]): fc = cb.fcurves.new(path, index=i); fc.keyframe_points.add(len(key)); fc.keyframe_points.foreach_set('co', np.column_stack((t[key] * 30 + 1, v[key, i])).astype(np.float32).ravel()); fc.keyframe_points.foreach_set('interpolation', np.full(len(key), 1, np.int32)); fc.update()
        act.use_frame_range = True; act.frame_start, act.frame_end = 1, t[-1] * 30 + 1; return act
    for c in E.SHOTS[::-1]: act = bake(f'launch_{c}', [(c, 0., '')])
    bake('launch_pair', [(E.PAIR[0], 0., ''), (E.PAIR[1], E.GAP, '_2')])
    for s in act.slots: o = obs[s.name_display]; ad = o.animation_data_create(); ad.action = act; ad.action_slot = s
    R = E.LA.CANR; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = E.LA.BLOCKS[1] if PAC3 else E.LA.CANS[1]
    for k in ('Canister_Open', 'Canister_Tube', 'Cover_Rim', 'RearCover_Rim'):
        if k in obs: obs[k].matrix_basis = Matrix(M.tolist())
    for k in ('Launch', 'Launch_second'): sc.view_layers[0].layer_collection.children[k].exclude = True
    bake_clips.assign('deploy_game'); sc.frame_set(1); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print(len(bpy.data.actions), 'Action:', sorted(a.name for a in bpy.data.actions), round(os.path.getsize(OUT) / 1e6, 1), 'МБ')
    shutil.copy(os.path.join(CACHE, 'Tractor_Anim.blend'), os.path.join(ANIM, 'Tractor_Anim.blend'))
