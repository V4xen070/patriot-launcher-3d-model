"""Залп четырьмя ракетами: python salvo300.py <сим пуска> <камеры> <ширина> <a:b:шаг>
Каждый пуск это готовое подробное облако одного пуска, сдвинутое к своей трубе и на 3 секунды. Плотности складываются, свет и тени считаются общие. Ветер и рост облаков уже в них.
Чего нет: струя новой ракеты не расталкивает дым прошлой."""
from comp300 import *
from volume import load_frame
ORDER, GAP = tuple(sorted(TUBES)), 3.


def shift(a, d):
    """Сдвиг на целые клетки по X и Y, с краю пусто."""
    if d == (0, 0): return a
    o = np.zeros_like(a); s, q = [(slice(max(-k, 0), n - max(k, 0)), slice(max(k, 0), n - max(-k, 0))) for k, n in zip(d, a.shape[-3:-1])], (Ellipsis,); o[q + (s[0][1], s[1][1], slice(None))] = a[q + (s[0][0], s[1][0], slice(None))]; return o


class Salvo300(Vol300):
    LIVE = False

    def __init__(v, sim, can=1, night=False):
        super().__init__(sim, can, night); v.src = dict(v.meta); v.meta = dict(v.meta, shots=[(c, i * GAP) for i, c in enumerate(ORDER)], frames=int((GAP * (len(ORDER) - 1) + v.src['frames'] / FPS) * FPS))
        v.off = {c: tuple(2 * int(round((TUBES[c][i] - TUBES[ORDER[0]][i]) / v.dx / 2)) for i in (0, 1)) for c in ORDER}; z = (np.arange(v.src['n'][2]) + .5) * v.dx; v.up = np.asarray(SM((z - 3.) / 1.2), F)

    def fields(v, f, t):
        g = int(f[2:]); S = None
        for c, a in v.meta['shots']:
            k = g - int(round(a * FPS))
            if not 0 <= k < v.src['frames']: continue
            q, d, age = load_frame(v.dir, v.src, f'f_{k:04d}'); T = k / FPS; w = float(1 - SM((T - 4.6) / 1.7)); m = float(SM((T - 1.7) / 1.2)) * v.up      # старое облако тает, его выброс к этому времени уже белёсый
            q[0] += q[1] * m * .85; q[1] *= 1 - m
            if w < 1: [np.multiply(x, w, out=x) for x in q]
            h = [n // 2 for n in q[0].shape]; e = np.empty(h, F); K.half(q[0] + q[1] + q[2], 1., e); e += 1e-4; q, d, e = [shift(x, v.off[c]) for x in q], shift(d, tuple(i // 2 for i in v.off[c])), shift(e, tuple(i // 2 for i in v.off[c]))
            if S is None: S = [q, d * e, e, age]
            else: [np.add(x, y, out=x) for x, y in zip(S[0], q)]; S[1] += d * e; S[2] += e; S[3] = age
        return [np.minimum(x, 2.) for x in S[0]], S[1] / np.maximum(S[2], 1e-6), S[3]


if __name__ == '__main__':
    sim, cams, W, fr = sys.argv[1], sys.argv[2].split(','), int(sys.argv[3]), [int(a) for a in sys.argv[4].split(':')]; V, G = setup(sim, cams, W, bool(os.environ.get('NIGHT')), Salvo300); run(V, G, 'SV', W, fr, False, bool(os.environ.get('NIGHT')))
