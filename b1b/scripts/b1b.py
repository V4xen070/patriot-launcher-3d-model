"""B-1B целиком: сборка деталей и позы."""
from bsys import *
import bsys


def build(msl=True):
    skins(); tail(); canards()
    for sg, s in ((1, 'L'), (-1, 'R')): wing(sg, s)
    nacelles(); gear()
    if msl: missiles()


R4 = lambda a, ax: M.Rotation(math.radians(a), 4, ax)


def _look(a, b):
    """Кратчайший поворот направления a в направление b."""
    return V(a).rotation_difference(V(b)).to_matrix().to_4x4()


AF_, AX_ = math.degrees(AF), hinge()[1]
FK = dict(e=.33, dz=-.12, ang=36., yaw=.75)                                       # ход закрылка: назад, вниз, угол, разворот из-за сужения ниши


def flap(f, sg):
    """Закрылок: сначала выезжает назад по рельсам, затем опускается вокруг линии щели."""
    q = lambda a, b: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (f - a) / (b - a)))); e = FK['e'] * (.75 * q(0, .55) + .25 * f); t = FK['ang'] * (.85 * q(.12, 1.) + .15 * f)
    return M.Translation((-e, 0, FK['dz'] * q(.05, 1.))) @ R4(-sg * (AF_ + FK['yaw'] * q(0, .7)), 'Z') @ R4(-t, 'Y') @ R4(sg * AF_, 'Z')


def bases(sweep=15., slats=0., flaps=0., spoil=0., gear=1., gdoor=None, bay1=0., bay2=0., bay3=0., stab=0., roll=0., rudder=0., drum1=0., drum2=0., drum3=0., wheels=0., steer=0., squat=0., bog=0.):
    """Матрицы подвижных деталей. sweep угол крыла, градусы 15…67,5; slats, flaps, spoil 0…1; gear 1 выпущено, 0 убрано; gdoor открытие створок шасси (None: по положению стоек); bay1…3 створки отсеков 0…1; stab, rudder градусы; drum поворот барабана, градусы; wheels путь колёс, м; squat ход амортизаторов, м (плюс: колесо уходит вверх); оба числом или тройкой (нос, левая, правая); bog наклон тележек, градусы."""
    tri = lambda q: dict(zip('NLR', q)) if isinstance(q, (tuple, list)) else dict.fromkeys('NLR', q); wheels, squat = tri(wheels), tri(squat)
    B = {}; t = 1 - gear; sm = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (x - a) / (b - a))))
    for sg, s in ((1, 'L'), (-1, 'R')):
        B['Wing_' + s] = R4(sg * sweep, 'Z')
        B['Slats_' + s] = M.Translation((.31 * slats, 0, -.105 * slats ** 2)) @ R4(17 * slats * slats, 'Y'); B['Flaps_' + s] = flap(flaps, sg); B['Spoilers_' + s] = M.Rotation(math.radians((spoil if not isinstance(spoil, (tuple, list)) else spoil[s == 'R']) * 60), 4, V((AX_.x * sg, AX_.y, AX_.z * sg)))
        B['Stab_' + s] = R4(-stab - sg * roll, 'Y')
        for k, a in (('Bay1', bay1), ('Bay2', bay2), ('Bay3', bay3)): B[f'{k}_Door_{s}'] = R4(sg * 97 * a, 'X')
        u = sm(.05, .74, t); d0 = V((MW[0] - MG[0], (MW[1] - MG[1]) * sg, MW[2] - MG[2])); r = R4(92.1 * sm(.10, 1, u), 'Y') @ R4(-30.7 * sg * sm(0, .55, u), 'X'); k = sm(.08, .60, u); ln = d0.length; g = M.Translation((1.12 * k, 0, .20 * u)) @ r
        B['MainGear_' + s] = g; B['Bogie_' + s] = M.Translation(V((0, 0, squat[s])) - d0.normalized() * (.95 * k)) @ r.inverted() @ R4(-14 * math.sin(math.pi * min(1, u * 1.15)) + bog, 'Y')
        for n_, (a0, b0) in (('BraceF_', BF), ('BraceA_', BA)): a0, b0 = V((a0[0], a0[1] * sg, a0[2])), V((b0[0], b0[1] * sg, b0[2])); m0 = V((MG[0], MG[1] * sg, MG[2])); B[n_ + s] = M.Translation((0, 0, .20 * u)) @ _look(b0 - a0, m0 + g @ (b0 - m0) - a0)
        for i in (1, 2): B[f'MainWheel_{s}{i}'] = R4(math.degrees(wheels[s] / .585) % 360, 'Y')
        o = sm(0, .16, t) * (1 - sm(.76, 1, t)); od = o if gdoor is None else gdoor; B['MainDoor_' + s] = R4(-sg * 86 * od, 'X'); B['LegDoor_' + s] = R4(sg * 90 * (1 - sm(.74, 1, t)), 'X'); B['NoseDoor_' + s] = R4(sg * 101 * (1 - sm(.72, 1, t)), 'X')
    u = sm(.03, .70, t); B['NoseGear'] = R4(-97 * u, 'Y'); B['NoseWheel'] = M.Translation((0, 0, squat['N'])) @ R4(steer, 'Z') @ R4(math.degrees(wheels['N'] / .435) % 360, 'Y'); B['NoseDoor_Aft'] = R4(114 * (1 - sm(.72, 1, t)), 'Y')
    B['Rudder'] = R4(rudder, 'Z'); B['Drum_1'] = R4(drum1, 'X'); B['Drum_2'] = R4(drum2, 'X'); B['Drum_3'] = R4(drum3, 'X'); return B


def pose(o, **kw):
    B = bases(**kw)
    for n, x in o.items():
        b = n.replace('_hi', '')
        if b in B: p = PARTS[b]; x.matrix_basis = M.Translation(p.pivot) @ B[b]
    bpy.context.view_layer.update()


POSE = {'ground': dict(sweep=15., gear=1.), 'land': dict(sweep=15., gear=1., slats=1., flaps=1., stab=-4), 'cruise': dict(sweep=25., gear=0.), 'dash': dict(sweep=67.5, gear=0.), 'attack': dict(sweep=45., gear=0., bay1=1., bay2=1., bay3=1.)}
