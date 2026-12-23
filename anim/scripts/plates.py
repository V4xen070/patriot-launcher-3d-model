"""Неподвижные проходы: небо, солнце, свет факела из опорных точек, мировые координаты.
Запуск: python plates.py <камера> <ширина> <сэмплы> [canister] [проходы через запятую]"""
import sys, time, mathutils
from scene import *
import smoke_sim as SS

name, W, spp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); can = int(sys.argv[4]) if len(sys.argv) > 4 else 1; H = W * 9 // 16
FIRE = [('f0', SS.can_point(can, REAR_X + 1.6, .486)), ('f1', SS.can_point(can, COVER_X - 1.0)), ('f2', SS.can_point(can, COVER_X - 7.)), ('f3', SS.can_point(can, COVER_X - 18.))]
want = sys.argv[5].split(',') if len(sys.argv) > 5 else ['sky', 'sun', 'sky0', 'sun0'] + [f[0] for f in FIRE]


def launch_scene(sc, col, can):
    old = bpy.data.objects[f'Canister_{can}']; op, tb = bpy.data.objects['Canister_Open'], bpy.data.objects['Canister_Tube']
    sc.collection.objects.link(op); sc.collection.objects.link(tb); M = old.matrix_world.copy(); op.matrix_world = M; old.hide_render = True
    for p in ('Cover_Rim', 'RearCover_Rim'): r = bpy.data.objects[p]; sc.collection.objects.link(r); r.matrix_world = M
    for d in bpy.data.objects[f'Canister_{can}_Decals'].children_recursive: pass
    return M


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND); sc = bpy.data.scenes['Deployed']; vl = sc.view_layers[0]; vl.update(); col = load_assets(); sun = environment(sc, col); launch_scene(sc, col, can)
    camera(sc, name, W, H); cycles(sc, spp, int(os.environ.get('THREADS', 4))); vl.use_pass_position = True; vl.use_pass_z = True
    s = sc.render.image_settings; s.media_type = 'MULTI_LAYER_IMAGE'; s.file_format = 'OPEN_EXR_MULTILAYER'
    s.color_depth = '32'; out = os.path.join(CACHE, 'plates', f'{name}_{W}_c{can}'); os.makedirs(out, exist_ok=True)
    ld = bpy.data.lights.new('Fire', 'POINT'); ld.shadow_soft_size = .8; ld.energy = 0; fl = bpy.data.objects.new('Fire', ld); sc.collection.objects.link(fl)
    bg = [n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'][0]; b0 = bg.inputs[1].default_value
    op = [bpy.data.objects[n] for n in ('Canister_Open', 'Canister_Tube', 'Cover_Rim', 'RearCover_Rim')]
    for p in want:
        intact = p.endswith('0') and p[0] == 's'; bpy.data.objects[f'Canister_{can}'].hide_render = not intact
        for o in op: o.hide_render = intact
        bg.inputs[1].default_value = b0 if p[:3] == 'sky' else 0.; sun.hide_render = p[:3] != 'sun'; ld.energy = 0
        if p[0] == 'f': ld.energy = 1000.; ld.color = (1, 1, 1); fl.location = dict(FIRE)[p]
        r = sc.render; r.use_border = bool(intact); r.use_crop_to_border = False
        if intact:      # целый контейнер отличается только в своей области, остальное compose берёт из общего прохода
            from bpy_extras.object_utils import world_to_camera_view as w2c
            o = bpy.data.objects[f'Canister_{can}']; q = [w2c(sc, sc.camera, o.matrix_world @ mathutils.Vector(c)) for c in o.bound_box]; m = .03; r.border_min_x, r.border_max_x = max(0, min(a.x for a in q) - m), min(1, max(a.x for a in q) + m); r.border_min_y, r.border_max_y = max(0, min(a.y for a in q) - m), min(1, max(a.y for a in q) + m)
        sc.cycles.samples = spp if p[0] == 's' else max(spp // 2, 12)
        sc.render.filepath = os.path.join(out, p); t = time.time(); bpy.ops.render.render(write_still=True, scene=sc.name); print('PLATE', p, f'{time.time() - t:.0f}s', flush=True)
