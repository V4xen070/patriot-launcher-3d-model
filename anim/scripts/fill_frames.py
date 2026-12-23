"""Достраивает пропущенные кадры спокойного дыма средним соседних: python fill_frames.py <папка> <a:b>"""
import sys, os
import numpy as np, cv2
d = sys.argv[1]; a, b = map(int, sys.argv[2].split(':')); n = 0; P = lambda f: os.path.join(d, f'{f:04d}.png')
for f in range(a, b):
    if os.path.exists(P(f)): continue
    if not (os.path.exists(P(f - 1)) and os.path.exists(P(f + 1))): print('нет соседей', f); continue
    u, v = (cv2.imread(P(q)).astype(np.float32) for q in (f - 1, f + 1)); cv2.imwrite(P(f), ((u + v) / 2 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); n += 1
print(d, 'достроено', n)
