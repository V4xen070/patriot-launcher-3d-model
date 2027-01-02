"""Быстрые кадры формы без текстур: python mk_view.py <модуль> <папка> <0 подробная|1 игровая> <кадры через запятую> [поза]
Кадры: fl fr rl rr top rts sl sr nose stern или photo:<имя> из PHOTOS модуля (рядом ляжет сам снимок и их наложение _mix)."""
from mk import *
import time, json, numpy as np, ras, shot, fitcam
T0 = time.time(); m = start(); out, lite, names = sys.argv[2], sys.argv[3] == '1', sys.argv[4].split(','); POSE = m.POSE[sys.argv[5]] if len(sys.argv) > 5 else {}
os.makedirs(out, exist_ok=True); o = make(m, lite, POSE); n = {k: tris(x) for k, x in o.items() if not k.endswith('_hi')}
print('треугольники по деталям:', n); print('ВСЕГО', sum(n.values()), '| больше 20000:', [k for k in n if n[k] > 20000], '| габарит', [round(q, 2) for q in frame(o)[1] - frame(o)[0]], '| низ', round(frame(o)[0].z, 3))
G = np.array([shot.GREY.get(z, getattr(m, 'GREY', {}).get(z, (.4, .4, .4))) for z in ZONES])


def gather():
    VV, FF, NN, CC, k = [], [], [], [], 0; dg = bpy.context.evaluated_depsgraph_get()
    for x in o.values():
        me = x.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); w = np.array(x.matrix_world); c, q = len(me.vertices), len(me.loop_triangles)
        v = np.empty(c * 3, 'f4'); me.vertices.foreach_get('co', v); f = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('vertices', f); l = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('loops', l); p = np.empty(q, 'i4'); me.loop_triangles.foreach_get('polygon_index', p)
        cn = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', cn); z = np.empty(len(me.polygons), 'i4'); me.attributes['zone'].data.foreach_get('value', z)
        VV.append(v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); FF.append(f.reshape(-1, 3) + k); NN.append(cn.reshape(-1, 3)[l].reshape(-1, 3, 3) @ np.linalg.inv(w[:3, :3])); CC.append(G[z[p]]); k += c
    return [np.concatenate(a).astype('i8' if i == 1 else 'f8') for i, a in enumerate((VV, FF, NN, CC))]


D = gather()
for k in names:
    fn = f'{out}/{m.__name__}_{k.replace("photo:", "photo_")}.jpg'
    if k.startswith('photo:'):
        from PIL import Image; s = m.PHOTOS[k[6:]]; ph = Image.open(s['file']).convert('RGB'); W, H = ph.size; az, el, dist = s['from']
        mod_pose = s.get('pose', {}); mod_pose and (m.pose(o, **mod_pose), bpy.context.view_layer.update()); D1 = gather() if mod_pose else D; c = (frame(o)[0] + frame(o)[1]) / 2
        p, e = fitcam.fit(s['points'], W, H, (math.radians(az), math.radians(el), 0, *c, math.log(dist), math.log(1.2))); eye, R, f = fitcam.cam(p); q = 1300 / W; w, h = 1300, int(H * q)
        print(k, 'ошибка точек, пикселей: средняя %.1f, наибольшая %.1f, это %.2f%% ширины снимка' % (e.mean(), e.max(), e.mean() / W * 100)); ras.shade(*D1, eye, R, f * w, w, h, fn, ground=False)
        im = Image.open(fn).convert('RGB').resize((w, h)); ph = ph.resize((w, h)); z = Image.new('RGB', (w * 2, h)); z.paste(ph, (0, 0)); z.paste(im, (w, 0)); z.save(fn, quality=88); Image.blend(ph, im, .5).save(fn[:-4] + '_mix.jpg', quality=88); m.pose(o, **POSE)
    else:
        e, a, l = view(o, k); W, H = 1440, 900; f = np.array((a - e).normalized()); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); ras.shade(*D, np.array(e), np.stack((r, -u, f)), l / 36 * W, W, H, fn, sun=(-.42 if e.x < 0 else .42, -.55 if e.y < 0 else .55, .72))
    print(fn, round(time.time() - T0), 'с', flush=True)
