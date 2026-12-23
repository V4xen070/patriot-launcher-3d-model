"""Клипы из clips.py -> отдельные Actions рига: python bake_clips.py [клипы...]  ->  cache/Patriot_Anim.blend"""
import bpy, sys, os, math, time
import numpy as np
from common import *
import clips

RIG = os.path.join(CACHE, 'Patriot_Anim.blend')


def channels(k):
    """(объект, путь, индекс, значения) для всех ведущих пустышек."""
    r = np.radians; o = [('CTRL_Drive', 'location', 0, k['x']), ('CTRL_Drive', 'location', 1, k['y'] + clips.REAR), ('CTRL_Drive', 'rotation_euler', 2, r(k['yaw'])), ('CTRL_Steer', 'rotation_euler', 2, r(k['steer'])), ('CTRL_Hitch', 'rotation_euler', 2, r(k['hitch'])),
        ('CTRL_Azimuth', 'rotation_euler', 2, r(k['az'])), ('CTRL_Elevation', 'rotation_euler', 0, -r(k['elev'])), ('CTRL_Mast', 'rotation_euler', 0, -r(k['mast']))]
    o += [(f'CTRL_Outrigger_{t}', '["deploy"]', 0, k['out'][:, i]) for i, t in enumerate(('FL', 'FR', 'RL', 'RR'))] + [(f'ROLL_{i + 1:02d}', 'rotation_euler', 0, k['roll'][:, i]) for i in range(12)]
    g = k.get('gen', np.zeros((len(k['t']), 3))); o += [('CTRL_Genset', 'location', 0, g[:, 0]), ('CTRL_Genset', 'location', 2, 1.94 + g[:, 1]), ('CTRL_Genset', 'rotation_euler', 0, r(g[:, 2]))]
    return o + [('CTRL_Lights', f'["{p}"]', 0, k[q]) for p, q in (('headlights', 'head'), ('markers', 'mark'), ('brake', 'brake'))]


def bake(name):
    k, meta = clips.get(name); n = len(k['t']); old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name); act.use_fake_user = True; st = act.layers.new('Base').strips.new(type='KEYFRAME'); slots = {}; fr = np.arange(1, n + 1, dtype=np.float32)
    for ob, path, idx, val in channels(k):
        if ob not in slots: slots[ob] = act.slots.new('OBJECT', ob)
        const = np.ptp(val) < 1e-9; x, y = (fr[:1], val[:1]) if const else (fr, val); fc = st.channelbag(slots[ob], ensure=True).fcurves.new(path, index=idx); fc.keyframe_points.add(len(x)); fc.keyframe_points.foreach_set('co', np.column_stack((x, y)).astype(np.float32).ravel()); fc.keyframe_points.foreach_set('interpolation', np.full(len(x), 1, np.int32)); fc.update()
    act.use_frame_range = True; act.frame_start, act.frame_end = 1, n; act.use_cyclic = bool(meta.get('loop')); return act, n


def assign(name):
    act = bpy.data.actions[name]
    for s in act.slots:
        o = bpy.data.objects[s.name_display]; ad = o.animation_data or o.animation_data_create(); ad.action = act; ad.action_slot = s
    sc = bpy.context.scene; sc.render.fps = 30; sc.frame_start, sc.frame_end = int(act.frame_start), int(act.frame_end)


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=RIG); t0 = time.time()
    for n in sys.argv[1:] or clips.NAMES: a, k = bake(n); print(f'{n:17s} {k:5d} кадров, каналов {len(channels(clips.get(n)[0]))}', flush=True)
    assign('drive_turn_left'); bpy.context.scene.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=RIG, compress=True); print('saved', round(time.time() - t0), 's')
