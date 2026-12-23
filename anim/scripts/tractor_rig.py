"""Те же колёса и рулевое для отдельного тягача: python tractor_rig.py  ->  cache/Tractor_Anim.blend
Клипы: tractor_drive_loop, tractor_steer (руль влево-вправо на месте), tractor_turn_left/right, tractor_brake_stop. Источник models/Tractor_HEMTT.blend не меняется."""
import bpy, os, math
import numpy as np
from common import *
import clips, rig
from rig import empty, attach, curve_driver, ackermann, WHEEL_Y
SRC = os.path.join(os.path.dirname(SRC_BLEND), 'Tractor_HEMTT.blend'); DY = 4.323; OUT = os.path.join(CACHE, 'Tractor_Anim.blend')


def steer_clip():
    k = clips.blank(5.); t = k['t']; s = clips.smooth; k['steer'] = 20 * (s((t - .3) / 1.1) - 2 * s((t - 1.7) / 1.7) + s((t - 3.6) / 1.1)); return k, dict(loop=True)


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=SRC); sc = bpy.context.scene; sc.view_layers[0].update(); O = [o for o in sc.objects if o.type == 'MESH' and o.name != 'Ground']; ref = {o.name: o.matrix_world.copy() for o in O}; R = rig.REAR + DY
    drive = empty('CTRL_Drive', (0, R, 0), None, 2.2, 'ARROWS'); steer = empty('CTRL_Steer', (0, WHEEL_Y[1] + DY - 1.6, .63), drive, .7, 'SINGLE_ARROW'); lights = empty('CTRL_Lights', (0, R, 4.5), drive, .3)
    for q in ('headlights', 'markers', 'brake'): lights[q] = 0.
    for o in O:
        if not o.name.startswith(('Wheel_', 'Hub_')): attach(o, drive, ref[o.name])
    for i in range(1, 9):
        c = ref[f'Wheel_{i:02d}'].translation; par = drive
        if i <= 4: s = empty(f'STEER_{i:02d}', c, drive, .5); xs = np.radians(np.linspace(-30, 30, 121)); curve_driver(s, 'rotation_euler', 2, steer, 'rot_Z', xs, [ackermann(a, R - c.y, c.x) for a in xs]); par = s
        r = empty(f'ROLL_{i:02d}', c, par, .35); [attach(bpy.data.objects[n], r, ref[n]) for n in (f'Wheel_{i:02d}', f'Hub_{i:02d}')]
    for i in (13, 14): [attach(bpy.data.objects[n], drive, ref[n]) for n in (f'Wheel_{i}_spare', f'Hub_{i}')]
    bpy.data.objects.remove(bpy.data.objects['Tractor_Root']); sc.view_layers[0].update(); d = max((bpy.data.objects[n].matrix_world.translation - M.translation).length for n, M in ref.items()); print('деталей', len(ref), 'сдвиг от исходника %.4f мм' % (d * 1000))
    import bake_clips as B; ch = B.channels
    def channels(k):      # только то, что есть у тягача, со сдвигом нуля
        return [(o, p, i, v + DY if (o, p, i) == ('CTRL_Drive', 'location', 1) else v) for o, p, i, v in ch(k) if o in bpy.data.objects]
    B.channels = channels; g = clips.get
    def get(n): return steer_clip() if n == 'tractor_steer' else g(n.replace('tractor_', 'drive_') if n != 'tractor_brake_stop' and not n.startswith('tractor_drive') else n.replace('tractor_', ''))
    B.clips.get = get
    for n in ('tractor_drive_loop', 'tractor_steer', 'tractor_turn_left', 'tractor_turn_right', 'tractor_brake_stop'): print(n, B.bake(n)[1])
    B.assign('tractor_steer'); sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print(os.path.getsize(OUT) // 2 ** 20, 'MB')
    for f in (1, 43, 100):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); print(f, [round(math.degrees(bpy.data.objects[f'STEER_{i:02d}'].evaluated_get(dg).matrix_world.to_euler().z), 1) for i in range(1, 5)])
