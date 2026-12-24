"""GLB на каждый клип радара, одна анимация на файл: python export_radar.py  ->  anim/radar/glb/<клип>.glb
Устроены как у пусковой: плоский список деталей под узлом Root, у каждой своя дорожка 30 к/с, имена и материалы как в модели. Текстуры не вложены, они лежат в models/Radar_MPQ53_*.glb."""
import bpy
from common_radar import *
import bake_radar as BR, export_glb as X
X.OUT = os.path.join(OUTR, 'glb'); os.makedirs(X.OUT, exist_ok=True)
NAMES = ['drive_loop', 'drive_turn_left', 'drive_turn_right', 'brake_stop', 'deploy_game', 'stow_game', 'azimuth_left_game', 'azimuth_right_game', 'track_target']

if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=RIGR); T = {}; sc = bpy.context.scene; O = [o for o in sc.objects if o.type == 'MESH']
    for n in sys.argv[1:] or NAMES:
        BR.assign(n); L = {o.name: [] for o in O}
        for f in range(sc.frame_start, sc.frame_end + 1): sc.frame_set(f); d = bpy.context.evaluated_depsgraph_get(); [L[o.name].append(np.array(o.evaluated_get(d).matrix_world)) for o in O]
        T[n] = {k: np.array(v) for k, v in L.items()}
    for m, src in (('Radar_Trailer_Stoplights', 'M_radar_trl_b'), ('Radar_Trailer_Markers', 'M_radar_trl_b')): bpy.data.objects[m].data.materials[0] = bpy.data.materials[src]      # в GLB материалы исходные
    J, B = X.geometry(os.path.join(RC, '_geo.glb'))
    for n, A in T.items(): X.write(n, J, B, A, np.zeros(len(next(iter(A.values())))))
