"""Основа новой модели. В своём модуле: from mk import *  и дальше Part, box, prism, rev, cyl, pipe, carve.
Оси: X вперёд, Y влево, Z вверх, метры. Ноль стоит на земле."""
import sys, os
KIT = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(KIT)
sys.path[:0] = [os.getcwd(), KIT] + [os.path.join(ROOT, q, 'scripts') for q in ('mshorad', 's400', 's300')]
from common400 import *          # Part, V, M, Z, ZONES, PARTS, rrect, circle, rpoly, carve, both, ring, wheel, lamp, turn, grate, strip, cap…
import lib
from lib import hull_bm, prism_bm
from hull import coin, washer    # круглая бобышка и болт с шайбой


def zones(*names):
    """Добавляет свои зоны окраски. Звать в начале модуля, до деталей."""
    for n in names:
        if n not in Z: Z[n] = len(ZONES); ZONES.append(n)


def copies(o, base, items):
    """Повторяющаяся деталь: items = {имя копии: (родитель или None, матрица)}. Копии делят одну сетку и одни карты."""
    col = bpy.data.collections['Model']
    for suf in ('', '_hi'):
        src = o.pop(base + suf, None)
        if src is None: continue
        for name, (parent, m) in items.items():
            x = src.copy(); x.name = name + suf; col.objects.link(x); x.parent = None
            if parent: x.parent = o[parent]; x.matrix_parent_inverse = M.Translation(-PARTS[parent].pivot)
            x.matrix_basis = m; o[x.name] = x
        bpy.data.objects.remove(src)


def turn_to(o, angles):
    """angles = {деталь: (угол в градусах, 'X'|'Y'|'Z')}: поворот вокруг своей оси (pivot)."""
    for name, x in o.items():
        b = name.replace('_hi', '')
        if b in angles: a, ax = angles[b]; x.matrix_basis = M.Translation(PARTS[b].pivot) @ M.Rotation(math.radians(a), 4, ax)
    bpy.context.view_layer.update()


def make(mod, lite, pose=None):
    """Собирает машину: {имя: объект}. lite=True игровая сетка, False подробная (из неё запекаются карты)."""
    lib.PARTS.clear(); lib.LITE = lite; mod.build(); o = lib.finish(hi=not lite); mod.place(o); mod.pose(o, **(pose or {})); bpy.context.view_layer.update(); return o


def frame(o):
    """Габарит: (нижний угол, верхний угол)."""
    P = [x.matrix_world @ V(c) for x in o.values() for c in x.bound_box]; return V([min(p[i] for p in P) for i in range(3)]), V([max(p[i] for p in P) for i in range(3)])


VIEWS = {'fl': (1, .72, .34), 'fr': (1, -.72, .34), 'rl': (-1, .72, .34), 'rr': (-1, -.72, .34), 'top': (-.35, -.05, 1.), 'rts': (.55, .55, .95), 'sl': (0, 1, .04), 'sr': (0, -1, .04), 'nose': (1, .12, .10), 'stern': (-1, -.12, .10)}


def view(o, name, lens=45., aspect=1.6):
    """Камера из готового набора VIEWS: (глаз, цель, объектив). Машина целиком входит в кадр."""
    lo, hi = frame(o); c = (lo + hi) / 2; d = V(VIEWS[name]).normalized(); r = d.cross(V((0, 0, 1))).normalized() if abs(d.z) < .99 else V((0, 1, 0)); u = r.cross(d); k = 36 / lens / 2; s = 0
    for p in (V((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)): q = p - c; s = max(s, abs(q.dot(r)) / k + q.dot(d), abs(q.dot(u)) / (k / aspect) + q.dot(d))
    return c + d * s * 1.06, c, lens


def start():
    import importlib; bpy.ops.wm.read_factory_settings(use_empty=True); return importlib.import_module(sys.argv[1])
