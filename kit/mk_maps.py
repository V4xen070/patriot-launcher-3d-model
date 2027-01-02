"""Карты после запекания: python mk_maps.py <папка PNG> <папка итога>
Чинит вывернутые нормали, делает <итог>/2K и <итог>/1K для сборки и <итог>/roblox/2K|1K с отдельными Color, Normal, Roughness, Metalness."""
import sys, os, glob, shutil, numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation
src, out = sys.argv[1:3]
for p in sorted(glob.glob(f'{src}/*_normal.png')):
    a = os.path.basename(p)[:-11]; n = np.array(Image.open(p).convert('RGB')); orm = np.array(Image.open(f'{src}/{a}_orm.png').convert('RGB')); col = Image.open(f'{src}/{a}_color.png').convert('RGB'); bad = n[..., 2] < 140
    if bad.any(): bad = binary_dilation(bad); n[bad] = (128, 128, 255); orm[bad, 0] = np.maximum(orm[bad, 0], 150)
    big = {'color': col, 'normal': Image.fromarray(n), 'orm': Image.fromarray(orm)}; print(a, col.size, 'вывернутых точек %.1f%%' % (bad.mean() * 100))
    for res, k in (('2K', 1), ('1K', 2)):
        d, r = f'{out}/{res}', f'{out}/roblox/{res}'; os.makedirs(d, exist_ok=True); os.makedirs(r, exist_ok=True); shutil.copy(f'{src}/{a}.npz', d); im = {q: x if k == 1 else x.resize((x.width // k, x.height // k), Image.BOX) for q, x in big.items()}
        for q, x in im.items(): x.save(f'{d}/{a}_{q}.jpg', quality=93 if q == 'normal' else 91, subsampling=0)
        R, G, B = im['orm'].split(); [x.save(f'{r}/{a}_{q}.jpg', quality=92, subsampling=0) for q, x in (('Color', im['color']), ('Normal', im['normal']), ('Roughness', G), ('Metalness', B))]
