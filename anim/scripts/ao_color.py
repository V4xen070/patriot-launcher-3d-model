"""Цветовые карты для Roblox: у SurfaceAppearance нет канала затенения щелей (AO), поэтому он вмешивается в копию цвета. Оригиналы не меняются.
python ao_color.py  ->  textures/roblox/<имя>_Color.jpg"""
import json, struct, io, os, sys
import numpy as np
from PIL import Image, ImageFilter
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(R, 'textures', 'roblox'); os.makedirs(OUT, exist_ok=True); K = .75; Image.MAX_IMAGE_PIXELS = None
def run(glb, only=None):
    f = open(os.path.join(R, 'models', glb), 'rb'); f.read(12); n, _ = struct.unpack('<II', f.read(8)); d = json.loads(f.read(n)); f.read(8); b = f.read()
    def img(i): v = d['bufferViews'][d['images'][d['textures'][i]['source']]['bufferView']]; o = v.get('byteOffset', 0); return Image.open(io.BytesIO(b[o:o + v['byteLength']])).convert('RGB')
    for m in d['materials']:
        k = m['name'][2:]
        if 'occlusionTexture' not in m or (only and k != only): continue
        ao = img(m['occlusionTexture']['index']); c = Image.open(os.path.join(R, 'textures', k + '_Color.jpg')).convert('RGB'); a = np.asarray(ao.filter(ImageFilter.MedianFilter(3)).resize(c.size, Image.BICUBIC), np.float32)[..., :1] / 255; x = np.asarray(c, np.float32) / 255
        l = x ** 2.2 * np.maximum(1 - K + K * a, .32); Image.fromarray((l.clip(0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, k + '_Color.jpg'), quality=93, subsampling=0); print(k, c.size, 'AO в среднем', round(float(a.mean()), 2), flush=True)
if __name__ == '__main__': run('Patriot_deployed_4K.glb'); run('Patriot_PAC3_CRI_deployed_4K.glb', 'canister_pac3')
