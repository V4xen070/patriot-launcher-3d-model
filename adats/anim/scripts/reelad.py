"""Видео-презентация движения ADATS: python reelad.py [итог.mp4]. Кадры из CACHE, звук из SFX (папка wav от sfxad.py)."""
import sys, os, json, subprocess, tempfile
ARGO = sys.argv[1:]; sys.argv = ['x']
from kad import *
SFX, TMP = os.environ['SFX'], tempfile.mkdtemp()
def move(name, wav, text, sub='', t0=0): return dict(frames=os.path.join(CACHE, 'frames', f'ad_{name}_1920'), fps=60, still='', pre=0, wav=os.path.join(SFX, f'ad_{wav}.wav'), skip=t0 / 60, text=text, sub=sub, to=None, **{'from': 0})
PLAN = dict(brake=move('brake', 'brake_stop', 'Езда и торможение'), turn=move('turn', 'drive_turn', 'Поворот на ходу'), pivot=move('pivot', 'pivot_rts', 'Разворот на месте, камера сверху', 'гусеницы идут навстречу друг другу'), track=move('track', 'track', 'Башня следит за целью', 'антенна, прицельная головка, пакеты и пушка двигаются порознь'), search=move('search', 'search_rts', 'Обзор по сторонам, камера сверху'), turn_top=move('turn_top', 'drive_turn_rts', 'Поворот, камера сверху', 'как в игре'), hatches=move('hatches', 'hatches', 'Люк водителя и кормовая аппарель'))
if __name__ == '__main__':
    n = lambda s: len([f for f in os.listdir(s['frames']) if f.endswith('.png') and f[0] != '.']) if os.path.isdir(s['frames']) else 0; miss = [k for k, s in PLAN.items() if not n(s)]; print('нет кадров:', miss); L = [s for k, s in PLAN.items() if k not in miss]; out = ARGO[0] if ARGO else os.path.join(ANIM, 'video', 'presentation_ADATS.mp4'); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    j = os.path.join(TMP, 'reel.json'); json.dump(dict(title=['ADATS', 'движение машины'], back=os.path.join(PLAN['track']['frames'], '0150.png'), shots=L), open(j, 'w'), ensure_ascii=False); subprocess.run([sys.executable, os.path.join(REPO, 'anim', 'scripts', 'make_reel.py'), j, out], check=True)
