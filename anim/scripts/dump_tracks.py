"""Дорожки клипов: python dump_tracks.py rig | <клип...>
rig: cache/web/rig.glb (меши рига без текстур, шланги с формой Deployed). Клип: cache/web/<клип>.bin, мировые матрицы всех мешей по кадрам."""
import bpy, sys, os, json
import numpy as np
from common import *
import clips
from bake_clips import assign, RIG
WEB = os.path.join(CACHE, 'web'); os.makedirs(WEB, exist_ok=True)


def dump(name):
    k, meta = clips.get(name); assign(name); sc = bpy.context.scene; O = sorted((o for o in sc.objects if o.type == 'MESH'), key=lambda o: o.name); N = len(k['t']); st = max(1, round(N / 900)); F_ = list(range(0, N, st)); A = np.empty((len(F_), len(O), 16), np.float32); H = []
    for j, i in enumerate(F_):
        sc.frame_set(i + 1); d = bpy.context.evaluated_depsgraph_get()
        for q, o in enumerate(O): A[j, q] = np.array(o.evaluated_get(d).matrix_world).T.ravel()
        H.append(float(bpy.data.objects['Hoses'].evaluated_get(d).data.shape_keys.key_blocks['Deployed'].value if bpy.data.objects['Hoses'].evaluated_get(d).data.shape_keys else np.interp(k['elev'][i], (0, clips.ELEV), (0, 1))))
    A.tofile(os.path.join(WEB, name + '.bin')); json.dump(dict(names=[o.name for o in O], frames=len(F_), step=st, fps=30, hoses=H, head=k['head'][F_].tolist(), mark=k['mark'][F_].tolist(), brake=k['brake'][F_].tolist(), x=k['x'][F_].tolist(), y=k['y'][F_].tolist(), yaw=k['yaw'][F_].tolist(), meta=meta), open(os.path.join(WEB, name + '.json'), 'w')); print(name, A.shape, flush=True)


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=RIG)
    if sys.argv[1] == 'rig':
        from rig import set_pose
        for o in bpy.data.objects:
            if o.animation_data and o.animation_data.action: o.animation_data.action = None
        for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
        bpy.ops.export_scene.gltf(filepath=os.path.join(WEB, 'rig.glb'), use_selection=True, export_image_format='NONE', export_animations=False, export_morph=True, export_morph_normal=False, export_yup=False, export_apply=False); print('rig.glb', os.path.getsize(os.path.join(WEB, 'rig.glb')) // 1024, 'KB', [m.name for m in bpy.data.materials])
    else:
        for n in sys.argv[1:]: dump(n)
