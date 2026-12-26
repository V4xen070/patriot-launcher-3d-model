"""Кадры роликов: python shots_buk.py <папка кадров> [планы через запятую] [ширина] [кадров в секунду] [a:b:шаг]
Для каждого плана: матрицы (dump_buk.py), машина (web/render.mjs, нужны THREE и MODEL), сборка на фоне (compose_buk.py). Готовые кадры не пересчитываются."""
import subprocess, time, shutil
from cams_buk import *
SH = json.load(open(os.path.join(HERE, 'shots.json'))); OUTF = os.path.abspath(sys.argv[1]); L = (sys.argv[2].split(',') if len(sys.argv) > 2 and sys.argv[2] != 'all' else list(SH)); W = int(sys.argv[3]) if len(sys.argv) > 3 else 1920; FR = int(sys.argv[4]) if len(sys.argv) > 4 else 30
WEB = os.path.join(CACHE, 'web'); E = {**os.environ, 'WEB': WEB, 'BUK_CACHE': CACHE}; PL = os.path.join(os.path.dirname(CACHE), 'plates')
for n in L:
    s = SH[n]; plate = os.path.join(PL, f"{s['cam']}_{W}.exr"); t0 = time.time()
    while not os.path.exists(plate) or time.time() - os.path.getmtime(plate) < 3: time.sleep(2)
    subprocess.run([sys.executable, os.path.join(HERE, 'dump_buk.py'), n, str(W), str(FR), str(s['sub'])], env=E, check=True); N = json.load(open(os.path.join(WEB, n + '.json')))['frames']; out = os.path.join(OUTF, n); os.makedirs(out, exist_ok=True)
    a, b, st = [int(q) for q in sys.argv[5].split(':')] if len(sys.argv) > 5 else (0, N, 1); need = [f for f in range(a, min(b, N), st) if not os.path.exists(os.path.join(out, f'{f:04d}.png'))]
    if not need: print(n, 'готов', flush=True); continue
    raw = os.path.join(CACHE, 'raw', n); shutil.rmtree(raw, ignore_errors=True); os.makedirs(raw); r = subprocess.Popen(['node', os.path.join(HERE, 'web', 'render.mjs'), n, raw, f'{need[0]}:{need[-1] + 1}:{st}'], env=E); c = subprocess.Popen([sys.executable, os.path.join(HERE, 'compose_buk.py'), n, raw, out, str(len(range(need[0], need[-1] + 1, st)))], env=E); r.wait(); c.wait(); print('PLAN', n, len(os.listdir(out)), 'из', N, round(time.time() - t0), 'с', flush=True)
