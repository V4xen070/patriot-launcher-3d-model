"""Чинит вывернутые места карты нормалей: flatten.py <папка запекания> [приставка]
У тонких листов луч запекания иногда попадает в обратную сторону, и нормаль смотрит внутрь: в игре такое место чёрное. Там ставится ровная нормаль, а затенение снимается."""
import sys, glob, numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation
for p in sorted(glob.glob(f'{sys.argv[1]}/{sys.argv[2] if len(sys.argv) > 2 else "ms"}_*_normal.png')):
    a = np.array(Image.open(p).convert('RGB')); b = a[..., 2] < 140
    if b.any(): b = binary_dilation(b, iterations=1); a[b] = (128, 128, 255); Image.fromarray(a).save(p); q = p.replace('_normal', '_orm'); o = np.array(Image.open(q).convert('RGB')); o[b, 0] = np.maximum(o[b, 0], 150); Image.fromarray(o).save(q)
    print(p.split('/')[-1], 'вывернутых точек', int(b.sum()), f'{b.mean() * 100:.2f}%')
