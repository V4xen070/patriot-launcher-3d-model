"""Проходы для пусков из труб 2-4 и для залпа: python merge300.py <камера> <ширина> <очередь труб, напр. 1234>
Берёт у каждой трубы только её изменившиеся пиксели, поэтому открытые раньше трубы остаются открытыми. Пишет папки c12, c123, c1234 и дополняет c2, c3, c4 недостающими проходами из c1.
Очередь из одной трубы (2, 3 или 4): вклеивает её в полный кадр, иначе вокруг трубы чёрный фон."""
import OpenEXR
from k300 import *
cam, W, seq = sys.argv[1], sys.argv[2], sys.argv[3]; P = lambda t: os.path.join(CACHE, 'plates', f'{cam}_{W}_c{t}')
def rd(t, n): q = {k: v.pixels for p in OpenEXR.File(os.path.join(P(t), n + '.exr')).parts for k, v in p.channels.items()}; return [v for k, v in q.items() if 'Combined' in k][0][..., :3].astype(np.float32), np.stack([q[f'ViewLayer.Position.{a}'] for a in 'XYZ'], -1).astype(np.float32)
def wr(t, n, rgb, pos): ch = {'ViewLayer.Combined.' + c: np.ascontiguousarray(rgb[..., i]) for i, c in enumerate('RGB')}; ch.update({f'ViewLayer.Position.{a}': np.ascontiguousarray(pos[..., i]) for i, a in enumerate('XYZ')}); os.makedirs(P(t), exist_ok=True); OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, ch).write(os.path.join(P(t), n + '.exr'))
def link(t, n):
    a, b = os.path.join(P(t), n + '.exr'), os.path.join(P(1), n + '.exr')
    if not os.path.exists(a) and os.path.exists(b): os.makedirs(P(t), exist_ok=True); os.symlink(b, a)
from scipy.ndimage import binary_dilation
S0, p0 = rd(1, 'sky0'); U0, _ = rd(1, 'sun0'); s1, p1 = rd(1, 'sky'); u1, _ = rd(1, 'sun'); e = np.abs(p0).max(2) + S0.max(2) == 0; S0[e], U0[e], p0[e] = s1[e], u1[e], p1[e]      # вне рамки кадр тот же
cur = [S0.copy(), U0.copy(), p0.copy()]
for i, c in enumerate(seq):
    for n in ('sky0', 'sun0', 'f0', 'f1', 'f2', 'f3', 'f4'): link(c, n)
    s, p = rd(c, 'sky'); u, _ = rd(c, 'sun'); m = binary_dilation(np.abs(p - p0).max(2) > .02, iterations=2) & (np.hypot(p[..., 0] - TUBES[int(c)][0], p[..., 1] - TUBES[int(c)][1]) < .62); m |= binary_dilation(np.hypot(p0[..., 0] - TUBES[int(c)][0], p0[..., 1] - TUBES[int(c)][1]) < .56, iterations=1) & (p0[..., 2] > Z_TOP - .02)
    t = seq[:i + 1]; one = len(seq) == 1 and c != '1'
    if one: [os.remove(f) for f in (os.path.join(P(c), n + '.exr') for n in ('sky0', 'sun0')) if os.path.islink(f)]      # иначе запись ушла бы по ссылке в проходы первой трубы
    if i or one: wr(t, 'sky0', cur[0], cur[2]); wr(t, 'sun0', cur[1], cur[2])
    for q, a in zip(cur, (s, u, p)): q[m] = a[m]
    if i or one: wr(t, 'sky', cur[0], cur[2]); wr(t, 'sun', cur[1], cur[2]); [link(t, n) for n in ('f0', 'f1', 'f2', 'f3', 'f4')]
    print(cam, W, t, 'пикселей трубы', int(m.sum()))
