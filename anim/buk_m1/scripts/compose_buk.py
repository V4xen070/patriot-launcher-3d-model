"""Кадры роликов: python compose_buk.py <план> <папка .raw> <папка кадров> <сколько кадров ждать>   машина кладётся на фон, цвет приводится к виду с камеры. Разобранные .raw удаляются."""
import sys, os, glob, json, time
import numpy as np, cv2
from cams_buk import *
sys.path.insert(1, os.path.join(ROOT, 'anim', 'scripts')); ARG = sys.argv; sys.argv = ['x']
from compose import grade, rd
PL = os.path.join(os.path.dirname(CACHE), 'plates'); EXPO = float(os.environ.get('EXPO', .12))


def exr_rgb(p): return rd(os.path.dirname(p), os.path.basename(p)[:-4])


def warp(P, cam, W, Rs):
    """Кусок полосы фона для повёрнутой камеры, среднее по подкадрам даёт размытие движения"""
    H = W * 9 // 16; w0, h0, f0, to = plate(cam, W); K = lambda f, w, h: np.array(((f, 0, -(w / 2 - .5)), (0, -f, -(h / 2 - .5)), (0, 0, -1.))); R0 = look(PAN[cam]['loc'], to); f = PAN[cam]['lens'] / 36 * W; o = 0.
    # поворот известен на краях выдержки, между ними он ровный: добираем промежуточные положения, чтобы не было двоения
    a, b = Rs[0], Rs[-1]; n = 9; from scipy.spatial.transform import Rotation as Ro; d = Ro.from_matrix(a.T @ b).as_rotvec() * (len(Rs) / max(1, len(Rs) - 1))
    for k in range(n): r = a @ Ro.from_rotvec(d * k / n).as_matrix(); o = o + cv2.warpPerspective(P, K(f0, w0, h0) @ R0.T @ r @ np.linalg.inv(K(f, W, H)), (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE) / n
    return o


if __name__ == '__main__':
    name, src, out, want = ARG[1], ARG[2], ARG[3], int(ARG[4]); J = json.load(open(os.path.join(CACHE, 'web', name + '.json'))); W, H = J['W'], J['H']; cam = json.load(open(own('shots.json')))[name]['cam']; os.makedirs(out, exist_ok=True); p = os.path.join(PL, f'{cam}_{W}.exr'); P = exr_rgb(p) if os.path.exists(p) else np.full((H, W, 3), .45, np.float32); idle = time.time(); done = 0
    while True:
        F = [f for f in sorted(glob.glob(os.path.join(src, '*.raw'))) if os.path.getsize(f) == W * H * 8]
        if not F:
            if done >= want or time.time() - idle > 180: break
            time.sleep(.3); continue
        for f in F:
            n = int(os.path.basename(f)[:-4]); q = np.fromfile(f, np.uint16).reshape(H, W, 4)[::-1].astype(np.float32); B = warp(P, cam, W, [np.array(m).reshape(4, 4).T[:3, :3] for m in J['cam'][n]]) if cam in PAN and P.shape[1] != W else P
            im = grade(q[..., :3] / 8191 + B * (1 - q[..., 3:] / 65535), exposure=EXPO); t = os.path.join(out, f'.{n:04d}.png'); img = (im[..., ::-1] * 255 + np.random.default_rng(n).random(im.shape)).clip(0, 255).astype(np.uint8); JQ = int(os.environ.get('FRAME_JPG', 0))      # FRAME_JPG=96: кадры сжаты и занимают втрое меньше места, имя остаётся .png
            cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, JQ])[1].tofile(t) if JQ else cv2.imwrite(t, img, [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(t, os.path.join(out, f'{n:04d}.png')); os.remove(f); done += 1; idle = time.time()
    print('кадров', done, flush=True)
