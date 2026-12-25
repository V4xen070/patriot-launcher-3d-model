"""С-300ПС, пусковая 5П85С: сборка и две позы."""
from lib import *
import lib, launcher, wheels, maz, cab, f3s

PV = maz.PV


def build():
    maz.frame(); maz.jacks(); maz.deck(); maz.deck_gear(); cab.cab(); cab.hood(); cab.bumper(); cab.mast(); f3s.f3s()
    launcher.build(maz.LB); (wheels.wheel_lite if lib.LITE else wheels.wheel_maz)('Wheel_00')


def assemble(o, hi=False):
    """Расставляет восемь колёс из одного образца."""
    col = bpy.data.collections['Model']; base = [o.pop(n, None) for n in ('Wheel_00', 'Hub_00')]; hb = [o.pop(n + '_hi', None) for n in ('Wheel_00', 'Hub_00')]
    k = 0
    for x in maz.AX:
        for s in (1, -1):
            k += 1; w = None
            for q, nm in zip(base + hb, ('Wheel', 'Hub', 'Wheel', 'Hub')):
                if q is None: continue
                c = q.copy(); c.name = f'{nm}_{k:02d}' + ('_hi' if q in hb else ''); c.parent = None; col.objects.link(c); o[c.name] = c
                if nm == 'Wheel' and q in base: w = c; c.location = (x, s * maz.YW, .75); c.rotation_euler = (0, .37 * k, 0 if s > 0 else math.pi)
                elif q in base: c.parent = w; c.matrix_parent_inverse = M.Identity(4); c.location = (0, 0, 0)
                else: c.location = (x, s * maz.YW, .75); c.rotation_euler = (0, .37 * k, 0 if s > 0 else math.pi)
    for q in base + hb:
        if q: bpy.data.objects.remove(q)
    return o


def pose(o, deployed, deg=None):
    """Трубы вертикально за кормой или уложены вдоль машины."""
    a = -math.radians(deg) if deg is not None else -math.pi / 2 if deployed else 0; R = M.Rotation(a, 4, 'Y'); T = M.Translation(PV) @ R
    base = PV + maz.LB; tip = T @ launcher.CYL_BOOM; d0 = (launcher.CYL_BOOM - maz.LB).normalized(); d = (tip - base).normalized(); Q = d0.rotation_difference(d).to_matrix().to_4x4()
    for n, x in o.items():
        r = n.replace('_hi', '')
        if r == 'Boom' or n == 'Boom_Rig_hi': x.matrix_world = T
        elif n.endswith('_hi') and r.startswith('Tube'): x.matrix_world = T @ M.Translation(PARTS[r].pivot)
        elif r == 'Lift_Cyl': x.matrix_world = M.Translation(base) @ Q
        elif r == 'Lift_Rod': x.matrix_world = M.Translation(tip) @ Q
        elif r.startswith('Jack_'): x.location = PARTS[r].pivot + V((0, 0, -.50 if deployed else 0))
    bpy.context.view_layer.update()
