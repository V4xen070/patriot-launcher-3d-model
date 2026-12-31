"""Видео-презентация «Искандера»: python reelisk.py [итог.mp4]   Обе машины подряд. Кадры из CACHE обеих машин,
звук движения и пуска из SFX (папка wav от sfxisk.py)."""
import sys, os, json, subprocess, tempfile
ARGO = sys.argv[1:]; sys.argv = ['x']; os.environ.setdefault('CAR', 'm')
from kisk import *
import soundfile as sf
SR = 48000
ROOT = os.path.dirname(CACHE); SFX, TMP = os.environ['SFX'], tempfile.mkdtemp(); D_ = lambda c, *a: os.path.join(ROOT, f'isk_{c}', *a)


def count(d): return len([f for f in os.listdir(d) if f.endswith('.png') and f[0] != '.']) if os.path.isdir(d) else 0


def launch(c, frames, text, sub='', kind='near', pre=30, b=None, half=1):
    """Звук пуска: готовые записи sfxisk.py своей машины, перед пуском pre кадров покоя в тишине."""
    d = D_(c, 'out', frames); n = count(d); who = dict(m='m_9p78', k='k_9p701')[c]
    if not n: return dict(frames=d)
    L = sorted(f for f in os.listdir(d) if f.endswith('.png') and f[0] != '.'); st = int(L[1][:4]) - int(L[0][:4]) if n > 1 else 1; b = min(b or n, n); T = b * st * half / FPS; w = os.path.join(TMP, f'{c}_{frames}.wav'); y = np.zeros((int(T * SR), 2), np.float32)
    if kind != 'none': x = sf.read(os.path.join(SFX, f'{who}_launch_{kind}.wav'), dtype='float32')[0]; x = x if half == 1 else np.stack([np.interp(np.arange(len(x) * half) / half, np.arange(len(x)), q) for q in x.T], 1); x = x[:len(y)]; y[:len(x)] = x      # half: показать ещё медленнее, звук растянуть так же
    f = min(int(.35 * SR), len(y)); y[-f:] *= np.linspace(1, 0, f)[:, None]; sf.write(w, np.concatenate((np.zeros((int(pre / FPS * SR), 2), np.float32), y)), SR, subtype='PCM_16')
    s = dict(frames=d, fps=60 // st // half, still=os.path.join(d, L[0]), pre=pre, wav=w, text=text, sub=sub, to=b); s['from'] = 0; return s


def move(c, name, wav, text, sub='', a=0, b=None, t0=0):
    s = dict(frames=D_(c, 'frames', f'{c}_{name}_1920'), fps=60 if name in ('brake', 'turn') or c + name == 'mdeploy' else 30,      # медленные планы посчитаны в 30 к/с
             still='', pre=0, wav=os.path.join(SFX, f'{c}_{wav}.wav'), skip=(t0 + a) / 60, text=text, sub=sub); s['from'] = a; s['to'] = b; return s


M_, K_ = 'Искандер-М', 'Искандер-К'
PLAN = dict(m_launch_side=launch('m', 'L1_side_1920', f'Пуск, {M_}', 'двигатель включается прямо на машине'), m_launch_close=launch('m', 'L1_close_1920_slow', 'Пуск вблизи', 'замедлено в 10 раз', 'slow', 30, half=2), m_launch_rts=launch('m', 'L1_rts_1920', 'Камера сверху', 'как в игре', 'rts'), m_launch_arc=launch('m', 'L1_fl_arc_1920', 'Полёт', 'ракета ложится на курс', 'rts', 20), m_launch_pair=launch('m', 'SV_rts_1920', 'Два пуска', 'пауза 3 секунды', 'pair_rts'),
    m_brake=move('m', 'brake', 'truck_brake_stop', f'{M_}: езда и торможение'), m_turn=move('m', 'turn', 'truck_drive_turn', f'{M_}: поворот', 'поворачивают две передние оси', t0=20), m_deploy=move('m', 'deploy', '9p78_deploy_game', f'{M_}: развёртывание', 'опоры, крыша, ракета'), m_stern=move('m', 'stern', '9p78_deploy_both', 'Обе ракеты'), m_top=move('m', 'top', '9p78_deploy_both_rts', 'Развёртывание, камера сверху'), m_stow=move('m', 'stow', '9p78_stow_after', f'{M_}: сворачивание после пуска'),
    k_launch_side=launch('k', 'L1_side_1920', f'Пуск, {K_}', 'крылатая ракета выходит из контейнера'), k_launch_rts=launch('k', 'L1_rts_1920', 'Камера сверху', 'как в игре', 'rts'), k_launch_arc=launch('k', 'L1_fl_arc_1920', 'Полёт', '', 'rts', 20), k_brake=move('k', 'brake', 'truck_brake_stop', f'{K_}: езда и торможение'), k_turn=move('k', 'turn', 'truck_drive_turn', f'{K_}: поворот', t0=20), k_deploy=move('k', 'deploy', '9p701_deploy_game', f'{K_}: развёртывание', 'опоры, крыша, контейнер, крышка'), k_stern=move('k', 'stern', '9p701_deploy_both', 'Оба контейнера'), k_top=move('k', 'top', '9p701_deploy_both_rts', 'Развёртывание, камера сверху'), k_stow=move('k', 'stow', '9p701_stow_after', f'{K_}: сворачивание после пуска'))


def reel(shots, out, title, back):
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); j = os.path.join(TMP, 'reel.json'); json.dump(dict(title=title, back=back, shots=shots), open(j, 'w'), ensure_ascii=False); subprocess.run([sys.executable, os.path.join(HERE, '..', '..', '..', 'anim', 'scripts', 'make_reel.py'), j, out], check=True)


if __name__ == '__main__':
    miss = [k for k, s in PLAN.items() if not count(s['frames'])]; print('нет кадров:', miss); S = {k: s for k, s in PLAN.items() if k not in miss}
    reel(list(S.values()), ARGO[0] if ARGO else os.path.join(ANIM, 'video', 'presentation_Iskander.mp4'), ['Искандер', 'Версии М и К'], os.path.join(D_('m', 'out', 'L1_side_1920'), '0030.png'))
