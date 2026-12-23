"""Сборка: python make_clip.py <имя> <папка кадров> <кадр покоя> <кадров до пуска> <звук.wav> <fps> [шаг раскадровки, мс]
Пишет anim/video/<имя>.mp4 и anim/storyboards/<имя>.jpg. EDGE=<edge.npy>: сгладить контуры машины в дыму."""
import sys, glob, subprocess, math
from PIL import Image, ImageDraw, ImageFont
from common import *
from fxaa import fxaa
EDGE = np.load(os.environ['EDGE']) if os.environ.get('EDGE') else None


def frame(f):
    im = Image.open(f).convert('RGB')
    if EDGE is None: return im
    a = np.asarray(im, np.float32) / 255; o = np.empty_like(a); fxaa(a, EDGE, o); fxaa(o, EDGE, a); return Image.fromarray((a * 255 + .5).clip(0, 255).astype(np.uint8))


name, d, still, pre, wav, fps = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5], int(sys.argv[6]); slow = float(sys.argv[7]) if len(sys.argv) > 7 else 1.
fs = sorted(glob.glob(os.path.join(d, '*.png'))); W, H = Image.open(fs[0]).size; os.makedirs(os.path.join(ANIM, 'video'), exist_ok=True); os.makedirs(os.path.join(ANIM, 'storyboards'), exist_ok=True)
if not os.environ.get('SB'):
  out = os.path.join(ANIM, 'video', name + '.mp4'); p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
  s = frame(still).tobytes()
  for _ in range(pre): p.stdin.write(s)
  for f in fs: p.stdin.write(frame(f).tobytes())
  p.stdin.close(); assert p.wait() == 0; print(out, os.path.getsize(out) // 1024, 'KB', (pre + len(fs)) / fps, 's')
# раскадровка: густо в первую секунду, потом реже
n = len(fs); t = [f / fps / slow for f in range(n)]; want = ([0, .03, .07, .11, .16, .22, .30, .38, .42, .46, .50, .56, .64, .74, .86, 1.0, 1.25, 1.6, 2.1, 2.7, 3.4, 4.2, 5.0, 5.9]); idx = ([round(a * (n - 1) / 15) for a in range(16)] if fps == 30 else sorted({min(n - 1, round(a * fps * slow)) for a in want if a <= t[-1] + .05})); cols = 4; w = 640; h = w * H // W; rows = math.ceil(len(idx) / cols); S = Image.new('RGB', (cols * w + (cols + 1) * 8, rows * (h + 8) + 8), (18, 18, 18)); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22); dr = ImageDraw.Draw(S)
for k, i in enumerate(idx): x, y = 8 + (k % cols) * (w + 8), 8 + (k // cols) * (h + 8); S.paste(Image.open(fs[i]).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); tx = f'+{t[i]:.2f} с  к. {i}'; dr.rectangle((x, y, x + 14 + dr.textlength(tx, ft), y + 32), fill=(0, 0, 0)); dr.text((x + 7, y + 3), tx, (255, 255, 255), ft)
S.save(os.path.join(ANIM, 'storyboards', name + '.jpg'), quality=88); print('кадров на раскадровке', len(idx))
