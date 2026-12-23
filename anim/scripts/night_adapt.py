"""Ночная камера привыкает к темноте: до пуска и после вспышки экспозиция выше, на вспышке опускается. python night_adapt.py <папка кадров> <итог> [номера]"""
import sys, os, glob
import numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
K = ((0., 1.6), (.06, .7), (.16, 0.), (.75, 0.), (1.7, 1.3), (2.6, 1.8), (9., 1.8))      # секунда, прибавка экспозиции в ступенях


def adapt(im, t):
    e = float(np.interp(t, *zip(*K))); x = im.astype(np.float32) / 255
    if e < .01: return im
    l = np.where(x < .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); m = l.max(2, keepdims=True); g = 2 ** e; k = (m * g) / (m * g + (1 - m)) / np.maximum(m, 1e-5); l = l * k      # белое остаётся белым, поднимаются тени
    y = np.where(l < .0031308, l * 12.92, 1.055 * np.clip(l, 1e-8, 1) ** (1 / 2.4) - .055); return (y * 255 + np.random.default_rng(1).random(y.shape)).clip(0, 255).astype(np.uint8)


if __name__ == '__main__':
    src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); F = sorted(glob.glob(src + '/*.png')); F = [f for f in F if not sys.argv[3:] or os.path.basename(f)[:4] in sys.argv[3:]]; cv2.setNumThreads(1)
    def one(f): n = os.path.basename(f); cv2.imwrite(os.path.join(out, n), adapt(cv2.imread(f), int(n[:4]) / 60), [cv2.IMWRITE_PNG_COMPRESSION, 2])
    with ThreadPoolExecutor(4) as p: list(p.map(one, F))
    print(out, len(F))
