"""Быстрые студийные рендеры деталей пуска: python preview300.py <missile|tail|cap|open> <ширина> <сэмплы> <файл>"""
import bpy, sys
from k300 import *
from mathutils import Vector, Euler, Matrix
what, W, spp, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
with bpy.data.libraries.load(os.path.join(CACHE, 'Launch_Assets.blend')) as (a, b): b.objects = a.objects
O = {o.name: o for o in b.objects}; add = lambda n: (sc.collection.objects.link(O[n]), O[n])[1]
def light(loc, e, size, col=(1, 1, 1), tgt=(0, 0, 0)):
    d = bpy.data.lights.new('A', 'AREA'); d.energy = e; d.size = size; d.color = col; o = bpy.data.objects.new('A', d); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
if what in ('missile', 'tail'):
    m = add('Missile_5V55R'); m.location = (0, 0, 1.35)
    for q in range(4): a = math.radians(45 + 90 * q); f = add(f'Missile_Fin_{q + 1}'); f.location = (X_HINGE - MISSILE_LEN / 2, R_HINGE * math.cos(a), 1.35 + R_HINGE * math.sin(a)); f.rotation_euler = (math.radians(float(os.environ.get('FOLD', 0))), 0, 0)
    cam, tgt, lens = ((-6.6, -3.4, 2.1), (-.9, .1, 1.28), 38) if what == 'missile' else ((4.6, -2.6, 2.3), (2.9, 0, 1.3), 45)
    light((-3, -5, 6), 900, 4, tgt=(0, 0, 1)); light((3, -4, 4), 400, 3, (1, .95, .88), (1, 0, 1)); light((0, 6, 5), 500, 5, (.85, .92, 1), (0, 0, 1))
elif what == 'cap':
    for i, n in enumerate(sorted(n for n in O if n.startswith(('Cap_Piece', 'Chip')))): o = add(n); g = np.random.default_rng(i); o.location = ((i % 7) * .34 - 1.02, (i // 7) * .34 - .5, .12); o.rotation_euler = (g.uniform(-.7, .7), math.pi / 2 * (-1 if i % 3 else 1) + g.uniform(-.5, .5), g.uniform(-3, 3))
    r = add('Cap_Rim'); r.rotation_euler = (0, -math.pi / 2, 0); r.location = (2.0, 0, -7.6); cam, tgt, lens = (.4, -3.2, 2.6), (.42, 0, 0), 42
    light((-2, -3, 4), 220, 2); light((3, 2, 3), 120, 3, (.8, .9, 1))
else:
    T = Matrix(((0, 0, -1, 0), (0, 1, 0, 0), (1, 0, 0, -7), (0, 0, 0, 1)))
    for n in ('Tube_Open', 'Tube_Bore', 'Cap_Rim'): add(n).matrix_world = T
    cam, tgt, lens = (1.9, -1.9, 2.6), (0, 0, .55), 42; light((-2, -3, 5), 300, 2); light((3, 2, 4), 200, 3, (.8, .9, 1))
bpy.ops.mesh.primitive_plane_add(size=60); f = bpy.context.object; f.location.z = -.02 if what in ('missile', 'tail', 'cap') else -8; mt = bpy.data.materials.new('f'); mt.use_nodes = True; mt.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.30, .30, .31, 1); f.data.materials.append(mt)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .58, .62, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .45; sc.world = w
c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); c.lens = lens; co.location = cam; co.rotation_euler = (Vector(tgt) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(co); sc.camera = co
sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = W, W * 9 // 16; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.filepath = out; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; bpy.ops.render.render(write_still=True)
