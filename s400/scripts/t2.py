"""Пусковая установка 5П85Т2: сборка автопоезда и позы."""
from common400 import *
import baz, trailer, boom400

R90 = math.pi / 2


def build(): baz.build(); trailer.build(); boom400.boom('T2'); boom400.tubes()


def assemble(o, hi=False):
    col = bpy.data.collections['Model']; g = lambda n: (o.pop(n, None), o.pop(n + '_hi', None))
    def put(pair, n, c, s, par, spin):
        for q, suf in zip(pair, ('', '_hi')):
            if q is None: continue
            x = q.copy(); x.name = n + suf; col.objects.link(x); x.parent = None; x.location = c; x.rotation_euler = (0, spin, 0 if s > 0 else math.pi); o[n + suf] = x
            if par and not suf and par in o: x.parent = o[par]; x.matrix_parent_inverse = M.Translation(-PARTS[par].pivot)
    w, sp, tw = g('T_Wheel'), g('T_Spare'), g('TR_Wheel'); k = 0
    for ax in baz.AX:
        for s in (1, -1): k += 1; put(w, f'Wheel_{k:02d}', (ax, s * baz.YW, baz.RZ), s, 'T_Frame', .37 * k)
    for ax in trailer.AX:
        for s in (1, -1): k += 1; put(tw, f'Wheel_{k:02d}', (ax, s * trailer.YW, trailer.RZ), s, 'Trailer', .41 * k)
    for i, c in enumerate(baz.SPARE): put(sp, f'Spare_{i + 1}', c, 1 if c[1] > 0 else -1, 'T_Body', .3 + i)
    for q in (*w, *sp, *tw): q and bpy.data.objects.remove(q)
    return o


def links(k):
    """k: доля подъёма 0..1 -> (угол рамы от вертикали вперёд, угол стрелы)."""
    a0 = math.atan2(trailer.H0.x - trailer.PF.x, trailer.H0.z - trailer.PF.z); a1 = -math.radians(52.2)
    f = k ** .80; g = k ** 1.12; return a0 + (a1 - a0) * f, R90 * g


def mats(k):
    """Матрицы рамы, стрелы, цилиндра и штока в осях прицепа."""
    a, th = links(k); PF, L = trailer.PF, (trailer.H0 - trailer.PF).length; H = PF + V((math.sin(a), 0, math.cos(a))) * L
    F = M.Translation(PF) @ M.Rotation(a, 4, 'Y'); B = M.Translation(H) @ M.Rotation(-th, 4, 'Y'); tip = B @ boom400.ROD; d = tip - trailer.CB; Q = M.Rotation(math.atan2(d.x, d.z), 4, 'Y')
    return F, B, M.Translation(trailer.CB) @ Q, M.Translation(tip) @ Q


def jack(n, d):
    """Опора: d 0..1. Поворот вниз вокруг продольной оси, тарелка ложится на землю."""
    c, s = trailer.JACKS[n]; v = trailer.PADV[n[0]].copy(); v.y *= s; L = math.hypot(v.y, v.z); a0 = math.atan2(v.z, abs(v.y)); a1 = -math.asin(min(1, (c.z - .035) / (L * 1.0))) if L > c.z - .035 else -R90
    ext = 1.; a = a0 + (a1 - a0) * d; rot = -s * (a0 - a) if s > 0 else (a0 - a)
    return M.Translation(c) @ M.Rotation(-s * (a0 - a), 4, 'X'), M.Rotation(-s * R90 * d, 4, 'X'), v


DROP = .057                                                                     # на сколько контейнеры в конце съезжают по стреле, чтобы встать на землю
def pose(o, k=0., j=0., steer=0., yaw=0., drop=0.):
    """k подъём контейнеров, j опоры, steer поворот колёс, yaw складывание автопоезда."""
    T = M.Translation(trailer.KP) @ M.Rotation(yaw, 4, 'Z') @ M.Translation(-trailer.KP); F, B, C, R = mats(k)
    for n, x in o.items():
        r = n.replace('_hi', '')
        if r == 'Lift_Frame': x.matrix_world = T @ F
        elif r == 'Lift_Cyl': x.matrix_world = T @ C
        elif r == 'Lift_Rod': x.matrix_world = T @ R
        elif r in ('Boom', 'Boom_Rig'): x.matrix_world = T @ B
        elif r.startswith('Tube'): x.matrix_world = T @ B @ M.Translation(PARTS[r].pivot - V((drop, 0, 0)))
        elif r.startswith('Jack_'): x.matrix_world = T @ jack(r[5:], j)[0]
        elif r.startswith('Pad_'): A, P, v = jack(r[4:], j); w = A @ M.Translation(v); x.matrix_world = T @ M.Translation(w.translation) @ P
        elif r in ('Trailer', 'Trailer_Cabin'): x.matrix_world = T @ M.Translation(PARTS[r].pivot)
        elif r.startswith('Wheel_'):
            i = int(r[6:]) - 1; s = 1 if i % 2 == 0 else -1; Z0 = 0 if s > 0 else math.pi; c = (baz.AX + trailer.AX)[i // 2]; W = M.Translation((c, s * (baz.YW if i < 6 else trailer.YW), baz.RZ if i < 6 else trailer.RZ)) @ M.Rotation(Z0 + (steer if i < 2 else 0), 4, 'Z') @ M.Rotation(.37 * i, 4, 'Y'); x.matrix_world = (T if i >= 6 else M.Identity(4)) @ W
    bpy.context.view_layer.update()


K, J, YAW, STEER = 0., 0., 0., 0.
def place(o): assemble(o); pose(o, K, J, STEER, YAW, DROP if K == 1 else 0.)
SHOTS = {'fr': ((7.5, -9.5, 3.0), (-4.6, 0, 1.6), 42), 'side': ((-5.0, 26, 2.0), (-5.0, 0, 1.75), 50), 'rr': ((-19.5, -7.5, 3.2), (-9.8, 0, 1.9), 48), 'top': ((3.5, -11.5, 13.0), (-5.0, 0, .9), 42), 'cab': ((.5, 5.5, 4.6), (-3.4, 0, 2.5), 48), 'mid': ((-6.0, -8.5, 3.0), (-7.0, 0, 1.4), 40)}
