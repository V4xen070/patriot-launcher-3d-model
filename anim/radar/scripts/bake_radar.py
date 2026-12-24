"""Клипы из clips_radar.py -> отдельные Actions рига: python bake_radar.py [клипы...]  ->  cache/radar/Radar_Anim.blend"""
import bpy, time
from common_radar import *
import clips_radar as clips, bake_clips as B


def channels(k):
    r = np.radians; o = [('CTRL_Drive', 'location', 0, k['x']), ('CTRL_Drive', 'location', 1, k['y'] + REAR), ('CTRL_Drive', 'rotation_euler', 2, r(k['yaw'])), ('CTRL_Steer', 'rotation_euler', 2, r(k['steer'])), ('CTRL_Hitch', 'rotation_euler', 2, r(k['hitch'])), ('CTRL_Azimuth', 'rotation_euler', 2, r(k['az'])), ('CTRL_Elevation', 'rotation_euler', 0, r(k['elev']))]
    o += [(f'CTRL_Outrigger_{t}', '["deploy"]', 0, k['out'][:, i]) for i, t in enumerate(OUTS)] + [(f'ROLL_{w[0]}', 'rotation_euler', 0, k['roll'][:, i]) for i, w in enumerate(WHEELS)]
    return o + [('CTRL_Lights', f'["{p}"]', 0, k[q]) for p, q in (('headlights', 'head'), ('markers', 'mark'), ('brake', 'brake'))]


B.clips, B.channels, B.RIG = clips, channels, RIGR; bake, assign = B.bake, B.assign
if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=RIGR); t0 = time.time()
    for n in sys.argv[1:] or clips.NAMES: a, k = bake(n); print(f'{n:18s} {k:5d} кадров', flush=True)
    assign('deploy_game'); bpy.context.scene.frame_set(1); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=RIGR, compress=True); print('saved', round(time.time() - t0), 's')
