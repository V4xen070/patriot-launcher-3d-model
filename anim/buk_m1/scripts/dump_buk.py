"""Матрицы деталей для web/render.mjs: python dump_buk.py <план> <ширина> <кадров в секунду> <подкадров>  ->  cache/web/<план>.{json,bin}
Положение считается точно на каждый подкадр: звено гусеницы за кадр проходит больше шага, между кадрами его интерполировать нельзя."""
from cams_buk import *
import clips_buk as C
# план: клип, камера, откуда едет машина (м вперёд от начала), с какой по какую секунду, скорость показа
SHOTS = json.load(open(own('shots.json')))
WEB = os.path.join(CACHE, 'web')


def chan(clip, t0, t1, hz):
    """Каналы клипа с шагом 1/hz. Цикл езды сам себя продолжает и двигает машину"""
    if clip == 'pass': t = np.arange(int(round((t1 - t0) * hz)) + 1) / hz + t0; k = C.clip(0); n = len(t); k = {a: np.zeros(n) + v[0] for a, v in k.items() if a != 'm'}; k.update(t=t, az=np.zeros(n) + C.TRAVEL, m=np.zeros((n, 8)), dl=t * C.V0, dr=t * C.V0, y=-t * C.V0, red=np.zeros(n) + .35); return k
    k = {**C.CLIPS, **getattr(C, 'STILL', {})}[clip][0](hz // FPS); a, b = int(round(t0 * hz)), int(round(t1 * hz)); b = min(b, len(k['t']) - 1); return {q: (v[a:b + 1] if isinstance(v, np.ndarray) else v) for q, v in k.items()}


def _rest(n): M = REST[n]; p = PARENT.get(n); return _rest(p) @ M if p else M
REST_W = {n: _rest(n) for n in NAMES}      # место каждой детали в собранной модели


def launches(clip, t0):
    """Время схода, точка сопла, направление и разгон каждой ракеты: от них считаются дым и пламя"""
    o = []
    for i, t, *q in getattr(C, 'LAUNCH', {}).get(clip, []):
        if isinstance(i, dict) and isinstance(i.get('gun'), str):      # выстрел из ствола с дульным тормозом: точка у дульного тормоза и куда смотрит ствол
            w = world(C.at(C.CLIPS[clip][0](1), int(round(t * FPS)))); g, e = CFG['gun'], math.radians(CFG['gun']['rest']); W0 = w[PRE + i['gun']] @ np.linalg.inv(REST_W[PRE + i['gun']]); d = np.array((0, -math.cos(e), math.sin(e))); p = np.array(g['trun']) + d * g['muzzle']; o.append([t - t0, (W0[:3, :3] @ p + W0[:3, 3]).tolist(), (W0[:3, :3] @ d).tolist(), 1., {**CFG.get('plume', {}), 'gun': 0, 'brake': 1}]); continue
        if isinstance(i, dict) and i.get('gun'):      # выстрел из пушки: точка на срезе ствола и куда он смотрит, снаряда нет
            k = {**C.CLIPS, **getattr(C, 'STILL', {})}[clip][0](1); n = PRE + i['part']; w = world(C.at(k, int(round(t * FPS)))); lo, hi = BOX[n]; w = w[n]; d = -w[:3, 1] / np.linalg.norm(w[:3, 1]); o.append([t - t0, (w[:3, :3] @ np.array(((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)) + w[:3, 3]).tolist(), d.tolist(), 0., dict(gun=1, **CFG.get('plume', {}))]); continue
        if isinstance(i, dict):      # выброс вверх из закрытой установки: точка на детали и куда потом летит; ракеты в модели нет, это только эффект
            k = C.CLIPS[clip][0](1); w = world(C.at(k, int(round(t * FPS))))[PRE + i['part']]; d = w[:3, :3] @ np.array(i['to'], float); d[2] = 0; d /= np.linalg.norm(d); o.append([t - t0, (w[:3, :3] @ np.array(i['at'], float) + w[:3, 3]).tolist(), d.tolist(), C.A0, dict(cold=1, **CFG.get('plume', {}))]); continue
        if isinstance(i, str):      # вертикальный старт с ускорителем: имя детали, время, сколько горит; путь берётся из самого клипа
            k = C.CLIPS[clip][0](1); a = int(round(t * FPS)); w, u = (world(C.at(k, a + j))[PRE + i] for j in (0, 3)); d = u[:3, 3] - w[:3, 3]; d /= np.linalg.norm(d); lo, hi = BOX[PRE + i]; m = int(np.argmax(hi - lo)); e = (lo + hi) / 2; E = []
            for v in (lo[m], hi[m]): e = e.copy(); e[m] = v; E.append(w[:3, :3] @ e + w[:3, 3])
            o.append([t - t0, min(E, key=lambda q: q @ d).tolist(), d.tolist(), C.A0, {**dict(burn=q[0], up=1), **CFG.get('plume', {})}]); continue
        c = C.at({**C.CLIPS, **getattr(C, 'STILL', {})}[clip][0](1), 0); w = world(c); n = f'{PRE}Missile_{i}'; lo, hi = BOX[n]; k = int(np.argmax(hi - lo)); a = (lo + hi) / 2; b = a.copy(); a[k], b[k] = lo[k], hi[k]; m = np.array(c['m'], float); m = m.copy(); m[i - 1] = 1.; d = world({**c, 'm': m})[n][:3, 3] - w[n][:3, 3]; d /= np.linalg.norm(d); e = [w[n][:3, :3] @ q + w[n][:3, 3] for q in (a, b)]; r = dict(CFG.get('plume', {})); o.append([t - t0, min(e, key=lambda q: q @ d).tolist(), d.tolist(), C.A0, *([{**r, 'tube': float(hi[k] - lo[k])} if 'tube' in r else r] if r else [])])
    return o


def dump(name, W, fps, sub):
    s = SHOTS[name]; hz = fps * sub * 2; k = chan(s['clip'], s['from'], s['to'], hz); H = W * 9 // 16; n = (len(k['t']) - 1) // (2 * sub) + 1; I = np.array([[min(f * 2 * sub + q, len(k['t']) - 1) for q in range(sub)] for f in range(n)]); k['y'] = k['y'] + s.get('y', 0.); k['x'] = k['x'] + s.get('x', 0.); names = [m for m in NAMES if '_Track_' not in m and m != PRE + 'Root']; A = np.empty((n, sub, len(names) + 2 * NL, 16), np.float32)
    for f in range(n):
        for q in range(sub):
            c = C.at(k, I[f, q]); w = world(c); R = w[PRE + 'Root']; A[f, q, :len(names)] = [w[m].T.ravel() for m in names]
            for j, (d, sd) in enumerate((('dl', 'L'), ('dr', 'R'))): A[f, q, len(names) + j * NL:len(names) + (j + 1) * NL] = (R @ link_m(sd, c[d])).transpose(0, 2, 1).reshape(NL, 16)
    os.makedirs(WEB, exist_ok=True); A.tofile(os.path.join(WEB, name + '.bin')); J = I[:, 0]
    if s['cam'] in PAN:
        c = PAN[s['cam']]; y = np.interp(np.arange(int((s['to'] - s['from']) * 240) + 1) / 240, k['t'] - k['t'][0], k['y']); x = np.interp(np.arange(len(y)) / 240, k['t'] - k['t'][0], k['x']); R = pan_rot(s['cam'], np.c_[x, y + s.get('lead', 0.)]); tt = (k['t'] - k['t'][0])[I] * 240; R = R[np.clip(np.round(tt).astype(int), 0, len(R) - 1)]; loc, lens = c['loc'], c['lens']
    else: c = CAMS[s['cam']]; R = np.broadcast_to(look(c['loc'], c['tgt']), (n, sub, 3, 3)); loc, lens = c['loc'], c['lens']
    M = np.tile(np.eye(4), (n, sub, 1, 1)); M[:, :, :3, :3] = R; M[:, :, :3, 3] = loc
    json.dump(dict(names=names, links=NL, frames=n, sub=sub, fps=fps, W=W, H=H, P=proj(lens, W, H).T.ravel().tolist(), cam=M.transpose(0, 1, 3, 2).reshape(n, sub, 16).round(7).tolist(), t=(k['t'][J] - s['from']).tolist(), x=k['x'][J].tolist(), y=k['y'][J].tolist(), yaw=k['yaw'][J].tolist(), red=k['red'][J].tolist(), head=k['head'][J].tolist(), sun=list(TO_SUN), sunE=SUN_E, lamps=CFG['lamps'], pre=PRE, hide=[PRE + q for q in s.get('hide', [])], launch=launches(s['clip'], s['from']), **CFG.get('view', {})), open(os.path.join(WEB, name + '.json'), 'w')); print(name, 'кадров', n, round(A.nbytes / 1e6), 'МБ', flush=True)


if __name__ == '__main__': dump(sys.argv[1], *[int(a) for a in sys.argv[2:5]])
