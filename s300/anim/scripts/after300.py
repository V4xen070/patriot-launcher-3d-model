"""После пуска: пустая труба без крышки, из неё ещё тянется дымок. python after300.py sim | python after300.py <ширина> <a:b:шаг>
Маленькая отдельная симуляция у среза трубы 1, камера cap."""
import json
import zstandard as zstd
from comp300 import *
from smoke_sim import Sim
SEC = 7.; LO, HI = (-10.4, -2.6, 6.4), (-2.6, 3.4, 14.4); DX = .10


def simulate():
    s = Sim(LO, HI, DX); x, y, z = np.meshgrid(*[s.o[i] + (np.arange(s.n[i]) + .5) * s.dx for i in range(3)], indexing='ij', sparse=True); m = np.ones(s.n, F)
    for n, c in TUBES.items(): r = np.hypot(x - c[0], y - c[1]); q = np.clip(.5 + (r - .49) / DX, 0, 1) if n != 1 else np.clip(.5 + np.abs(r - .47) / DX - .4, 0, 1); m = m * np.where(z < Z_TOP + (.06 if n != 1 else 0), q, 1.)
    s.solid[:] = m; s.u[:] = WIND[0] * .35; s.v[:] = WIND[1] * .35; d = os.path.join(CACHE, 'sim_after'); os.makedirs(d, exist_ok=True); n = int(SEC * FPS); json.dump(dict(lo=[float(a) for a in s.o], n=s.n, dx=DX, fps=FPS, frames=n, can=1), open(os.path.join(d, 'meta.json'), 'w')); C = zstd.ZstdCompressor(level=1); enc = lambda a: np.clip(np.sqrt(np.clip(a / 2., 0, 1)) * 255 + .5, 0, 255).astype(np.uint8); par = dict(conf=.32 / DX * .25, buoy=11., heavy=.0, turb=9., winddrag=1.2, cool=.7, ksm=.38, kdu=.3, dust=0.); s.period = .5
    for f in range(-120, n):
        for i in range(2): t = f / FPS + i / 120; a = .75 + .25 * math.sin(t * 2.1) * math.sin(t * 3.7 + 1); s.step(1 / 120, [dict(P=np.array((TUBES[1][0] + .10 * math.sin(t * 2.7), TUBES[1][1] + .10 * math.cos(t * 1.9), Z_TOP - .75)), D=np.array((0, 0, 1.)), L=.35, r0=.22, r1=.30, V=.9 * a, turb=.9, dens=.30 * a * math.exp(-max(0., t) / 5.5), temp=.10, expand=0.)], np.array(WIND) * .35, par)
        if f >= 0: open(os.path.join(d, f'f_{f:04d}.zst'), 'wb').write(np.array(s.age, F).tobytes() + C.compress(enc(s.sm).tobytes() + enc(s.du).tobytes() + enc(s.T * 0).tobytes() + np.stack([np.clip(a * 200, -32000, 32000).astype(np.int16) for a in s.hd]).tobytes()))
        if f % 60 == 0: print(f, s.n, round(float(s.sm.max()), 2), flush=True)


class After(Vol300):
    def plume(v, t): return []
    def fire_levels(v, T, t): return [0.] * 5


if __name__ == '__main__':
    if sys.argv[1] == 'sim': simulate(); sys.exit()
    W, fr = int(sys.argv[1]), [int(a) for a in sys.argv[2].split(':')]; V = After('after', 1); V.tag = '1'; I = [a for a in build(1, 1.) if a['kind'] == 'missile'][:1]; I[0]['P'] = I[0]['P'] * 0 + 1e5; V.t0 = 0.; S = Shot300(V, 'cap', W, I); fr0 = S.frame; S.frame = lambda nm, t, dt=1 / FPS: fr0(nm, t + 5., dt); run(V, [(0., 1, '1', [S])], 'after', W, fr)
