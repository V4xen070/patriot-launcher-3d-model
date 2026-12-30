"""Чёрные метки на ракете «Искандер-М»: поясные линии, «БАНДАЖ», «Ц.М.», обозначение вдоль корпуса. Места сняты с фотографий выставки «Армия»."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../s300/scripts'))
import numpy as np
from PIL import Image, ImageDraw
from stencil import G as G0
G = {**G0, 'А': [[(0, 7), (1.7, 0), (2.3, 0), (4, 7)], [(.9, 4.6), (3.1, 4.6)]], 'Б': [[(3.8, 0), (0, 0), (0, 7), (3.2, 7), (4, 6.2), (4, 4.0), (3.2, 3.2), (.8, 3.2)]], 'Ж': [[(2, 0), (2, 7)], [(0, 0), (1.7, 3.5), (0, 7)], [(4, 0), (2.3, 3.5), (4, 7)]], 'Ц': [[(0, 0), (0, 7), (4.4, 7), (4.4, 8.1)], [(3.6, 0), (3.6, 6.4)]],
     '9': [[(4, 3.4), (.8, 3.4), (0, 2.6), (0, .8), (.8, 0), (3.2, 0), (4, .8), (4, 6.2), (3.2, 7), (.4, 7)]], '.': [[(0, 6.9), (.3, 6.9)]]}
PATCH = .06      # светлые пятна подкраски есть у контейнеров С-400, у 9М723 краска ровная
U0, U1, R, CUT = 0., 7.25, .46, 3.40
MM = .002; SS = 2; W, H = round((U1 - U0) / MM), round(2 * np.pi * R / MM); INK = (13, 14, 13)


def mask():
    """Массив H x W x 4: столбец вдоль ракеты от донца, строка по углу от низа (-90) через левый борт (0) и верх (90)."""
    im = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im); q = lambda u, a, du=0., da=0.: ((u - U0 + du) / MM * SS, (np.radians(a + 90) * R + da) / MM * SS)
    def line(P, w):
        d.line(P, fill=(*INK, 255), width=max(1, round(w / MM * SS)), joint='curve'); r = w / MM * SS / 2
        for x, y in P: d.ellipse((x - r, y - r, x + r, y + r), fill=(*INK, 255))
    def text(s, u, a, h, turn, gap=1.75, wide=1.):
        k = h / 7; n = (len(s) * (4 + gap) - gap) * k; r = np.array({0: (1, 0), 180: (-1, 0), 90: (0, 1), -90: (0, -1)}[turn], float); v = np.array((-r[1], r[0]))
        for i, ch in enumerate(s):
            for st in G.get(ch, []): line([q(u, a, *(r * (-n / 2 + (i * (4 + gap) + x) * k) * wide + v * (-h / 2 + y * k))) for x, y in st], k * .95)
    def belt(u, a, w, s='', wide=1., k=1): line([q(u, a, 0, -w / 2), q(u, a, 0, w / 2)], .009); s and text(s, u + .035 * k, a, .034, 90, 1.5, wide)
    L = U1
    for a in (118, -62):                                                      # два противоположных борта
        e = 1.55; belt(L - 1.215, a, .36, 'БАНДАЖ', e, -1); belt(L - 1.335, a, .36); line([q(L - 1.215, a), q(L - 1.165, a)], .009); line([q(L - 1.335, a), q(L - 1.385, a)], .009)
        belt(L - 1.79, a, .32, 'Ц.М.', 1.4, 1); belt(L - 2.84, a, .26, 'БАНДАЖ', 1.2, -1); belt(L - 2.96, a, .26); belt(L - 3.76, a, .22, 'БАНДАЖ', 1, -1); belt(L - 3.86, a, .22)
        for u, s in ((4.62, 'Ц.М.'), (4.78, 'Ц.М.'), (5.18, 'Ц.М.'), (6.95, '')): belt(L - u, a, .48 if u < 6 else .2, s)
        text('9М723', L - 3.42, a - 52, .085, 180); line([q(L - 2.60, a - 44), q(L - 2.52, a - 44)], .016)
    im = im.resize((W, H), Image.LANCZOS); a = np.asarray(im, 'f4') / 255; rgb, al = a[..., :3], a[..., 3:]; rgb = np.where(al > .02, rgb, .05); return np.concatenate([(rgb / 12.92), al], 2)


if __name__ == '__main__': m = mask(); c = .75 * (1 - m[..., 3:].repeat(3, 2)); Image.fromarray((c * 255).astype('u1')).resize((2400, 956)).save(sys.argv[1])
