"""Клип after_launch: спустя минуту после пуска. python after_launch.py <сим> <камера> <ширина> <папка> [кадров]
Пустой контейнер, остаток крышки в раме, обломки на земле, лёгкая копоть у проёма и редкая струйка дыма. Копоть слабая намеренно: на кадрах DVIDS сразу после пуска торец почти чистый."""
import sys
from compose import *
from compose_rig import Haze


def soot(s):
    """Затемнение вокруг проёма и заднего торца в осях контейнера, рваное по краю."""
    L = s.local(s.pos); y, z = L[..., 1], L[..., 2] - (0. if PAC3 else .405); w, h = (.16, .16) if PAC3 else (.45, .41); d = np.maximum(np.maximum(np.abs(y) - w, np.abs(z) - h), 0.); r = np.random.default_rng(5); g = sum(gaussian_filter(r.random((256, 256)), q, mode='wrap') * k for q, k in ((9, 9.), (3, 2.))); g = (g - g.mean()) / g.std()
    u, v = ((y + 1) * 110).astype(int) % 256, ((z + 1) * 60 + L[..., 0] * 25).astype(int) % 256; n = g[u, v].astype(np.float32); near = (np.abs(y) < 1.) & (np.abs(z) < 1.) & (s.dist < 9e5)
    f = np.exp(-np.maximum(d - .02 * n, 0) / .10) * np.clip((-2.45 - L[..., 0]) / .35, 0, 1) * .38; b = np.exp(-d / .16) * np.clip((L[..., 0] - 2.35) / .5, 0, 1) * .34; k = np.where(near, np.clip((f + b) * (1 + .25 * n), 0, .55), 0).astype(np.float32); return cv2.GaussianBlur(k, (0, 0), .7)


if __name__ == '__main__':
    sim, cam, W, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; N = int(sys.argv[5]) if len(sys.argv) > 5 else 120; V = Vol(sim, json.load(open(os.path.join(CACHE, 'sim_' + sim, 'meta.json')))['can']); s = Shot(V, cam, W); os.makedirs(out, exist_ok=True); s.R.near = .5 / 30
    k = soot(s); base = (s.sky + s.sun) * (1 - k[..., None] * np.array((1., 1.02, 1.05), np.float32)); one = np.ones((8, 8, 8), F); lo = np.array((-9e3, -9e3, -9e3), F)      # дыма нет: пропускание света равно единице
    mc, cov, md = s.R.render(V.meta['frames'] / FPS, s.zl, np.array(TO_SUN), V.sunc, V.skyc * .9, V.skyc * 1.1 + V.gndc * .2, V.gndc * .9, np.zeros((1, 3)), np.zeros((1, 3)), one * 0, one, lo, 2.5e3, 4, {'missile'}); c = cov[..., None]; base = np.where(c > 0, mc + (1 - c) * base, base)
    H1 = Haze(cam, W, can_point(V.can, COVER_X, .05 if PAC3 else .25), period=4., n=22); H2 = Haze(cam, W, can_point(V.can, REAR_X), period=4., n=16)
    for f in range(N):
        im = H1.draw(H2.draw(base.copy(), f / 30 + .37, (.62, .62, .64), .06), f / 30, (.80, .80, .82), .13); im = grade(im, exposure=.4); cv2.imwrite(os.path.join(out, f'{f:04d}.png'), (im[..., ::-1] * 255 + np.random.default_rng(f).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2])
