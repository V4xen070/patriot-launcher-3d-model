"""Видео-презентация: python make_reel.py <описание.json> <итог.mp4>
Описание: {"title": [строка, строка], "back": кадр для титула, "shots": [{"frames": папка, "fps": 60, "still": кадр покоя, "pre": кадров покоя, "wav": звук, "text": подпись, "sub": вторая строка, "edge": edge.npy}]}
Итог 1920x1080, 60 к/с, H.264 + AAC: играет на iPad и телефоне. "skip": сколько секунд отрезать у звука в начале.
VIDEO=<готовый ролик по тому же описанию>: картинку взять из него, заново собрать только звук."""
import sys, json, glob, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import soundfile as sf
from common import *
from fxaa import fxaa
W, H, FR, SR = 1920, 1080, 60, 48000


def font(size, bold=True):
    q = subprocess.run(['fc-match', '-f', '%{file}|%{index}', 'Inter Display:style=' + ('SemiBold' if bold else 'Regular')], capture_output=True, text=True).stdout.split('|'); return ImageFont.truetype(q[0], size, index=int(q[1] or 0) & 0xffff)


def label(rows, x, y, size, anchor='la'):
    """Белый текст с мягкой тенью, без плашки. Возвращает цвет, прозрачность и рамку."""
    L = Image.new('L', (W, H), 0); d = ImageDraw.Draw(L)
    for i, t in enumerate(rows): d.text((x, y + int(i * size * 1.22)), t, 255, font(size if i == 0 else int(size * .64), i == 0), anchor=anchor)
    a = np.asarray(L, np.float32) / 255; sh = np.maximum(np.asarray(L.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255 * 1.9, np.asarray(L.filter(ImageFilter.GaussianBlur(4)), np.float32) / 255 * 1.5).clip(0, .82); ys, xs = np.nonzero(np.maximum(a, sh) > .004); b = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1); return a[b[0]:b[1], b[2]:b[3], None], sh[b[0]:b[1], b[2]:b[3], None], b


def put(im, lb, k):
    if k <= 0: return im
    a, sh, b = lb; q = im[b[0]:b[1], b[2]:b[3]].astype(np.float32); q = q * (1 - sh * k); q = q * (1 - a * k) + 250 * a * k; im = im.copy(); im[b[0]:b[1], b[2]:b[3]] = q.clip(0, 255).astype(np.uint8); return im


def load(p, edge):
    im = np.asarray(Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS) if Image.open(p).size != (W, H) else Image.open(p).convert('RGB'))
    if edge is None: return im
    a = im.astype(np.float32) / 255; o = np.empty_like(a); fxaa(a, edge, o); fxaa(o, edge, a); return (a * 255 + .5).clip(0, 255).astype(np.uint8)


if __name__ == '__main__':
    D = json.load(open(sys.argv[1])); out = sys.argv[2]; tmp = tempfile.mktemp(suffix='.mp4'); A = []; n = 0
    OLD = os.environ.get('VIDEO'); p = None if OLD else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FR), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', D.get('crf', '19'), '-maxrate', '24M', '-bufsize', '48M', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', tmp], stdin=subprocess.PIPE); w = lambda im: None if OLD else p.stdin.write(im.tobytes())
    ease = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., x)))
    if D.get('title'):
        T = int(D.get('title_s', 2.4) * FR); b = Image.open(D['back']).convert('RGB').resize((W, H)).filter(ImageFilter.GaussianBlur(9)); b = np.asarray(b, np.float32) * .50; lb = label(D['title'], W // 2, H // 2 - 70, 92, 'ma')
        for i in range(T): k = ease(i / 18) * ease((T - i) / 14); w(put((b * (ease(i / 12) * ease((T - i) / 10))).astype(np.uint8), lb, k))
        A.append(np.zeros((T * SR // FR, 2), np.float32)); n += T
    for s in D['shots']:
        E = np.load(s['edge']) if s.get('edge') else None; fs = sorted(glob.glob(os.path.join(s['frames'], '*.png')))[s.get('from', 0):s.get('to')]; rep = FR // s.get('fps', 60); pre = s.get('pre', 0); N = pre + len(fs) * rep; lb = label([s['text']] + ([s['sub']] if s.get('sub') else []), W - 84 if s.get('right') else 84, 66, 58, 'ra' if s.get('right') else 'la'); hold = int(s.get('hold', 3.2) * FR); st = load(s['still'], E) if pre else None; j = -1
        for i in range(0 if OLD else N):
            if i < pre: im = st
            elif (i - pre) // rep != j: j = (i - pre) // rep; im = load(fs[j], E)
            fade = ease((i + 1) / 7) * ease((N - i) / 7); q = put(im, lb, ease((i - 6) / 16) * ease((hold - i) / 20)); w(q if fade >= 1 else (q * fade).astype(np.uint8))
        a = np.zeros((N * SR // FR, 2), np.float32)
        if s.get('wav'): x, sr = sf.read(s['wav'], dtype='float32', always_2d=True); assert sr == SR; x = x if x.shape[1] == 2 else np.repeat(x[:, :1], 2, 1); x = x[int(s.get('skip', 0) * SR):]; m = min(len(a), len(x)); a[:m] = x[:m]; f = int(.35 * SR); e = np.linspace(0, 1, f)[:, None] ** 1.5; a[:f // 6] *= np.linspace(0, 1, f // 6)[:, None]; a[-f:] *= e[::-1]
        A.append(a); n += N; print(s['text'], N / FR, 'с', flush=True)
    if not OLD: p.stdin.close(); assert p.wait() == 0
    wav = tmp + '.wav'; sf.write(wav, np.concatenate(A), SR, subtype='PCM_16')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OLD or tmp, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '224k', '-movflags', '+faststart', out], check=True); os.path.exists(tmp) and os.remove(tmp); os.remove(wav); print(out, os.path.getsize(out) // 1024 // 1024, 'МБ', n / FR, 'с')
