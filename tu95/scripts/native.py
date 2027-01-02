"""Сборка rast.c во временную папку и обёртки."""
import ctypes, os, subprocess, tempfile, hashlib
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_src = os.path.join(_HERE, 'rast.c')
_tag = hashlib.md5(open(_src, 'rb').read()).hexdigest()[:10]
_so = os.path.join(tempfile.gettempdir(), f'tu95rast_{os.getuid()}_{_tag}.so')
if not os.path.exists(_so):
    subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', _src, '-o', _so, '-lm'])
_lib = ctypes.CDLL(_so)
_d = np.ctypeslib.ndpointer(np.float64, flags='C'); _f = np.ctypeslib.ndpointer(np.float32, flags='C'); _i = np.ctypeslib.ndpointer(np.int32, flags='C')
_lib.raster.argtypes = [_d, ctypes.c_int, ctypes.c_int, ctypes.c_int, _f, _i, _f, ctypes.c_double]
_lib.ao.argtypes = [_f, ctypes.c_int, _f, _f, ctypes.c_int, ctypes.c_int, ctypes.c_float, _f]


def raster(tri, W, H, eps=0.0):
    """tri (n, 3, 4): x, y, depth, invw. Возвращает id (H, W; -1 пусто), bary (H, W, 3), depth."""
    tri = np.ascontiguousarray(tri, np.float64)
    z = np.full((H, W), 1e30, np.float32); ids = np.full((H, W), -1, np.int32); b = np.zeros((H, W, 3), np.float32)
    _lib.raster(tri.reshape(-1), len(tri), W, H, z.reshape(-1), ids.reshape(-1), b.reshape(-1), eps)
    return ids, b, z


def ao(tris, pts, nrm, nrays=32, maxd=4.0):
    tris = np.ascontiguousarray(tris, np.float32); pts = np.ascontiguousarray(pts, np.float32); nrm = np.ascontiguousarray(nrm, np.float32)
    out = np.zeros(len(pts), np.float32)
    _lib.ao(tris.reshape(-1), len(tris), pts.reshape(-1), nrm.reshape(-1), len(pts), nrays, maxd, out)
    return out
