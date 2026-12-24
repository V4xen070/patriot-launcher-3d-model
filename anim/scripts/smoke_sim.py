"""Объёмная симуляция дыма, огня и пыли пуска. MAC-сетка, MacCormack, давление через быстрые преобразования.
Запуск: python smoke_sim.py <имя> <dx> <кадров> [контейнер=1]
Результат: CACHE/sim_<имя>/f_0000.zst ... и meta.json"""
import sys, time, json, math, os
import numpy as np, numba as nb, scipy.fft as sf, zstandard as zstd
from common import *

F = np.float32; KMAX = float(os.environ.get("KMAX", 14))
fm = dict(fastmath=True, cache=True)


@nb.njit(inline='always', **fm)
def tri(f, x, y, z):
    nx, ny, nz = f.shape
    x = min(max(x, 0.), nx - 1.001); y = min(max(y, 0.), ny - 1.001); z = min(max(z, 0.), nz - 1.001)
    i, j, k = int(x), int(y), int(z); a, b, c = x - i, y - j, z - k
    f00 = f[i, j, k] * (1 - c) + f[i, j, k + 1] * c; f01 = f[i, j + 1, k] * (1 - c) + f[i, j + 1, k + 1] * c
    f10 = f[i + 1, j, k] * (1 - c) + f[i + 1, j, k + 1] * c; f11 = f[i + 1, j + 1, k] * (1 - c) + f[i + 1, j + 1, k + 1] * c
    return (f00 * (1 - b) + f01 * b) * (1 - a) + (f10 * (1 - b) + f11 * b) * a


@nb.njit(inline='always', **fm)
def vel(u, v, w, x, y, z):           # x,y,z в координатах ячеек, центр ячейки = целое
    return tri(u, x + .5, y, z), tri(v, x, y + .5, z), tri(w, x, y, z + .5)


@nb.njit(inline='always', **fm)
def trace(u, v, w, x, y, z, h):
    a, b, c = vel(u, v, w, x, y, z)
    a, b, c = vel(u, v, w, x - .5 * h * a, y - .5 * h * b, z - .5 * h * c)
    return x - h * a, y - h * b, z - h * c


@nb.njit(parallel=True, **fm)
def adv(f, u, v, w, h, ox, oy, oz, out):
    nx, ny, nz = f.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                x, y, z = trace(u, v, w, i - ox, j - oy, k - oz, h); out[i, j, k] = tri(f, x + ox, y + oy, z + oz)


@nb.njit(parallel=True, **fm)
def adv_mc(f, u, v, w, h, ox, oy, oz, tmp, out, soft):
    """MacCormack с ограничением по соседям."""
    adv(f, u, v, w, h, ox, oy, oz, tmp)
    nx, ny, nz = f.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                p = tmp[i, j, k]
                if soft and p < 1e-4 and f[i, j, k] < 1e-4: out[i, j, k] = p if p > 1e-5 else 0.; continue
                x, y, z = trace(u, v, w, i - ox, j - oy, k - oz, -h); back = tri(tmp, x + ox, y + oy, z + oz)
                x, y, z = trace(u, v, w, i - ox, j - oy, k - oz, h); x += ox; y += oy; z += oz
                x = min(max(x, 0.), nx - 1.001); y = min(max(y, 0.), ny - 1.001); z = min(max(z, 0.), nz - 1.001)
                a, b, c = int(x), int(y), int(z); lo = 1e30; hi = -1e30
                for d in range(8):
                    q = f[a + (d & 1), b + ((d >> 1) & 1), c + (d >> 2)]; lo = min(lo, q); hi = max(hi, q)
                r = p + .5 * (f[i, j, k] - back); out[i, j, k] = min(max(r, lo), hi)


@nb.njit(parallel=True, **fm)
def divergence(u, v, w, src, out):
    nx, ny, nz = out.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                out[i, j, k] = u[i + 1, j, k] - u[i, j, k] + v[i, j + 1, k] - v[i, j, k] + w[i, j, k + 1] - w[i, j, k] - src[i, j, k]


@nb.njit(parallel=True, **fm)
def grad_sub(u, v, w, p):
    nx, ny, nz = p.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                q = p[i, j, k]
                u[i, j, k] -= q - (p[i - 1, j, k] if i else -q)
                v[i, j, k] -= q - (p[i, j - 1, k] if j else -q)
                if k: w[i, j, k] -= q - p[i, j, k - 1]
                if i == nx - 1: u[nx, j, k] += 2 * q
                if j == ny - 1: v[i, ny, k] += 2 * q
                if k == nz - 1: w[i, j, nz] += 2 * q


@nb.njit(parallel=True, **fm)
def solids(u, v, w, s):
    """s: доля открытого объёма ячейки 0..1, поэтому наклонные контейнеры не дают лесенки."""
    nx, ny, nz = s.shape
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                q = s[i, j, k]; a = s[i - 1, j, k] if i else q; b = s[i, j - 1, k] if j else q; c = s[i, j, k - 1] if k else q
                m = .5 * (a + q); u[i, j, k] *= m if m < 1 else 1.
                m = .5 * (b + q); v[i, j, k] *= m if m < 1 else 1.
                m = .5 * (c + q); w[i, j, k] *= m if m < 1 else 1.
            w[i, j, 0] = 0


@nb.njit(parallel=True, **fm)
def forces(u, v, w, sm, du, T, tu, dt, dx, eps, buoy, heavy, drag, cx, cy, cz, om, nz_t, tstep, q_):
    """Завихрённость (удержание мелких вихрей), плавучесть, случайная турбулентность в дыму."""
    nx, ny, nz = sm.shape
    for i in nb.prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                wy = (w[i, j + 1, k] - w[i, j - 1, k] + w[i, j + 1, k + 1] - w[i, j - 1, k + 1]) * .25
                wx = (w[i + 1, j, k] - w[i - 1, j, k] + w[i + 1, j, k + 1] - w[i - 1, j, k + 1]) * .25
                vz = (v[i, j, k + 1] - v[i, j, k - 1] + v[i, j + 1, k + 1] - v[i, j + 1, k - 1]) * .25
                vx = (v[i + 1, j, k] - v[i - 1, j, k] + v[i + 1, j + 1, k] - v[i - 1, j + 1, k]) * .25
                uz = (u[i, j, k + 1] - u[i, j, k - 1] + u[i + 1, j, k + 1] - u[i + 1, j, k - 1]) * .25
                uy = (u[i, j + 1, k] - u[i, j - 1, k] + u[i + 1, j + 1, k] - u[i + 1, j - 1, k]) * .25
                cx[i, j, k] = wy - vz; cy[i, j, k] = uz - wx; cz[i, j, k] = vx - uy
                om[i, j, k] = math.sqrt(cx[i, j, k] ** 2 + cy[i, j, k] ** 2 + cz[i, j, k] ** 2)
    N = tu.shape[0]
    for i in nb.prange(2, nx - 2):
        for j in range(2, ny - 2):
            for k in range(1, nz - 2):
                d = sm[i, j, k] + du[i, j, k]
                if d < .003: continue
                gx = om[i + 1, j, k] - om[i - 1, j, k]; gy = om[i, j + 1, k] - om[i, j - 1, k]; gz = om[i, j, k + 1] - om[i, j, k - 1]
                g = 1. / (math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-3); gx *= g; gy *= g; gz *= g
                m = min(1., d * 8)
                fx = eps * (gy * cz[i, j, k] - gz * cy[i, j, k]); fy = eps * (gz * cx[i, j, k] - gx * cz[i, j, k]); fz = eps * (gx * cy[i, j, k] - gy * cx[i, j, k])
                sp = min(1., (abs(u[i, j, k]) + abs(v[i, j, k] - 4.) + abs(w[i, j, k])) * .035) + .05
                a, b, c = (int(i * q_) + tstep // 3) % N, (int(j * q_) + tstep // 2) % N, (int(k * q_) + tstep // 4) % N
                fx += nz_t * sp * tu[a, b, c, 0]; fy += nz_t * sp * tu[a, b, c, 1]; fz += nz_t * sp * tu[a, b, c, 2]
                fz += buoy * T[i, j, k] - heavy * du[i, j, k]
                u[i, j, k] += dt * m * fx; v[i, j, k] += dt * m * fy; w[i, j, k] += dt * m * fz


@nb.njit(parallel=True, **fm)
def jet(u, v, w, sm, T, src, o, dx, P, D, L, r0, r1, V, turb, dens, temp, expand, nse, tick, q_):
    """Струя: конус длиной L от точки P по направлению D."""
    nx, ny, nz = sm.shape; N = nse.shape[0]
    for i in nb.prange(nx):
        X = o[0] + (i + .5) * dx - P[0]
        for j in range(ny):
            Y = o[1] + (j + .5) * dx - P[1]
            for k in range(nz):
                Z = o[2] + (k + .5) * dx - P[2]; s = X * D[0] + Y * D[1] + Z * D[2]
                if s < -.2 or s > L: continue
                q = math.sqrt(max(X * X + Y * Y + Z * Z - s * s, 0.)); r = r0 + (r1 - r0) * max(s, 0.) / L
                if q > r * 1.25: continue
                f = min(1., (r * 1.25 - q) / (.45 * r)); I, J_, K = int(i * q_) % N, int(j * q_) + 2 * tick, int(k * q_) + tick; n = nse[I, J_ % N, K % N, 0]
                f2 = f * (.75 + .25 * n)
                sm[i, j, k] = max(sm[i, j, k], dens * f2); T[i, j, k] = max(T[i, j, k], temp * f2); src[i, j, k] += expand * f
                VV = V * (.85 + .3 * n)
                jx = VV * D[0] + turb * nse[I, J_ % N, K % N, 1]; jy = VV * D[1] + turb * nse[I, J_ % N, K % N, 2]; jz = VV * D[2] + .5 * turb * nse[I, J_ % N, K % N, 0]
                u[i, j, k] += f * (jx - u[i, j, k]); v[i, j, k] += f * (jy - v[i, j, k]); w[i, j, k] += f * (jz - w[i, j, k])


@nb.njit(parallel=True, **fm)
def puff(u, v, w, sm, T, src, o, dx, P, R, flat, long, Q, dens, temp, kick, nse, tick, q_):
    """Расширение газа: объёмный источник Q (м3/с) в шаре радиуса R, с неровностями, чтобы облако клубилось."""
    nx, ny, nz = sm.shape; N = nse.shape[0]; vol = 4.18879 * R * R * R * flat * long * .80
    for i in nb.prange(nx):
        X = o[0] + (i + .5) * dx - P[0]
        if abs(X) > R: continue
        for j in range(ny):
            Y = (o[1] + (j + .5) * dx - P[1]) / long
            if abs(Y) > R: continue
            for k in range(nz):
                Z = (o[2] + (k + .5) * dx - P[2]) / flat; q = math.sqrt(X * X + Y * Y + Z * Z) / R
                if q >= 1: continue
                f = min(1., (1 - q) * 2.2); a, b, c = (int(i * q_ * .6) + tick // 2) % N, (int(j * q_ * .6) + tick // 3) % N, (int(k * q_ * .6) + tick // 4) % N
                src[i, j, k] += Q / vol * dx * f * max(0., 1 + 2.4 * nse[a, b, c, 0]); sm[i, j, k] = max(sm[i, j, k], dens * f * min(1., max(.12, .72 + .5 * nse[a, b, c, 2]))); T[i, j, k] = max(T[i, j, k], temp * f * max(.2, .85 + .3 * nse[a, b, c, 1]))
                u[i, j, k] += kick * f * nse[a, b, c, 0]; v[i, j, k] += kick * f * nse[a, b, c, 1]; w[i, j, k] += kick * f * nse[a, b, c, 2]


@nb.njit(parallel=True, **fm)
def scalars(sm, du, T, u, v, w, dt, cool, ksm, kdu, patch, rate, dx):
    nx, ny, nz = sm.shape; ds = math.exp(-ksm * dt); dd = math.exp(-kdu * dt)
    for i in nb.prange(nx):
        for j in range(ny):
            # пыль поднимается там, где у земли быстрый поток
            sp = math.sqrt(u[i, j, 0] ** 2 + v[i, j, 0] ** 2)
            if sp > 9.:
                e = rate * dt * min(1., (sp - 9.) / 45.) * patch[i, j]
                for k in range(int(.9 / dx) + 1): du[i, j, k] = max(du[i, j, k], min(1.1, du[i, j, k] + e * 1.3 * math.exp(-(k + .5) * dx / .30)))      # масса на столб не зависит от шага сетки
            for k in range(nz):
                t = T[i, j, k]; T[i, j, k] = max(0., t - dt * cool * (t * t * .8 + .10 * t)) if t > 1e-3 else 0.
                sm[i, j, k] *= ds; du[i, j, k] *= dd


@nb.njit(parallel=True, **fm)
def sponge(sm, du, T, u, v, w, mx, my, mz, wx, wy):
    """Слой у открытых границ: дым наружу уходит, назад втекает только чистый воздух со скоростью ветра."""
    nx, ny, nz = sm.shape
    for i in nb.prange(nx):
        for j in range(ny):
            q = mx[i] * my[j]
            for k in range(nz):
                m = q * mz[k]
                if m < 1: sm[i, j, k] *= m; du[i, j, k] *= m; T[i, j, k] *= m; e = .5 * (1 - m); u[i, j, k] += e * (wx - u[i, j, k]); v[i, j, k] += e * (wy - v[i, j, k]); w[i, j, k] -= e * w[i, j, k]


def curl_noise(n=96, seed=5):
    r = np.random.default_rng(seed); k = np.fft.fftfreq(n) * n; kx, ky, kz = np.meshgrid(k, k, k, indexing='ij'); k2 = kx ** 2 + ky ** 2 + kz ** 2
    A = [np.fft.fftn(r.normal(size=(n,) * 3)) * np.where((k2 > 6) & (k2 < KMAX ** 2), (k2 + 1e-9) ** -1.35, 0) for _ in range(3)]
    c = [1j * (ky * A[2] - kz * A[1]), 1j * (kz * A[0] - kx * A[2]), 1j * (kx * A[1] - ky * A[0])]
    o = np.stack([np.fft.ifftn(a).real for a in c], -1); return (o / o.std()).astype(F)


class Sim:
    def __init__(s, lo, hi, dx):
        s.dx = dx; s.o = np.array(lo, F); n = [sf.next_fast_len(int(round((b - a) / dx))) for a, b in zip(lo, hi)]; s.n = tuple(n)
        nx, ny, nz = n; Z = lambda *q: np.zeros(q, F)
        s.u, s.v, s.w = Z(nx + 1, ny, nz), Z(nx, ny + 1, nz), Z(nx, ny, nz + 1); s.sm, s.du, s.T, s.src, s.p = (Z(*n) for _ in range(5))
        s.t1, s.t2 = Z(*n), Z(*n); s.c = [Z(*n) for _ in range(4)]
        a = [2 - 2 * np.cos(np.pi * (np.arange(m) + q) / m) for m, q in ((nx, 1), (ny, 1), (nz, .5))]
        s.ev = (1 / -(a[0][:, None, None] + a[1][None, :, None] + a[2][None, None, :])).astype(F)
        s.solid = np.ones(n, F); s.noise = curl_noise(); s.tick = 0
        s.hd = [Z(*(m // 2 for m in n)) for _ in range(6)]; s.age = [0., .25]
        r = np.random.default_rng(3); g = r.random((nx // 6 + 2, ny // 6 + 2)); from scipy.ndimage import zoom
        s.patch = (zoom(g, (nx / g.shape[0], ny / g.shape[1]), order=1)[:nx, :ny] * 1.3 + .35).astype(F)

    def project(s):
        divergence(s.u, s.v, s.w, s.src, s.p); q = sf.dstn(s.p, type=2, axes=(0, 1), workers=4, overwrite_x=True); q = sf.dct(q, type=4, axis=2, workers=4, overwrite_x=True)
        q *= s.ev; q = sf.idct(q, type=4, axis=2, workers=4, overwrite_x=True); s.p = sf.idstn(q, type=2, axes=(0, 1), workers=4, overwrite_x=True).astype(F)
        grad_sub(s.u, s.v, s.w, s.p)

    def step(s, dt, jets, wind, par):
        h = dt / s.dx; u, v, w = s.u, s.v, s.w; s.src[:] = 0
        for J in jets:
            A = s.du if J.get('dust') else s.sm      # жёлто-бурое облако пишем в поле пыли
            if 'Q' in J: puff(u, v, w, A, s.T, s.src, s.o, s.dx, np.array(J['P'], F), J['R'], J['flat'], J.get('long', 1.), J['Q'], J['dens'], J['temp'], J['kick'], s.noise, s.tick, s.dx / .15); continue
            jet(u, v, w, A, s.T, s.src, s.o, s.dx, np.array(J['P'], F), np.array(J['D'], F), J['L'], J['r0'], J['r1'], J['V'], J.get('turb', 16.), J['dens'], J['temp'], J['expand'] * s.dx, s.noise, s.tick, s.dx / .15)
        forces(u, v, w, s.sm, s.du, s.T, s.noise, dt, s.dx, par['conf'], par['buoy'], par['heavy'], 0., *s.c, par['turb'], s.tick, s.dx / .15)
        k = min(1., dt * par['winddrag']); u += k * (wind[0] - u) * .25; v += k * (wind[1] - v) * .25
        solids(u, v, w, s.solid); s.project(); solids(u, v, w, s.solid)
        a, b = np.empty_like(u), np.empty_like(u); adv_mc(u, u, v, w, h, .5, 0., 0., a, b, False)
        c, d = np.empty_like(v), np.empty_like(v); adv_mc(v, u, v, w, h, 0., .5, 0., c, d, False)
        e, f = np.empty_like(w), np.empty_like(w); adv_mc(w, u, v, w, h, 0., 0., .5, e, f, False)
        for nm in ('sm', 'du', 'T'):
            adv_mc(getattr(s, nm), u, v, w, h, 0., 0., 0., s.t1, s.t2, True); q = getattr(s, nm); setattr(s, nm, s.t2); s.t2 = q
        s.advect_uvw(dt); s.u, s.v, s.w = b, d, f; s.src[:] = 0; solids(s.u, s.v, s.w, s.solid); s.project()
        scalars(s.sm, s.du, s.T, s.u, s.v, s.w, dt, par['cool'], par['ksm'], par['kdu'], s.patch, par['dust'], s.dx); s.tick += 1
        if not hasattr(s, 'edge'): e = lambda n, a: np.clip((np.minimum(np.arange(n), n - 1 - np.arange(n)) if a else n - 1 - np.arange(n)) / max(3, round(1. / s.dx)), 0, 1).astype(F); nx, ny, nz = s.sm.shape; s.edge = (e(nx, 1), e(ny, 1), e(nz, 0))
        sponge(s.sm, s.du, s.T, s.u, s.v, s.w, *s.edge, wind[0], wind[1])

    def advect_uvw(s, dt):
        """Смещения для мелкой детализации: шум едет вместе с дымом. Два набора с перекрытием."""
        for q in range(2):
            s.age[q] += dt * .5 / s.period      # фаза 0..0,5; при взрывном росте шум обновляется чаще, иначе он растягивается и край становится гладким
            if s.age[q] >= .5:
                s.age[q] = 0.
                for c in range(3): s.hd[q * 3 + c][:] = 0
            uvw_step(s.hd[q * 3], s.hd[q * 3 + 1], s.hd[q * 3 + 2], s.u, s.v, s.w, dt, s.dx)


@nb.njit(parallel=True, **fm)
def _uvw(a, b, c, u, v, w, dt, dx, A, B, C):
    nx, ny, nz = a.shape; h = dt / dx
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                x, y, z = 2 * i + .5, 2 * j + .5, 2 * k + .5; q, r, t = vel(u, v, w, x, y, z)
                X, Y, Z = (x - h * q - .5) / 2, (y - h * r - .5) / 2, (z - h * t - .5) / 2
                A[i, j, k] = tri(a, X, Y, Z) - q * dt; B[i, j, k] = tri(b, X, Y, Z) - r * dt; C[i, j, k] = tri(c, X, Y, Z) - t * dt


def uvw_step(a, b, c, u, v, w, dt, dx):
    A, B, C = np.empty_like(a), np.empty_like(b), np.empty_like(c); _uvw(a, b, c, u, v, w, dt, dx, A, B, C); a[:], b[:], c[:] = A, B, C


# --- сцена пуска -----------------------------------------------------------------
EL = math.radians(35.5); WIND = (.8, 4.2, 0.)       # ветер по скорости, с которой дым открывает установку на кадрах
AX = np.array((0., -math.cos(EL), math.sin(EL)))        # куда летит ракета
UP = np.array((0., math.sin(EL), math.cos(EL)))
BLOCKS = {1: (.5575, 5.3744, 4.3076), 2: (-.5575, 5.3744, 4.3076), 3: (.5575, 5.9035, 5.0493), 4: (-.5575, 5.9035, 5.0493)}      # блоки PAC-3 по четыре трубы
CANS = {1: (0.610, 5.348, 3.760), 2: (-0.610, 5.348, 3.760), 3: (0.610, 5.934, 4.583), 4: (-0.610, 5.934, 4.583)}
if PAC3:     # 16 труб: 31 = третий блок, первая труба. Локальная +Y блока смотрит в мировую -X
    CANS = {c * 10 + k: tuple(np.array(o) + np.array((-1., 0, 0)) * y + UP * z) for c, o in BLOCKS.items() for k, (y, z) in TUBE_YZ.items()}


def can_point(c, x, z=AXIS_Z):
    """Локальный X контейнера (перёд = −X) -> мир."""
    return np.array(CANS[c]) - AX * x + UP * z


def nozzle(c, t):
    return can_point(c, NOSE_X0 + MISSILE_LEN - float(travel(t)))


def scene_solids(s):
    nx, ny, nz = s.n; X = s.o[0] + (np.arange(nx) + .5) * s.dx; Y = s.o[1] + (np.arange(ny) + .5) * s.dx; Z = s.o[2] + (np.arange(nz) + .5) * s.dx
    x, y, z = np.meshgrid(X, Y, Z, indexing='ij', sparse=True)
    B = lambda a: np.clip(.5 + np.maximum(np.maximum(np.maximum(a[0] - x, x - a[1]), np.maximum(a[2] - y, y - a[3])), np.maximum(a[4] - z, z - a[5])) / s.dx, 0, 1)
    m = B((-1.2, 1.2, 1.3, 9.2, .85, 1.6)) * B((-.95, .95, -1.8, 0., 1.9, 3.6)) * B((-1.2, 1.2, -2.2, 1.4, 1.3, 1.9)) * B((-1.3, 1.3, -8.7, -7.1, .6, 2.9)) * B((-1.3, 1.3, -7.1, -.6, .6, 1.7)) * B((-1.2, 1.2, 1.3, 4.6, .5, 1.9))
    c0 = np.mean(list(CANS.values()), 0) + UP * AXIS_Z; dy, dz = y - c0[1], z - c0[2]
    along, up = dy * AX[1] + dz * AX[2], dy * UP[1] + dz * UP[2]
    s.solid[:] = m * np.clip(.5 + np.maximum(np.maximum(np.abs(x) - 1.14, np.abs(along) - (2.66 if PAC3 else 2.82)), np.abs(up) - (.88 if PAC3 else .98)) / s.dx, 0, 1)


def ground_hit(c):
    """Точка, куда струя из заднего торца бьёт в грунт."""
    p = can_point(c, REAR_X, REAR_Z); return p - AX * (p[2] / AX[2])


# клубы у торца: угол вокруг оси, вынос вбок, вдоль оси, радиус, задержка (с), расход (м³/с)
LOBES = ((1.95, 1.30, -.9, 1.00, .000, 105.), (.50, 1.05, .0, .80, .012, 62.), (-.45, 1.00, .6, .80, .006, 60.), (-1.7, .85, .5, .70, .018, 45.), (2.85, 1.10, .4, .82, .022, 60.), (1.3, .60, 1.3, .75, .030, 55.), (-2.5, .65, 1.8, .65, .036, 42.))


LOBES3 = ((1.75, .85, -.2, .80, .000, 60.), (.35, .80, .3, .66, .010, 44.), (-.75, .75, .7, .66, .006, 42.), (-1.8, .70, .4, .60, .014, 34.), (2.8, .85, .5, .68, .018, 44.), (1.2, .45, 1.5, .62, .026, 40.), (-2.5, .50, 2.1, .55, .032, 32.))
# боковые вспышки у носа: момент, сила. Замедленный план 782607, кадры e100-e120: язык бьёт почти отвесно вниз, за 0,05 с облако вырастает до 5 м в высоту и 3 м в ширину
SIDE = ((.420, 1.), (.438, .85), (.454, .95), (.470, .9), (.488, .85), (.504, .6)); SIDE_DUR = .017


def side_flames(c, t):
    """[(точка, направление, длина, сила)] языков, которые горят в момент t."""
    p = nozzle(c, t) + AX * MISSILE_LEN * (1 - .235); d = -UP * .80 + np.array((.10, .16, -.42)); d /= np.linalg.norm(d); o = []
    for t0, k in SIDE:
        z = t - t0
        if 0 <= z < SIDE_DUR: o.append((p + d * MISSILE_R * .9, d, (.9 + 1.3 * min(1., z / .008)) * k ** .5, k * min(1., z / .002) * min(1., (SIDE_DUR - z) / .004)))
    return o


def jets3(c, t):
    """PAC-3: струя тоньше, шар у торца меньше, чем у PAC-2, а сбоку у носа две короткие вспышки с жёлто-бурым облаком."""
    D = -AX; J = []
    if t <= 0: return J
    rear, front, hit = can_point(c, REAR_X + .05), can_point(c, COVER_X - .45), ground_hit(c)
    g = 1. if t < T_TAIL else max(0., 1 - (t - T_TAIL) / .30)
    if g > 0:
        r = min(1., t / .02); J.append(dict(P=rear, D=D, L=2.4, r0=.30, r1=.66, V=(30 + 170. * g) * r, turb=44., dens=1.1 * g ** .5, temp=1.35 * g ** .5, expand=62. * g * r))
        a = min(1., max(0., t - .015) / .06) * g ** 1.3
        if a > 0: J.append(dict(P=hit + np.array((0, 1.4, .8)), R=1.45, flat=.75, long=2.3, Q=980. * a, dens=1., temp=1.0 * a ** .5, kick=17. * a))
    if t > T_TAIL - .005:
        n = nozzle(c, t); v = float(speed(t)); d = float(np.dot(n - can_point(c, COVER_X), AX)); q = t - T_TAIL + .005
        J.append(dict(P=n + D * .1, D=D, L=max(.6, min(3.4, d + .4)), r0=.27, r1=.60, V=200. - v, turb=20., dens=1., temp=1.25, expand=52. if d < 8 else 28.))
        for ang, rho, ax_, R1, dl, Q in LOBES3:
            z = q - dl; b = min(1., z / .015) * max(0., 1 - max(0., z - .06) / .13) if z > 0 else 0.
            if b > 0: R = .30 + (R1 - .30) * min(1., z / .12); gr = .45 + .55 * min(1., z / .10); J.append(dict(P=front + AX * ax_ + (np.array((1., 0, 0)) * math.cos(ang) + UP * math.sin(ang)) * rho * gr, R=R, flat=1., Q=Q * b, dens=1.05, temp=1.25 * b ** .4, kick=15. * b))
    for i, (t0, k) in enumerate(SIDE):
        z = t - t0
        if 0 < z < .040:       # каждый язык оставляет свой клуб; он ниже предыдущих, а ракета за это время уходит вперёд
            p, d = side_flames(c, t0 + .009)[0][:2]; f = max(0., 1 - z / .040); q = min(1., z / .010); far = (1.5, 3.5, 2.5, 4.2, 1.6, 1.1)[i] * (.35 + .65 * min(1., z / .022)); o = p + d * far
            J.append(dict(P=p + d * .2, D=d, L=max(.5, far), r0=.14, r1=.34, V=95. * f, turb=30., dens=.06, temp=.95 * max(0., 1 - z / .018), expand=22. * f)); J.append(dict(P=o, R=.30 + .26 * q, flat=1.15, Q=88. * k * f, dens=.08, temp=.70 * f * f, kick=20. * f)); J.append(dict(P=o, R=.30 + .26 * q, flat=1.15, Q=0., dens=1.2, temp=0., kick=0., dust=1)); J.append(dict(P=p + d * .2, D=d, L=max(.5, far), r0=.12, r1=.30, V=95. * f, turb=0., dens=.8 * f, temp=0., expand=0., dust=1))
    return J


def jets(c, t):
    if PAC3: return jets3(c, t)
    """Источники газа. Размеры и скорость роста облаков измерены по кадрам Fort Bliss (DVIDS 975591)."""
    D = -AX; J = []
    if t <= 0: return J
    rear, front, hit = can_point(c, REAR_X + .05, REAR_Z), can_point(c, COVER_X - .45), ground_hit(c)
    g = 1. if t < T_TAIL else max(0., 1 - (t - T_TAIL) / .42)      # догорание струи сквозь пустой контейнер, видно на кадрах 0,40-0,75 с
    if g > 0:
        r = min(1., t / .02); J.append(dict(P=rear, D=D, L=2.4, r0=.42, r1=.80, V=(30 + 170. * g) * r, turb=44., dens=1.1 * g ** .5, temp=1.35 * g ** .5, expand=80. * g * r))
        a = min(1., max(0., t - .015) / .06) * g ** 1.3
        if a > 0: J.append(dict(P=hit + np.array((0, 1.6, .9)), R=1.7, flat=.75, long=2.3, Q=1500. * a, dens=1., temp=1.0 * a ** .5, kick=17. * a))
    if t > T_TAIL - .005:
        n = nozzle(c, t); v = float(speed(t)); d = float(np.dot(n - can_point(c, COVER_X), AX)); q = t - T_TAIL + .005
        J.append(dict(P=n + D * .1, D=D, L=max(.6, min(3.4, d + .4)), r0=.34, r1=.72, V=190. - v, turb=20., dens=1., temp=1.25, expand=60. if d < 8 else 34.))
        # вспышка у переднего торца: газ бьёт в раму и расходится вокруг неё отдельными клубами, как на кадрах 902897 (42,60) и 975591 (21,39)
        for ang, rho, ax_, R1, dl, Q in LOBES:
            z = q - dl; b = min(1., z / .015) * max(0., 1 - max(0., z - .07) / .15) if z > 0 else 0.
            if b > 0: R = .32 + (R1 - .32) * min(1., z / .12); gr = .45 + .55 * min(1., z / .10); J.append(dict(P=front + AX * ax_ + (np.array((1., 0, 0)) * math.cos(ang) + UP * math.sin(ang)) * rho * gr, R=R, flat=1., Q=Q * b, dens=1.05, temp=1.25 * b ** .4, kick=15. * b))
    return J


def main():
    name, dx, nf = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); can = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    s = Sim((-16, -24, 0), (18, 36, 26), dx); scene_solids(s); s.v[:] = WIND[1]; s.u[:] = WIND[0]; out = os.path.join(CACHE, 'sim_' + name); os.makedirs(out, exist_ok=True)
    par = dict(conf=.32 / dx * .25, buoy=11., heavy=1.6, turb=60., winddrag=.35, cool=9.5, ksm=.10, kdu=.14, dust=5.5)
    par.update(json.loads(os.environ.get('PAR', '{}')))
    # SHOTS=1:0,4:3.7 : несколько пусков подряд, контейнер:секунда
    shots = [(int(q.split(':')[0]), float(q.split(':')[1])) for q in os.environ['SHOTS'].split(',')] if os.environ.get('SHOTS') else [(can, 0.)]; since = lambda x: x - max([a for _, a in shots if a <= x + 1e-9] or [0.])
    json.dump(dict(lo=[float(a) for a in s.o], n=s.n, dx=dx, fps=FPS, frames=nf, can=can, par=par, shots=shots), open(os.path.join(out, 'meta.json'), 'w'))
    print('grid', s.n, np.prod(s.n) / 1e6, 'M', flush=True); C = zstd.ZstdCompressor(level=1, threads=4); t0 = time.time()
    enc = lambda a, m: np.clip(np.sqrt(np.clip(a / m, 0, 1)) * 255 + .5, 0, 255).astype(np.uint8)
    def save(n):
        blob = enc(s.sm, 2.).tobytes() + enc(s.du, 2.).tobytes() + enc(s.T, 2.).tobytes(); disp = np.stack([np.clip(a * 200, -32000, 32000).astype(np.int16) for a in s.hd]).tobytes()
        open(os.path.join(out, n + '.zst'), 'wb').write(np.array(s.age, F).tobytes() + C.compress(blob + disp))
    slow = int(os.environ.get('SLOW', 0))          # кадры g_*: каждый подшаг, 300 к/с, для замедленного повтора
    for f in range(nf):
        T_ = f / FPS; t = since(T_); s.period = .16 + .34 * min(1., max(0., (t - .55) / .5)); ns = 5 if t < .85 else 3 if t < 1.5 else 2 if t < 2.6 else 1
        if f:
            for q in range(ns):
                TT = T_ - 1 / FPS + (q + 1) / FPS / ns; tt = since(TT); s.step(1 / FPS / ns, sum((jets(c, TT - a) for c, a in shots), []), WIND, dict(par, turb=par['turb'] * (.10 + .90 * math.exp(-max(0., tt - .55) / .40)), winddrag=par['winddrag'] + 5. * min(1., max(0., tt - 1.0) / 1.2), ksm=par['ksm'] + .38 * min(1., max(0., tt - 1.2) / 1.2), kdu=par['kdu'] + .75 * min(1., max(0., tt - .9) / 1.2)))      # дальше струи нет: турбулентность гаснет, ветер уносит дым, пыль оседает
                if slow and f <= slow and ns == 5 and q < 4: save(f'g_{(f - 1) * 5 + q + 1:04d}')
        save(f'f_{f:04d}')
        if f % 10 == 0: print(f, f'{time.time() - t0:.0f}s', 'max', float(s.sm.max()), float(s.du.max()), float(s.T.max()), 'umax', float(max(np.abs(s.u).max(), np.abs(s.v).max(), np.abs(s.w).max())), flush=True)


if __name__ == '__main__': main()
