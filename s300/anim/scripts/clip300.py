"""Готовые клипы из кадров: python clip300.py <имя> <папка кадров> <звук: near|rts|slow|salvo|none> [кадров покоя] [кадр покоя.png]
Пишет s300/anim/video/<имя>.mp4 и storyboards/<имя>.jpg. LOWMEM: кадры читаются по одному."""
import sys, glob, subprocess, tempfile
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from k300 import *
import audio300 as A
name, d, snd = sys.argv[1:4]; pre = int(sys.argv[4]) if len(sys.argv) > 4 else 0; fs = sorted(glob.glob(os.path.join(d, '*.png'))); still = sys.argv[5] if len(sys.argv) > 5 else fs[0]; W, H = Image.open(fs[0]).size; rate = 5 if snd == 'slow' else 1
for k in ('video', 'storyboards'): os.makedirs(os.path.join(ANIM, k), exist_ok=True)
n = pre + len(fs); dur = n / FPS; gap = 3.; y = {'near': lambda q: A.launch(q), 'rts': lambda q: A.launch(q, view='rts'), 'slow': lambda q: A.slowmo(q), 'salvo': lambda q: A.launch(q, [(i * gap, 1.) for i in range(4)], 'rts'), 'none': lambda q: np.zeros((int(q * A.SR), 2), np.float32)}[snd](len(fs) / FPS); y = np.concatenate((np.zeros((int(pre / FPS * A.SR), 2), np.float32), y)); wav = tempfile.mktemp(suffix='.wav'); sf.write(wav, y, A.SR, subtype='PCM_16'); out = os.path.join(ANIM, 'video', name + '.mp4')
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '24M', '-bufsize', '48M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE); s = Image.open(still).convert('RGB').tobytes()
for _ in range(pre): p.stdin.write(s)
for f in fs: p.stdin.write(Image.open(f).convert('RGB').tobytes())
p.stdin.close(); assert p.wait() == 0; os.remove(wav); print(out, os.path.getsize(out) // 1024, 'КБ', round(dur, 2), 'с')
want = [0, .05, .10, .17, .25, .33, .45, .65, .90, .97, 1.02, 1.08, 1.15, 1.25, 1.4, 1.6, 2., 2.6, 3.4, 4.4] if rate == 1 and snd != 'salvo' else list(np.linspace(0, len(fs) / FPS / rate - .02, 16)); ix = sorted({min(len(fs) - 1, round(a * FPS * rate)) for a in want if a * FPS * rate <= len(fs)}); w, h, C = 640, 640 * H // W, 4; S = Image.new('RGB', (C * (w + 8) + 8, -(-len(ix) // C) * (h + 8) + 8), (18, 18, 18)); dr = ImageDraw.Draw(S); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
for k, i in enumerate(ix): x, v = 8 + (k % C) * (w + 8), 8 + (k // C) * (h + 8); S.paste(Image.open(fs[i]).convert('RGB').resize((w, h), Image.LANCZOS), (x, v)); t = f'{i / FPS / rate:.2f} с'; dr.rectangle((x, v, x + 14 + dr.textlength(t, ft), v + 32), fill=(0, 0, 0)); dr.text((x + 7, v + 3), t, (255, 255, 255), ft)
S.save(os.path.join(ANIM, 'storyboards', name + '.jpg'), quality=88)
