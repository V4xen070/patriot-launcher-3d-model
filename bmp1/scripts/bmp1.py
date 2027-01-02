"""БМП-1 (объект 765Сп2) с ПТУР «Малютка», игровая модель. Черновик крупных форм: с фотографиями ещё не сверен."""
from b1dim import *
import b1hull, b1tur, b1gear

RUN = ['RoadWheel', 'Sprocket', 'Idler', 'Roller', 'Link']
HATCHES = ['DriverHatch', 'HatchL1', 'HatchL2', 'HatchR1', 'HatchR2', 'DoorL', 'DoorR']

ATLAS = {
    'hull': (['Hull', 'Fenders', 'Fittings', 'TrimVane'], ['Gear'], 'cab'),
    'hatch': (HATCHES, ['Hull'], 'cab'),
    'turret': (['Turret', 'Gun', 'Missile', 'Cupola'], ['Hull'], 'cab'),
    'gear': (['Gear'], ['Hull', 'Fenders'], 'chassis'),
    'run': (RUN, [], 'wheel')}

AWAY = {'Turret': (0, 0, 5), 'Gun': (0, 0, 7), 'Missile': (0, 0, 9), 'Cupola': (0, 5, 5), 'DriverHatch': (0, 5, 0), 'TrimVane': (5, 0, 0),
        'HatchL1': (0, 5, 3), 'HatchL2': (0, 5, 6), 'HatchR1': (0, -5, 3), 'HatchR2': (0, -5, 6), 'DoorL': (-5, 2, 0), 'DoorR': (-5, -2, 0),
        **{k: (0, 0, 0) for k in RUN}}

MAT = {'paint': ((78, 86, 52), .56, 0, 1), 'track': ((72, 64, 54), .52, .55, 0), 'rubber': ((36, 35, 34), .85, 0, 0), 'steel': ((110, 106, 100), .42, 1, 0), 'glass': ((20, 28, 30), .07, 0, 0)}
GREY = {'track': (.23, .19, .16)}
# Пушка и ракета задевают корпус при некоторых поворотах: нужный угол подъёма не меньше 9° (yaw 25), 13° (30), 9° (35), 5° (40) над командирской башенкой
# и до 15° при стрельбе прямо назад (люки и труба). Остальные углы свободны от горизонтали.
POSE = {'travel': {}, 'combat': dict(yaw=-40., gun=10.), 'dismount': dict(doors=1., hatches=1., driver=1.)}


def build():
    """Собирает детали. Порядок: сначала родители."""
    b1hull.build(); b1tur.build(); b1gear.build()


def place(o): b1gear.place(o)


def pose(o, yaw=0., gun=0., doors=0., hatches=0., driver=0., vane=0.):
    """yaw поворот башни влево, gun подъём пушки (градусы); doors, hatches, driver, vane от 0 до 1."""
    G = {'Turret': (yaw, 'Z'), 'Gun': (-gun, 'Y'), 'DoorL': (-94 * doors, 'Z'), 'DoorR': (94 * doors, 'Z'), 'DriverHatch': (-100 * driver, 'Z'), 'TrimVane': (-75 * vane, 'Y')}
    G.update({f'Hatch{s}{i}': ((100 if s == 'L' else -100) * hatches, 'X') for s in 'LR' for i in (1, 2)})
    turn_to(o, G)
    for n, x in o.items():                                     # люк водителя сначала приподнимается над перископами, потом поворачивается
        if n.replace('_hi', '') == 'DriverHatch': x.matrix_basis = M.Translation((0, 0, .075 * min(1., 12 * driver))) @ x.matrix_basis
    bpy.context.view_layer.update()
