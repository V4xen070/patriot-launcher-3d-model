"""Риг радара: те же пустышки CTRL_*, что у пусковой. Ноль всех CTRL = походная поза. Меши, развёртки и текстуры не меняются.
python rig_radar.py  ->  cache/radar/Radar_Anim.blend и таблица отклонений от сцен Deployed и Travel."""
import bpy, json
from mathutils import Matrix, Vector
from common_radar import *
from rig import empty, attach, curve_driver
CONTROLS = ('CTRL_Drive', 'CTRL_Hitch', 'CTRL_Azimuth', 'CTRL_Elevation', 'CTRL_Steer', 'CTRL_Lights')


def ackermann(delta, l, x):
    if abs(delta) < 1e-6: return 0.
    R = LT / math.tan(delta); return math.atan(l / (R - x))


def lamp_drivers(lights):
    """Огни загораются от свойств CTRL_Lights: headlights, markers, brake. Базовые цвета ламп не меняются."""
    def drv(sock, expr, props):
        d = sock.driver_add('default_value').driver; d.type = 'SCRIPTED'; d.expression = expr
        for n, p in props: v = d.variables.new(); v.name = n; v.type = 'SINGLE_PROP'; v.targets[0].id = lights; v.targets[0].data_path = f'["{p}"]'
    def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for n, col, expr, props in (('M_lamp_clear', (1, .93, .78), 'a*30', [('a', 'headlights')]), ('M_lamp_amber', (1, .42, .05), 'a*4', [('a', 'markers')]), ('M_lamp_red', (1, .035, .012), 'a*1.5+b*14', [('a', 'markers'), ('b', 'brake')])):
        m = bpy.data.materials[n]; b = bsdf(m); [m.node_tree.links.remove(k) for k in list(m.node_tree.links) if k.to_socket in (b.inputs['Emission Color'], b.inputs['Emission Strength'])]; b.inputs['Emission Color'].default_value = (*col, 1); drv(b.inputs['Emission Strength'], expr, props)
    src = bpy.data.materials['M_radar_trl_b']      # лампы прицепа: копия материала, светится сам рисунок линзы
    for ob, name, expr, props in (('Radar_Trailer_Stoplights', 'M_radar_stop', 'a*1.2+b*14', [('a', 'markers'), ('b', 'brake')]), ('Radar_Trailer_Markers', 'M_radar_marker', 'a*5', [('a', 'markers')])):
        m = src.copy(); m.name = name; nt = m.node_tree; b = bsdf(m); tex = next(k.from_socket for k in nt.links if k.to_socket == b.inputs['Base Color']); gm = nt.nodes.new('ShaderNodeGamma'); gm.inputs[1].default_value = 2.2; nt.links.new(tex, gm.inputs[0]); nt.links.new(gm.outputs[0], b.inputs['Emission Color']); drv(b.inputs['Emission Strength'], expr, props); bpy.data.objects[ob].data.materials[0] = m


def build():
    bpy.ops.wm.open_mainfile(filepath=SRC_RADAR); D, T = bpy.data.scenes['Deployed'], bpy.data.scenes['Travel']; bpy.context.window.scene = D
    for s in (D, T): s.view_layers[0].update()
    objs = [o for o in D.objects if o.type == 'MESH' and o.name != 'Ground']; ref = {'D': {o.name: o.matrix_world.copy() for o in objs}, 'T': {o.name: T.objects[o.name + '_T'].matrix_world.copy() for o in objs}}; ob = bpy.data.objects
    drive = empty('CTRL_Drive', (0, REAR, 0), None, 2.2, 'ARROWS'); hitch = empty('CTRL_Hitch', HITCH, drive, .9); az = empty('CTRL_Azimuth', AZ, hitch, 2.2, 'CIRCLE'); el = empty('CTRL_Elevation', ELV, az, 1.4); steer = empty('CTRL_Steer', (0, -8.45, .63), drive, .7, 'SINGLE_ARROW'); lights = empty('CTRL_Lights', (0, REAR, 4.5), drive, .3)
    for k in ('headlights', 'markers', 'brake'): lights[k] = 0.; lights.id_properties_ui(k).update(min=0., max=1., soft_min=0., soft_max=1.)
    def P(o, p): attach(o, p, ref['T'][o.name])
    for o in objs:
        n = o.name
        if n.startswith(('Wheel_', 'Hub_', 'Radar_Wheel', 'Radar_Hub', 'RadarOut_', 'Lift_')): continue
        P(o, el if n.startswith('Antenna') else az if n.startswith('Shelter') else hitch if n.startswith('Radar_') else drive)
    for i, (n, x, y, r) in enumerate(WHEELS):      # колёса: поворот -> качение -> меш
        rad = n[0] == 'R'; w, h = ob[f'Radar_Wheel_{n[1]}' if rad else f'Wheel_{n}'], ob[f'Radar_Hub_{n[1]}' if rad else f'Hub_{n}']; c = ref['T'][w.name].translation; par = hitch if rad else drive
        if i < 4:
            s = empty(f'STEER_{n}', c, par, .5); xs = np.radians(np.linspace(-30, 30, 121)); curve_driver(s, 'rotation_euler', 2, steer, 'rot_Z', xs, [ackermann(a, REAR - c.y, c.x) for a in xs]); par = s
        q = empty(f'ROLL_{n}', c, par, .35); P(w, q); P(h, q)
    for i in (13, 14):
        for n in (f'Wheel_{i}_spare', f'Hub_{i}'): P(ob[n], drive)
    es = np.linspace(0, ELEV, 55); K = [lift(e) for e in es]; xs = np.radians(es)      # цилиндры антенны
    for s in 'LR':
        b, r = ob['Lift_Body_' + s], ob['Lift_Rod_' + s]
        for o, e in ((b, empty('LIFT_Body_' + s, ref['T'][b.name].translation, az, .15)), (r, empty('LIFT_Rod_' + s, ref['T'][r.name].translation, az, .15))):
            P(o, e); curve_driver(e, 'rotation_euler', 0, el, 'rot_X', xs, [k[2] for k in K])
            if o is r: curve_driver(e, 'location', 1, el, 'rot_X', xs, [k[0] for k in K]); curve_driver(e, 'location', 2, el, 'rot_X', xs, [k[1] for k in K])
    ts = np.linspace(0, 1, 61); K = [outrigger(t) for t in ts]
    for tag in OUTS:
        sx = 1 if tag[1] == 'L' else -1; y = ref['T'][f'RadarOut_Arm_{tag}'].translation.y; ct = empty(f'CTRL_Outrigger_{tag}', (sx * .95, y, .9), hitch, .5); ct['deploy'] = 0.; ct.id_properties_ui('deploy').update(min=0., max=1., soft_min=0., soft_max=1.)
        for part in PARTS:
            o = ob[f'RadarOut_{part}_{tag}']; e = empty(f'OUT_{part}_{tag}', (sx * K[0][part][0], y, K[0][part][1]), ct, .12); P(o, e); a0 = K[0][part][2]
            curve_driver(e, 'location', 0, ct, 'deploy', ts, [sx * k[part][0] for k in K]); curve_driver(e, 'location', 2, ct, 'deploy', ts, [k[part][1] for k in K]); curve_driver(e, 'rotation_euler', 1, ct, 'deploy', ts, [-sx * (k[part][2] - a0) for k in K])
    for o in list(D.objects):
        if o.name in ('MPQ53_Root', 'Radar_Root', 'Radar_Azimuth', 'Radar_Elevation', 'Tractor_Root', 'Ground') or o.name.startswith('Radar_Outrigger_') or o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o)
    for o in list(T.objects): bpy.data.objects.remove(o)
    bpy.data.scenes.remove(T); D.name = 'Rig'; lamp_drivers(lights); return D, ref


def set_pose(d, elev=None):
    bpy.data.objects['CTRL_Elevation'].rotation_euler.x = math.radians(ELEV * (d if elev is None else elev))
    for t in OUTS: o = bpy.data.objects[f'CTRL_Outrigger_{t}']; o['deploy'] = float(d); o.update_tag()


def compare(sc, ref):
    sc.view_layers[0].update(); g = bpy.context.evaluated_depsgraph_get(); rows = []
    for n, M in ref.items():
        me = bpy.data.objects[n].data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = np.c_[v.reshape(-1, 3)[::7], np.ones(len(v.reshape(-1, 3)[::7]))]; W = np.array(bpy.data.objects[n].evaluated_get(g).matrix_world); rows.append((n, float(np.abs((v @ W.T - v @ np.array(M).T)[:, :3]).max()) * 1000))
    return sorted(rows, key=lambda q: -q[1])


if __name__ == '__main__':
    sc, ref = build(); out = {}
    for tag, v in (('Travel', 0.), ('Deployed', 1.)): set_pose(v); r = compare(sc, ref[tag[0]]); out[tag] = r; print(tag, 'деталей', len(r), 'наибольшее расхождение точек %.3f мм' % r[0][1], [(n, round(d, 3)) for n, d in r[:4]])
    json.dump(out, open(os.path.join(RC, 'rig_check.json'), 'w')); set_pose(0.); bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=RIGR, compress=True); print('saved', round(os.path.getsize(RIGR) / 1e6, 1), 'MB', 'объектов', len(sc.objects), 'материалы', [m.name for m in bpy.data.materials])
