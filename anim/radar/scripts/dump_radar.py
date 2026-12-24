"""Дорожки клипов для web/render.mjs: python dump_radar.py rig | <клип...>  ->  cache/radar/web/"""
import bpy, json
from common_radar import *
import clips_radar as clips
from bake_radar import assign
WEB = os.path.join(RC, 'web'); os.makedirs(WEB, exist_ok=True)


def dump(name):
    k, meta = clips.get(name); assign(name); sc = bpy.context.scene; O = sorted((o for o in sc.objects if o.type == 'MESH'), key=lambda o: o.name); N = len(k['t']); A = np.empty((N, len(O), 16), np.float32)
    for i in range(N):
        sc.frame_set(i + 1); d = bpy.context.evaluated_depsgraph_get()
        for q, o in enumerate(O): A[i, q] = np.array(o.evaluated_get(d).matrix_world).T.ravel()
    A.tofile(os.path.join(WEB, name + '.bin')); json.dump(dict(names=[o.name for o in O], frames=N, step=1, fps=30, meta=meta, **{q: k[q].tolist() for q in ('head', 'mark', 'brake', 'x', 'y', 'yaw')}), open(os.path.join(WEB, name + '.json'), 'w')); print(name, A.shape, flush=True)


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=RIGR)
    if sys.argv[1] == 'rig':
        for o in bpy.data.objects:
            if o.animation_data and o.animation_data.action: o.animation_data.action = None
        for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
        p = os.path.join(WEB, 'rig.glb'); bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_image_format='NONE', export_animations=False, export_yup=False, export_apply=False); print('rig.glb', os.path.getsize(p) // 1024, 'KB')
    else:
        for n in sys.argv[1:]: dump(n)
