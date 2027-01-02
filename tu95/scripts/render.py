"""Кадры без Blender: растеризация, солнце с тенями, небо, земля.
render.py <вид,вид> <папка> [--maps папка] [--pose parked|flight|strike] [--size 1600x1000] [--ss 2]"""
import argparse, math, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import native, tu95
from geo import unit, arr

ZONE_RGB = {'paint': (160, 166, 170), 'radome': (198, 198, 192), 'dark': (52, 54, 58), 'metal': (150, 152, 156), 'soot': (26, 24, 22), 'exhaust': (88, 74, 62),
            'spinner': (112, 118, 124), 'blade': (78, 80, 84), 'rubber': (34, 33, 32), 'hub': (150, 155, 158), 'gear': (164, 168, 170), 'chrome': (200, 202, 205),
            'glass': (30, 42, 52), 'bay': (86, 104, 94), 'lamp': (225, 225, 210), 'beacon': (170, 30, 24)}
VIEWS = {'fl': (1, .72, .30), 'fr': (1, -.72, .30), 'rl': (-1, .72, .34), 'rr': (-1, -.72, .34), 'top': (-.001, 0, 1.), 'rts': (.55, .55, .95),
         'sl': (0, 1, .02), 'sr': (0, -1, .02), 'nose': (1, 0, .03), 'stern': (-1, 0, .06), 'belly': (.25, .18, -1.), 'hi': (.8, .65, .62)}
SUN = unit(arr(.35, .55, .76))


def lin(c):
    c = np.asarray(c, np.float32); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def scene(parts, pose='parked', uv=None):
    """Все треугольники мира: позиции, нормали, uv, атлас, цвет зоны."""
    D = tu95.pose(parts, pose); by = {q.name: q for q in parts}
    V, N, T, A, C = [], [], [], [], []; atl = []
    for q in parts:
        src = by[q.of] if q.of else q
        m = D[q.name] @ q.matrix
        v, n, f, idx = src.mesh(); v = v @ m[:3, :3].T + m[:3, 3]; n = n @ m[:3, :3].T
        V.append(v[f]); N.append(n[f])
        if src.atlas not in atl: atl.append(src.atlas)
        A.append(np.full(len(f), atl.index(src.atlas)))
        cols = np.array([ZONE_RGB[p.zone] for p in src.patches], np.float32) / 255; C.append(cols[idx])
        if uv is not None: T.append(uv[src.name][f])
    return np.concatenate(V), np.concatenate(N), (np.concatenate(T) if uv is not None else None), np.concatenate(A), np.concatenate(C), atl


def sample(img, uv):
    h, w = img.shape[:2]
    x = np.clip(uv[:, 0] * w - .5, 0, w - 1.001); y = np.clip(uv[:, 1] * h - .5, 0, h - 1.001)
    x0 = x.astype(np.int32); y0 = y.astype(np.int32); fx = (x - x0)[:, None]; fy = (y - y0)[:, None]
    a = img[y0, x0].astype(np.float32); b = img[y0, x0 + 1].astype(np.float32); c = img[y0 + 1, x0].astype(np.float32); d = img[y0 + 1, x0 + 1].astype(np.float32)
    return ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy) / 255


def camera(V, view, lens, aspect, margin=1.04):
    lo = V.reshape(-1, 3).min(0); hi = V.reshape(-1, 3).max(0); c = (lo + hi) / 2
    d = unit(arr(*VIEWS[view])); f = -d
    up = arr(0, 0, 1.) if abs(d[2]) < .99 else arr(1, 0, 0)
    r = unit(np.cross(f, up)); u = np.cross(r, f); k = 18 / lens
    P = V.reshape(-1, 3)[::3] - c
    s = np.maximum(np.abs(P @ r) / k + P @ d, np.abs(P @ u) / (k / aspect) + P @ d).max()
    return c + d * s * margin, c, lens


def light_map(V, size=4096):
    d = SUN; r = unit(np.cross(arr(0, 0, 1.), d)); u = np.cross(d, r)
    P = V.reshape(-1, 3); a = P @ r; b = P @ u
    # в карту входит и тень на земле
    g = P - d * (P[:, 2:] / d[2]); ga = g @ r; gb = g @ u
    a0, a1 = min(a.min(), ga.min()) - 1, max(a.max(), ga.max()) + 1; b0, b1 = min(b.min(), gb.min()) - 1, max(b.max(), gb.max()) + 1
    s = size / max(a1 - a0, b1 - b0)
    t = np.stack([(a - a0) * s, (b - b0) * s, -(P @ d), np.ones(len(P))], 1).reshape(-1, 3, 4)
    _, _, z = native.raster(t, size, size)
    return dict(z=z, r=r, u=u, d=d, a0=a0, b0=b0, s=s, size=size)


def shadow(L, P, bias=.07):
    a = (P @ L['r'] - L['a0']) * L['s']; b = (P @ L['u'] - L['b0']) * L['s']; z = -(P @ L['d']); n = L['size']
    out = np.zeros(len(P), np.float32)
    for dx in (-1.2, 0, 1.2):
        for dy in (-1.2, 0, 1.2):
            x = np.clip((a + dx).astype(np.int32), 0, n - 1); y = np.clip((b + dy).astype(np.int32), 0, n - 1)
            out += (L['z'][y, x] > z - bias)
    return out / 9


def render(parts, view, W, H, pose='parked', maps=None, uv=None, ss=2, lens=70, ground=True):
    V, N, T, A, C, atl = scene(parts, pose, uv if maps else None)
    if isinstance(view, str): eye, tgt, lens = camera(V, view, lens, W / H)
    else: eye, tgt, lens = view
    eye = np.asarray(eye, float); tgt = np.asarray(tgt, float)
    f = unit(tgt - eye); up = arr(0, 0, 1.) if abs(f[2]) < .99 else arr(1, 0, 0); r = unit(np.cross(f, up)); u = np.cross(r, f)
    w, h = W * ss, H * ss; F = lens / 36 * w
    q = V.reshape(-1, 3) - eye; zc = q @ f
    tri = np.stack([w / 2 + q @ r / zc * F, h / 2 - q @ u / zc * F, -1 / zc, 1 / zc], 1).reshape(-1, 3, 4)
    keep = (zc.reshape(-1, 3) > .3).all(1)
    ids, bary, _ = native.raster(tri[keep], w, h)
    back = np.where(keep)[0]
    yy, xx = np.mgrid[0:h, 0:w]
    ray = (f[None, None] + ((xx + .5 - w / 2) / F)[..., None] * r - ((yy + .5 - h / 2) / F)[..., None] * u).astype(np.float32)
    ray /= np.linalg.norm(ray, axis=2, keepdims=True)
    up_ = np.clip(ray[..., 2], -.0, 1)[..., None]
    img = lin(arr(.80, .84, .89)) * (1 - up_ ** .5) + lin(arr(.43, .57, .76)) * up_ ** .5
    img = img.astype(np.float32)
    L = light_map(V)
    hit = ids >= 0
    if ground:
        gm = (~hit) & (ray[..., 2] < -1e-4) & (eye[2] > 0)
        t = -eye[2] / ray[gm][:, 2]; P = eye + ray[gm] * t[:, None]
        sh = shadow(L, P, .25)
        noise = (np.sin(P[:, 0] * .71) * np.sin(P[:, 1] * .53) * .012 + np.sin(P[:, 0] * 2.9 + P[:, 1] * 1.7) * .006)
        slab = ((np.abs((P[:, 0] / 6) % 1 - .5) > .4965) | (np.abs((P[:, 1] / 6) % 1 - .5) > .4965))
        base = lin(arr(.52, .515, .50)) * (1 + noise[:, None] * 3) * (1 - .18 * slab[:, None])
        col = base * (arr(.42, .48, .60) * .9 + arr(1.0, .95, .85) * 1.5 * SUN[2] * sh[:, None])
        fog = np.clip((t - 120) / 500, 0, 1)[:, None]
        img[gm] = col * (1 - fog) + lin(arr(.74, .78, .83)) * fog
    i = back[ids[hit]]; b = bary[hit]
    P = (V[i] * b[..., None]).sum(1); n = unit((N[i] * b[..., None]).sum(1))
    if maps:
        t = (T[i] * b[..., None]).sum(1)
        alb = np.zeros((len(i), 3), np.float32); orm = np.zeros((len(i), 3), np.float32); nm = np.zeros((len(i), 3), np.float32)
        for k, name in enumerate(atl):
            m = A[i] == k
            if not m.any(): continue
            col, nor, o = maps[name]
            alb[m] = sample(col, t[m]); orm[m] = sample(o, t[m]); nm[m] = sample(nor, t[m]) * 2 - 1
        # касательный базис по развёртке
        e1 = V[i, 1] - V[i, 0]; e2 = V[i, 2] - V[i, 0]; d1 = T[i, 1] - T[i, 0]; d2 = T[i, 2] - T[i, 0]
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det = np.where(np.abs(det) < 1e-14, 1e-14, det)
        tan = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; bit = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]
        tan = unit(tan - n * (tan * n).sum(1)[:, None]); bt = np.cross(n, tan)
        bt *= np.where((bt * -bit).sum(1) < 0, -1, 1)[:, None]                 # вверх по картинке = против v
        n = unit(tan * nm[:, 0:1] + bt * nm[:, 1:2] + n * nm[:, 2:3])
        ao, rough, metal = orm[:, 0], orm[:, 1], orm[:, 2]
    else:
        alb = C[i]; ao = np.ones(len(i)); rough = np.full(len(i), .55); metal = np.zeros(len(i))
    alb = lin(alb)
    v = unit(eye - P)
    n = np.where(((n * v).sum(1) < -.05)[:, None], -n, n)
    sh = shadow(L, P + n * .05)
    ndl = np.clip(n @ SUN, 0, 1); ndv = np.clip((n * v).sum(1), 1e-3, 1)
    hlf = unit(SUN + v); ndh = np.clip((n * hlf).sum(1), 0, 1); vdh = np.clip((v * hlf).sum(1), 0, 1)
    a2 = np.clip(rough, .06, 1) ** 4
    Dg = a2 / (math.pi * (ndh ** 2 * (a2 - 1) + 1) ** 2 + 1e-7)
    F0 = (.04 + (alb - .04) * metal[:, None])
    Fr = F0 + (1 - F0) * ((1 - vdh) ** 5)[:, None]
    spec = Dg[:, None] * Fr / (4 * (ndv * .8 + .2))[:, None]
    sky = arr(.55, .65, .85) * .82; gnd = arr(.42, .39, .35) * .55
    amb = gnd + (sky - gnd) * (n[:, 2] * .5 + .5)[:, None]
    sunc = arr(1.0, .95, .86) * 1.55
    diff = alb * (1 - metal[:, None])
    col = diff * (amb * ao[:, None] + sunc * (ndl * sh)[:, None]) + sunc * np.minimum(spec, 6) * (ndl * sh)[:, None]
    # отражение неба
    refl = 2 * (n * v).sum(1)[:, None] * n - v
    env = np.where(refl[:, 2:] > 0, arr(.52, .62, .80), arr(.30, .28, .26))
    env = env * (1 - rough[:, None]) + amb * rough[:, None]
    Fv = F0 + (np.maximum(1 - rough[:, None], F0) - F0) * ((1 - ndv) ** 5)[:, None]
    col += env * Fv * ao[:, None]
    img[hit] = col
    # свёртка сглаживания в линейном свете
    img = img.reshape(H, ss, W, ss, 3).mean((1, 3))
    img = img * 1.02
    img = (img * (2.51 * img + .03)) / (img * (2.43 * img + .59) + .14)
    return Image.fromarray((srgb(img) * 255 + .5).astype(np.uint8))


def load_maps(d):
    out = {}
    for a in ('fuselage', 'wing', 'tail', 'engines', 'gear'):
        out[a] = tuple(np.array(Image.open(os.path.join(d, f'{a}_{k}.jpg')).convert('RGB')) for k in ('color', 'normal', 'orm'))
    u = np.load(os.path.join(d, 'uv.npz'))
    return out, {k: u[k] for k in u.files}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('views'); ap.add_argument('out'); ap.add_argument('--maps'); ap.add_argument('--pose', default='parked')
    ap.add_argument('--size', default='1600x1000'); ap.add_argument('--ss', type=int, default=2); a = ap.parse_args()
    parts = tu95.build(); os.makedirs(a.out, exist_ok=True); W, H = map(int, a.size.split('x'))
    maps, uv = load_maps(a.maps) if a.maps else (None, None)
    for v in a.views.split(','):
        render(parts, v, W, H, a.pose, maps, uv, a.ss).save(os.path.join(a.out, f'{v}_{a.pose}.jpg'), quality=92)
    print('треугольников', sum((next(p for p in parts if p.name == q.of) if q.of else q).tris() for q in parts), 'деталей', len(parts))
