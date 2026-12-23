"""Автопроверка рига и клипов: python check_anim.py [клипы...]  ->  таблица и cache/check_anim.json
Крайние позы, земля, качение колёс, новые пересечения, рывки, замкнутость петель, целость исходных мешей."""
import bpy, sys, os, json, math, hashlib, time
import numpy as np
from mathutils.bvhtree import BVHTree
from scipy.spatial import ConvexHull
from common import *
import clips
from bake_clips import assign, RIG

GROUPS = {'пусковая': ('Launcher', 'Canister', 'Turntable', 'Cyl_', 'Mast'), 'опоры': ('Out_',), 'тягач': ('Cab', 'Tractor', 'Wheel_01', 'Wheel_02', 'Wheel_03', 'Wheel_04', 'Wheel_05', 'Wheel_06', 'Wheel_07', 'Wheel_08', 'Wheel_13', 'Wheel_14'), 'прицеп': ('Trailer', 'Genset', 'Wheel_09', 'Wheel_10', 'Wheel_11', 'Wheel_12')}
grp = lambda n: next((g for g, p in GROUPS.items() if n.startswith(p)), None)


def sig(me):
    h = hashlib.sha256()
    for a, d, t in ((me.vertices, 'co', 3), (me.loops, 'vertex_index', 1), (me.polygons, 'loop_total', 1), (me.polygons, 'material_index', 1)): b = np.empty(len(a) * t, np.float32 if t == 3 else np.int32); a.foreach_get(d, b); h.update(b.tobytes())
    for u in me.uv_layers: b = np.empty(len(u.data) * 2, np.float32); u.data.foreach_get('uv', b); h.update(b.tobytes())
    return h.hexdigest()[:16] + '|' + ','.join(m.name if m else '-' for m in me.materials)


def meshes(): return [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.endswith('Decals') and 'Decals' not in o.name]


def source_check():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND); a = {o.data.name: sig(o.data) for o in bpy.data.scenes['Deployed'].objects if o.type == 'MESH'}; bpy.ops.wm.open_mainfile(filepath=RIG); bad = [o.name for o in bpy.context.scene.objects if o.type == 'MESH' and o.data.name != 'Hoses_Rig' and a.get(o.data.name) != sig(o.data)]; return len(a), bad


def pairs(tree, W, O):
    """Пары деталей из разных подвижных групп, которые пересекаются сейчас."""
    r = set(); T = {}
    for o in O:
        v, f = tree[o.name]; w = v @ W[o.name][:3, :3].T + W[o.name][:3, 3]; T[o.name] = (w.min(0), w.max(0), w, f)
    N = list(T); B = {}
    def bv(n):
        if n not in B: B[n] = BVHTree.FromPolygons(T[n][2].tolist(), T[n][3])
        return B[n]
    for i, a in enumerate(N):
        for b in N[i + 1:]:
            ga, gb = grp(a), grp(b)
            if ga is None or gb is None or ga == gb: continue
            if (T[a][0] > T[b][1]).any() or (T[b][0] > T[a][1]).any(): continue
            k = len(bv(a).overlap(bv(b)))
            if k: r.add((a, b))
    return r


def mats(O):
    d = bpy.context.evaluated_depsgraph_get(); return {o.name: np.array(o.evaluated_get(d).matrix_world) for o in O}


if __name__ == '__main__':
    t0 = time.time(); n, bad = source_check(); res = dict(source_meshes=n, changed=bad); print('исходных мешей', n, 'изменено', bad); O = meshes(); hull, tree = {}, {}
    for o in O:
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); hull[o.name] = v[ConvexHull(v).vertices] if len(v) > 8 else v; tree[o.name] = (v, [tuple(p.vertices) for p in o.data.polygons])
    sc = bpy.context.scene; base = None
    for name in sys.argv[1:] or clips.NAMES:
        k, meta = clips.get(name); assign(name); N = len(k['t']); step = max(1, N // 60); F_ = sorted(set(range(0, N, step)) | {N - 1}); low = 9.; slip = 0.; lat = 0.; new = set(); first = None
        if base is None:
            base = set()
            for e in (0., 1.):
                from rig import set_pose
                for a in bpy.context.scene.objects:
                    if a.animation_data and a.animation_data.action: a.animation_data.action = None
                for q in ('CTRL_Drive', 'CTRL_Steer', 'CTRL_Hitch', 'CTRL_Azimuth'): bpy.data.objects[q].rotation_euler = (0, 0, 0)
                bpy.data.objects['CTRL_Drive'].location = (0, clips.REAR, 0); set_pose(e); sc.view_layers[0].update(); base |= pairs(tree, mats(O), O)
            print('пересечений в исходных позах (детали соприкасаются в самой модели):', len(base)); assign(name)
        for j, i in enumerate(F_):
            sc.frame_set(i + 1); W = mats(O); first = first or W; low = min(low, min(((hull[a] @ W[a][2, :3]) + W[a][2, 3]).min() for a in W))
            if j % 4 == 0 or i == N - 1: new |= pairs(tree, W, O) - base
        if np.ptp(k['roll']) > 1e-6:       # качение: путь центра колеса вдоль его плоскости против R·угол
            C = []; 
            for i in range(0, N, 1 if N < 400 else 2): sc.frame_set(i + 1); d = bpy.context.evaluated_depsgraph_get(); C.append([np.array(bpy.data.objects[f'ROLL_{w:02d}'].evaluated_get(d).matrix_world) for w in range(1, 13)])
            C = np.array(C); P = C[:, :, :3, 3]; ax = C[:, :, :3, 0]; r = k['roll'][::1 if N < 400 else 2]; mv = np.diff(P, axis=0); axm = ax[:-1] + ax[1:]; axm /= np.linalg.norm(axm, axis=2, keepdims=True); fw = np.cross(axm, (0, 0, 1.)); s = -(mv * fw).sum(2) * -1; dr = np.diff(r, axis=0) * clips.WR
            if name != 'drive_loop': m = np.abs(dr) > .01; s = np.abs(s); slip = float((np.abs(s - dr)[m] / dr[m]).max()); lat = float((np.abs((mv * axm).sum(2))[:, :4][m[:, :4]] / dr[:, :4][m[:, :4]]).max())
        jerk = {}
        for a, lim in (('yaw', .4), ('steer', .4), ('hitch', .4), ('az', .4), ('elev', .4), ('mast', .5), ('out', .02)): q = np.abs(np.diff(k[a], 2, axis=0)).max(); jerk[a] = float(q); 
        W1 = W; loop = max(float(np.abs(W1[a] - first[a]).max()) for a in W1) if meta.get('loop') else None
        ok = low > -.005 and slip <= .01 and not new and (loop is None or loop < 1e-3) and all(jerk[a] <= b for a, b in (('yaw', .4), ('steer', .4), ('hitch', .4), ('az', .4), ('elev', .4), ('mast', .5), ('out', .02)))
        res[name] = dict(ok=ok, low_mm=low * 1000, slip=slip, steer_lateral=lat, new=sorted(map(list, new)), jerk=jerk, loop=loop); print(f"{'ОК ' if ok else 'НЕТ'} {name:17s} низ {low * 1000:6.1f} мм  проскальзывание {slip * 100:.2f}%  увод рулевых {lat * 100:.1f}%  новые пересечения {len(new)} {sorted(new)[:4]}  петля {loop}", flush=True)
    json.dump(res, open(os.path.join(CACHE, os.environ.get('RES', 'check_anim.json')), 'w'), ensure_ascii=False, indent=1, default=float); print(round(time.time() - t0), 's')
