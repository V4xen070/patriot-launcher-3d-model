"""Ролики B-1B: самолёт рисуется в браузере (three.js, s300/anim/scripts/web) с картами модели, небо, облака и полоса на каждый кадр из skyb1.py.
python webb1.py dump | shot <план> <W> [a:b] | look <W> <файл> <план:кадр> ...   Нужны THREE и OUTFPS (30). Планы и камеры в sceneb1.py."""
import sys, json, glob, subprocess, time, tempfile, os
ARG = sys.argv[1:]; sys.argv = ['x', 'none']
from kb1 import *
import sceneb1 as V
WEB = os.path.join(CACHE, 'web_b1'); FR = os.path.join(CACHE, 'b1frames'); FPSO = int(os.environ.get('OUTFPS', 30)); SUB = int(os.environ.get('SUB', 4)); os.makedirs(WEB, exist_ok=True); SELF = os.path.abspath(__file__); NODE = os.path.join(REPO, 's300', 'anim', 'scripts', 'web', 'render.mjs')
MODEL = MODEL_BLEND[:-6] + '_ground_2K.glb'; SUN = V.SUN; NF = V.NF


def dump(only=None):
    import bpy; from mathutils import Matrix; from scipy.ndimage import gaussian_filter; from PIL import Image, ImageDraw
    if not only:
        bpy.ops.wm.open_mainfile(filepath=MODEL_BLEND); sc = bpy.data.scenes['Travel']; bpy.context.window.scene = sc; P = V.K.rest(); D = Image.new('L', (1024, 1024)); d = ImageDraw.Draw(D); H = V.OCC / 512.
        for o in list(bpy.data.scenes['Deployed'].objects): bpy.data.objects.remove(o)
        for o in sc.objects: o.name = o.name.split('.')[0]; o.parent = None; o.matrix_world = Matrix(P[o.name].tolist())
        for o in sc.objects:      # вид сверху для мягкой тени под самолётом
            m = P[o.name]; q = np.array([v.co[:] for v in o.data.vertices]) @ m[:3, :3].T + m[:3, 3]; q = q[:, :2] / H + 512; [d.polygon([tuple(q[i]) for i in p.vertices], fill=255) for p in o.data.polygons]
        a = np.asarray(D, np.float32) / 255; np.save(os.path.join(WEB, 'occ.npy'), (.35 * gaussian_filter(a, .8 / H) + .40 * gaussian_filter(a, 2.2 / H) + .25 * gaussian_filter(a, 5 / H)).astype(np.float32))
        f = {}; bpy.ops.import_scene.gltf(filepath=os.path.join(os.path.dirname(MODEL_BLEND), 'B1B_Missile_2K.glb'))
        for n in ('Missile_Body', 'Missile_Wing_L', 'Missile_Wing_R', 'Missile_Fin'): f[n] = bpy.data.objects[n]; f[n].data.materials[0].name = 'M_B1B_Missile'
        for i in range(NF):
            for n, o in f.items(): q = o.copy(); q.name = f'F{i:02d}_{n[8:]}'; q.parent = None; q.matrix_world = Matrix(); sc.collection.objects.link(q)
        np.savez(os.path.join(WEB, 'mis.npz'), **{n: np.array(o.matrix_world) for n, o in f.items()}); [bpy.data.objects.remove(o) for o in list(sc.objects) if o.name in f or o.type != 'MESH']
        mk = {}
        for o in sc.objects: m = o.data.materials[0]; q = m.name.split('.')[0]; mk.setdefault(q, m); o.data.materials[0] = mk[q]; o.select_set(True)
        for q, m in mk.items(): m.name = 'zz'; m.name = q
        p = os.path.join(WEB, 'rig.glb'); bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_image_format='NONE', export_animations=False, export_yup=False, export_apply=False); print('rig.glb', os.path.getsize(p) // 1024, 'КБ', sorted(mk))
    M0 = dict(np.load(os.path.join(WEB, 'mis.npz')))
    for s in only or V.SHOTS:
        N, M, w, fl = V.world(s, M0); M.transpose(0, 1, 3, 2).reshape(len(M), len(N), 16).astype(np.float32).tofile(os.path.join(WEB, s + '.bin')); json.dump(dict(names=N, frames=len(M), step=1, fps=30, x=w[:, 0].tolist(), y=w[:, 1].tolist(), z=w[:, 2].tolist(), flame=[round(float(a), 3) for a in fl]), open(os.path.join(WEB, s + '.json'), 'w')); print(s, M.shape, flush=True)


def camjson(s, W, F, sub):
    """Камера на каждый кадр и подкадр. F: номера кадров выхода."""
    H = W * 9 // 16; m = 30 / FPSO; a, n, r = W / H, V.SHOTS[s].get('near', .8), 6000.; P = np.zeros((4, 4)); P[0, 0], P[1, 1], P[2, 2], P[2, 3], P[3, 2] = 2, 2 * a, -(r + n) / (r - n), -2 * r * n / (r - n), -1; fr = {}
    for i in F:
        L = [V.cam(s, i * m + (j / sub * m * .5 if sub > 1 else 0)) for j in range(sub)]; Q = []
        for o, R, f in L: A = np.eye(4); A[:3, 0], A[:3, 1], A[:3, 2], A[:3, 3] = R[:, 0], R[:, 1], -R[:, 2], o; Q.append(A.T.ravel().tolist())
        fr[i] = dict(M=Q, f=[float(c[2]) for c in L])
    hi = V.SHOTS[s]['mode'] == 0; return dict(W=W, H=H, P=P.T.ravel().tolist(), M=fr[F[0]]['M'][0], sun=list(SUN), sunE=V.SHOTS[s].get('sunE', 5.2), sky=V.SHOTS[s].get('sky', .62 if hi else .55), half=27, sfar=460, sdist=130, ground=700, gnd=(.56, .63, .72) if hi else (.25, .25, .22), blobs=[], frames=fr, flame=dict(on=['Nozzle_L1', 'Nozzle_L2', 'Nozzle_R1', 'Nozzle_R2'], r=.60, len=11., step=1.45, x=-1.22))


def compose(s, W, raw, out, want, once=False):
    import skyb1; from compose import grade, cv2; H = W * 9 // 16; q = V.SHOTS[s]; occ = np.load(os.path.join(WEB, 'occ.npy')); m = 30 / FPSO; pf = V.Puffs(s); mode = q['mode']
    while True:
        F = [f for f in sorted(glob.glob(os.path.join(raw, '*.raw'))) if os.path.getsize(f) == W * H * 8]
        if not F:
            if all(os.path.exists(os.path.join(out, f'{i:04d}.png')) for i in want): break
            time.sleep(.4); continue
        for f in F:
            n = os.path.basename(f)[:-4]; x = np.fromfile(f, np.uint16).reshape(H, W, 4)[::-1].astype(np.float32); al = x[..., 3] / 65535; im = x[..., :3] / 8191; i = int(n) * m; L = [V.cam(s, i + j / 4 * m * .5) for j in range(4)]; w, yaw = V.body(s, i)
            B = skyb1.frame([c[0] for c in L], [c[1] for c in L], L[0][2], W, H, SUN, mode=mode, cover=q.get('cover', .42), occ=occ, body=(w[0], w[1], yaw, V.OCC, .72 * math.exp(-w[2] / 5) if mode else 0.), hz=5200. if mode else 9000., **({} if mode else dict(zb=q.get('zb', 1450.), zt=q.get('zt', 2150.)))); im = pf.draw(im + B * (1 - al[..., None]), al, i / 30, L[0])
            im = grade(im, exposure=.4); p = f[:-4] + '.png'; cv2.imwrite(p, (im[..., ::-1] * 255 + np.random.default_rng(int(n)).random(im.shape)).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2]); os.replace(p, os.path.join(out, n + '.png')); os.remove(f)
        if once: break


def run(s, W, F, raw, png, sub, procs):
    os.makedirs(raw, exist_ok=True); os.makedirs(png, exist_ok=True); cj = os.path.join(raw, 'cam.json'); json.dump(camjson(s, W, F, sub), open(cj, 'w')); env = dict(os.environ, RAWMAX=os.environ.get('RAWMAX', '60'), WEB=WEB, DONE=png, OUTFPS=str(FPSO), MODEL=MODEL); L = [i for i in F if not os.path.exists(os.path.join(png, f'{i:04d}.png'))] or [F[0]]; q = [F[0]] + [L[len(L) * j // procs] for j in range(1, procs)] + [F[-1] + 1]
    return [subprocess.Popen(['node', NODE, s, cj, raw, f'{x}:{y}:1', str(sub)], env=env, cwd=HERE, stdout=open(os.path.join(raw, f'log{x}.txt'), 'w')) for x, y in zip(q, q[1:])], env


def shot(s, W, rng=None):
    q = V.SHOTS[s]; m = FPSO // 30; A, B = rng or (q['a'] * m, q['b'] * m); raw, png = os.path.join(FR, f'{s}_{W}_raw'), os.path.join(FR, f'{s}_{W}'); t0 = time.time(); P, env = run(s, W, list(range(A, B)), raw, png, SUB, int(os.environ.get('PROC', 2)))
    c = subprocess.Popen([sys.executable, SELF, 'compose', s, str(W), raw, png, f'{A}:{B}'], env=env, cwd=HERE); bad = [p.wait() for p in P]; assert not any(bad), bad; assert c.wait() == 0; print(s, B - A, 'кадров', round(time.time() - t0), 'с', flush=True)


def look(W, out, L):
    from PIL import Image, ImageDraw; H = W * 9 // 16; J = []
    for a in L:
        s, f = a.split(':'); d = tempfile.mkdtemp(); P, _ = run(s, W, [int(f)], d, d + '/png', 1, 1); J.append((s, int(f), d, P)); len(J) % 3 or [p.wait() for j in J for p in j[3]]
    n = 2 if len(L) < 9 else 3; S = Image.new('RGB', (n * W, -(-len(J) // n) * H))
    for i, (s, f, d, P) in enumerate(J): [p.wait() for p in P]; compose(s, W, d, d + '/png', [f], True); t = Image.open(f'{d}/png/{f:04d}.png'); ImageDraw.Draw(t).text((6, 4), f'{s} {f / 30:.1f}', fill=(255, 255, 0)); S.paste(t, (i % n * W, i // n * H))
    S.save(out, quality=88)


if __name__ == '__main__':
    m = ARG[0]
    if m == 'dump': dump(ARG[1:] or None)
    elif m == 'compose': compose(ARG[1], int(ARG[2]), ARG[3], ARG[4], range(*(int(a) for a in ARG[5].split(':'))))
    elif m == 'shot': shot(ARG[1], int(ARG[2]), tuple(int(a) for a in ARG[3].split(':')) if len(ARG) > 3 else None)
    elif m == 'look': look(int(ARG[1]), ARG[2], ARG[3:])
