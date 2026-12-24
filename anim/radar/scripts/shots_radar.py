"""Все кадры роликов радара: python shots_radar.py <ширина> [планы...]   PROC: сколько браузеров сразу. Кадры: cache/radar/frames/<план>_<ширина>/
Фоны заранее считает plates_radar.py. Нужны THREE, NODE_PATH, MODEL (glb с текстурами)."""
import json, subprocess, time
from common_radar import *
import clips_radar as clips
# план: клип, камера, первый и последний кадр
SHOTS = {'turn_left': ('drive_turn_left', 'rturn', 0, 369), 'turn_right_top': ('drive_turn_right', 'rturntop', 24, 345), 'brake': ('brake_stop', 'rbrake', 0, 136), 'deploy': ('deploy_game', 'rdeploy', 0, 291), 'deploy_face': ('deploy_game', 'rface', 120, 291),
         'azimuth_left': ('azimuth_left_game', 'raz', 0, 109), 'azimuth_right': ('azimuth_right_game', 'raz', 0, 109), 'track': ('track_target', 'rrts', 0, 361), 'stow': ('stow_game', 'rrear', 0, 288)}
WEB = os.path.join(RC, 'web'); FR = os.path.join(RC, 'frames')


def run(name, W, proc):
    clip, cam, a, b = SHOTS[name]; raw, png = os.path.join(FR, f'{name}_{W}_raw'), os.path.join(FR, f'{name}_{W}'); os.makedirs(raw, exist_ok=True); os.makedirs(png, exist_ok=True); fps = int(os.environ.get('OUTFPS', 30)); m = fps // 30; n0 = len(clips.get(clip)[0]['t']); A, B = a * m, min(b * m, (n0 - 1) * m + 1)
    env = dict(os.environ, WEB=WEB, DONE=png, SUB=os.environ.get('SUB', '3')); cj = os.path.join(raw, 'cam.json'); subprocess.run([sys.executable, 'cams_radar.py', cam, str(W), clip, cj], check=True, env=env, cwd=HERE); t0 = time.time()
    c = subprocess.Popen([sys.executable, 'compose_radar.py', 'day', raw, cam, str(W), png, clip, str(B - A)], env=env, cwd=HERE); q = np.linspace(A, B, proc + 1).round().astype(int); P = [subprocess.Popen(['node', 'web/render.mjs', clip, cj, raw, f'{x}:{y}:1', env['SUB']], env=env, cwd=HERE, stdout=open(os.path.join(raw, 'log.txt'), 'a')) for x, y in zip(q, q[1:])]
    bad = [p.wait() for p in P]; assert not any(bad), bad; assert c.wait() == 0; print(name, B - A, 'кадров', round(time.time() - t0), 'с', flush=True)


if __name__ == '__main__':
    for n in sys.argv[2:] or SHOTS: run(n, int(sys.argv[1]), int(os.environ.get('PROC', 3)))
