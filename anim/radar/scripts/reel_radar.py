"""Ролики радара: python reel_radar.py wav | clips [планы] | reel      Кадры берёт из cache/radar/frames, код сборки общий с пусковой (make_clip.py, make_reel.py)."""
import glob, json, runpy, subprocess
from common_radar import *
import common
FR, WV = os.path.join(RC, 'frames'), os.path.join(RC, 'wav'); W = int(os.environ.get('W', 1920)); SC = os.path.join(HERE, '..', '..', 'scripts'); OUT = os.path.realpath(os.environ.get('OUT', OUTR)); D = lambda n: os.path.join(FR, f'{n}_{W}')
fps = lambda n: 30 if n.startswith('lights') else 60
# план: файл ролика, клип звука, вид, с какого кадра клипа начинается, заголовок, подпись
P = {'turn_left': ('drive_turn_left_follow', 'drive_turn_left', 'near', 0, 'Поворот с прицепом', 'прицеп идёт по своей дуге, передние колёса рулят'),
     'turn_right_top': ('drive_turn_right_rts', 'drive_turn_right', 'rts', 24, 'Поворот направо', 'вид сверху, как в игре'),
     'brake': ('brake_stop_rear', 'brake_stop', 'near', 0, 'Торможение', 'горят стоп-сигналы тягача и прицепа'),
     'deploy': ('deploy_game_front', 'deploy_game', 'near', 0, 'Развёртывание', 'сначала опоры, потом антенна. Ускорено в 9 раз'),
     'deploy_face': ('deploy_game_antenna', 'deploy_game', 'near', 120, 'Подъём антенны', 'решётка из ячеек крупно'),
     'azimuth_left': ('azimuth_left_game', 'azimuth_left_game', 'near', 0, 'Поворот радара', 'кунг с антенной поворачивается на 90°'),
     'azimuth_right': ('azimuth_right_game', 'azimuth_right_game', 'near', 0, 'И в другую сторону', ''),
     'track': ('track_target_rts', 'track_target', 'rts', 0, 'Слежение за целью', 'кунг ведёт цель, вид сверху'),
     'stow': ('stow_game_rear', 'stow_game', 'near', 0, 'Сворачивание', 'антенна ложится, опоры складываются последними'),
     'lights_front': ('lights_front', None, 'near', 0, 'Огни ночью', 'габариты и фары'),
     'lights_rear': ('lights_rear', None, 'near', 0, 'Огни сзади', 'габариты и стоп-сигналы')}
ORDER = ['turn_left', 'turn_right_top', 'brake', 'deploy', 'deploy_face', 'azimuth_left', 'azimuth_right', 'track', 'stow', 'lights_rear', 'lights_front']


def wavs():
    import soundfile as sf, sfx_radar as X; os.makedirs(WV, exist_ok=True)
    for n, (_, clip, view, a, *_r) in P.items():
        if clip: y = X.build(clip, view)[int(a / 30 * X.SR):].copy(); m = X.SR // 5; y[:m] *= np.linspace(0, 1, m)[:, None]
        else: g = X.norm(X.generator(), .07); y = np.tile(g, (2, 1))[:int(5 * X.SR)].copy(); m = X.SR // 4; y[:m] *= np.linspace(0, 1, m)[:, None]; y[-m:] *= np.linspace(1, 0, m)[:, None]
        sf.write(os.path.join(WV, n + '.wav'), y.astype(np.float32), X.SR, subtype='PCM_16'); print(n, round(len(y) / X.SR, 2), 'с')


def board(n):
    """Раскадровка: 16 кадров с равным шагом. Время и номер кадра те же, что в timeline.json."""
    from PIL import Image, ImageDraw, ImageFont
    F = sorted(glob.glob(D(n) + '/*.png')); w, h, g = 640, 360, 8; S = Image.new('RGB', (4 * (w + g) + g, 4 * (h + g) + g), (16, 18, 20)); d = ImageDraw.Draw(S); q = subprocess.run(['fc-match', '-f', '%{file}', 'DejaVu Sans:bold'], capture_output=True, text=True).stdout; T = ImageFont.truetype(q, 22)
    for k in range(16): i = round(k * (len(F) - 1) / 15); c = P[n][3] + i * 30 // fps(n); x, y = g + k % 4 * (w + g), g + k // 4 * (h + g); S.paste(Image.open(F[i]).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); t = f'{c / 30:.2f} с   кадр {c}'; d.rectangle((x, y, x + d.textlength(t, T) + 16, y + 32), (0, 0, 0)); d.text((x + 8, y + 3), t, (255, 255, 255), T)
    S.save(os.path.join(OUT, 'storyboards', P[n][0] + '.jpg'), quality=88)


def clips(names):
    common.ANIM = OUT
    for n in names: sys.argv = ['make_clip.py', P[n][0], D(n), sorted(glob.glob(D(n) + '/*.png'))[0], '0', os.path.join(WV, n + '.wav'), str(fps(n))]; runpy.run_path(os.path.join(SC, 'make_clip.py'), run_name='__main__'); board(n)


def reel():
    S = [dict(frames=D(n), fps=fps(n), wav=os.path.join(WV, n + '.wav'), text=P[n][4], sub=P[n][5], hold=3.4) for n in ORDER]; back = sorted(os.listdir(D('deploy')))[-1]
    j = os.path.join(RC, 'reel.json'); json.dump(dict(title=['AN/MPQ-53', 'радар Patriot: анимации для Roblox'], title_s=2.6, back=os.path.join(D('deploy'), back), crf='20', shots=S), open(j, 'w'), ensure_ascii=False); subprocess.run([sys.executable, os.path.join(SC, 'make_reel.py'), j, os.path.join(OUT, 'video', 'presentation_MPQ53.mp4')], check=True)


if __name__ == '__main__': dict(wav=wavs, reel=reel, boards=lambda: [board(n) for n in sys.argv[2:]], clips=lambda: clips(sys.argv[2:] or P))[sys.argv[1]]()
