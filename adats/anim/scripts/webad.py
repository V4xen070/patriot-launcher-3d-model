"""Ролики движения ADATS: машина рисуется в браузере (three.js) с картами модели, фон и свет из Cycles. Общий код с С-300 и С-400.
python webad.py prep | dump | bg <камера> <W> <сэмплы> | shot <план> <W> [a:b] | look <W> <файл> [план ...]   Нужны THREE и OUTFPS (30 или 60).
Гусеница в роликах собрана из отдельных звеньев, на каждый кадр 30 к/с записано KS положений: звенья на звёздочке не срезают угол."""
import sys, json
ARG = sys.argv[1:]; sys.argv = ['x']
from kad import *
import clipsad as K, clips400 as C, scenead
C.NAMES, C.get, C.matrices = K.NAMES, K.get, K.matrices; sys.modules['scene400'] = scenead; sys.argv = ['x', 'none']
import web400 as Q
W = Q.W; P = C.rest(); W.SELF = os.path.abspath(__file__); W.AX, W.WYY, W.V0 = (0., -2.6, -3.3, -4.0), K.G.TY, C.V0D; KS = 4
W.MODEL = MODEL_BLEND[:-6] + '_travel_2K.glb'; Q.MID = -2.0; W.CAMX.update(half=13, blobs=[['Hull', 2.7, 5.6, float(-1.95 - P['Hull'][0, 3])]])
W.SHOTS = dict(ad_brake=('brake_stop', 'drive', 0, 151), ad_turn=('drive_turn_left', 'turn', 0, 201), ad_turn_top=('drive_turn_left', 'turnrts', 0, 201), ad_pivot=('pivot_left', 'rtsd', 0, 132), ad_track=('track', 'turret', 0, 361), ad_search=('search', 'rtsd', 0, 288), ad_hatches=('hatches', 'hatch', 0, 133))


def dump():
    import bpy; from mathutils import Matrix
    bpy.ops.wm.open_mainfile(filepath=MODEL_BLEND); sc = bpy.data.scenes['Travel']; bpy.context.window.scene = sc
    for o in list(bpy.data.scenes['Deployed'].objects): bpy.data.objects.remove(o)
    for s, q in ((1, 'L'), (-1, 'R')):      # первое звено гусеницы, повторённое на все места
        t = next(o for o in sc.objects if o.name.startswith('ADATS_Track_' + q)); me = t.data; n = K.BELT.N; nv, nl, np_ = len(me.vertices) // n, len(me.loops) // n, len(me.polygons) // n; F = np.array(K.BELT.frames(s, 0.)[0]); v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); v = (v.reshape(-1, 3)[:nv] - F[:3, 3]) @ F[:3, :3]
        cn = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)[:nl] @ F[:3, :3]; u = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers[0].data.foreach_get('uv', u); li = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', li); ls = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_start', ls); lt = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get('loop_total', lt); assert li[:nl].max() < nv and np.abs(v).max() < .4, 'звено вырезано неверно'
        g = bpy.data.meshes.new('Link_' + q); g.vertices.add(nv); g.vertices.foreach_set('co', v.astype('f4').ravel()); g.loops.add(nl); g.loops.foreach_set('vertex_index', li[:nl]); g.polygons.add(np_); g.polygons.foreach_set('loop_start', ls[:np_]); g.polygons.foreach_set('loop_total', lt[:np_]); g.uv_layers.new(name='UVMap').data.foreach_set('uv', u[:nl * 2]); g.update(); g.polygons.foreach_set('use_smooth', np.ones(np_, bool)); g.normals_split_custom_set(cn); g.materials.append(me.materials[0]); bpy.data.objects.remove(t)
        for i in range(n): sc.collection.objects.link(bpy.data.objects.new(f'Link_{q}{i:02d}', g))
    for o in sc.objects: o.name = o.name.split('.')[0]; o.parent = None; o.matrix_world = Matrix(P[o.name].tolist()) if o.name in P else Matrix(); o.select_set(True)
    p = os.path.join(W.WEB, 'rig.glb'); bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_image_format='NONE', export_animations=False, export_yup=False, export_apply=False); print('rig.glb', os.path.getsize(p) // 1024, 'КБ')
    rig = K.Rig(); off = Q.off
    for n in sorted({a[0] for a in W.SHOTS.values()}):
        k, _ = K.get(n); t = k['t']; T = np.linspace(0, t[-1], (len(t) - 1) * KS + 1); k = {a: T if a == 't' else np.interp(T, t, v) for a, v in k.items()}; A = K.matrices(k, rig); A = {o: m for o, m in A.items() if o not in K.TRK}; A.update(K.links(k)); N = sorted(A); M = np.stack([A[o] for o in N], 1); M[..., 0, 3] += off(n); M.transpose(0, 1, 3, 2).reshape(len(M), len(N), 16).astype(np.float32).tofile(os.path.join(W.WEB, n + '.bin')); a = np.radians(k['yaw'])
        json.dump(dict(names=N, frames=len(M), k=KS, step=1, fps=30, x=(k['x'] + off(n) + Q.MID * np.cos(a)).tolist(), y=(k['y'] + Q.MID * np.sin(a)).tolist(), yaw=k['yaw'].tolist()), open(os.path.join(W.WEB, n + '.json'), 'w')); print(n, M.shape, flush=True)


Q.dump = dump
if __name__ == '__main__':
    if ARG[0] == 'prep': import prep400
    else: Q.main(ARG)
