"""Видео-презентация B-1B: python reelb1.py [итог.mp4]. Кадры из CACHE/b1frames, звук из SFX (папка wav от sfxb1.py)."""
import sys, os, json, subprocess, tempfile
ARGO = sys.argv[1:]; sys.argv = ['x']
from kb1 import *
import sceneb1 as V, soundfile as sf
SFX, TMP = os.environ['SFX'], tempfile.mkdtemp(); FR = os.path.join(CACHE, 'b1frames')
def rd(n): x, r = sf.read(os.path.join(SFX, f'b1_{n}.wav'), dtype='float32', always_2d=True); assert r == 48000; return x if x.shape[1] == 2 else np.repeat(x[:, :1], 2, 1)
def peak(x): c = np.cumsum(np.r_[0., (x ** 2).mean(1)]); return (int(np.argmax(c[12000:] - c[:-12000])) + 6000) / 48000


def sound(s, wav, add=None):
    """Звук плана: тот же клип с того же места. add: второй звук и время его начала в клипе."""
    q = V.SHOTS[s]; a, T = q['a'] / 30, (q['b'] - q['a']) / 30; x = rd(wav); a = max(0, peak(x) - 3.4) if wav == 'flyby' else a; y = np.zeros((int(T * 48000), 2), 'f4'); z = x[int(a * 48000):][:len(y)]; y[:len(z)] = z
    if add: n, t0 = add; z = rd(n); i = int((t0 - a) * 48000); z = z[max(0, -i):][:len(y) - max(0, i)]; y[max(0, i):max(0, i) + len(z)] = y[max(0, i):max(0, i) + len(z)] * .8 + z * .8
    p = os.path.join(TMP, s + '.wav'); sf.write(p, y.clip(-1, 1), 48000, subtype='PCM_16'); return p


def move(s, wav, text, sub='', add=None): return dict(frames=os.path.join(FR, f'{s}_1920'), fps=30, still='', pre=0, wav=(s, wav, add), text=text, sub=sub)
PLAN = [move('taxi', 'taxi', 'Руление'), move('taxi_top', 'taxi_rts', 'Руление, камера сверху', 'как в игре'), move('controls', 'controls_check', 'Проверка рулей', 'стабилизатор, интерцепторы, закрылки'), move('run', 'takeoff', 'Разбег на форсаже'), move('lift', 'takeoff', 'Подъём носа и отрыв'), move('gear', 'takeoff', 'Уборка шасси'), move('to_top', 'takeoff_rts', 'Взлёт, камера сверху', 'как в игре'), move('sweep', 'sweep_back', 'Крыло складывается назад', 'от 25 до 67,5 градуса'), move('flyby', 'flyby', 'Пролёт над полосой'), move('turn', 'turn_fast', 'Боевой разворот'),
        move('launch', 'launch_three', 'Сброс крылатых ракет', 'три отсека по очереди'), move('missile', 'launch_one', 'Крылья ракеты раскрываются', '', ('missile', 2.9)), move('salvo', 'launch_salvo_rts', 'Залп из всех отсеков, камера сверху', 'барабаны поворачиваются и подают следующую ракету'), move('approach', 'approach', 'Заход на посадку', 'крыло вперёд, шасси, закрылки'), move('land', 'landing', 'Касание полосы'), move('land_side', 'landing', 'Торможение', 'интерцепторы подняты')]
if __name__ == '__main__':
    n = lambda s: len([f for f in os.listdir(s['frames']) if f.endswith('.png')]) if os.path.isdir(s['frames']) else 0; miss = [s['wav'][0] for s in PLAN if n(s) < V.SHOTS[s['wav'][0]]['b'] - V.SHOTS[s['wav'][0]]['a']]; print('не хватает кадров:', miss); L = [dict(s, wav=sound(*s['wav'])) for s in PLAN if s['wav'][0] not in miss]; out = ARGO[0] if ARGO else os.path.join(ANIM, 'video', 'presentation_B1B.mp4'); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    j = os.path.join(TMP, 'reel.json'); json.dump(dict(title=['B-1B Lancer', 'движение и сброс ракет'], back=os.path.join(FR, 'lift_1920', '0480.png'), shots=L), open(j, 'w'), ensure_ascii=False); subprocess.run([sys.executable, os.path.join(REPO, 'anim', 'scripts', 'make_reel.py'), j, out], check=True)
