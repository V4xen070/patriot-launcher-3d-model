"""Поверхность корпуса B-1B как функция (s, t): s = расстояние от носа, t = 0 вверху … 1 внизу, левая половина."""
import numpy as np, os, hashlib, tempfile; from scipy.ndimage import map_coordinates
import shape as H
_S = np.unique(np.concatenate([np.linspace(0, .3, 31), np.linspace(.3, 2, 60), np.linspace(2, 42, 1001), np.linspace(42, H.END, 90)])); NT = 385
def _grid():
    k = hashlib.md5(open(H.__file__, 'rb').read() + repr((len(_S), NT)).encode()).hexdigest()[:12]; f = f'{tempfile.gettempdir()}/b1surf_{k}.npy'      # расчёт сетки занимает секунды, поэтому хранится до изменения формы
    if os.path.exists(f): return np.load(f)
    G = np.concatenate([H.section(q, NT) for q in np.array_split(_S, 24)]); np.save(f + '.tmp.npy', G); os.replace(f + '.tmp.npy', f); return G
G = _grid(); _S1 = _S[:, None]
dl = np.linalg.norm(np.diff(G, axis=1), axis=2).sum(1); LEN = dl                                   # длина полуобхода на каждой станции
_du = np.gradient(G, axis=0) / np.gradient(_S)[:, None, None]; _dt = np.gradient(G, axis=1); N = np.cross(_dt, _du); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
if (N[len(_S) // 2, 0, 2]) < 0: N = -N
N[:, 0, 1] = 0; N[:, -1, 1] = 0; N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]
def _ix(s, t): return np.stack([np.interp(s, _S, np.arange(len(_S))), np.clip(t, 0, 1) * (NT - 1)])
def X(s, t): s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float)); i = _ix(s.ravel(), t.ravel()); return np.stack([map_coordinates(G[..., k], i, order=1) for k in range(3)], -1).reshape(s.shape + (3,))
def nrm(s, t): s, t = np.broadcast_arrays(np.asarray(s, float), np.asarray(t, float)); i = _ix(s.ravel(), t.ravel()); n = np.stack([map_coordinates(N[..., k], i, order=1) for k in range(3)], -1); return (n / np.maximum(np.linalg.norm(n, axis=-1), 1e-9)[..., None]).reshape(s.shape + (3,))
def length(s): return np.interp(s, _S, LEN)
def _col(s): i = np.interp(s, _S, np.arange(len(_S))); a = int(i); b = min(a + 1, len(_S) - 1); return G[a] + (G[b] - G[a]) * (i - a)
def t_y(s, y, low=True):
    """t точки на днище (low) или на спине, где боковое удаление равно y."""
    c = _col(s); Y = c[:, 1]; r = range(NT - 1, 0, -1) if low else range(NT - 1)
    for i in r:
        j = i - 1 if low else i + 1
        if (Y[i] - y) * (Y[j] - y) <= 0 and Y[i] != Y[j]: return (i + (j - i) * (y - Y[i]) / (Y[j] - Y[i])) / (NT - 1)
    return float(np.argmax(Y)) / (NT - 1)
def t_z(s, z):
    c = _col(s)[:, 2]; i = int(np.argmax(c < z)); i = max(i, 1); return (i - 1 + (c[i-1] - z) / max(c[i-1] - c[i], 1e-9)) / (NT - 1)
