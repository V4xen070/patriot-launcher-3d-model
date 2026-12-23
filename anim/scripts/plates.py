"""Неподвижные проходы: небо, солнце, свет факела из опорных точек, мировые координаты.
Запуск: python plates.py <камера> <ширина> <сэмплы> [canister | bg] [проходы через запятую]
bg: пустая площадка без машины, фон для клипов рига."""
import sys, time
from scene import *
import smoke_sim as SS

name, W, spp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); BG = len(sys.argv) > 4 and sys.argv[4] == 'bg'; can = 1 if BG or len(sys.argv) < 5 else int(sys.argv[4]); H = W * 9 // 16
FIRE = [('f0', SS.can_point(can, REAR_X + 1.6, .486)), ('f1', SS.can_point(can, COVER_X - 1.0)), ('f2', SS.can_point(can, COVER_X - 7.)), ('f3', SS.can_point(can, COVER_X - 18.))]
want = sys.argv[5].split(',') if len(sys.argv) > 5 else ['sky', 'sun'] if BG else ['sky', 'sun', 'sky0', 'sun0'] + [f[0] for f in FIRE]


def launch_scene(sc, col, can):
    old = bpy.data.objects[f'Canister_{can}']; op, tb = bpy.data.objects['Canister_Open'], bpy.data.objects['Canister_Tube']
    sc.collection.objects.link(op); sc.collection.objects.link(tb); M = old.matrix_world.copy(); op.matrix_world = M; old.hide_render = True
    for p in ('Cover_Rim', 'RearCover_Rim'): r = bpy.data.objects[p]; sc.collection.objects.link(r); r.matrix_world = M
    for d in bpy.data.objects[f'Canister_{can}_Decals'].children_recursive: pass
    return M


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND); sc = bpy.data.scenes['Deployed']; vl = sc.view_layers[0]; vl.update(); car = list(sc.objects); col = load_assets(); sun = environment(sc, col); launch_scene(sc, col, can)
    if BG:
        import clips
        k = clips.get('drive_turn_left')[0]; q = np.radians(k['yaw']); p = np.concatenate([np.column_stack((k['x'] + d * np.sin(q), k['y'] - d * np.cos(q))) for d in (-10, -4, 0, 5)] + [np.column_stack((np.zeros(60), np.linspace(-34, 14, 60)))]); p = np.concatenate((p, p * (-1, 1))); low = CAMS[name]['loc'][2] < 5
        for o in list(sc.objects):      # машина не едет сквозь кусты и камни
            if o.name.startswith(('scatter', 'shrub')):
                d = float(np.hypot(*(p - np.array(o.location)[:2]).T).min()); near = math.dist(CAMS[name]['loc'][:2], o.location[:2]) < 48 and max(abs(o.location[0]), abs(o.location[1])) < 48
                if d < 2.4 or (o.name.startswith('shrub') and (d < 3.2 or (low and near))): o.hide_render = True
        for o in car + [bpy.data.objects[n] for n in ('Canister_Open', 'Canister_Tube', 'Cover_Rim', 'RearCover_Rim')]: o.hide_render = True
    camera(sc, name, W, H); cycles(sc, spp, int(os.environ.get('THREADS', 4))); vl.use_pass_position = True; vl.use_pass_z = True
    s = sc.render.image_settings; s.media_type = 'MULTI_LAYER_IMAGE'; s.file_format = 'OPEN_EXR_MULTILAYER'
    s.color_depth = '32'; out = os.path.join(CACHE, 'plates', f'{name}_{W}_' + ('bg' if BG else f'c{can}')); os.makedirs(out, exist_ok=True)
    ld = bpy.data.lights.new('Fire', 'POINT'); ld.shadow_soft_size = .8; ld.energy = 0; fl = bpy.data.objects.new('Fire', ld); sc.collection.objects.link(fl)
    bg = [n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'][0]; b0 = bg.inputs[1].default_value
    op = [bpy.data.objects[n] for n in ('Canister_Open', 'Canister_Tube', 'Cover_Rim', 'RearCover_Rim')]
    for p in want:
        intact = p.endswith('0') and p[0] == 's'
        if not BG: bpy.data.objects[f'Canister_{can}'].hide_render = not intact
        for o in op: o.hide_render = intact or BG
        bg.inputs[1].default_value = b0 if p[:3] == 'sky' else 0.; sun.hide_render = p[:3] != 'sun'; ld.energy = 0
        if p[0] == 'f': ld.energy = 1000.; ld.color = (1, 1, 1); fl.location = dict(FIRE)[p]
        sc.cycles.samples = spp if p[0] == 's' else max(spp // 2, 12)
        sc.render.filepath = os.path.join(out, p); t = time.time(); bpy.ops.render.render(write_still=True, scene=sc.name); print('PLATE', p, f'{time.time() - t:.0f}s', flush=True)
