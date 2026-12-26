"""Ролик и раскадровка плана движения: python move300.py <имя ролика> <план> <звук> [первый кадр клипа, 60 к/с]   Кадры из cache/frames, звук из SFX."""
import sys, glob, subprocess
from PIL import Image, ImageDraw, ImageFont
name, plan, wav = sys.argv[1:4]; t0 = int(sys.argv[4]) if len(sys.argv) > 4 else 0
from k300 import *
fs = sorted(glob.glob(os.path.join(CACHE, 'frames', plan + '_1920', '*.png'))); T = len(fs) / 60; out = os.path.join(ANIM, 'video', name + '.mp4'); a = int(os.path.basename(fs[0])[:4]); assert [int(os.path.basename(f)[:4]) for f in fs] == list(range(a, a + len(fs))), 'есть пропуски'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '60', '-start_number', str(a), '-i', os.path.join(os.path.dirname(fs[0]), '%04d.png'), '-ss', str(a / 60), '-i', os.path.join(os.environ['SFX'], wav + '.wav'), '-map', '0:v', '-map', '1:a', '-t', str(T), '-af', f'afade=t=in:d=0.08,afade=t=out:st={T - .3}:d=0.3', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '24M', '-bufsize', '48M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True); print(out, os.path.getsize(out) // 1024, 'КБ', round(T, 2), 'с')
w, h, C = 640, 360, 4; ix = np.linspace(0, len(fs) - 1, 12).round().astype(int); S = Image.new('RGB', (C * (w + 8) + 8, 3 * (h + 8) + 8), (18, 18, 18)); d = ImageDraw.Draw(S); ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
for k, i in enumerate(ix): x, y = 8 + k % C * (w + 8), 8 + k // C * (h + 8); S.paste(Image.open(fs[i]).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); t = f'{(a + i) / 60:.1f} с'; d.rectangle((x, y, x + 14 + d.textlength(t, ft), y + 32), fill=(0, 0, 0)); d.text((x + 7, y + 3), t, (255, 255, 255), ft)
S.save(os.path.join(ANIM, 'storyboards', name + '.jpg'), quality=88)
