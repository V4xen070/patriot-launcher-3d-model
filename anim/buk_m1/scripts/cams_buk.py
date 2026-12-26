"""Камеры роликов Бука и движение камеры. Перёд машины -Y, левый борт +X.
Камера стоит на месте. PAN: она поворачивается вслед за машиной, фон снят один раз широкой полосой из той же точки, поэтому параллакса нет."""
from common_buk import *
from field import TO_SUN, SUN_E
CAMS = {      # положение, цель, фокусное при матрице 36 мм
    'deploy': dict(loc=(13.6, -13.0, 2.5), tgt=(.1, -.25, 3.05), lens=37),       # развёртывание, спереди слева
    'rear': dict(loc=(12.6, 13.4, 3.1), tgt=(0, .1, 2.6), lens=35),              # сзади слева: сворачивание
    'rts': dict(loc=(21, -16.5, 25), tgt=(0, .1, 3.7), lens=62),                 # вид из стратегии
    'rtsturn': dict(loc=(38, -45, 44), tgt=(5.6, -10.2, .6), lens=52),           # поворот сверху, весь путь в кадре
    'wide': dict(loc=(31, -13, 3.0), tgt=(0, -6.2, 6.6), lens=37),               # пуск сбоку
    'tracks': dict(loc=(6.1, -1.9, 1.02), tgt=(1.4, .35, .80), lens=30),         # гусеница крупно
}
PAN = {'pass': dict(loc=(24., -9.0, 1.8), z=2.0, lens=46, y0=9., y1=-27.),     # машина проезжает мимо
       'stop': dict(loc=(7.4, 7.2, 2.2), z=2.0, lens=30, y0=0., y1=-10.)}          # торможение, задние огни

if os.path.exists(os.path.join(VEH, 'cams_own.json')): _o = json.load(open(os.path.join(VEH, 'cams_own.json'))); CAMS.update(_o.get('cams', {})); PAN.update(_o.get('pan', {}))      # у машины свои камеры


def look(o, t): z = np.asarray(o, float) - np.asarray(t, float); z /= np.linalg.norm(z); x = np.cross((0, 0, 1.), z); x /= np.linalg.norm(x); return np.column_stack((x, np.cross(z, x), z))


def pan_rot(name, P, soft=.35):
    """Поворот камеры на каждый момент: цель это машина, сглаженная по времени. P: (n,2) путь, шаг 1/240 с"""
    from scipy.ndimage import gaussian_filter1d
    c = PAN[name]; o = np.array(c['loc']); Q = gaussian_filter1d(P, soft * 240, axis=0, mode='nearest'); return np.array([look(o, (*q, c['z'])) for q in Q])


def plate(name, W):
    """Полоса фона: ширина, высота, фокусное в точках, куда смотрит. При повороте камеры фон смазан, поэтому полоса вдвое мельче кадра"""
    c = PAN[name]; o = np.array(c['loc']); f = c['lens'] / 36 * W * .6; H = W * 9 // 16; E = np.array([(x, y) for x in (-.5, 0, .5) for y in (-H / W / 2, 0, H / W / 2)]); V = np.concatenate([np.c_[E * 36 / c['lens'], -np.ones(9)] @ look(o, (0, y, c['z'])).T for y in np.linspace(c['y0'], c['y1'], 60)])
    a = np.unwrap(np.arctan2(V[:, 0], V[:, 1])); a = (a - a[0] + math.pi) % (2 * math.pi) - math.pi + a[0]; m = (a.min() + a.max()) / 2; t = o + 10 * np.array((math.sin(m), math.cos(m), -.01)); u = V @ look(o, t); w, h = (int(math.ceil(2 * np.abs(u[:, k] / u[:, 2]).max() * f / 16) * 16 + 32) for k in (0, 1)); return w, h, f, t


def proj(lens, W, H, n=.1, r=3000.):
    f, a = lens / 36., W / H; P = np.zeros((4, 4)); P[0, 0], P[1, 1], P[2, 2], P[2, 3], P[3, 2] = 2 * f, 2 * f * a, -(r + n) / (r - n), -2 * r * n / (r - n), -1; return P
