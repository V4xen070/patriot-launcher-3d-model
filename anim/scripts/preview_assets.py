"""Быстрый просмотр ассетов: ракета, пробитая крышка, вскрытый контейнер."""
import bpy, sys, math
from mathutils import Vector, Matrix
from common import *
which = sys.argv[1]; out = sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=SRC_BLEND)
sc = bpy.data.scenes['Deployed']; vl = sc.view_layers[0]
with bpy.data.libraries.load(os.path.join(CACHE, 'Launch_Assets.blend')) as (a, b): b.collections = ['Launch_Assets']
col = b.collections[0]
for o in list(sc.objects):
    if o.type == 'MESH' and o.name != 'Ground' : o.hide_render = True
def add(o): sc.collection.objects.link(o)
if which == 'missile':
    m = bpy.data.objects['Missile_PAC2']; add(m); m.location = (0, 0, 1.2); cam, tgt, lens = (-3.4, -5.2, 2.3), (0, 0, 1.15), 50
if which == 'tail':
    m = bpy.data.objects['Missile_PAC2']; add(m); m.location = (0, 0, 1.2); cam, tgt, lens = (4.6, -2.2, 2.0), (2.0, 0, 1.15), 45
if which in ('open', 'rear'):
    c = bpy.data.objects['Canister_Open']; add(c); add(bpy.data.objects['Canister_Tube']); c.location = (0, 0, 1)
    pre = 'Cover_' if which == 'open' else 'RearCover_'
    for o in col.objects:
        if o.name.startswith(pre):
            add(o); M = Matrix.Translation((0, 0, 1)) @ Matrix.Translation(Vector(o.get('home', (0, 0, 0))))
            if o.get('root'):
                h = Vector((0, *o['hinge'])) - Vector((0, o['home'][1], o['home'][2])); d = Vector((0, *o['dir'])); ax = Vector((-1 if which == 'open' else 1, 0, 0)).cross(d)
                M = M @ Matrix.Translation(h) @ Matrix.Rotation(math.radians(62), 4, ax) @ Matrix.Translation(-h); o.data.shape_keys.key_blocks['Curl'].value = .25
            elif 'home' in o: M = Matrix.Translation(((-.5 if which == 'open' else .5), 0, 0)) @ M; o.data.shape_keys.key_blocks['Curl'].value = 1
            o.matrix_world = M
    s = -1 if which == 'open' else 1; cam, tgt, lens = (s * 5.2, -1.6, 2.1), (s * 2.7, 0, 1.4), 45
cd = bpy.data.cameras.new('c'); c = bpy.data.objects.new('c', cd); add(c); cd.lens = lens; c.location = cam
c.rotation_euler = (Vector(tgt) - Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
r = sc.render; r.resolution_x, r.resolution_y = 1100, 620; r.resolution_percentage = 100; sc.cycles.samples = 24; r.threads_mode = 'FIXED'; r.threads = 1; r.filepath = out
bpy.ops.render.render(write_still=True, scene=sc.name)
