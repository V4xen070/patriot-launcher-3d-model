"""Ролики движения 5П85С: машина рисуется в браузере (three.js) с текстурами модели, фон и свет из Cycles.
python web300.py dump | bg <камера> <W> <сэмплы> | shot <план> <W> | preview <план> <W> <кадр> <out.jpg>
Нужны THREE и OUTFPS (30 или 60). Планы в SHOTS."""
import sys, json, glob, subprocess, time
ARG = sys.argv[1:]; sys.argv = ['x']
from clips300 import *
CAR63 = os.environ.get('CAR') == '63'
if CAR63: from clips63 import *
WEB = os.path.join(CACHE, 'web63' if CAR63 else 'web'); FR = os.path.join(CACHE, 'frames'); os.makedirs(WEB, exist_ok=True); DIR = os.path.dirname(os.path.abspath(__file__)); SELF = os.path.join(DIR, 'web300.py'); CAMX = {}; MODEL = os.path.join(ROOT, 'models', '5N63S_Roblox_travel_2K.glb' if CAR63 else 'S300PS_Roblox_travel_2K.glb'); FPSO = int(os.environ.get('OUTFPS', 60)); SUB = os.environ.get('SUB', '4')
# план: клип, камера, первый и последний кадр при 30 к/с
SHOTS = dict(brake=('brake_stop', 'drive', 0, 150), turn=('drive_turn_left', 'turn', 20, 290), turn_top=('drive_turn_left', 'turnrts', 10, 298), deploy=('deploy_game', 'deploy', 0, 312), deploy_top=('deploy_game', 'rts', 0, 312), stow=('stow_game', 'rear', 0, 315))
if CAR63: SHOTS = dict(r_deploy=('deploy_game', 'r_deploy', 0, 301), r_turn=('turn_left', 'r_turn', 0, 268), r_search=('search', 'r_top', 0, 420), r_drive=('brake_stop', 'drive', 0, 150))


def dump():
    sys.argv = ['x', 'none']; import motion300 as MO; bpy, O = MO.load()
    for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
    p = os.path.join(WEB, 'rig.glb'); bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_image_format='NONE', export_animations=False, export_yup=False, export_apply=False); print('rig.glb', os.path.getsize(p) // 1024, 'КБ')
    for n in NAMES:
        if n.endswith('_real'): continue
        k, info = get(n); A = matrices(k, MO.P0); N = sorted(A); M = np.stack([A[o] for o in N], 1).transpose(0, 1, 3, 2).reshape(len(k['t']), len(N), 16).astype(np.float32); M.tofile(os.path.join(WEB, n + '.bin')); json.dump(dict(names=N, frames=len(k['t']), step=1, fps=30, x=k['x'].tolist(), y=k['y'].tolist(), yaw=k['yaw'].tolist()), open(os.path.join(WEB, n + '.json'), 'w')); print(n, M.shape)


def bg(cam, W, spp):
    from scene300 import bpy, environment, load_assets, camera, cycles, CAMS
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'models', '5N63S_Roblox.blend') if cam.startswith('r_') else SRC_BLEND); sc = bpy.data.scenes['Deployed']; vl = sc.view_layers[0]; vl.update(); car = list(sc.objects); sun = environment(sc, load_assets(), CAMS[cam]['loc'], motion=True)
    for o in car: o.hide_render = True
    camera(sc, cam, W, W * 9 // 16); cycles(sc, spp, int(os.environ.get('THREADS', 4))); s = sc.render.image_settings; s.media_type = 'MULTI_LAYER_IMAGE'; s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '32'; out = os.path.join(CACHE, 'plates', f'{cam}_{W}_bg'); os.makedirs(out, exist_ok=True); t = time.time(); sc.render.filepath = os.path.join(out, 'all'); bpy.ops.render.render(write_still=True, scene=sc.name); print('PLATE', cam, 'bg', f'{time.time() - t:.0f}s', flush=True)


class Dust:
    """Пыль с дороги: клубы рождаются за колёсами, стоят в воздухе, растут, сносятся ветром и тают."""
    def __init__(s, clip, cam, W):
        import cv2; from scipy.ndimage import gaussian_filter; from scene300 import cam_rays; s.cv = cv2; k, _ = get(clip); r = np.random.default_rng(5); s.W, s.H = W, W * 9 // 16; s.o, b0, s.b1, s.b2 = [np.asarray(a, float) for a in cam_rays(cam, W, s.H)]; c0 = b0 + s.b1 * W * .5 + s.b2 * s.H * .5; s.inv = np.linalg.inv(np.column_stack((c0, s.b1, s.b2))); s.f = np.linalg.norm(c0) / np.linalg.norm(s.b1)
        u = np.linspace(-1, 1, 128); d = np.hypot(*np.meshgrid(u, u)); s.K = []
        for i in range(6): a = sum(q / q.std() * w for q, w in ((lambda g: (g - g.mean(), w))(gaussian_filter(r.random((128, 128)), f, mode='wrap')) for f, w in ((13, 1.), (6, .7), (2.6, .35)))); s.K.append((np.clip(1 - d, 0, 1) ** .8 * np.clip(.55 + .33 * a, 0, 1.3)).astype(np.float32))
        t = k['t']; v = np.gradient(k['x'], t), np.gradient(k['y'], t); sp = np.hypot(*v); L = []; pre = 2.2      # машина ехала и до начала клипа
        for q in np.arange(-pre, t[-1], 1 / 46.):
            i = np.interp(max(q, 0), t, np.arange(len(t))); f = lambda a: float(np.interp(i, np.arange(len(t)), a)); V = f(sp)
            if r.random() > min(1., V / V0) ** 1.3: continue
            a = math.radians(f(k['yaw'])); x, y = f(k['x']) + min(q, 0) * f(v[0]), f(k['y']) + min(q, 0) * f(v[1]); ax = AX[r.integers(1, 4)] - .75; yy = r.choice((-1, 1)) * (WYY + r.normal(0, .12)); L.append((q, x + ax * math.cos(a) - yy * math.sin(a), y + ax * math.sin(a) + yy * math.cos(a), V * math.cos(a), V * math.sin(a), r.uniform(.7, 1.35), r.integers(6), r.uniform(0, 360), r.uniform(-14, 14), V / V0, r.uniform(-.5, .5), r.uniform(-.5, .5)))
        s.L = np.array(L) if L else np.zeros((0, 12))

    def draw(s, im, t, alpha, near):
        """near: расстояние от камеры до машины. Дальние клубы закрывает машина."""
        A = np.zeros(im.shape[:2], np.float32); B = A.copy(); cv2 = s.cv
        for q in s.L:
            g = t - q[0]
            if not 0 < g < 3.4: continue
            P = np.array((q[1] + q[3] * .22 * (1 - math.exp(-g / .35)) + (q[10] * .7 + WIND[0] * .22) * g, q[2] + q[4] * .22 * (1 - math.exp(-g / .35)) + (q[11] * .7 + WIND[1] * .22) * g, 0.)); R = q[5] * (.28 + .85 * (1 - math.exp(-g / .7)) + .16 * g); P[2] = R * .50 + .10 * g; a = s.inv @ (P - s.o)
            if a[0] <= 0: continue
            d = np.linalg.norm(P - s.o); px = R / d * s.f; x, y = a[1] / a[0] + s.W / 2, a[2] / a[0] + s.H / 2; S = int(2 * px * 1.25)
            if S < 4 or S > 2200: continue
            m = cv2.warpAffine(s.K[int(q[6])], cv2.getRotationMatrix2D((64, 64), q[7] + q[8] * g, 1), (128, 128)); m = cv2.resize(m, (S, S), interpolation=cv2.INTER_LINEAR) * .34 * min(1, g * 7) * (1 - g / 3.4) ** 1.5 * q[9] / (1 + .25 * g); X, Y = int(x - S / 2), int(y - S / 2); x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + S, s.W), min(Y + S, s.H)
            if x1 <= x0 or y1 <= y0: continue
            T = B if d > near else A; z = T[y0:y1, x0:x1]; z += (1 - z) * m[y0 - Y:y1 - Y, x0 - X:x1 - X]
        c = np.array((.50, .405, .285), np.float32) * 1.05; w = (B * (1 - alpha))[..., None]; im = im * (1 - w) + c * w; w = A[..., None]; return im * (1 - w) + c * w


def compose(name, W, raw, out, want):
    from compose import grade, exr, cv2; from scene300 import CAMS; clip, cam, a, b = SHOTS[name]; H = W * 9 // 16; q = exr(os.path.join(CACHE, 'plates', f'{cam}_{W}_bg', 'all.exr')); P = [v for k, v in q.items() if 'Combined' in k]; P = (P[0][..., :3] if P[0].ndim == 3 else np.stack([next(v for k, v in q.items() if k.endswith('Combined.' + c)) for c in 'RGB'], -1)).astype(np.float32); k, _ = get(clip); D = Dust(clip, cam, W) if clip.startswith(('drive', 'brake')) else None; o = np.array(CAMS[cam]['loc'][:2])
    while True:
        F = [f for f in sorted(glob.glob(os.path.join(raw, '*.raw'))) if os.path.getsize(f) == W * H * 8]
        if not F:
            if all(os.path.exists(os.path.join(out, f'{i:04d}.png')) for i in range(*want)): break
            time.sleep(.5); continue
        for f in F:
            n = os.path.basename(f)[:-4]; q = np.fromfile(f, np.uint16).reshape(H, W, 4)[::-1].astype(np.float32); al = q[..., 3] / 65535; im = q[..., :3] / 8191 + P * (1 - al[..., None]); t = int(n) / FPSO
            if D: x = np.array((np.interp(t, k['t'], k['x']), np.interp(t, k['t'], k['y']))); im = D.draw(im, t, al, float(np.hypot(np.hypot(*(x - o)), CAMS[cam]['loc'][2])) - .5)
            im = grade(im, exposure=.4); p = f[:-4] + '.png'; cv2.imwrite(p, (im[..., ::-1] * 255 + np.random.default_rng(int(n)).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(p, os.path.join(out, n + '.png')); os.remove(f)


def shot(name, W, rng=None, tag=''):
    from webcam import cam_json; from scene300 import CAMS, TO_SUN; import webcam; webcam.TO_SUN = TO_SUN
    clip, cam, a, b = SHOTS[name]; m = FPSO // 30; n0 = len(get(clip)[0]['t']); A, B = rng or (a * m, min(b * m, (n0 - 1) * m + 1)); raw, png = os.path.join(FR, f'{name}_{W}{tag}_raw'), os.path.join(FR, f'{name}_{W}{tag}'); os.makedirs(raw, exist_ok=True); os.makedirs(png, exist_ok=True); cj = os.path.join(raw, 'cam.json'); json.dump(dict(cam_json(CAMS[cam], W), **CAMX), open(cj, 'w')); t0 = time.time(); n = int(os.environ.get('PROC', 3)) if B - A > 8 else 1
    env = dict(os.environ, RAWMAX=os.environ.get('RAWMAX', '60'), WEB=WEB, DONE=png, OUTFPS=str(FPSO), MODEL=MODEL); L = [i for i in range(A, B) if not os.path.exists(os.path.join(png, f'{i:04d}.png'))] or [A]; q = np.array([A] + [L[len(L) * j // n] for j in range(1, n)] + [B]); P = [subprocess.Popen(['node', os.path.join(DIR, 'web', 'render.mjs'), clip, cj, raw, f'{x}:{y}:1', SUB], env=env, cwd=HERE, stdout=open(os.path.join(raw, f'log{x}.txt'), 'w')) for x, y in zip(q, q[1:])]
    c = subprocess.Popen([sys.executable, SELF, 'compose', name, str(W), raw, png, f'{A}:{B}'], env=env, cwd=HERE); bad = [p.wait() for p in P]; assert not any(bad), bad; assert c.wait() == 0; print(name, B - A, 'кадров', round(time.time() - t0), 'с', flush=True)


if __name__ == '__main__':
    m = ARG[0]
    if m == 'dump': dump()
    elif m == 'bg': bg(ARG[1], int(ARG[2]), int(ARG[3]))
    elif m == 'compose': compose(ARG[1], int(ARG[2]), ARG[3], ARG[4], tuple(int(a) for a in ARG[5].split(':')))
    elif m == 'shot': shot(ARG[1], int(ARG[2]), tuple(int(a) for a in ARG[3].split(':')) if len(ARG) > 3 else None)
