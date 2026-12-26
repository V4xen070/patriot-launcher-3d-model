"""Видео-презентации: python reel300.py s300 | 5n63 [итог.mp4]   Кадры из cache, звук движения из SFX (папка wav от sfx300.py), звук пуска из audio300 (REF_AUDIO)."""
import sys, json, subprocess, tempfile
WHAT = sys.argv[1]; ARGO = sys.argv[2] if len(sys.argv) > 2 else None
from k300 import *
OUT_, FR = os.path.join(CACHE, 'out'), os.path.join(CACHE, 'frames'); SFX = os.environ['SFX']; TMP = tempfile.mkdtemp()


def launch(frames, text, sub='', kind='near', pre=30, a=0, b=None, shots=None):
    import audio300 as A, soundfile as sf
    d = os.path.join(OUT_, frames); n = len([f for f in os.listdir(d) if f.endswith('.png')]); b = min(b or n, n); T = b / FPS; y = dict(near=lambda: A.launch(T), rts=lambda: A.launch(T, view='rts'), slow=lambda: A.slowmo(T), salvo=lambda: A.launch(T, [(i * 3., 1.) for i in range(4)], 'rts'), none=lambda: np.zeros((int(T * A.SR), 2), np.float32))[kind](); w = os.path.join(TMP, f'{frames}_{a}.wav'); sf.write(w, np.concatenate((np.zeros((int(pre / FPS * A.SR), 2), np.float32), y[int(a / FPS * A.SR):])), A.SR, subtype='PCM_16'); s = dict(frames=d, fps=60, still=os.path.join(d, f'{a:04d}.png'), pre=pre, wav=w, text=text, sub=sub, to=b); s['from'] = a; return s


def move(name, wav, text, sub='', a=0, b=None, t0=0):
    """t0: кадр клипа (60 к/с), с которого начинается план."""
    s = dict(frames=os.path.join(FR, name + '_1920'), fps=60, still='', pre=0, wav=os.path.join(SFX, wav + '.wav'), skip=(t0 + a) / 60, text=text, sub=sub); s['from'] = a; s['to'] = b; return s


if WHAT == 's300':
    D = dict(title=['С-300ПС, пусковая 5П85С', 'Все анимации'], back=os.path.join(OUT_, 'L1_side_1920', '0064.png'), shots=[
        launch('L1_side_1920', 'Пуск', 'холодный старт, двигатель включается в воздухе'),
        launch('L1_close_1920', 'Вблизи', '', b=100),
        launch('L1_cap_1920_slow', 'Крышка', 'замедлено в 5 раз', 'slow', 10),
        launch('L1_rts_1920', 'Камера сверху', 'как в игре', 'rts', b=330),
        *[launch(f'L1c{c}_rts_1920', f'Труба {c}', '', 'rts', 12, b=130) for c in (2, 3, 4)],
        launch('L1_fl_arc_1920', 'Полёт', 'ракета ложится на курс', 'rts', 20),
        launch('SV_rts_1920', 'Залп', 'четыре пуска, пауза 3 секунды', 'salvo'),
        launch('L1_close_1920_n', 'Ночной пуск', '', 'near', b=88),
        launch('L1_rts_1920_n', 'Ночь, камера сверху', '', 'rts', b=270),
        launch('after_cap_1920', 'После пуска', 'труба пустая, тянется дымок', 'none', 0, b=240),
        move('brake_1920', 'brake_stop_near', 'Езда и торможение'),
        move('turn_1920', 'drive_turn_left_near', 'Поворот', 'рулят две передние оси', b=500, t0=40),
        move('turn_top_1920', 'drive_turn_left_rts', 'Поворот, камера сверху', b=460, t0=20),
        move('deploy_1920', 'deploy_game_near', 'Развёртывание', 'опоры и подъём контейнеров, ускорено в 7 раз'),
        move('deploy_top_1920', 'deploy_game_rts', 'Развёртывание, камера сверху', a=120, b=530),
        move('stow_1920', 'stow_game_near', 'Сворачивание', 'ускорено в 7 раз')])
else:
    D = dict(title=['Станция 5Н63С', 'Все анимации'], back=os.path.join(FR, 'r_deploy_1920', '0598.png'), shots=[
        move('r_drive_1920', 'brake_stop_near', 'Езда и торможение'), move('r_deploy_1920', 'deploy_game_near', 'Развёртывание', 'опоры, антенна, мачта'),
        move('r_turn_1920', 'turn_left_near', 'Поворот антенны', '12 градусов в секунду, как на видео'), move('r_search_1920', 'search_rts', 'Поиск, камера сверху', 'сектор 90 градусов')])
miss = [s['frames'] for s in D['shots'] if not os.path.isdir(s['frames'])]; D['shots'] = [s for s in D['shots'] if s['frames'] not in miss]; print('нет кадров:', miss)
j = os.path.join(TMP, 'reel.json'); json.dump(D, open(j, 'w'), ensure_ascii=False); out = ARGO or os.path.join(ANIM, 'video', 'presentation_S300PS.mp4' if WHAT == 's300' else 'presentation_5N63S.mp4'); subprocess.run([sys.executable, os.path.join(HERE, '..', '..', '..', 'anim', 'scripts', 'make_reel.py'), j, out], check=True)
