"""Спрайт-лист чёрного выброса из трубы для ParticleEmitter Roblox (Flipbook Grid8x8): python sprite300.py -> s300/anim/roblox/eject_8x8_1024.png
Белый дым, огонь и пыль берутся готовые от Patriot: anim/roblox/. Тот же способ, что в anim/scripts/sprites.py."""
from comp300 import *
import sprites as S
import scene
S.OUT = os.path.join(ANIM, 'roblox'); S.SET['eject'] = dict(lo=(-8, -8, 0), hi=(8, 8, 17), dx=.22, T=2.2, w=14., z=7.5)


def jets(name, t):
    k = max(0., min(1., t / .02)) * max(0., 1 - max(0., t - .12) / .12); P = lambda i: np.array((.95 * math.cos(2.1 + 2.4 * i), .95 * math.sin(2.1 + 2.4 * i), 7. + .45 * math.sin(5. * i + 1)))
    return [dict(P=P(i), R=.80 * (.8 + .4 * (i * .618 % 1)), flat=1.1, Q=60. * k / 9, dens=1.6, temp=.10 * k, kick=5. * k, dust=1) for i in range(9)] if k > 0 else []


S.jets = jets; K.dust_rgb = S.dust_rgb = lambda t, second=False: (.045, .038, .034)
if "sheet" not in sys.argv: S.sim("eject")
p = json.load(open(os.path.join(CACHE, 'sim_spr_eject', 'meta.json'))); S.sheet('eject'); print('кадров', p['frames'])
