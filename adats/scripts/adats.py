"""ADATS на «Брэдли» целиком."""
from bhull import *
import bhull, btur, bgear
from lib import PARTS


def build(only=None): bhull.build(); lib.FINE = 3.6; btur.turret(); btur.optics(); btur.launcher(); btur.gun(); btur.radar(); lib.FINE = 1.; bgear.parts()


def pose(o, yaw=0., lift=0., gun=0., eye=0., radar=0., ramp=0., driver=0., recoil=0., left=0., right=0.):
    """Углы в градусах: yaw поворот башни влево, lift подъём пакетов, gun подъём пушки, eye наклон прицельной головки, radar поворот антенны; ramp, driver 0…1; recoil откат ствола, м; left, right пройденный путь гусениц, м."""
    R = lambda a, ax: M.Rotation(math.radians(a), 4, ax); G = {'Turret': R(yaw, 'Z'), 'Launcher': R(-lift, 'Y'), 'Gun': R(-gun, 'Y'), 'Optics': R(-eye, 'Y'), 'Radar': R(radar, 'Z'), 'Barrel': M.Translation((-recoil, 0, 0)), 'Ramp': R(-115 * ramp, 'Y'), 'DriverHatch': R(-24 * driver, 'Y')}
    for n, x in o.items():
        b = n.replace('_hi', '')
        if b in G: x.matrix_basis = M.Translation(PARTS[b].pivot) @ G[b]
        for k in bgear.KINDS:
            for s in (1, -1):
                if b == bgear.nm(k, s): x.matrix_basis = bgear.wheel_m(k, s, left if s > 0 else right)
    bpy.context.view_layer.update()


def photo(o, q, yaw, el): pose(o, yaw=23.8, lift=17.8, radar=-90) if q == 'D' else pose(o, yaw=math.degrees(yaw), radar={'W': -78, 'F': 60}.get(q, 0))


SHOTS = {**btur.SHOTS, **bgear.SHOTS, 'in': ((-8.6, -.9, 1.9), (-4.2, .1, 1.15), 48), 'rack': ((-6.6, 4.6, 3.3), (-3.7, 1.0, 1.8), 50), 'rts': ((8.5, 7.5, 11.0), (-2.2, 0, 1.0), 52)}


def place(o): bgear.place(o); pose(o)
