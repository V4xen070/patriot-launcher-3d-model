"""Ролики: python reel_buk.py <папка кадров> clips|boards|reel [планы через запятую]    1080p, 30 к/с, без звука. Подписи и порядок планов в shots.json"""
import glob, subprocess
from common_buk import *
sys.path.insert(1, os.path.join(ROOT, 'anim', 'scripts')); A = sys.argv; sys.argv = ['x']
from make_reel import label, put, font
from PIL import Image, ImageDraw, ImageFilter
W, H = 1920, 1080; SH = json.load(open(own('shots.json'))); FR, NAME = os.path.abspath(A[1]), os.path.basename(CFG['glb']).split('_lite')[0]; ONE = A[3].split(',') if len(A) > 3 else list(SH)
ease = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., x))); files = lambda n: sorted(glob.glob(os.path.join(FR, n, '*.png')))[:round((SH[n]['to'] - SH[n]['from']) * FPS) + 1]; pic = lambda p: np.asarray(Image.open(p).convert('RGB'))


for _d in ('video', 'storyboards', 'stills'): os.makedirs(os.path.join(VEH, _d), exist_ok=True)
def enc(out, crf): return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-maxrate', '20M', '-bufsize', '40M', '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
def done(p, out, n): p.stdin.close(); assert p.wait() == 0; print(os.path.basename(out), round(os.path.getsize(out) / 1e6, 1), 'МБ', round(n / FPS, 2), 'с', flush=True)


def clips():
    for n in ONE:
        o = os.path.join(VEH, 'video', SH[n]['file'] + '.mp4'); p = enc(o, '22'); F = files(n)
        for f in F: p.stdin.write(pic(f).tobytes())
        done(p, o, len(F))


def boards():
    """Раскадровка: 12 кадров с равным шагом, время то же, что в timeline.json"""
    for n in ONE:
        F = files(n); w, h, g = 640, 360, 8; S = Image.new('RGB', (4 * (w + g) + g, 3 * (h + g) + g), (16, 18, 20)); d = ImageDraw.Draw(S); T = font(22)
        for k in range(12): i = round(k * (len(F) - 1) / 11); t = f"{max(0, SH[n]['from']) + i / FPS:.2f} с"; x, y = g + k % 4 * (w + g), g + k // 4 * (h + g); S.paste(Image.open(F[i]).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + d.textlength(t, T) + 16, y + 32), (0, 0, 0)); d.text((x + 8, y + 3), t, (255, 255, 255), T)
        S.save(os.path.join(VEH, 'storyboards', SH[n]['file'] + '.jpg'), quality=86)


def reel():
    o = os.path.join(VEH, 'video', f"presentation_{NAME}.mp4"); p = enc(o, '21'); n = 0; T = int(2.4 * FPS); b = np.asarray(Image.open(files(CFG['title_shot'])[-1]).convert('RGB').filter(ImageFilter.GaussianBlur(9)), np.float32) * .5; lb = label([CFG['title'], 'анимации для Roblox'], W // 2, H // 2 - 70, 92, 'ma')
    for i in range(T): p.stdin.write(put((b * ease(i / 6) * ease((T - i) / 5)).astype(np.uint8), lb, ease(i / 9) * ease((T - i) / 7)).tobytes())
    n += T
    for s in ONE:
        F = files(s); N = len(F); lb = label([SH[s]['text'], SH[s]['note']], 84, 66, 58); hold = min(N, int(3.4 * FPS))
        for i, f in enumerate(F): q = put(pic(f), lb, ease((i - 3) / 8) * ease((hold - i) / 10)); k = ease((i + 1) / 4) * ease((N - i) / 4); p.stdin.write((q if k >= 1 else (q * k).astype(np.uint8)).tobytes())
        n += N
    done(p, o, n)


if __name__ == '__main__': [dict(clips=clips, boards=boards, reel=reel)[q]() for q in A[2].split(',')]
