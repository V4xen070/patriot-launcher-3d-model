"""Звук движения 5П85С: python sfx300.py [папка для wav]  ->  s300/anim/sounds/<клип>.ogg и wav для роликов. CAR=63: станция 5Н63С, файлы radar_*.ogg
Записи те же, что у Patriot (DVIDS, общественное достояние): дизель тяжёлого грузовика, насос гидравлики, выпуск воздуха. Записи самого МАЗ-543 со свободной лицензией не нашлось. REF_AUDIO: папка с p.wav и f.wav."""
import sys, types
OUTW = sys.argv[1] if len(sys.argv) > 1 else None; sys.argv = ['x']
from clips300 import *
CAR63 = os.environ.get('CAR') == '63'; import make_sfx as M, soundfile as sf
if CAR63: import clips63 as C
else: import clips300 as C


def get_(n):
    k, m = C.get(n); z = np.zeros(len(k['t'])); k = dict(k, elev=k['ant'] * C.UP, mast=k['mast'] * 90, az=k['az']) if CAR63 else dict(k, elev=k['boom'], mast=k['slide'], az=z); [k.pop(a, None) for a in ('curv',)]; return k, m


M.clips = types.SimpleNamespace(get=get_); os.makedirs(os.path.join(ANIM, 'sounds'), exist_ok=True)
for n, o in (('brake_stop', 'brake_stop'), ('drive_turn_left', 'drive_turn'), ('deploy_game', 'deploy_game'), ('stow_game', 'stow_game'), ('idle', 'engine_idle'), ('drive_loop', 'drive_loop')) if not CAR63 else (('deploy_game', 'radar_deploy_game'), ('stow_game', 'radar_stow_game'), ('turn_left', 'radar_turn'), ('search', 'radar_search')):
    for v in ('near', 'rts'):
        y = M.build(n, v, 8. - .8 if n == 'drive_loop' else 4. if n == 'idle' else 0.).astype(np.float32)
        if n in ('idle', 'drive_loop'):      # петля без шва
            w = int(.8 * M.SR); r = np.sqrt(np.linspace(0, 1, w))[:, None]; q = y[:-w].copy(); q[:w] = q[:w] * r + y[-w:] * r[::-1]; y = q
        pk = float(np.abs(y).max()); rms = float(np.sqrt((y ** 2).mean()))
        if v == 'near' or n in ('drive_turn_left', 'deploy_game'): sf.write(os.path.join(ANIM, 'sounds', o + ('_rts' if v == 'rts' else '') + '.ogg'), y, M.SR, format='OGG', subtype='VORBIS')
        if OUTW: os.makedirs(OUTW, exist_ok=True); sf.write(os.path.join(OUTW, f'{n}_{v}.wav'), y, M.SR, subtype='PCM_16')
        print(f'{o:14s} {v:5s} {len(y) / M.SR:5.2f} с  пик {pk:.2f}  громкость {20 * math.log10(rms):.1f} дБ')
