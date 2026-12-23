"""Клип рига поверх фона Cycles: python compose_rig.py <папка .raw> <камера> <ширина> <папка кадров>
Кадры .raw делает web/render.mjs: линейный цвет, домноженный на альфу, 16 бит, снизу вверх. Фон: plates.py <камера> <ширина> <сэмплы> bg.
HAZE=x,y,z: слабое марево выхлопа из этой точки (на съёмке 874523 у работающего генератора дыма почти не видно)."""
import sys, glob
from compose import *


class Haze:
    """Прозрачные клубы: рождаются в точке, всплывают, их сносит ветром. Зациклены на period секунд."""
    def __init__(s, cam, W, p, period=4., n=26):
        s.o, s.b0, s.b1, s.b2 = [np.asarray(a, float) for a in cam_rays(cam, W, W * 9 // 16)]; s.W, s.p, s.T, s.n = W, np.array(p), period, n; r = np.random.default_rng(3); s.r = r.random((n, 5)); g = [gaussian_filter(r.random((128, 128)), q, mode='wrap') for q in (12, 5, 2.2)]; t = sum((a - a.mean()) / a.std() * w for a, w in zip(g, (.6, .5, .3))); y, x = np.mgrid[-1:1:128j, -1:1:128j]; s.k = (np.clip(1 - np.hypot(x, y), 0, 1) ** 1.3 * np.clip(.75 + .45 * t, 0, 2)).astype(np.float32)

    def draw(s, im, t, col=(.34, .33, .33), a0=.085):
        M = np.linalg.inv(np.column_stack((s.b0 + s.b1 * s.W * .5 + s.b2 * s.W * 9 / 32, s.b1, s.b2)))
        for i in range(s.n):
            u = ((t / s.T + i / s.n) % 1.); q = s.r[i]; age = u * s.T * .8; P = s.p + np.array((.35 * age + (q[0] - .5) * .5 * age, .9 * age + (q[1] - .5) * .4 * age, 1.05 * age ** .8 + (q[2] - .5) * .2)); a = M @ (P - s.o); x, y = a[1] / a[0] + s.W / 2, a[2] / a[0] + s.W * 9 / 32; R = (.10 + .55 * age ** .8) * np.linalg.norm(s.b0 + s.b1 * s.W * .5 + s.b2 * s.W * 9 / 32) / np.linalg.norm(s.b1) / np.linalg.norm(P - s.o)
            A = a0 * min(1, u * 9) * (1 - u) ** 1.4; m = cv2.warpAffine(s.k, cv2.getRotationMatrix2D((64, 64), 360 * q[3] + 40 * u * (q[4] - .5), 1), (128, 128)); S = max(3, int(2 * R)); m = cv2.resize(m, (S, S)) * A; X, Y = int(x - S / 2), int(y - S / 2); x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + S, im.shape[1]), min(Y + S, im.shape[0])
            if x1 > x0 and y1 > y0: w = m[y0 - Y:y1 - Y, x0 - X:x1 - X, None]; im[y0:y1, x0:x1] = im[y0:y1, x0:x1] * (1 - w) + np.array(col, np.float32) * w
        return im


if __name__ == '__main__':
    src, cam, W, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; H = W * 9 // 16; os.makedirs(out, exist_ok=True); d = os.path.join(CACHE, 'plates', f'{cam}_{W}_bg'); P = rd(d, 'sky') + rd(d, 'sun'); hz = Haze(cam, W, [float(a) for a in os.environ['HAZE'].split(',')]) if os.environ.get('HAZE') else None
    sx = round(-CAMS[cam].get('sx', 0.) * W)      # кадры машины сняты без сдвига, сдвигаем картинку
    for f in sorted(glob.glob(os.path.join(src, '*.raw'))):
        n = os.path.basename(f)[:-4]; p = os.path.join(out, n + '.png')
        if os.path.exists(p) or os.path.getsize(f) < W * H * 8: continue
        q = np.fromfile(f, np.uint16).reshape(H, W, 4)[::-1].astype(np.float32); q = np.pad(q, ((0, 0), (sx, 0), (0, 0)))[:, :W] if sx else q; im = q[..., :3] / 8191 + P * (1 - q[..., 3:] / 65535)
        if hz: im = hz.draw(im, int(n) / 30)
        im = grade(im, exposure=.4); cv2.imwrite(p, (im[..., ::-1] * 255 + np.random.default_rng(int(n)).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2])
