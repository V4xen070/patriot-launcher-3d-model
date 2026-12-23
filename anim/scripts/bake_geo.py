"""Выгружает сетки Launch_Assets в geo.npz для растеризатора и физики обломков."""
import bpy, numpy as np
from common import *
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(os.path.join(CACHE, 'Launch_Assets.blend')) as (a, b): b.collections = ['Launch_Assets']
out, names = {}, []; TEXI = {'M_missile': 0, 'M_cover': 1, 'M_canister_pac3': 1, 'M_rock': 2}
for o in b.collections[0].objects:
    if not o.name.startswith(('Missile', 'Cover_Piece', 'RearCover_Piece', 'Chip_', 'Rock_', 'Block_')): continue
    me = o.data; me.calc_loop_triangles(); n = len(me.vertices); g = lambda c, k, m, t: (lambda q: (c.foreach_get(k, q), q.reshape(-1, m) if m > 1 else q)[1])(np.empty(len(c) * m, t))
    lt = g(me.loop_triangles, 'loops', 3, np.int32); vt = g(me.loop_triangles, 'vertices', 3, np.int32); P = g(me.vertices, 'co', 3, np.float32); uv = g(me.uv_layers[0].data, 'uv', 2, np.float32)
    nr = g(me.corner_normals, 'vector', 3, np.float32); C = P
    if me.shape_keys: C = g(me.shape_keys.key_blocks['Curl'].data, 'co', 3, np.float32)
    k = o.name; names.append(k); out[k + ':P'] = P; out[k + ':C'] = C; out[k + ':T'] = vt; out[k + ':N'] = nr[lt]; out[k + ':U'] = uv[lt]; out[k + ':m'] = np.array(TEXI[me.materials[0].name])
    for q in ('home', 'hinge', 'dir', 'root', 'area'):
        if q in o: out[f'{k}:{q}'] = np.array(o[q])
out['names'] = np.array(names); np.savez(os.path.join(CACHE, 'geo.npz'), **out); print('geo', len(names), 'tris', sum(len(out[k + ':T']) for k in names))
