"""Клип рига поверх фона Cycles: python compose_rig.py <папка .raw> <камера> <ширина> <папка кадров>
Кадры .raw делает web/render.mjs: линейный цвет, домноженный на альфу, 16 бит, снизу вверх. Фон: plates.py <камера> <ширина> <сэмплы> bg."""
import sys, glob
from compose import *

if __name__ == '__main__':
    src, cam, W, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; H = W * 9 // 16; os.makedirs(out, exist_ok=True); d = os.path.join(CACHE, 'plates', f'{cam}_{W}_bg'); P = rd(d, 'sky') + rd(d, 'sun')
    for f in sorted(glob.glob(os.path.join(src, '*.raw'))):
        p = os.path.join(out, os.path.basename(f)[:-4] + '.png')
        if os.path.exists(p): continue
        q = np.fromfile(f, np.uint16).reshape(H, W, 4)[::-1].astype(np.float32); im = grade(q[..., :3] / 8191 + P * (1 - q[..., 3:] / 65535), exposure=.4)
        cv2.imwrite(p, (im[..., ::-1] * 255 + np.random.default_rng(1).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2])
