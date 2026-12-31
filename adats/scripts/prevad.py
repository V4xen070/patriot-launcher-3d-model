"""Быстрые кадры формы: prevad.py <модуль> <папка> <0|1 лёгкая> <кадры через запятую>. Кадр pG, pW, pF, pD: камера настоящего снимка (CAMS), рядом кладётся сам снимок из REFS."""
import sys, os, json, time, math, importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bhull import *
import shot, ras, numpy as np
shot.GREY.update(seat=(.45,.55,.44), lid=(.17,.20,.13), band=(.50,.38,.20), rust=(.30,.24,.18), lensb=(.16, .10, .55), mirror=(.55, .58, .60), mesh=(.10, .12, .08), tapey=(.62, .58, .22), vio=(.2, .1, .4), lensg=(.2, .5, .1), canvas=(.24, .23, .15))
SHOTS = {'fl': ((8.2, 5.2, 3.6), (-1.6, .1, 1.5), 40), 'fr': ((7.6, -5.8, 3.2), (-1.5, -.1, 1.5), 40), 'rl': ((-12.0, 6.0, 3.8), (-2.6, .1, 1.4), 42), 'rr': ((-11.6, -6.4, 3.4), (-2.6, 0, 1.4), 42), 'top': ((-2.2, -.6, 13.5), (-2.2, 0, 1), 46), 'nose': ((4.6, 2.2, 2.3), (.5, .0, 1.2), 36), 'noser': ((4.4, -2.4, 2.1), (.5, .0, 1.2), 36), 'stern': ((-9.4, -2.0, 2.3), (-4.9, .0, 1.3), 38), 'sl': ((-1.95, 10.5, 1.5), (-1.95, 0, 1.45), 42), 'sr': ((-1.95, -10.5, 1.5), (-1.95, 0, 1.45), 42), 'roofl': ((1.6, 3.6, 4.6), (-1.6, .1, 2.0), 40), 'roofr': ((-5.6, -3.4, 4.8), (-2.4, .1, 2.0), 40)}
mod, out, lite = sys.argv[1], sys.argv[2], sys.argv[3] == '1'; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); lib.LITE = lite
m = importlib.import_module(mod); m.build(); o = finish(hi=not lite); hasattr(m, 'place') and m.place(o); T = {n: tris(x) for n, x in o.items() if not n.endswith('_hi')}; print(T, 'всего', sum(T.values()), 'сборка %.0f с' % (time.time() - t)); SHOTS.update(getattr(m, 'SHOTS', {}))
G = np.array([shot.GREY.get(a, (.4, .4, .4)) for a in ZONES]); W0 = {'G': (720, 576), 'W': (1381, 751), 'F': (5542, 5360), 'D': (720, 576)}; REF = {'G': 'green2', 'W': 'wsmr', 'F': 'faad', 'D': 'desert'}


def gather():
    bpy.context.view_layer.update(); VV, FF, NN, CC = [], [], [], []; k = 0; dg = bpy.context.evaluated_depsgraph_get()
    for n, x in o.items():
        if x.hide_render: continue
        me = x.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); c = len(me.vertices); v = np.empty(c * 3, 'f4'); me.vertices.foreach_get('co', v); w = np.array(x.matrix_world); q = len(me.loop_triangles); f = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('vertices', f); l = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('loops', l); p = np.empty(q, 'i4'); me.loop_triangles.foreach_get('polygon_index', p)
        cn = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); z = np.empty(len(me.polygons), 'i4'); me.attributes['zone'].data.foreach_get('value', z); VV.append(v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); FF.append(f.reshape(-1, 3) + k); NN.append(cn.reshape(-1, 3)[l].reshape(-1, 3, 3) @ np.linalg.inv(w[:3, :3])); CC.append(G[z[p]]); k += c
    return [np.concatenate(a).astype('f8' if i != 1 else 'i8') for i, a in enumerate((VV, FF, NN, CC))]


D0 = gather(); print('сетка %.0f с' % (time.time() - t))
for k in sys.argv[4].split(','):
    ref = len(k) == 2 and k[0] == 'p'
    if ref:
        J = json.load(open(os.environ['CAMS'])); E = J['e']; q = k[1]; i = 'GWFD'.index(q); hasattr(m, 'photo') and m.photo(o, q, E[5 + 2 * i], E[6 + 2 * i]); D = gather(); W, H = W0[q]; ex, ey, ez, yaw, pit, rol, lf = J['cams'][q]; eye = np.array([ex, ey, ez]); foc = math.exp(lf) * W; f = np.array([math.cos(pit) * math.cos(yaw), math.cos(pit) * math.sin(yaw), math.sin(pit)]); a, b = E[13 + 2 * i], E[14 + 2 * i]; Q = 1300 / W
    else: D = D0; e, a_, l = SHOTS[k][:3]; W, H = 1500, 900; eye = np.array(e, float); f = np.array(a_, float) - eye; f /= np.linalg.norm(f); rol = 0.; foc = l / 36 * W; a = b = 0.; Q = .8
    Q *= float(os.environ.get('KSC', 1)); foc *= Q; W, H = int(W * Q), int(H * Q); r = np.cross(f, [0, 0, 1]) if abs(f[2]) < .99 else np.array([0., -1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); c, s = math.cos(rol), math.sin(rol); R = np.stack([c * r + s * u, -(c * u - s * r), f])
    # сдвиг главной точки: рисуем кадр шире и вырезаем нужное
    dx, dy = int(round(a * W)), int(round(b * W)); PW, PH = W + 2 * abs(dx), H + 2 * abs(dy); fn = f'{out}/{mod}_{k}.jpg'; ras.shade(D[0], D[1], D[2], D[3], eye, R, foc, PW, PH, fn, sun=(.45, -.62, .66) if k in ('fr', 'rr', 'pG', 'pW', 'pD', 'noser', 'sr') else (.35, .62, .66))
    if ref:
        from PIL import Image; im = Image.open(fn).convert('RGB').crop((abs(dx) - dx, abs(dy) - dy, abs(dx) - dx + W, abs(dy) - dy + H)); ph = Image.open(os.environ['REFS'] + f'/{REF[q]}.jpg').convert('RGB').resize(im.size); z = Image.new('RGB', (W * 2, H)); z.paste(ph, (0, 0)); z.paste(im, (W, 0)); z.save(fn, quality=88); Image.blend(ph, im, .5).save(f'{out}/{mod}_{k}_mix.jpg', quality=88)
    print(k, round(time.time() - t, 1), flush=True)
