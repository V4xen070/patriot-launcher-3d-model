"""Быстрые кадры формы: prevb1.py <папка> <0|1 лёгкая> <кадр:поза,...>. Кадр p<имя>: камера настоящего снимка (FIT), рядом снимок (REFS)."""
import sys, os, json, time, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../mshorad/scripts'))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True)
import b1b, lib, ras, numpy as np; from b1b import V, M, OX, OZ, ZONES
SHOTS = {'fl': ((38, 24, 13), (3, 0, 3), 42), 'fr': ((38, -24, 9), (3, 0, 3), 42), 'rl': ((-44, 26, 14), (-2, 0, 3), 42), 'top': ((0, 0, 75), (1, 0, 3), 48), 'low': ((30, 20, -9), (2, 0, 3), 42), 'belly': ((2, 6, -46), (2, 0, 2), 40), 'nose': ((31, 9, 7.5), (20, .3, 4.6), 42), 'gear': ((7.5, 9.5, 2.2), (-1.6, 1.0, 1.9), 42), 'geart': ((-14, 9, 1.4), (-1.6, 1.0, 2.0), 42), 'ngear': ((23, 6.5, 2.0), (16, 0, 2.0), 40), 'inlet': ((14, 10, 1.6), (1.5, 3.2, 2.4), 60), 'eng': ((-19, 9, 4.6), (-8, 3, 2.6), 50), 'tail': ((-32, 12, 9), (-16, 0, 6), 46), 'wing': ((6, 18, 14), (-4, 10, 3.7), 40), 'root': ((-8, 11, 9.5), (-4, 3.5, 4), 45), 'bay': ((9, 5, -2.6), (3.5, 0, 3.4), 36), 'rts': ((40, 34, 62), (0, 0, 2), 50), 'sl': ((0, 70, 6), (0, 0, 4.5), 50)}
C = dict(skin=(.105, .118, .125), radomeb=(.085, .095, .078), cover=(.55, .47, .32), metal=(.55, .55, .53), nozzle=(.17, .13, .10), nozzin=(.12, .10, .085), bay=(.62, .64, .60), white2=(.68, .69, .67), ducts=(.05, .05, .05), glassb=(.02, .025, .03), frame=(.5, .5, .5), black=(.012, .012, .012), tire=(.03, .03, .03), oleo=(.7, .7, .7), steel=(.35, .35, .34), missile=(.30, .32, .33), mslnose=(.18, .19, .19), lamp_w=(.9, .9, .85), lamp_r=(.6, .03, .03), lamp_g=(.03, .45, .1))
out, lite = sys.argv[1], sys.argv[2] == '1'; t = time.time(); lib.LITE = lite; b1b.build(); o = lib.finish(hi=not lite); T = {n: lib.tris(x) for n, x in o.items() if not n.endswith('_hi')}
gr = {}; [gr.__setitem__(k := n.rstrip('0123456789').rsplit('_', 1)[0], gr.get(k, 0) + v) for n, v in T.items()]; print(gr, 'всего', sum(T.values()), 'деталей', len(T), 'сборка %.0f с' % (time.time() - t), flush=True)
G = np.array([C.get(a, (.4, .4, .4)) for a in ZONES]); K = .3


def gather():
    VV, FF, NN, CC = [], [], [], []; k = 0; dg = bpy.context.evaluated_depsgraph_get()
    for n, x in o.items():
        me = x.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); c = len(me.vertices); v = np.empty(c * 3, 'f4'); me.vertices.foreach_get('co', v); w = np.array(x.matrix_world); q = len(me.loop_triangles); f = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('vertices', f); l = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('loops', l); p = np.empty(q, 'i4'); me.loop_triangles.foreach_get('polygon_index', p)
        cn = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); z = np.empty(len(me.polygons), 'i4'); me.attributes['zone'].data.foreach_get('value', z); VV.append(v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); FF.append(f.reshape(-1, 3) + k); NN.append(cn.reshape(-1, 3)[l].reshape(-1, 3, 3) @ np.linalg.inv(w[:3, :3])); CC.append(G[z[p]]); k += c
    return [np.concatenate(a).astype('f8' if i != 1 else 'i8') for i, a in enumerate((VV, FF, NN, CC))]


last = None
for k in sys.argv[3].split(','):
    k, _, ps = k.partition(':'); ps = ps or 'ground'
    if ps != last: b1b.pose(o, **b1b.POSE[ps]); D = gather(); last = ps
    if k[0] == 'p' and k[1:] in json.load(open(os.environ['FIT']))['cam']:
        from PIL import Image; J = json.load(open(os.environ['FIT'])); q = k[1:]; c = J['cam'][q]; W, H = J['size'][q]; Q = 1500 / W; eye = np.array(c[:3]) + (OX, 0, OZ); foc = math.exp(c[6]) * W * Q; f = np.array([math.cos(c[4]) * math.cos(c[3]), math.cos(c[4]) * math.sin(c[3]), math.sin(c[4])]); rol = c[5]; W, H = int(W * Q), int(H * Q); ref = Image.open(os.environ['REFS'] + f'/{q}.jpg').convert('RGB').resize((W, H))
    else: e, a, l = SHOTS[k]; W, H = 1500, 900; eye = np.array(e, float); f = np.array(a, float) - eye; f /= np.linalg.norm(f); rol = 0.; foc = l / 36 * W; ref = None
    r = np.cross(f, [0, 0, 1]) if abs(f[2]) < .999 else np.array([0., -1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); cc, ss = math.cos(rol), math.sin(rol); R = np.stack([cc * r + ss * u, -(cc * u - ss * r), f]); fn = f'{out}/{k}_{ps}.jpg'
    ras.shade(D[0] * K, D[1], D[2], D[3], eye * K, R, foc, W, H, fn, sun=(.45, .5, .72) if eye[2] > 0 else (.4, .5, -.4), ground=b1b.POSE[ps].get('gear') == 1. and ref is None and eye[2] > 0)
    if ref: im = Image.open(fn); z = Image.new('RGB', (W, H * 2)); z.paste(ref, (0, 0)); z.paste(im, (0, H)); z.save(fn, quality=88)
    print(k, ps, round(time.time() - t, 1), flush=True)
