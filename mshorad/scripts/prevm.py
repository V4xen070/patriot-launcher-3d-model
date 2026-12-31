"""Быстрые кадры формы: prevm.py <модуль> <папка> <0|1 лёгкая> <кадры через запятую>. Кадр pA…pD: камера настоящего снимка (файл камер в CAMS), рядом кладётся сам снимок из REFS."""
import sys, os, json, time, math, importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hull import *
import shot, ras, numpy as np
shot.GREY.update(vio=(.22, .10, .40), blue=(.10, .32, .42), cloth2=(.09, .12, .07), lensg=(.25, .75, .10), lensc=(.05, .55, .60), cream=(.80, .72, .42), tan=(.60, .42, .26), wood=(.55, .36, .16), lamp_y=(.75, .22, .10), canvas=(.24, .23, .15))
mod, out, lite = sys.argv[1], sys.argv[2], sys.argv[3] == '1'; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); lib.LITE = lite
m = importlib.import_module(mod); m.build(); o = finish(hi=not lite); hasattr(m, 'place') and m.place(o); os.environ.get('POSE') and m.pose(o, **json.loads(os.environ['POSE'])); bpy.context.view_layer.update(); T = {n: tris(x) for n, x in o.items() if not n.endswith('_hi')}; print(T, 'всего', sum(T.values()), 'сборка %.0f с' % (time.time() - t))
only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None
VV, FF, NN, CC, OO = [], [], [], [], []; k = 0; dg = bpy.context.evaluated_depsgraph_get()
for n, x in o.items():
    if only and n.replace('_hi', '') not in only: continue
    me = x.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); c = len(me.vertices); v = np.empty(c * 3, 'f4'); me.vertices.foreach_get('co', v); w = np.array(x.matrix_world); q = len(me.loop_triangles); f = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('vertices', f); l = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('loops', l); p = np.empty(q, 'i4'); me.loop_triangles.foreach_get('polygon_index', p)
    cn = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); z = np.empty(len(me.polygons), 'i4'); me.attributes['zone'].data.foreach_get('value', z); G = np.array([shot.GREY[a] for a in ZONES]); VV.append(v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); FF.append(f.reshape(-1, 3) + k); NN.append(cn.reshape(-1, 3)[l].reshape(-1, 3, 3) @ np.linalg.inv(w[:3, :3])); CC.append(G[z[p]]); OO += [n] * c; k += c
V_, F_, N_, C_ = [np.concatenate(a).astype('f8' if i != 1 else 'i8') for i, a in enumerate((VV, FF, NN, CC))]; OO = np.array(OO); print('сетка %.0f с' % (time.time() - t))
for k in sys.argv[4].split(','):
    v = V_
    if k[0] == 'p' and len(k) == 2:
        J = json.load(open(os.environ['CAMS'])); W, H = {'A': (2000, 1428), 'B': (1999, 1428), 'C': (2000, 1333), 'D': (1999, 1333)}[k[1]]; ex, ey, ez, yaw, pit, rol, lf = J['cams'][k[1]]; eye = np.array([ex, ey, ez]); foc = math.exp(lf) * W; f = np.array([math.cos(pit) * math.cos(yaw), math.cos(pit) * math.sin(yaw), math.sin(pit)])
        if k[1] == 'A': v = v.copy(); b = ~np.char.startswith(OO.astype(str), 'Wheel'); v[b, 2] += J['e'][2] + J['e'][3] * (v[b, 0] + 2)
    else: e, a, l = m.SHOTS[k][:3]; W, H = 1500, 900; eye = np.array(e, float); f = np.array(a, float) - eye; f /= np.linalg.norm(f); rol = 0.; foc = l / 36 * W
    Q = .55 if k[0] == 'p' and len(k) == 2 else .8; Q *= float(os.environ.get('KSC', 1)); foc *= Q; W, H = int(W * Q), int(H * Q)
    r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f); c, s = math.cos(rol), math.sin(rol); R = np.stack([c * r + s * u, -(c * u - s * r), f]); im = ras.shade(v, F_, N_, C_, eye, R, foc, W, H, f'{out}/{mod}_{k}.jpg', sun=(.45, -.62, .66) if k in ('fr', 'rr', 'pB', 'pD') else (.35, .62, .66))
    if len(k) == 2 and k[0] == 'p' and 'REFS' in os.environ:
        from PIL import Image; ph = Image.open(os.environ['REFS'] + '/' + {'A': '6612526', 'B': '6612524', 'C': '6612525', 'D': '9019268'}[k[1]] + '.jpg').convert('RGB').resize(im.size); z = Image.new('RGB', (im.width, im.height * 2)); z.paste(ph, (0, 0)); z.paste(im, (0, im.height)); z.save(f'{out}/{mod}_{k}.jpg', quality=88); Image.blend(ph, im, .5).save(f'{out}/{mod}_{k}_mix.jpg', quality=88)
    print(k, round(time.time() - t, 1), flush=True)
