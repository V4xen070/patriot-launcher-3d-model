"""Риг: пустышки CTRL_*, ограничения и драйверы-кривые (без Python-выражений). Ноль всех CTRL = походная поза.
python rig.py  ->  anim/Patriot_Anim.blend и таблица отклонений от сцен Deployed и Travel."""
import bpy, math, sys, json
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from common import *

HITCH, AZ, ELV = Vector((0, -1.56, 1.6)), Vector((0, 6.58, 1.7)), Vector((0, 7.40, 2.10)); ELEV_DEG, WR = 35.5, .63
WHEEL_Y = {1: -6.85, 3: -5.33, 5: -2.11, 7: -.645, 9: 5.594, 11: 7.061}; REAR = (WHEEL_Y[5] + WHEEL_Y[7]) / 2; TRAILER_AX = (WHEEL_Y[9] + WHEEL_Y[11]) / 2
STEER_MAX = math.degrees(math.asin((REAR - WHEEL_Y[1]) / 13.87))        # габаритный диаметр разворота 91 фут (FAS), наружное переднее колесо


def ackermann(delta, l, x):
    """Угол колеса на плече l и борту x при общем угле delta (рад) передней тележки. + = поворот налево (к +X)."""
    if abs(delta) < 1e-6: return 0.
    L = REAR - (WHEEL_Y[1] + WHEEL_Y[3]) / 2; R = L / math.tan(delta); return math.atan(l / (R - x))


def outrigger(t):
    """Плоская кинематика опоры, t: 0 походное, 1 на земле. Координаты (u наружу, z), углы в градусах от горизонтали."""
    th = 87.5 + (-14.3 - 87.5) * t; A = np.array((.90, 1.44 + .03 * t)); La, Lf = 1.5768, 1.478; c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); tip = A + La * np.array((c, s)); F_ = np.array((.95, .90))
    def joint(tipk, ph, fa):  # точка вилки в осях стойки для крайней позы
        e = F_ + Lf * np.array((math.cos(math.radians(fa)), math.sin(math.radians(fa)))) - tipk; c, s = math.cos(math.radians(ph)), math.sin(math.radians(ph)); return np.array((e[0] * c + e[1] * s, -e[0] * s + e[1] * c))
    j = joint(np.array((.969, 3.015)), 29., 80.) * (1 - t) + joint(np.array((2.428, 1.08)), 0., -16.7) * t
    f = lambda p: np.linalg.norm(tip + np.array((j[0] * math.cos(p) - j[1] * math.sin(p), j[0] * math.sin(p) + j[1] * math.cos(p))) - F_) - Lf
    lo, hi = math.radians(-12), math.radians(75); g = np.linspace(lo, hi, 400); v = [f(q) for q in g]; r = [g[i] - v[i] * (g[i + 1] - g[i]) / (v[i + 1] - v[i]) for i in range(399) if v[i] * v[i + 1] <= 0]; want = math.radians(29 * (1 - t)); ph = min(r, key=lambda q: abs(q - want)) if r else want
    e = tip + np.array((j[0] * math.cos(ph) - j[1] * math.sin(ph), j[0] * math.sin(ph) + j[1] * math.cos(ph))) - F_; fa = math.atan2(e[1], e[0])
    lug = F_ + np.array((.7749 * math.cos(fa) - .3052 * math.sin(fa), .7749 * math.sin(fa) + .3052 * math.cos(fa))); B = np.array((.71, .92)); ca = math.atan2(*(lug - B)[::-1])
    ax = np.array((math.sin(ph), -math.cos(ph))); inner = tip + ax * (.384 + .008 * t); pad = inner + ax * .600; pt = math.radians(88) * (1 - t) ** 1.0
    return dict(Arm=(*A, math.radians(th)), Fork=(*F_, fa), Cyl=(*B, ca), Rod=(*lug, ca), Leg=(*tip, ph), Inner=(*inner, ph), Pad=(*pad, pt))


def empty(name, loc, parent=None, size=.4, kind='PLAIN_AXES'):
    o = bpy.data.objects.new(name, None); o.empty_display_size = size; o.empty_display_type = kind; bpy.context.scene.collection.objects.link(o); o.rotation_mode = 'XYZ'
    if parent: o.parent = parent; o.matrix_parent_inverse = Matrix.Translation(parent['rest']).inverted()
    o.location = loc; o['rest'] = list(loc); return o


def attach(o, p, M):
    """Поставить o в мировую матрицу M походной позы и привязать к пустышке p (все пустышки в нуле, без поворота)."""
    o.parent = p; o.matrix_parent_inverse = Matrix.Translation(p['rest']).inverted(); o.matrix_basis = M


def curve_driver(o, path, idx, src, prop, xs, ys):
    """Значение свойства x100 -> кривая по точкам. Выражение простое, Blender считает его без запуска Python.
    x100 нужен, потому что ключи ближе 0,01 Blender сливает в один."""
    fc = o.driver_add(path, idx) if idx is not None else o.driver_add(path); d = fc.driver; d.type = 'SCRIPTED'; d.expression = 'v*100'; v = d.variables.new(); v.name = 'v'
    if prop.startswith('rot'): v.type = 'TRANSFORMS'; v.targets[0].id = src; v.targets[0].transform_type = 'ROT_' + prop[-1]; v.targets[0].transform_space = 'LOCAL_SPACE'
    else: v.type = 'SINGLE_PROP'; v.targets[0].id = src; v.targets[0].data_path = f'["{prop}"]'
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    fc.keyframe_points.add(len(xs) - len(fc.keyframe_points)); fc.keyframe_points.foreach_set('co', np.column_stack((np.asarray(xs) * 100, ys)).ravel())
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    fc.extrapolation = 'CONSTANT'; fc.update()


def build():
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND); D, T = bpy.data.scenes['Deployed'], bpy.data.scenes['Travel']; bpy.context.window.scene = D
    for s in (D, T): s.view_layers[0].update()
    ref = {'D': {}, 'T': {}}; objs = [o for o in D.objects if o.type == 'MESH' and o.name not in ('Ground', 'Hoses_T')]
    for o in objs: q = T.objects.get('Hoses_T_T' if o.name == 'Hoses_D' else o.name + '_T'); ref['D'][o.name] = o.matrix_world.copy(); ref['T'][o.name] = q.matrix_world.copy()
    hz = np.array([v.co[:] for v in bpy.data.objects['Hoses_T'].data.vertices])
    drive = empty('CTRL_Drive', (0, REAR, 0), None, 2.2, 'ARROWS'); hitch = empty('CTRL_Hitch', HITCH, drive, .9); az = empty('CTRL_Azimuth', AZ, hitch, 1.6, 'CIRCLE'); el = empty('CTRL_Elevation', ELV, az, 1.2); steer = empty('CTRL_Steer', (0, WHEEL_Y[1] - 1.6, .63), drive, .7, 'SINGLE_ARROW')
    mp = ref['T']['Mast'].translation; mast = empty('CTRL_Mast', mp, el, .5); lights = empty('CTRL_Lights', (0, REAR, 4.5), drive, .3)
    for k in ('headlights', 'markers', 'brake', 'warning'): lights[k] = 0.
    gen = empty('CTRL_Genset', (0, -.92, 1.94), hitch, .5)      # только дрожь работающего генератора
    pose = {}; TR = ('Trailer', 'Genset'); inst = lambda n: Matrix.Translation((0, 0, 0))
    def P(o, p): attach(o, p, ref['T'][o.name])
    for o in objs:
        n = o.name
        if n.startswith(('Wheel_', 'Hub_', 'Out_', 'Cyl_')) or n.endswith('_Decals') and n.startswith('Canister') or n == 'Mast': continue
        if n.startswith(('Launcher', 'Canister')): P(o, el)
        elif n in ('Turntable', 'Hoses_D'): P(o, az)
        elif n.startswith('Genset'): P(o, gen)
        elif n.startswith(TR): P(o, hitch)
        else: P(o, drive)
    P(bpy.data.objects['Mast'], mast)
    for i in range(1, 5):
        if f'Canister_{i}_Decals' in ref['T']: P(bpy.data.objects[f'Canister_{i}_Decals'], el)      # у PAC-3 надписи в самой текстуре
    # колёса: поворот -> качение -> меш
    for i in range(1, 13):
        w = bpy.data.objects[f'Wheel_{i:02d}']; h = bpy.data.objects[f'Hub_{i:02d}']; c = ref['T'][w.name].translation; par = drive if i <= 8 else hitch
        if i <= 4:
            s = empty(f'STEER_{i:02d}', c, par, .5); l = REAR - c.y; xs = np.radians(np.linspace(-30, 30, 121)); curve_driver(s, 'rotation_euler', 2, steer, 'rot_Z', xs, [ackermann(a, l, c.x) for a in xs]); par = s
        r = empty(f'ROLL_{i:02d}', c, par, .35); P(w, r); P(h, r)
    for i in (13, 14):
        for n in (f'Wheel_{i}_spare', f'Hub_{i}'): P(bpy.data.objects[n], drive)
    # цилиндры подъёма
    for s, x in (('L', 1.), ('R', -1.)):
        b, rd = bpy.data.objects['Cyl_Body_' + s], bpy.data.objects['Cyl_Rod_' + s]; P(b, az); P(rd, az); top = empty('AIM_Rod_' + s, ref['T'][rd.name].translation, el, .15); bot = empty('AIM_Body_' + s, ref['T'][b.name].translation, az, .15)
        c = b.constraints.new('DAMPED_TRACK'); c.target = top; c.track_axis = 'TRACK_Z'
        c = rd.constraints.new('COPY_LOCATION'); c.target = top; c = rd.constraints.new('DAMPED_TRACK'); c.target = bot; c.track_axis = 'TRACK_NEGATIVE_Z'
    tie = bpy.data.objects['Cyl_Tie']; P(tie, az); c = tie.constraints.new('COPY_LOCATION')      # стяжка едет вместе с корпусами на 0,35 м от оси
    q = bpy.data.objects.new('AIM_Tie', None); D.collection.objects.link(q); q.empty_display_size = .1; q.parent = bpy.data.objects['Cyl_Body_L']; q.location = (0, 0, .35); c.target = q; c.use_x = False
    # опоры
    ts = np.linspace(0, 1, 49); K = [outrigger(t) for t in ts]
    for tag, sx in (('FL', 1), ('FR', -1), ('RL', 1), ('RR', -1)):
        y = ref['T'][f'Out_Arm_{tag}'].translation.y; ct = empty(f'CTRL_Outrigger_{tag}', (sx * .95, y, .9), hitch, .5); ct['deploy'] = 0.; ct.id_properties_ui('deploy').update(min=0., max=1., soft_min=0., soft_max=1.)
        for part in ('Arm', 'Fork', 'Cyl', 'Rod', 'Leg', 'Inner', 'Pad'):
            o = bpy.data.objects[f'Out_{part}_{tag}']; e = empty(f'OUT_{part}_{tag}', (sx * K[0][part][0], y, K[0][part][1]), ct, .12); a0 = K[0][part][2]; M = ref['T'][o.name].copy(); attach(o, e, M)
            curve_driver(e, 'location', 0, ct, 'deploy', ts, [sx * k[part][0] for k in K]); curve_driver(e, 'location', 2, ct, 'deploy', ts, [k[part][1] for k in K]); curve_driver(e, 'rotation_euler', 1, ct, 'deploy', ts, [-sx * (k[part][2] - a0) for k in K])
            if part == 'Arm': P(bpy.data.objects[f'Out_Decals_{tag}'], e); d = bpy.data.objects[f'Out_Decals_{tag}']; d.matrix_basis = o.matrix_basis.copy()
    # шланги: переход между двумя готовыми формами
    h = bpy.data.objects['Hoses_D']; me = h.data.copy(); me.name = 'Hoses_Rig'; dz = np.array([v.co[:] for v in me.vertices]); h.data = me; h.name = 'Hoses'; me.vertices.foreach_set('co', hz.astype(np.float32).ravel()); h.shape_key_add(name='Travel'); kb = h.shape_key_add(name='Deployed'); kb.data.foreach_set('co', dz.astype(np.float32).ravel()); kb.value = 0
    xs = np.radians(np.linspace(-ELEV_DEG, 0, 37)); curve_driver(me.shape_keys.key_blocks['Deployed'], 'value', None, el, 'rot_X', xs, np.linspace(1, 0, 37)); ref['D']['Hoses'] = ref['D'].pop('Hoses_D'); ref['T']['Hoses'] = ref['T'].pop('Hoses_D')
    for o in list(D.objects):
        if o.name.startswith(('Patriot_Root', 'Outrigger_')) or o.name == 'Hoses_T' or o.type in ('CAMERA', 'LIGHT') or o.name == 'Ground': bpy.data.objects.remove(o)
    for o in list(T.objects): bpy.data.objects.remove(o)
    bpy.data.scenes.remove(T); D.name = 'Rig'; return D, ref


def set_pose(d, elev=None, mast=None):
    e = d if elev is None else elev; m = d if mast is None else mast; bpy.data.objects['CTRL_Elevation'].rotation_euler.x = -math.radians(ELEV_DEG * e); bpy.data.objects['CTRL_Mast'].rotation_euler.x = -math.radians(39.5 * m)
    for t in ('FL', 'FR', 'RL', 'RR'): bpy.data.objects[f'CTRL_Outrigger_{t}']['deploy'] = float(d); bpy.data.objects[f'CTRL_Outrigger_{t}'].update_tag()


def compare(sc, ref):
    sc.view_layers[0].update(); rows = []
    for n, M in ref.items():
        W = bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world; d = (W.translation - M.translation).length * 1000; a = math.degrees(W.to_quaternion().rotation_difference(M.to_quaternion()).angle); rows.append((n, d, min(a, 360 - a)))
    return rows


if __name__ == '__main__':
    sc, ref = build(); out = {}
    for tag, v in (('Travel', 0.), ('Deployed', 1.)):
        set_pose(v); r = compare(sc, ref[tag[0]]); out[tag] = r; b = sorted(r, key=lambda q: -q[1])[:4]; c = sorted(r, key=lambda q: -q[2])[:3]
        print(tag, 'деталей', len(r), 'макс сдвиг %.3f мм' % b[0][1], 'макс угол %.4f°' % c[0][2], '|', [(n, round(d, 2)) for n, d, _ in b], [(n, round(a, 3)) for n, _, a in c])
    json.dump(out, open(os.path.join(CACHE, 'rig_check.json'), 'w')); set_pose(0.); bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CACHE, 'Patriot_Anim.blend'), compress=True); print('saved', round(os.path.getsize(os.path.join(CACHE, 'Patriot_Anim.blend')) / 1e6, 1), 'MB', 'steer max', round(STEER_MAX, 1))
