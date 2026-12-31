"""Видео-презентация С-400: python reel400.py [итог.mp4]   Кадры из CACHE, звук движения из SFX (папка wav от sfx400.py), звук пуска из REF400."""
import sys, json, subprocess, tempfile
ARGO = sys.argv[1] if len(sys.argv) > 1 else None; sys.argv = ['x']
from k400 import *
import sfx400 as A, soundfile as sf
OUT_, FR, SFX, TMP = os.path.join(CACHE, 'out'), os.path.join(CACHE, 'frames'), os.environ['SFX'], tempfile.mkdtemp()


def launch(frames, text, sub='', kind='near', pre=30, a=0, b=None):
    d = os.path.join(OUT_, frames)
    if not os.path.isdir(d): return dict(frames=d)
    L = sorted(f for f in os.listdir(d) if f.endswith('.png') and f[0] != '.'); n = len(L)
    if not n: return dict(frames=d + ' (пусто)')
    st = int(L[1][:4]) - int(L[0][:4]) if n > 1 else 1; b = min(b or n, n); T = b * st / FPS      # залп посчитан через кадр: 30 к/с
    y = dict(near=lambda: A.launch(T), rts=lambda: A.launch(T, view='rts'), slow=lambda: A.slowmo(T), salvo=lambda: A.launch(T, [(i * 3., 1.) for i in range(4)], 'rts'), none=lambda: np.zeros((int(T * A.SR), 2), np.float32))[kind](); w = os.path.join(TMP, f'{frames}_{a}.wav')
    sf.write(w, np.concatenate((np.zeros((int(pre / FPS * A.SR), 2), np.float32), y[int(a / FPS * A.SR):])), A.SR, subtype='PCM_16'); s = dict(frames=d, fps=60 // st, still=os.path.join(d, f'{a:04d}.png'), pre=pre, wav=w, text=text, sub=sub, to=b); s['from'] = a; return s


def move(name, wav, text, sub='', a=0, b=None, t0=0):
    """t0: кадр клипа (60 к/с), с которого начинается план."""
    s = dict(frames=os.path.join(FR, name), fps=60, still='', pre=0, wav=os.path.join(SFX, wav + '.wav'), skip=(t0 + a) / 60, text=text, sub=sub); s['from'] = a; s['to'] = b; return s


D = dict(title=['С-400', 'Две пусковые и станция 92Н6'], back=os.path.join(OUT_, 'L4_side_1920', '0064.png'), shots=[
    launch('L4_side_1920', 'Пуск, 5П85Т2', 'холодный старт, двигатель включается в воздухе'),
    launch('L4_p_mid_1920', 'Пуск, 51П6', 'камера у земли, как в ролике Минобороны'),
    launch('L4_cap_1920_slow', 'Крышка', 'замедлено в 5 раз', 'slow', 10),
    launch('L4_rts_1920', 'Камера сверху', 'как в игре', 'rts'),
    launch('L4_fl_arc_1920', 'Полёт', 'ракета ложится на курс', 'rts', 20),
    launch('SV_p_rts_1920', 'Залп, 51П6', 'пуск за пуском, пауза 3 секунды', 'salvo', b=250),
    launch('after_cap_1920', 'После пуска', 'контейнер пустой, тянется дымок', 'none', 0, b=200),
    move('t_brake_1920', 't2_brake_stop_near', '5П85Т2: езда и торможение'),
    move('t_turn_1920', 't2_drive_turn_left_near', '5П85Т2: поворот', 'полуприцеп идёт за тягачом', t0=40),
    move('t_turn_top_1920', 't2_drive_turn_left_rts', 'Поворот, камера сверху', t0=20),
    move('t_deploy_1920', 't2_deploy_game_near', '5П85Т2: развёртывание', 'опоры, подъём, контейнеры встают на землю'),
    move('p_brake_1920', 'p51_brake_stop_near', '51П6: езда и торможение'),
    move('p_deploy_1920', 'p51_deploy_game_near', '51П6: развёртывание'),
    move('p_deploy_top_1920', 'p51_deploy_game_rts', 'Развёртывание, камера сверху'),
    move('r_brake_1920', 'r92_brake_stop_near', '92Н6: езда и торможение'),
    move('r_deploy_1920', 'r92_deploy_game_near', '92Н6: развёртывание', 'опоры, антенна, мачта'),
    move('r_turn_1920', 'r92_turn_left_near', '92Н6: поворот антенны'),
    move('r_search_1920', 'r92_search_rts', '92Н6: поиск, камера сверху', 'сектор 90 градусов')])
# ONLY=план,план: предварительный ролик из готового
only = os.environ.get('ONLY', '').split(',') if os.environ.get('ONLY') else None; miss = [s['frames'] for s in D['shots'] if not os.path.isdir(s['frames']) or only and os.path.basename(s['frames']) not in only]; D['shots'] = [s for s in D['shots'] if s['frames'] not in miss]; print('нет кадров:', miss)
j = os.path.join(TMP, 'reel.json'); json.dump(D, open(j, 'w'), ensure_ascii=False); out = ARGO or os.path.join(ANIM, 'video', 'presentation_S400.mp4'); os.makedirs(os.path.dirname(out), exist_ok=True); subprocess.run([sys.executable, os.path.join(HERE, '..', '..', '..', 'anim', 'scripts', 'make_reel.py'), j, out], check=True)
