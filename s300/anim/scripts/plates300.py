"""Неподвижные проходы: небо, солнце, свет факела из опорных точек, координаты. python plates300.py <камера> <ширина> <сэмплы> <открытые трубы, напр. 1 или 12> [проходы]
Последняя труба в списке открывается в этом клипе: проходы sky0/sun0 показывают её ещё закрытой."""
import time
from scene300 import *
from bpy_extras.object_utils import world_to_camera_view
FIRE = lambda c: [('f0', mouth(c, 2.6)), ('f1', mouth(c, 9.)), ('f2', mouth(c, 19.)), ('f3', mouth(c, 34.)), ('f4', np.array((TUBES[c][0] - 2.6, 0., 2.6)))]

def border(sc, can):
    """Рамка вокруг верха трубы: закрытая и открытая труба отличаются только здесь."""
    sc.view_layers[0].update(); P = [world_to_camera_view(sc, sc.camera, Vector((TUBES[can][0] + .60 * math.cos(a), TUBES[can][1] + .60 * math.sin(a), z))) for a in np.linspace(0, 6.283, 24) for z in (Z_TOP - .75, Z_TOP + .25)]; r = sc.render; x, y = [p.x for p in P], [p.y for p in P]; k = .008
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = [min(1., max(0., v)) for v in (min(x) - k, max(x) + k, min(y) - k, max(y) + k)]


def main(passes=('sky', 'sun', 'sky0', 'sun0', 'f0', 'f1', 'f2', 'f3', 'f4')):
    name, W, spp, cans = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), [int(c) for c in sys.argv[4]]; H = W * 9 // 16; can = cans[-1] if cans[0] else 1; want = sys.argv[5].split(',') if len(sys.argv) > 5 else passes
    bpy.ops.wm.open_mainfile(filepath=SRC_BLEND); sc = bpy.data.scenes['Deployed']; vl = sc.view_layers[0]; vl.update(); sun = environment(sc, load_assets(), CAMS[name]['loc']); S = [open_tube(sc, c) for c in cans if c]
    for sh, op in S[:-1]:
        for o in sh: o.hide_render = True
    camera(sc, name, W, H); cycles(sc, spp, int(os.environ.get('THREADS', 4))); vl.use_pass_position = True; vl.use_pass_z = True; s = sc.render.image_settings; s.media_type = 'MULTI_LAYER_IMAGE'; s.file_format = 'OPEN_EXR_MULTILAYER'; s.color_depth = '32'
    out = os.path.join(CACHE, 'plates', f'{name}_{W}_c{sys.argv[4]}'); os.makedirs(out, exist_ok=True); ld = bpy.data.lights.new('Fire', 'POINT'); ld.shadow_soft_size = 1.2; ld.energy = 0; fl = bpy.data.objects.new('Fire', ld); sc.collection.objects.link(fl); bg = [n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'][0]; b0 = bg.inputs[1].default_value
    for p in want:
        shut = p in ('sky0', 'sun0')
        for sh, op in S[-1:]:
            for o in sh: o.hide_render = not shut
            for o in op: o.hide_render = shut
        sc.render.use_border = shut or bool(os.environ.get('BORDER')) and p[0] == 's'; border(sc, can)
        bg.inputs[1].default_value = b0 if p[:3] == 'sky' else 0.; sun.hide_render = p[:3] != 'sun'; ld.energy = 0
        if p[0] == 'f': ld.energy = 1000.; ld.color = (1, 1, 1); fl.location = dict(FIRE(can))[p]
        sc.cycles.samples = spp if p[0] == 's' else max(spp // 2, 12); sc.render.filepath = os.path.join(out, p); t = time.time(); bpy.ops.render.render(write_still=True, scene=sc.name); print('PLATE', name, p, f'{time.time() - t:.0f}s', flush=True)


if __name__ == '__main__': main()
