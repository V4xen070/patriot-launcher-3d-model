"""Камеры для web/render.mjs: python webcam.py <имя> <ширина> <out.json> [x,y,z цель x,y,z фокусное сдвиг]"""
import sys, json, numpy as np
from scene import CAMS, TO_SUN, SUN_E


def cam_json(c, W):
    H = W * 9 // 16; o, t = np.array(c['loc'], float), np.array(c['tgt'], float); z = o - t; z /= np.linalg.norm(z); x = np.cross((0, 0, 1.), z); x /= np.linalg.norm(x); y = np.cross(z, x); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o
    f, a, n, r = c['lens'] / 36., W / H, .1, 3000.; P = np.zeros((4, 4)); P[0, 0], P[1, 1], P[1, 2], P[2, 2], P[2, 3], P[3, 2] = 2 * f, 2 * f * a, 2 * c.get('shift', 0) * a, -(r + n) / (r - n), -2 * r * n / (r - n), -1
    return dict(W=W, H=H, P=P.T.ravel().tolist(), M=M.T.ravel().tolist(), sun=list(TO_SUN), sunE=SUN_E, sky=float(__import__('os').environ.get('SKY', .5)))


if __name__ == '__main__':
    n, W, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; a = [float(q) for q in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
    c = CAMS[n] if a is None else dict(loc=a[:3], tgt=a[3:6], lens=a[6], shift=a[7]); json.dump(cam_json(c, W), open(out, 'w'))
