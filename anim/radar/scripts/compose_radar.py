"""Кадры роликов радара. python compose_radar.py day <папка .raw> <камера> <ширина> <папка кадров> <клип> <сколько кадров ждать>   разобранные .raw удаляются
                        python compose_radar.py night <lfront|lrear> <ширина> <папка кадров>        огни из plates_radar.py lights"""
import sys, glob
sys.argv, ARG = ['x'], sys.argv
from cams_radar import *
from compose import *
STEPS = {'lfront': (('mark', 1.0), ('head', 2.2)), 'lrear': (('mark', 1.0), ('head', 1.6), ('brake', 2.6), ('brake', -3.7))}; DUR = 5.0


def warp(P, cam, W, L):
    """Кусок полосы фона для повёрнутой камеры. L: поворот и фокусное каждого подкадра, среднее даёт размытие движения."""
    H = W * 9 // 16; w0, h0, f0, to = plate(cam, W); K = lambda f, w, h: np.array(((f, 0, -(w / 2 - .5)), (0, -f, -(h / 2 - .5)), (0, 0, -1.))); R0 = look(PAN[cam]['loc'], to); o = 0.
    for r, f in L: o = o + cv2.warpPerspective(P, K(f0, w0, h0) @ R0.T @ r @ np.linalg.inv(K(f * W, W, H)), (W, H), flags=(cv2.INTER_CUBIC if f * W > f0 * .7 else cv2.INTER_AREA) | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE) / len(L)
    return o


def day(src, cam, W, out, clip='', want=0):
    H = W * 9 // 16; L = pan_cams(cam, clip, int(os.environ.get('SUB', 3)), int(os.environ.get('OUTFPS', 30))) if cam in PAN else None
    os.makedirs(out, exist_ok=True); d = os.path.join(CACHE, 'plates', f'{cam}_{W}_bg'); P = rd(d, 'sky') + rd(d, 'sun')
    while True:
      F = [f for f in sorted(glob.glob(os.path.join(src, '*.raw'))) if os.path.getsize(f) == W * H * 8]
      if not F:
          if len(glob.glob(os.path.join(out, '*.png'))) >= want: break
          time.sleep(.5); continue
      for f in F:
        n = os.path.basename(f)[:-4]; p = os.path.join(out, n + '.png')
        q = np.fromfile(f, np.uint16).reshape(H, W, 4)[::-1].astype(np.float32); B = P if L is None else warp(P, cam, W, L[int(n)]); im = q[..., :3] / 8191 + B * (1 - q[..., 3:] / 65535); im = grade(im, exposure=.4)
        t = f[:-4] + '.png'; cv2.imwrite(t, (im[..., ::-1] * 255 + np.random.default_rng(int(float(n))).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(t, p); os.remove(f)      # готовый кадр появляется сразу целиком


def night(cam, W, out):
    H = W * 9 // 16; D = os.path.join(CACHE, 'plates', f'{cam}_{W}_rlights'); P = {p: rd(D, p) for p in ('sky', 'sun', 'mark', 'head', 'brake')}; q = exr(os.path.join(D, 'sky.exr')); s = type('S', (), {})(); s.pos = np.stack([next(v for k, v in q.items() if k.endswith('Position.' + a)) for a in 'XYZ'], -1); s.W, s.H = W, H
    base = Shot.moon(None, P['sky'], 0) + Shot.moon(None, P['sun'], 1) + Shot.stars(s); os.makedirs(out, exist_ok=True); done = {}
    for f in range(int(DUR * 30)):
        lv = dict(mark=0., head=0., brake=0.)
        for n, t0 in STEPS[cam]: k = 1 - math.exp(-max(0., f / 30 - abs(t0)) / (.055 if t0 > 0 else .075)); lv[n] = lv[n] * (1 - k) + (k if t0 > 0 else 0.)      # нить лампы разгорается и гаснет не мгновенно
        key = tuple(round(a, 4) for a in lv.values())
        if key not in done: im = grade(base * (1.9 if cam == 'lfront' else 3.0) + sum(P[n] * a for n, a in lv.items()), exposure=-.35, bloom=.16); done = {key: (im[..., ::-1] * 255 + np.random.default_rng(1).random(im.shape)).clip(0, 255).astype(np.uint8)}
        cv2.imwrite(os.path.join(out, f'{f:04d}.png'), done[key], [cv2.IMWRITE_PNG_COMPRESSION, 2])


if __name__ == '__main__': (day if ARG[1] == 'day' else night)(*[int(a) if a.isdigit() else a for a in ARG[2:]])
