"""Ролики движения С-400: машина рисуется в браузере (three.js) с текстурами модели, фон и свет из Cycles. Общий код с С-300 (web300.py).
CAR=t2|p51|r92 python web400.py dump | bg <камера> <W> <сэмплы> | shot <план> <W> [a:b]
Нужны THREE и OUTFPS (30 или 60). Планы в SHOTS: клип, камера, первый и последний кадр при 30 к/с."""
import sys, json
ARG = sys.argv[1:]; sys.argv = ['x']
from k400 import *
import clips400 as C
sys.modules['clips300'] = C; import scene400; from scene400 import XM
C0 = C.get; off = lambda n: XM if n.startswith(('drive', 'brake')) else X0
def get(n): k, m = C0(n); return dict(k, x=k['x'] + off(n)), m
C.get = get; import web300 as W
W.AX, W.WYY, W.V0 = tuple(C.AXF) + tuple(C.AXT if C.T2 else ()), C.YWF, C.V0D; W.SELF = os.path.abspath(__file__); W.WEB = os.path.join(CACHE, 'web_' + CAR); os.makedirs(W.WEB, exist_ok=True)
W.MODEL = os.path.join(os.path.dirname(MODEL_BLEND), os.path.basename(MODEL_BLEND)[:-6] + '_travel_2K.glb'); MID = -4.9 if C.T2 else -3.4
W.SHOTS = dict(
    t2=dict(t_brake=('brake_stop', 'drive', 0, 150), t_turn=('drive_turn_left', 'turn', 20, 288), t_turn_top=('drive_turn_left', 'turnrts', 10, 298), t_deploy=('deploy_game', 'deploy', 0, 304), t_deploy_front=('deploy_game', 'front', 0, 304), t_stow=('stow_game', 'front', 0, 306)),
    p51=dict(p_brake=('brake_stop', 'drive', 0, 156), p_turn=('drive_turn_left', 'turn', 20, 290), p_deploy=('deploy_game', 'deploy', 0, 304), p_deploy_top=('deploy_game', 'rtsd', 0, 304)),
    r92=dict(r_brake=('brake_stop', 'drive', 0, 156), r_deploy=('deploy_game', 'r_deploy', 0, 330), r_turn=('turn_left', 'r_turn', 0, 268), r_close=('turn_right', 'r_close', 0, 268), r_search=('search', 'r_top', 0, 510))).get(CAR, {})
P = C.rest() if os.path.exists(os.path.join(C.OUT, CAR + '_rest.npz')) else {}
if P and CAR in ('t2', 'p51', 'r92'): W.CAMX.update(half=15 if C.T2 else 13, blobs=[['T_Frame', 2.4, 8.6, float(-2.6 - P['T_Frame'][0, 3])], ['Trailer', 2.4, 8.2, float(-9.6 - P['Trailer'][0, 3])]] if C.T2 else [['Frame', 2.5, 10.8, float(-4.0 - P['Frame'][0, 3])]])


def dump():
    import bpy; from mathutils import Matrix
    bpy.ops.wm.open_mainfile(filepath=MODEL_BLEND); bpy.context.window.scene = bpy.data.scenes['Travel']
    for o in list(bpy.data.scenes['Deployed'].objects): bpy.data.objects.remove(o)
    for o in bpy.context.scene.objects: o.name = o.name.split('.')[0]; o.matrix_world = Matrix(P[o.name].tolist()); o.select_set(True)
    p = os.path.join(W.WEB, 'rig.glb'); bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_image_format='NONE', export_animations=False, export_yup=False, export_apply=False); print('rig.glb', os.path.getsize(p) // 1024, 'КБ')
    for n in C.NAMES:
        k, _ = get(n); A = C.load(n); N = sorted(A); M = np.stack([A[o] for o in N], 1); M[..., 0, 3] += off(n); M.transpose(0, 1, 3, 2).reshape(len(M), len(N), 16).astype(np.float32).tofile(os.path.join(W.WEB, n + '.bin')); a = np.radians(k['yaw'])
        json.dump(dict(names=N, frames=len(M), step=1, fps=30, x=(k['x'] + MID * np.cos(a)).tolist(), y=(k['y'] + MID * np.sin(a)).tolist(), yaw=k['yaw'].tolist()), open(os.path.join(W.WEB, n + '.json'), 'w')); print(n, M.shape)


def main(ARG):
    m = ARG[0]
    if m == 'dump': dump()
    elif m == 'bg': W.bg(ARG[1], int(ARG[2]), int(ARG[3]))
    elif m == 'compose': W.compose(ARG[1], int(ARG[2]), ARG[3], ARG[4], tuple(int(a) for a in ARG[5].split(':')))
    elif m == 'shot': W.shot(ARG[1], int(ARG[2]), tuple(int(a) for a in ARG[3].split(':')) if len(ARG) > 3 else None)
    elif m == 'look':      # быстрый просмотр планов без фона: look <W> <файл> [план ...]
        import subprocess, tempfile; from webcam import cam_json; import webcam; webcam.TO_SUN = scene400.TO_SUN; from PIL import Image, ImageDraw; w = int(ARG[1]); h = w * 9 // 16; names = ARG[3:] or list(W.SHOTS); S = Image.new('RGB', (4 * w, len(names) * h))
        for j, n in enumerate(names):
            clip, cam, a, b = W.SHOTS[n]; d = tempfile.mkdtemp(); json.dump(dict(cam_json(scene400.CAMS[cam], w), **W.CAMX), open(d + '/cam.json', 'w')); e = min(b, len(get(clip)[0]['t'])) - 1; F = [a, a + (e - a) // 3, a + 2 * (e - a) // 3, e]
            for i, f in enumerate(F):
                subprocess.run(['node', os.path.join(W.DIR, 'web', 'render.mjs'), clip, d + '/cam.json', d, f'{f}:{f + 1}:1', '1'], env=dict(os.environ, WEB=W.WEB, OUTFPS='30', MODEL=W.MODEL), check=True, stdout=subprocess.DEVNULL); q = np.fromfile(f'{d}/{f:04d}.raw', np.uint16).reshape(h, w, 4)[::-1].astype(float); al = q[..., 3:] / 65535; y = np.linspace(0, 1, h)[:, None, None]; im = q[..., :3] / 8191 + np.where(y < .55, (.35, .5, .75), (.35, .28, .18)) * (1 - al); t = Image.fromarray((np.clip(im * 1.3, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); ImageDraw.Draw(t).text((6, 4), f'{n} {f / 30:.1f}', fill=(255, 255, 0)); S.paste(t, (i * w, j * h))
        S.save(ARG[2], quality=88)


if __name__ == '__main__': main(ARG)
