"""Развёртка и запекание одного атласа: python tex.py <атлас> <размер> <папка> [camo|parade|grey]
Атласы с хвостом 63 (станция 5Н63С) и 85 (пусковая 5П85С): лёгкая сетка, рельеф с подробной.
Игровая сетка очищается от невидимых граней, рельеф и износ переносятся с подробной."""
import sys, os, time, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np; bpy.ops.wm.read_factory_settings(use_empty=True)
from mathutils import Vector as V, Matrix as M
from mathutils.bvhtree import BVHTree
import lib, ps, launcher
from lib import ZONES, Z
A, RES, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]; CAMO = 'camo' in sys.argv; VAR = next((q for q in ('camo', 'parade', 'grey') if q in sys.argv), ''); T0 = time.time()
log = lambda *a: print(A, *a, round(time.time() - T0), flush=True)
GROUPS = {'cab': ['Cab', 'Hood', 'Grille', 'Bumper', 'Antenna'], 'f3s': ['F3S', 'F3S_Gear'], 'chassis': ['Frame', 'Deck', 'Deck_Gear', 'Jack_FL', 'Jack_FR', 'Jack_RL', 'Jack_RR'], 'boom': ['Boom', 'Boom_Rig', 'Lift_Cyl', 'Lift_Rod'], 'tube': ['Tube_1', 'Tube_1_Cap'], 'wheel': ['Wheel_00', 'Hub_00']}
N63, N85 = A.endswith('63'), A.endswith('85'); LT = N63 or N85; K = A[:-2] if LT else A                                             # LT: лёгкая сборка; K: имя атласа без хвоста
CUTS = ART = None; WRAP = SOLID = False                                                                                                 # подменяются для машин С-400: порядок очистки, рисунок на контейнере, несколько колёс в ряд
GREY = A == 'tube85' or VAR == 'grey'                                                                                            # контейнер целиком серо-голубой, крышка красная, трафареты (5П85-1 и 5В55 в парке «Патриот»)
for q in ('cab', 'f3s', 'chassis', 'boom', 'tube'): GROUPS[q + '85'] = GROUPS[q]
GROUPS.update({'cab63': ['Cab', 'Hood', 'Grille', 'Bumper', 'Antenna', 'Power', 'Lid_1', 'Lid_2', 'Mast_1', 'Mast_2', 'Mast_3', 'Mast_4', 'Mast_Whip'], 'chassis63': ['Frame', 'Chassis_Gear', 'Jack_FL', 'Jack_FR', 'Jack_RL', 'Jack_RR'],
               'radar63': ['Radar_Cabin', 'Feed', 'Duct_L', 'Duct_R'], 'array63': ['Radar_Array'] + [f'{n}_{k}' for n in ('Strut', 'Strut_Rod1', 'Strut_Rod2', 'Stay_Post', 'Stay_Bar') for k in 'LR'], 'control63': ['Control_Cabin', 'Steps', 'Whip_L', 'Whip_R'], 'wheel63': ['Wheel_00']})
SPLIT = {'cab63': ('Lid_1', 'Lid_2'), 'radar63': ('Feed', 'Duct_L', 'Duct_R')}                                                      # эти детали открывают то, что за ними: чистятся отдельно
# что стоит рядом и затеняет, кроме самого атласа
OCC = {'cab': ['F3S', 'F3S_Gear', 'Frame', 'Deck'], 'f3s': ['Cab', 'Hood', 'Frame', 'Deck'], 'chassis': ['Cab', 'Hood', 'F3S', 'F3S_Gear', 'Bumper'], 'boom': [], 'tube': [], 'wheel': [], 'cab63': ['Frame'], 'chassis63': ['Cab', 'Hood', 'Bumper', 'Power', 'Control_Cabin'], 'radar63': ['Radar_Array'], 'array63': ['Radar_Cabin'], 'control63': ['Frame', 'Chassis_Gear'], 'wheel63': []}
OCC.update({q + '85': OCC[q] for q in ('cab', 'f3s', 'chassis', 'boom', 'tube')})
g = lambda r, gg, b: tuple((c / 255 / 12.92 if c / 255 < .04045 else ((c / 255 + .055) / 1.055) ** 2.4) for c in (r, gg, b))
# зона: цвет, шероховатость, металл, доля краски (на ней бывают сколы)
MAT = {'paint': (g(79, 85, 51), .54, 0, 1), 'tubegrey': (g(168, 173, 168), .50, 0, 1), 'dark': (g(34, 35, 34), .46, 0, .8), 'rubber': (g(38, 37, 36), .84, 0, 0), 'steel': (g(112, 108, 102), .42, 1, 0), 'chrome': (g(205, 205, 208), .12, 1, 0), 'red': (g(168, 30, 22), .46, 0, 1), 'white': (g(205, 203, 194), .55, 0, 1), 'yellow': (g(196, 150, 30), .5, 0, 1), 'glass': (g(20, 26, 26), .06, 0, 0), 'lamp_w': (g(196, 200, 198), .10, 0, 0), 'lamp_a': (g(214, 104, 18), .16, 0, 0), 'lamp_r': (g(168, 22, 16), .16, 0, 0), 'canvas': (g(98, 100, 70), .88, 0, 0), 'brass': (g(150, 118, 62), .38, 1, 0), 'inner': (g(20, 21, 20), .85, 0, 0), 'cabin': (g(58, 128, 108), .55, 0, .3), 'seat': (g(122, 72, 42), .75, 0, 0), 'lamp_y': (g(226, 196, 92), .12, 1, 0), 'radome': (g(98, 100, 67), .74, 0, .3), 'sleeve': (g(186, 181, 158), .86, 0, 0)}
if N63: MAT['red'] = (g(116, 34, 25), .60, 0, 1)
if GREY: MAT.update({**{q: (g(163, 170, 174), .36, .32, 1) for q in ('paint', 'tubegrey', 'white')}, 'red': (g(158, 20, 26), .34, 0, 1)})   # эмаль с отблеском металла
elif A == 'tube': MAT.update({'paint': MAT['tubegrey']} if VAR == 'parade' else {'red': MAT['paint']})              # парад: серая труба и красная крышка; строй: зелёные перед и крышка


def arrays(obs):
    """Вершины в мировых координатах, треугольники, нормали углов, зоны, номер объекта."""
    dg = bpy.context.evaluated_depsgraph_get(); VV, FF, NN, ZZ, OO = [], [], [], [], []; k = 0
    for i, o in enumerate(obs):
        me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); n = len(me.vertices); v = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', v); mw = np.array(o.matrix_world); v = v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        t = len(me.loop_triangles); f = np.empty(t * 3, 'i4'); me.loop_triangles.foreach_get('vertices', f); l = np.empty(t * 3, 'i4'); me.loop_triangles.foreach_get('loops', l); p = np.empty(t, 'i4'); me.loop_triangles.foreach_get('polygon_index', p)
        cn = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); z = np.empty(len(me.polygons), 'i4'); me.attributes['zone'].data.foreach_get('value', z)
        VV.append(v); FF.append(f.reshape(-1, 3) + k); NN.append(cn.reshape(-1, 3)[l].reshape(-1, 3, 3) @ mw[:3, :3].T); ZZ.append(z[p]); OO.append(np.full(t, i, 'i4')); k += n
    return [np.concatenate(x) for x in (VV, FF, NN, ZZ, OO)]


def to_mesh(name, v, f, n, z, o, uv=None):
    me = bpy.data.meshes.new(name); u, inv = np.unique(f, return_inverse=True); me.from_pydata(v[u].tolist(), [], inv.reshape(-1, 3).tolist())
    me.polygons.foreach_set('use_smooth', [True] * len(f)); me.normals_split_custom_set(n.reshape(-1, 3).tolist())
    me.attributes.new('zone', 'INT', 'FACE').data.foreach_set('value', z.astype('i4')); me.attributes.new('oid', 'INT', 'FACE').data.foreach_set('value', o.astype('i4'))
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel().astype('f4'))
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob


def cull(v, f, occ):
    """Убирает грани, из которых ни один луч не выходит наружу."""
    tr = BVHTree.FromPolygons(np.concatenate([v] + [a for a, _ in occ]).tolist(), np.concatenate([f] + [b + sum([len(v)] + [len(a) for a, _ in occ[:i]]) for i, (_, b) in enumerate(occ)]).tolist())
    p = v[f]; fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); ar = np.linalg.norm(fn, axis=1); fn /= np.maximum(ar, 1e-12)[:, None]; rng = np.random.default_rng(3); D = rng.normal(size=(40, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
    B = np.array([(1/3, 1/3, 1/3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8), (.45, .45, .1), (.1, .45, .45), (.45, .1, .45)]); K = 12; G = np.array([((i + .3) / K, (j + .3) / K, 1 - (i + j + .6) / K) for i in range(K) for j in range(K - i)]); keep = np.zeros(len(f), bool)
    for i in range(len(f)):
        if ar[i] < 1e-10: continue
        n = fn[i]; d = D * np.sign(D @ n)[:, None] + n * .05; q = (B if ar[i] < .012 else np.concatenate([B, G])) @ p[i] + n * 8e-4; m = len(q)
        for k in range(len(d) + 1):
            e = n if k == 0 else d[k - 1]
            if any(tr.ray_cast(V(o), V(e))[0] is None for o in (q if k < 8 else q[(k * 5) % m:(k * 5) % m + 1])): keep[i] = True; break
    for i in np.nonzero(~keep & (ar > 1e-10))[0]:                                                                  # второй заход: случайные точки и направления, чтобы не терять дно узких щелей
        m = min(4000, 90 + int(ar[i] * 4000)); w = rng.dirichlet((1, 1, 1), m); d = rng.normal(size=(m, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; d *= np.sign(d @ fn[i])[:, None]; q = w @ p[i] + fn[i] * 5e-4
        for o, e in zip(q, d):
            if tr.ray_cast(V(o), V(e))[0] is None: keep[i] = True; break
    # тонкие полоски после вырезов: луч стартует у самой соседней грани и упирается в неё, поэтому полоска остаётся, если видна соседняя грань в той же плоскости
    alt = ar / np.maximum(np.linalg.norm(p - p[:, [1, 2, 0]], axis=2).max(1), 1e-9); E = {}
    for i in np.nonzero(ar > 1e-10)[0]:
        for a, b in ((0, 1), (1, 2), (2, 0)): E.setdefault((min(f[i][a], f[i][b]), max(f[i][a], f[i][b])), []).append(i)
    n0 = int(keep.sum())
    for _ in range(4):
        add = [i for i in np.nonzero(~keep & (alt < .008) & (ar > 1e-10))[0] if any(keep[j] and fn[i] @ fn[j] > .7 for a, b in ((0, 1), (1, 2), (2, 0)) for j in E[(min(f[i][a], f[i][b]), max(f[i][a], f[i][b]))])]
        keep[add] = True
        if not add: break
    print(A, 'возвращено тонких граней', int(keep.sum()) - n0, flush=True); return keep


def islands(f, uv):
    """Номер острова развёртки для каждого треугольника."""
    key, par = {}, list(range(len(f)))
    def fd(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    r = np.round(uv, 6)
    for i in range(len(f)):
        for k in range(3): a, b = fd(i), fd(key.setdefault((f[i][k], r[i, k, 0], r[i, k, 1]), i)); par[a] = b
    return np.unique([fd(i) for i in range(len(f))], return_inverse=True)[1]


def widen(ob, px=5.):
    """Острова уже px точек (при 4K) растягиваются поперёк: иначе на кромки затекает цвет соседей. Возвращает, сколько таких было."""
    lay = ob.data.uv_layers[0].data; uv = np.empty(len(ob.data.loops) * 2, 'f4'); lay.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2).astype('f8'); f = np.empty(len(ob.data.loops), 'i4'); ob.data.loops.foreach_get('vertex_index', f); I = islands(f.reshape(-1, 3), uv); c = 0; od = np.argsort(I, kind='stable')
    for q in np.split(od, np.nonzero(np.diff(I[od]))[0] + 1):
        P = uv[q].reshape(-1, 2); m = P.mean(0); X = P - m; w, E = np.linalg.eigh(X.T @ X); Y = X @ E; ext = np.ptp(Y, axis=0) * 4096
        if ext.min() >= px: continue
        c += 1
        for k in (0, 1):
            if ext[k] < px: Y[:, k] = Y[:, k] * (px / ext[k]) if ext[k] > 1e-4 else Y[:, k] + np.tile([0., px / 4096, 0.], len(q))
        uv[q] = (Y @ E.T + m).reshape(-1, 3, 2)
    lay.foreach_set('uv', uv.astype('f4').ravel()); return c


def weigh(ob):
    """Меньше места в атласе тому, чего с камеры сверху не видно: днища, салон, изнанка колёс, нутро рамы."""
    lay = ob.data.uv_layers[0].data; uv = np.empty(len(ob.data.loops) * 2, 'f4'); lay.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2).astype('f8'); f = np.empty(len(ob.data.loops), 'i4'); ob.data.loops.foreach_get('vertex_index', f); f = f.reshape(-1, 3)
    v = np.empty(len(ob.data.vertices) * 3, 'f4'); ob.data.vertices.foreach_get('co', v); p = v.reshape(-1, 3)[f]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); z = np.empty(len(f), 'i4'); ob.data.attributes['zone'].data.foreach_get('value', z); I = islands(f, uv)
    for q in [np.nonzero(I == i)[0] for i in range(I.max() + 1)]:
        m = n[q].sum(0); m /= max(1e-12, np.linalg.norm(m)); c = p[q].reshape(-1, 3).mean(0); k = 1.
        if K == 'wheel': k = .45 if m[1] < -.5 else 1.
        elif K == 'tube':                                                   # торцы рёбер: кольца шириной 3 см не должны занимать место самих труб; нутро трубы закрыто крышкой
            t = uv[q]; a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; ring = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2 < .4 * np.prod(np.ptp(t.reshape(-1, 2), axis=0)) and abs(m[0]) > .9 and np.ptp(p[q].reshape(-1, 3)[:, 1]) > .5
            k = .30 if ring else .45 if ((n[q] * (p[q].mean(1) - (0, 0, 3)))[:, 1:].sum() < 0 and len(q) > 8 and np.ptp(p[q].reshape(-1, 3)[:, 0]) > .3) else 1.
        else:
            if m[2] < -.75: k = .40
            if ZONES[z[q[0]]] in ('cabin', 'seat', 'inner'): k = min(k, .6)
            if K == 'chassis' and abs(c[1]) < .62: k = min(k, .6)
        if k < 1: g = uv[q].reshape(-1, 2).mean(0); uv[q] = g + (uv[q] - g) * k
    lay.foreach_set('uv', uv.astype('f4').ravel())


def unwrap(ob, res):
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); ed = lambda m: bpy.ops.object.mode_set(mode=m); ed('EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    pack = lambda: bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', margin_method='FRACTION', margin=(8 if LT else 6) / 4096, shape_method='AABB' if len(ob.data.polygons) > 60000 else 'CONVEX')
    bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0, area_weight=.2, correct_aspect=True, scale_to_bounds=False); bpy.ops.uv.average_islands_scale()
    if LT: ed('OBJECT'); weigh(ob); ed('EDIT')
    pack()
    for px in (7., 6.) if LT else (6., 5.): ed('OBJECT'); log('узких островов', widen(ob, px)); ed('EDIT'); pack()
    ed('OBJECT'); ob.select_set(False); uv = np.empty(len(ob.data.loops) * 2, 'f4'); ob.data.uv_layers[0].data.foreach_get('uv', uv); return uv.reshape(-1, 2)


class N:
    """Короткая запись узлов шейдера."""
    def __init__(s, nt): s.t = nt
    def node(s, typ, inp={}, out=0, **kw):
        n = s.t.nodes.new('ShaderNode' + typ); [setattr(n, k, v) for k, v in kw.items()]
        for k, x in inp.items():
            if isinstance(x, bpy.types.NodeSocket): s.t.links.new(x, n.inputs[k])
            else: n.inputs[k].default_value = x
        return n.outputs[out]
    def m(s, op, a, b=0., c=0., clamp=False): return s.node('Math', {0: a, 1: b, 2: c} if op in ('MULTIPLY_ADD', 'SMOOTH_MIN', 'WRAP') else {0: a, 1: b}, operation=op, use_clamp=clamp)
    def mul(s, *a):
        r = a[0]
        for x in a[1:]: r = s.m('MULTIPLY', r, x)
        return r
    def add(s, a, b): return s.m('ADD', a, b)
    def ramp(s, x, a, b, c=0., d=1.): return s.node('MapRange', {'Value': x, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d}, interpolation_type='SMOOTHSTEP')
    def noise(s, vec, sc, det=4., rough=.55): return s.node('TexNoise', {'Vector': vec, 'Scale': sc, 'Detail': det, 'Roughness': rough})
    def mix(s, f, a, b):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.clamp_factor = True
        for i, x in ((0, f), (6, a), (7, b)):
            if isinstance(x, bpy.types.NodeSocket): s.t.links.new(x, n.inputs[i])
            else: n.inputs[i].default_value = x if i == 0 else (*x[:3], 1)
        return n.outputs[2]


def shader():
    mt = bpy.data.materials.new('bake'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); n = N(nt)
    zc = n.node('Attribute', attribute_name='zc'); zp = n.node('Attribute', attribute_name='zp'); sp = n.node('SeparateColor', {0: zp}); zr, zm, pm = sp, sp.node.outputs[1], sp.node.outputs[2]; rd = n.m('SUBTRACT', 1., zp.node.outputs[3]) if K == 'array' else None
    P = n.node('NewGeometry'); nor = P.node.outputs['Normal']; pz = n.node('SeparateXYZ', {0: P}); px, py, z = pz, pz.node.outputs[1], pz.node.outputs[2]; nz = n.node('SeparateXYZ', {0: nor}, out=2)
    n1, n2, n3 = n.noise(P, .85, 6), n.noise(P, 5.5, 6, .6), n.noise(P, 38., 5, .65); st = n.noise(n.node('VectorMath', {0: P, 1: (11., 11., .75)}, operation='MULTIPLY'), 1., 5, .6)
    ao = n.node('AmbientOcclusion', {'Distance': .45}, out=1, samples=6); aos = n.node('AmbientOcclusion', {'Distance': .05}, out=1, samples=6)
    bv = n.node('Bevel', {'Radius': .011}, samples=6); ed = n.m('SUBTRACT', 1., n.node('VectorMath', {0: bv, 1: nor}, out=1, operation='DOT_PRODUCT'))
    edge = n.mul(n.ramp(ed, .012, .10), n.ramp(aos, .80, .97)); top = n.ramp(nz, .35, .95); vert = n.m('SUBTRACT', 1., n.m('ABSOLUTE', nz))
    wheel = K == 'wheel'; qx = n.m('WRAP', px, 1.5, -1.5) if WRAP else px; rad = n.m('SQRT', n.add(n.mul(qx, qx), n.mul(z, z)))
    # краска: выцветание, разный тон, для камуфляжа три цвета крупными пятнами
    base = zc
    if CAMO:
        w = n.node('VectorMath', {0: P, 1: n.node('VectorMath', {0: n.node('TexNoise', {'Vector': P, 'Scale': .9, 'Detail': 2.}, out=1), 'Scale': 1.3}, operation='SCALE')}, operation='ADD'); c1 = n.noise(w, .55, 1.2, .4); c2 = n.noise(n.node('VectorMath', {0: w, 1: (17.3, 4.1, 9.7)}, operation='ADD'), .60, 1.2, .4); isg = n.node('Attribute', out=3, attribute_name='zc')
        cm = n.mix(n.ramp(c1, .553, .561), zc, g(152, 146, 116)); cm = n.mix(n.ramp(c2, .565, .573), cm, g(40, 42, 38)); base = n.mix(isg, zc, cm)
    v = n.add(1., n.add(n.mul(n.m('SUBTRACT', n1, .5), .16 if GREY else .34), n.mul(n.m('SUBTRACT', n2, .5), .12 if GREY else .20))); col = n.node('VectorMath', {0: base, 'Scale': v}, operation='SCALE')
    lt = lambda k: n.node('VectorMath', {0: base, 'Scale': k}, operation='SCALE'); G = K == 'tube'
    if rd:                                                                                                                              # обшивка антенны: светлые выцветшие пятна и потёки вдоль ската, как на снимках
        dn = n.add(n.mul(px, -math.cos(math.radians(58))), n.mul(z, math.sin(math.radians(58)))); s2 = n.noise(n.node('CombineXYZ', {0: n.mul(py, 13.), 1: n.mul(dn, .55), 2: 0.}), 1., 6, .66); s3 = n.noise(n.node('CombineXYZ', {0: n.mul(py, 1.5), 1: n.mul(dn, 1.1), 2: 3.}), 1., 7, .66); fr = n.ramp(nz, -.05, .3, .30, 1.)
        col = n.mix(n.mul(rd, n.ramp(s3, .40, .70), fr, .36), col, g(150, 146, 112)); col = n.mix(n.mul(rd, n.ramp(s2, .54, .74), fr, .20), col, g(164, 158, 126)); col = n.mix(n.mul(rd, n.ramp(s2, .46, .28), fr, .24), col, g(62, 62, 42))
    col = n.mix(n.mul(pm, top, .45), col, n.mix(.16, lt(1.35), (.30, .30, .26)))                                                       # выгоревший верх
    streak = n.mul(vert, n.ramp(st, .53, .74), n.ramp(n2, .35, .62), .20 if GREY else .26 if G else .40); col = n.mix(streak, col, (.030, .026, .018))
    stl = n.mul(vert, pm, n.ramp(st, .47, .30), n.ramp(n1, .45, .65), .20); col = n.mix(stl, col, n.mix(.5, lt(1.3), (.23, .21, .16)))    # светлые потёки пыли
    # сколы: сначала светлая потёртость, потом голый металл с ржавчиной
    ch = n.add(n.mul(n3, .62), n.mul(n2, .55)); scuff = n.mul(pm, edge, n.ramp(ch, .50, .64), .55); chip = n.mul(pm, n.ramp(n.mul(edge, ch), .47, .53)); spot = n.mul(pm, n.ramp(n3, .735, .765), n.ramp(n2, .54, .66), .8); chip = n.m('MAXIMUM', chip, spot); chip = n.mul(chip, .75) if GREY else chip
    col = n.mix(scuff, col, n.mix(.25, lt(1.7), (.36, .35, .30))); col = n.mix(chip, col, n.mix(n2, (.30, .29, .27), (.46, .46, .45)) if GREY else n.mix(n2, (.115, .062, .032), (.12, .115, .108)))
    if GREY:                                                                                                                            # чёрные трафареты, местами стёртые
        import stencil; from launcher import U0, U1; q = (ART or stencil).mask()[::-1]; U0, U1 = (ART.U0, ART.U1) if ART else (U0, U1); im = bpy.data.images.new('stencil', q.shape[1], q.shape[0], alpha=True, float_buffer=False); im.alpha_mode = 'CHANNEL_PACKED'; im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set((q if ART else np.repeat(q[:, :, None], 4, axis=2)).astype('f4').ravel())
        uv = n.node('CombineXYZ', {0: n.m('DIVIDE', n.m('SUBTRACT', px, U0), U1 - U0), 1: n.m('SUBTRACT', 1., n.m('FRACT', n.m('MULTIPLY_ADD', n.m('ARCTAN2', n.m('SUBTRACT', z, 3.), py), 1 / math.tau, 1.25)))}); ink = n.node('TexImage', {'Vector': uv}); ink.node.image = im
        icol = ink; ink = n.mul(ink.node.outputs[1] if ART else ink, pm, n.ramp(n3, .30, .42, .55, .92)); pat = n.mul(pm, n.ramp(n.noise(P, 1.1, 3, .45), .60, .64), n.ramp(n2, .30, .55, .35, 1.), .34 * getattr(ART, 'PATCH', 1.)) if ART else None
        col = n.mix(pat, col, (.58, .575, .49)) if ART else col; col = n.mix(ink, col, icol if ART else (.012, .012, .013))                       # у С-400 ещё светлые пятна подкраски, как на съёмке пуска
    cav = n.mul(n.m('SUBTRACT', 1., n.ramp(aos, .35, .95)), n.mul(n.ramp(n2, .25, .55, .45, .85), .40 if GREY else .42 if G else .85)); col = n.mix(cav, col, (.045, .036, .024))
    # дорожная пыль: снизу, на горизонтальных поверхностях и в углах
    if wheel: dust = n.m('MAXIMUM', n.mul(n.ramp(rad, .42, .74), n.ramp(n2, .34, .74), .46), n.mul(n.m('SUBTRACT', 1., n.ramp(aos, .3, .9)), .55))
    else:
        low = n.mul(n.ramp(z, 1.75, .45), n.ramp(n.add(n2, n.mul(n1, .4)), .52, 1.0), .42); up = n.mul(top, n.ramp(n1, .38, .68), .30); cor = n.mul(top, n.m('SUBTRACT', 1., n.ramp(ao, .35, .85)), .45); dust = n.m('MAXIMUM', low if K not in ('tube', 'boom') else n.mul(n.ramp(n2, .5, .8), .16), n.m('MAXIMUM', up, cor))
    keep = n.node('Attribute', out=2, attribute_name='zk'); dust = n.mul(dust, keep, .45) if GREY else n.mul(dust, keep); col = n.mix(dust, col, n.mix(n2, (.155, .125, .083), (.245, .205, .145)))
    col = n.node('VectorMath', {0: col, 'Scale': n.ramp(ao, 0., 1., .52, 1.)}, operation='SCALE')
    rg = n.add(zr, n.mul(n.m('SUBTRACT', n2, .5), .22)); rg = n.add(rg, n.mul(n.m('SUBTRACT', n3, .5), .10)); rg = n.add(rg, n.mul(streak, .25)); rg = n.add(rg, n.add(n.mul(n.m('SUBTRACT', n.noise(n.node('VectorMath', {0: P, 1: (42., 1.6, 1.6)}, operation='MULTIPLY'), 1., 4, .6), .5), .16), n.mul(ink, .22))) if GREY else rg; rg = n.add(n.mul(rg, n.m('SUBTRACT', 1., dust)), n.mul(dust, .93)); rg = n.m('SUBTRACT', rg, n.mul(scuff, .10), clamp=True)
    me = n.mul(n.m('MAXIMUM', n.mul(zm, n.m('SUBTRACT', 1., ink)) if GREY else zm, n.mul(chip, 1.2 if GREY else .75)), n.m('SUBTRACT', 1., dust)); orm = n.node('CombineColor', {0: ao, 1: rg, 2: me})
    # рельеф: шагрень, лёгкая волна листа, глубина сколов
    hgt = n.add(n.mul(n.noise(P, 210., 2), .00012), n.mul(n.noise(P, 2.6, 2), n.mul(pm, .0075))); hgt = n.add(hgt, n.mul(rd, n.add(n.mul(n.noise(P, 1.6, 2), .011), n.mul(n.noise(P, 7., 3), .0011)))) if rd else hgt; bump = n.node('Bump', {'Strength': 1., 'Distance': 1., 'Height': hgt, 'Normal': n.node('Bevel', {'Radius': .005}, samples=6)})
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); df = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(bump, df.inputs['Normal'])
    def use(k):
        if k == 'normal': nt.links.new(df.outputs[0], out.inputs[0])
        else: nt.links.new({'color': col, 'orm': orm}[k], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
    return mt, use


def paintattrs(ob):
    me = ob.data; z = np.empty(len(me.polygons), 'i4'); me.attributes['zone'].data.foreach_get('value', z)
    c = np.array([[*MAT[k][0], 1. if k in ('paint', 'tubegrey') else 0.] for k in ZONES], 'f4'); p = np.array([[*MAT[k][1:], 0. if k == 'radome' else 1.] for k in ZONES], 'f4'); kp = np.array([[0. if k in ('cabin', 'seat', 'inner', 'glass') else .35 if k.startswith('lamp') or k in ('chrome', 'white') else 1.] * 3 + [1.] for k in ZONES], 'f4')
    for nm, a in (('zc', c), ('zp', p), ('zk', kp)): me.attributes.new(nm, 'FLOAT_COLOR', 'FACE').data.foreach_set('color', a[z].ravel())


def collect63():
    """Станция собирается дважды: подробная даёт рельеф, лёгкая идёт в игру. Рабочая поза: видно и антенну, и крышу под ней."""
    import n63
    def make(lite):
        lib.PARTS.clear(); lib.LITE = lite; n63.build(); o = lib.finish(hi=not lite)
        if A != 'wheel63': n63.assemble(o, True); n63.pose(o, True); [setattr(x, 'hide_viewport', False) for x in o.values()]; [setattr(x, 'matrix_world', M.Translation((0, 0, 5)) @ x.matrix_world) for k, x in o.items() if k.startswith('Duct_')]      # рукава запекаются в стороне: в рабочей позе их место занимает плита
        bpy.context.view_layer.update(); return o
    names = GROUPS[A]; o = make(False); hi = arrays([o[q] for k in names + (['Hub_00'] if A == 'wheel63' else []) for q in (k, k + '_hi') if q in o]); hi[4][:] = 0
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    o = make(True); return names, arrays([o[k] for k in names]), hi, [arrays([o[k]]) for k in OCC[A]], np.array([np.array(o[k].matrix_world) for k in names])


def tube_axes(o):
    """Труба запекается в местных осях, лёжа на высоте 3 м."""
    for k in list(o):
        if k.startswith('Tube_1'): o[k].parent = None; o[k].matrix_world = M.Translation(V((0, 0, 3)) + lib.PARTS[k.replace('_hi', '')].pivot - V((0, launcher_y(), lib.PARTS['Tube_1'].pivot.z)))


def collect85():
    """Лёгкая 5П85С: походная поза, как у подробной; колёса берутся готовые из атласа wheel63."""
    def make(lite):
        lib.PARTS.clear(); lib.LITE = lite; launcher.LOOPS = True; ps.build(); o = lib.finish(hi=not lite); ps.assemble(o, True); ps.pose(o, False); K == 'tube' and tube_axes(o); bpy.context.view_layer.update(); return o
    names = GROUPS[A]; o = make(False); hi = arrays([o[q] for k in names for q in (k, k + '_hi') if q in o]); hi[4][:] = 0
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    o = make(True); return names, arrays([o[k] for k in names]), hi, [arrays([o[k]]) for k in OCC[A]], np.array([np.array(o[k].matrix_world) for k in names])


def main():
    os.makedirs(OUT, exist_ok=True)
    if LT: return bake(*(collect63 if N63 else collect85)())
    ps.build(); o = lib.finish(hi=True); names = GROUPS[A]
    if A != 'wheel': ps.assemble(o, True); ps.pose(o, False)
    bpy.context.view_layer.update()
    if A == 'tube':
        tube_axes(o)
        bpy.context.view_layer.update()
    lo = arrays([o[k] for k in names]); hs = [o[k + '_hi'] for k in names if k + '_hi' in o]; hi = arrays([o[k] for k in names] + hs)
    if hs: hi[4][:] = 0
    bake(names, lo, hi, [arrays([o[k]]) for k in OCC[A]])


def bake(names, lo, hi, oc, mw=np.zeros(0)):
    npz = f'{OUT}/{A}.npz'
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    if os.path.exists(npz): d = np.load(npz); L = to_mesh('low', d['v'], d['f'], d['n'], d['z'], d['o'], d['uv']); log('развёртка из файла')
    else:
        occ = [(a[0], a[1]) for a in oc]; k = np.zeros(len(lo[1]), bool)
        for part in (CUTS(names) if CUTS else [[0, 1], [2], [3]] if K == 'boom' else [[i] for i in range(len(names))] if K == 'tube' else [[i for i, q in enumerate(names) if q not in SPLIT.get(A, ())]] + [[names.index(q)] for q in SPLIT.get(A, ())]):       # подвижные детали чистятся порознь: шток, труба под крышкой видны в другой позе
            m = np.isin(lo[4], list(part)); k[m] = cull(lo[0], lo[1][m], occ if K in ('cab', 'f3s', 'chassis') or N63 or SOLID else [])
        log('граней', len(k), '->', int(k.sum()))
        if K == 'tube' and LT: far = lo[0][lo[1]].mean(1)[:, 0] > (ART.CUT if ART else 2.188); lo[1][far] += len(lo[0]); lo[0] = np.concatenate([lo[0], lo[0]])                    # разрез развёртки по кольцевому ребру: две половины ложатся в атлас вдвое крупнее
        L = to_mesh('low', lo[0], lo[1][k], lo[2][k], lo[3][k], lo[4][k]); uv = unwrap(L, RES); log('развёртка'); np.savez_compressed(npz, v=lo[0], f=lo[1][k], n=lo[2][k], z=lo[3][k], o=lo[4][k], uv=uv, keep=k, names=np.array(names), mw=mw)
    a = uv_area(L); log('заполнение атласа %.0f%%' % (a * 100))
    H = to_mesh('high', *hi); paintattrs(H); mt, use = shader(); H.data.materials.append(mt)
    for i, x in enumerate(oc): q = to_mesh(f'occ{i}', *x); q.data.materials.append(bpy.data.materials.new('occ'))
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = False; b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = (.012 if K == 'wheel' else .014 if K == 'tube' else .026) if LT else .018; b.max_ray_distance = .06 if LT else .05; b.margin = 6; b.margin_type = 'EXTEND'; b.use_clear = not (N85 or CUTS)                           # у 85-х фон карты остаётся цветом краски, а не чёрным
    lm = bpy.data.materials.new('low'); lm.use_nodes = True; L.data.materials.append(lm); tn = lm.node_tree.nodes.new('ShaderNodeTexImage'); lm.node_tree.nodes.active = tn
    H.select_set(True); L.select_set(True); bpy.context.view_layer.objects.active = L
    for k, spp in ((('color', 6),) if VAR in ('camo', 'parade', 'green') else (('color', 6), ('orm', 6), ('normal', 6))):
        if k not in os.environ.get('MAPS', 'color,orm,normal').split(','): continue      # MAPS=color: перепечь одну карту
        im = bpy.data.images.new(k, RES, RES, float_buffer=k == 'normal'); im.colorspace_settings.name = 'sRGB' if k == 'color' else 'Non-Color'; im.generated_color = (.5, .5, 1, 1) if k == 'normal' else (1, .55, 0, 1) if (N85 or CUTS) and k == 'orm' else (.62, .65, .67, 1) if GREY else (.06, .07, .04, 1); tn.image = im; use(k); sc.cycles.samples = spp
        bpy.ops.object.bake(type='NORMAL' if k == 'normal' else 'EMIT'); im.filepath_raw = f"{OUT}/{A}_{k}{'_' + VAR if VAR else ''}.png"; im.file_format = 'PNG'; im.save(); log(k)


def launcher_y():
    import launcher; return launcher.LOW[0]


def uv_area(ob):
    uv = np.empty(len(ob.data.loops) * 2, 'f4'); ob.data.uv_layers[0].data.foreach_get('uv', uv); t = uv.reshape(-1, 3, 2); a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; return float(np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2)


if __name__ == '__main__': main()
