"""Пуск С-300 для Roblox: python export300.py          -> s300/anim/glb/launch_1..4.glb, launch_salvo.glb, roblox/launch_assets.glb, launch_reference.json
                        python export300.py check    -> открыть файлы заново и сверить с расчётом
launch_N: ракета и осколки крышки с движением, 60 к/с, координаты машины. launch_assets: ракета, осколки, вскрытая труба, ствол, обод, комья с текстурами."""
import bpy, json, sys
from k300 import *
from debris300 import build, q_mat, HZ, RT
import export_glb as X
KEYS, DUR, GAP = ('Cap_Piece', 'Missile'), 5., 3.0; SALVO = [(c, i * GAP, f'_{c}') for i, c in enumerate((1, 2, 3, 4))]
RB = os.path.join(ANIM, 'roblox'); GL = os.path.join(ANIM, 'glb'); K = 1 / .28; R3 = lambda v: [round(float(v[0]) * K, 3), round(float(v[2]) * K, 3), round(-float(v[1]) * K, 3)]


PAIR, ASSETS = 'launch_salvo', 'launch_assets.glb'      # имена файлов; своя машина может подставить другие


def tracks(shots):
    n = int((DUR + max(t for _, t, _ in shots)) * FPS) + 1; A = {}
    for c, t0, suf in shots:
        for a in build(c, DUR + .5):
            if not a['mesh'].startswith(KEYS): continue
            i = np.round(np.clip(np.arange(n) / FPS - t0, 0, DUR if a['kind'] != 'missile' else 3.2) * HZ).astype(int); M = np.tile(np.eye(4), (n, 1, 1)); M[:, :3, :3] = q_mat(a['Q'][i].astype(float)); M[:, :3, 3] = a['P'][i]; A[a['mesh'] + suf] = M
    return A, n


def load(keep=None):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(CACHE, 'Launch_Assets.blend')); sc = bpy.context.scene
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        if keep and not o.name.startswith(keep): bpy.data.objects.remove(o); continue
        if o.name not in sc.collection.all_objects: sc.collection.objects.link(o)
        o.parent = None; o.matrix_world = o.matrix_world.Identity(4)
    return [o for o in bpy.data.objects if o.type == 'MESH']


def reference():
    t = np.arange(0, 4.0001, .05); P, a = nose(1, t), axis(t); q = {c: np.array((*TUBES[c], Z_TOP)) for c in TUBES}
    J = dict(единицы='studs и секунды, 1 stud = 0,28 м; оси Roblox: машина в нуле, перёд +X, вверх +Y', события=dict(крышка_рвётся=T_OPEN, нос_вышел=round(T_NOSE, 3), чёрный_выброс=[round(T_EJ - .012, 3), round(T_EJ + .14, 3)], хвост_вышел=round(T_TAIL, 3), двигатель=T_IGN, дым_у_земли=round(T_IGN + .095, 3), наклон=[round(T_IGN + T_TILT, 3), round(T_IGN + T_TILT + TILT_DUR, 3)]),
             хвост_при_зажигании=R3(tail(1, T_IGN)), срез_трубы={str(c): R3(v) for c, v in q.items()}, пауза_в_залпе=GAP, ракета=dict(длина=round(MISSILE_LEN * K, 2), столбцы='t, x, y, z носа, направление x, y, z; для трубы 1, у остальных сдвинуть на разницу срезов', путь=[[round(float(x), 2), *R3(p), *[round(float(c), 4) for c in (e[0], e[2], -e[1])]] for x, p, e in zip(t, P, a)]),
             след=dict(что='клуб рождается в точке, где только что прошло сопло; g = возраст клуба, с', радиус='R(g) = 4.8 + 7.9·(1 − exp(−g/0.5)) + 2.2·g', плотность='(4.8/R)^0.95 · exp(−0.08·g)', ветер=R3(WIND), множитель_ветра='0.55 + 0.45·clamp(высота/214 studs, 0, 1)', начало='от зажигания; ниже 120 studs его закрывает стартовое облако'))
    json.dump(J, open(os.path.join(RB, 'launch_reference.json'), 'w'), ensure_ascii=False, separators=(',', ':'))


def check():
    B = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float); bad = 0
    for n in [str(c) for c in TUBES] + ['salvo']:
        A, _ = tracks([(int(n), 0., '')] if n != 'salvo' else SALVO); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 60; bpy.ops.import_scene.gltf(filepath=os.path.join(GL, (PAIR if n == 'salvo' else f'launch_{n}') + '.glb')); e = 0; miss = [k for k in A if k not in bpy.data.objects]; extra = [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name not in A]
        for t in (0, .05, .3, .6, 1.5, 3., 4.9) + ((9.3, 13.) if n == 'salvo' and len(TUBES) > 2 else ()):
            f = int(round(t * 60)); sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            for k, M in A.items():
                if k in miss: continue
                m = np.array(bpy.data.objects[k].evaluated_get(dg).matrix_world); e = max(e, np.abs(m[:3, 3] - M[f][:3, 3]).max(), min(np.abs(m[:3, :3] @ B - M[f][:3, :3]).max(), np.abs(m[:3, :3] @ B.T - M[f][:3, :3]).max()) * .3)
        ok = e < .004 and not miss and not extra; bad += not ok; print('ОК ' if ok else 'НЕТ', f'launch_{n}: деталей {len(A)}, расхождение до {e * 1000:.2f} мм', miss[:3], extra[:3], flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(RB, ASSETS)); T = {}
    for o in bpy.data.objects:
        if o.type == 'MESH': o.data.calc_loop_triangles(); T[o.name] = (len(o.data.loop_triangles), len(o.data.materials))
    big = {k: v for k, v in T.items() if v[0] > 20000 or v[1] != 1}; im = {i.name: tuple(i.size) for i in bpy.data.images if i.size[0]}; bad += bool(big); print('ОК ' if not big else 'НЕТ', 'launch_assets: ракета', T[MISSILE], 'всего', sum(v[0] for v in T.values()), 'треугольников, деталей', len(T), 'нарушают предел', big, im); return bad


def main():
    if 'check' in sys.argv: sys.exit(check())
    os.makedirs(RB, exist_ok=True); load(KEYS); J, B = X.geometry(os.path.join(CACHE, '_geo.glb'))
    for c in TUBES: A, n = tracks([(c, 0., '')]); assert len(A) == len(J['nodes']), (len(A), len(J['nodes'])); X.write(f'launch_{c}', J, B, A, np.zeros(n), 60.)
    O = load(KEYS); A, n = tracks(SALVO)
    for o in O:
        for _, _, s in SALVO: bpy.context.scene.collection.objects.link(bpy.data.objects.new(o.name + s, o.data))
        bpy.data.objects.remove(o)
    J, B = X.geometry(os.path.join(CACHE, '_geo.glb')); assert len(A) == len(J['nodes']); X.write(PAIR, J, B, A, np.zeros(n), 60.); reference(); load(); p = os.path.join(RB, ASSETS)
    for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
    bpy.ops.export_scene.gltf(filepath=p, use_selection=True, export_image_format='JPEG', export_image_quality=90, export_animations=False); print(p, round(os.path.getsize(p) / 1e6, 1), 'МБ')


if __name__ == '__main__': main()
