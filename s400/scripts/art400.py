"""Рисунок на контейнере С-400: цветная карта с прозрачностью, развёрнутая вокруг трубы.
Ромбы, рыжая табличка, красная заглушка и места строк сняты с кадров пусков на полигоне Ашулук (Минобороны РФ, CC BY 4.0). Сами строки на съёмке не читаются, поэтому номер условный."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../s300/scripts"))
import numpy as np
from PIL import Image, ImageDraw
from stencil import G
U0, U1, R, CUT = -2.00, 6.20, .476, 2.38                                   # CUT: кольцо, по которому развёртка трубы делится пополам
MM = .002; SS = 2; W, H = round((U1 - U0) / MM), round(2 * np.pi * R / MM)
INK, ORG, RED = (14, 14, 15), (214, 104, 34), (172, 34, 28)


def mask():
    """Массив H x W x 4: столбец вдоль трубы, строка по углу от низа (-90) через левый борт (0), верх (90) и правый борт (180)."""
    im = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(im); q = lambda u, a, du=0., da=0.: ((u - U0 + du) / MM * SS, (np.radians(a + 90) * R + da) / MM * SS)
    def poly(u, a, P, c): d.polygon([q(u, a, *p) for p in P], fill=(*c, 255))
    def line(P, w, c=INK):
        d.line(P, fill=(*c, 255), width=max(1, round(w / MM * SS)), joint='curve'); r = w / MM * SS / 2
        for x, y in P: d.ellipse((x - r, y - r, x + r, y + r), fill=(*c, 255))
    def text(s, u, a, h, turn, gap=1.75):                                    # turn: куда идёт строка в осях (вдоль, вокруг)
        k = h / 7; n = (len(s) * (4 + gap) - gap) * k; r = np.array({0: (1, 0), 180: (-1, 0), 90: (0, 1), -90: (0, -1)}[turn], float); v = np.array((-r[1], r[0]))
        for i, ch in enumerate(s):
            for st in G.get(ch, []): line([q(u, a, *(r * (-n / 2 + (i * (4 + gap) + x) * k) + v * (-h / 2 + y * k))) for x, y in st], k * .95)
    def diamond(u, a, s=.135):                                              # знак опасности: ромб с рамкой, вспышка и строки
        poly(u, a, [(0, -s), (s, 0), (0, s), (-s, 0)], ORG); t = s * .88; P = [(0, -t), (t, 0), (0, t), (-t, 0), (0, -t)]; line([q(u, a, *p) for p in P], .0045)
        poly(u, a, [(.050 + (.030 if i % 2 else .013) * np.cos(np.pi * i / 6), (.030 if i % 2 else .013) * np.sin(np.pi * i / 6)) for i in range(12)], INK); [line([q(u, a, x, -y), q(u, a, x, y)], .006) for x, y in ((-.010, .062), (-.028, .050))]; line([q(u, a, -.070, -.008), q(u, a, -.070, .008)], .010)
    def plate(u, a, w=.27, h=.075):                                          # рыжая табличка со строками, вытянута вдоль трубы
        poly(u, a, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], ORG); e = .007; line([q(u, a, *p) for p in ((-w / 2 + e, -h / 2 + e), (w / 2 - e, -h / 2 + e), (w / 2 - e, h / 2 - e), (-w / 2 + e, h / 2 - e), (-w / 2 + e, -h / 2 + e))], .0035)
        for y in (-.014, .010): x = -w / 2 + .03; rng = np.random.default_rng(int(1000 * abs(y))); [line([q(u, a, x0, y), q(u, a, x0 + l, y)], .010) for x0, l in ((x + .033 * i, .012 + .012 * rng.random()) for i in range(6))]
    for c in (90,): diamond(U0 + 2.52, c - 9); plate(U0 + 2.52, c + 16)
    poly(U0 + 6.60, -84, [(.115 * np.sign(np.cos(t)) + .055 * np.cos(t), .055 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 40)], RED)      # красная заглушка снизу
    N = '2050 0113'
    for side in (0, 1):                                                    # общая развёртка у четырёх труб, поэтому строки стоят на обоих бортах
        A = (lambda x: 180 - x) if side else (lambda x: x); T = 0 if side else 180
        text(N, U0 + 1.02, A(58), .040, T); text('7 0 1 2', U0 + 1.02, A(51), .030, T); text(N, U0 + 7.45, A(40), .052, T); text('5 0 7 3 2 0 1', U0 + 7.42, A(30), .036, T); text('ПОДЪЕМНЫЕ', U0 + 5.42, A(33), .036, -90 if side else 90, 1.5); text(N, U0 + 3.32, A(50), .034, T)
        P = [(-.075, .055), (.055, .055), (.055, -.060)]; [line([q(U0 + 6.62, A(38), *a), q(U0 + 6.62, A(38), *b)], .006) for a, b in zip(P, P[1:] + P[:1])]
    im = im.resize((W, H), Image.LANCZOS); a = np.asarray(im, 'f4') / 255; rgb, al = a[..., :3], a[..., 3:]; rgb = np.where(al > .02, rgb, .06); rgb = np.where(rgb < .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4); return np.concatenate([rgb, al], 2)      # цвет сразу линейный


if __name__ == '__main__':
    import sys; m = mask(); c = np.clip(m[..., :3], 0, 1) ** (1 / 2.2) * m[..., 3:] + .68 * (1 - m[..., 3:]); Image.fromarray((c * 255).astype('u1')).resize((2050, 748)).save(sys.argv[1])
