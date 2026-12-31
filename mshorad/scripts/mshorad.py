"""M-SHORAD целиком."""
from hull import *
import hull, tur, gear
from lib import PARTS


FN = {'hull': 2.4, 'tur': 3.2, 'wheel': 2.0, 'radar': 2.0, 'kit': 2.0, 'msl': 1.8}                 # сколько мелочи оставлять в игровой сетке


def build(only=None):
    def f(k): lib.FINE = FN[k]
    f('hull'); p = hull.body(); hull.stern(p); gear.driver(); f('tur'); tur.build(); f('wheel'); gear.wheel_s(); f('radar'); gear.radar(); f('kit'); gear.kit(); f('msl'); gear.missiles(); lib.FINE = 1.


def pose(o, yaw=0., gun=0., pod=0., hell=0., sight=(0., 0.), recoil=0., hatch=0., driver=0., ramp=0., cutter=0., steer=0., roll=0.):
    """Поза. Углы в градусах: yaw поворот башни влево, gun/pod/hell подъём пушки, контейнера и «Хеллфайров», sight поворот и наклон прицела, steer руль; hatch, driver, ramp, cutter 0…1; recoil откат ствола в метрах; roll качение колёс в радианах."""
    R = lambda a, ax: M.Rotation(math.radians(a), 4, ax); A1 = math.radians(steer); G = {'Turret': R(yaw, 'Z'), 'Gun': R(-gun, 'Y'), 'Pod': R(-pod, 'Y'), 'HellfireMount': R(-hell, 'Y'), 'SightYoke': R(sight[0], 'Z'), 'Sight': R(-sight[1], 'Y'), 'GunBarrel': M.Translation((-recoil, 0, 0)), 'CommanderHatch': R(90 * (1 - hatch), 'Y'), 'DriverHatch': R(-100 * driver, 'Y'), 'Ramp': R(-95 * ramp, 'Y'), 'WireCutter': R(-84 * cutter, 'Y')}
    for n, x in o.items():
        b = n.replace('_hi', '')
        if b in G: x.matrix_basis = M.Translation(PARTS[b].pivot) @ G[b]
        elif b.startswith('Wheel_'): i = int(b[-1]) - 1; x.matrix_basis = gear.wheel_m(i, 1 if b[-2] == 'L' else -1, (A1, A1 * .62, 0., 0.)[i], roll)
    'StingerFins' in o and setattr(o['StingerFins'], 'hide_render', True); bpy.context.view_layer.update()


SHOTS = {**hull.SHOTS, **tur.SHOTS, 'rts': ((7.5, 6.5, 9.5), (-2.1, 0, .9), 52), 'rl': ((-10.2, 5.6, 3.0), (-2.3, 0, 1.4), 48), 'fl': ((5.2, 5.4, 3.2), (-2.0, 0, 1.45), 42), 'fr': ((5.2, -5.6, 2.8), (-2.0, 0, 1.45), 42), 'rr': ((-9.4, -5.6, 3.2), (-2.3, 0, 1.5), 42), 'wh': ((1.2, 3.4, .9), (-.5, 1.2, .6), 50), 'front': ((3.6, 1.6, 2.3), (.7, .1, 1.6), 50), 'side': ((-3.6, 3.6, 2.0), (-3.6, 1.2, 1.85), 40), 'stern': ((-8.4, 2.4, 2.4), (-5.2, 0, 1.6), 50)}


def place(o): gear.place(o); pose(o)
