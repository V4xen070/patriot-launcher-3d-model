"""Кадры готовой модели: beauty.py <папка карт> <поза 0|1> <файл> <ex,ey,ez> <ax,ay,az> <объектив> <ШxВ> <лучей> [camo|parade] [studio] [cam=ключ] [n63 yaw=градусы: станция 5Н63С] [lite: лёгкая 5П85С]; поза: 0 походная, 1 трубы вертикально, другое число = градусы подъёма"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math; bpy.ops.wm.read_factory_settings(use_empty=True)
import assemble, ps
from mathutils import Vector as V
d, dep, out, e, a, lens, res, spp = sys.argv[1:9]; S63 = 'n63' in sys.argv; MOD = __import__('n63') if S63 else ps; o = (assemble.build63 if S63 else assemble.build85 if 'lite' in sys.argv else assemble.build)(d, next((q for q in ('camo', 'parade') if q in sys.argv), '')); MOD.pose(o, dep == '1', **({'yaw': float(next((q[4:] for q in sys.argv if q.startswith('yaw=')), 0))} if S63 else {})) if dep in '01' else MOD.pose(o, True, float(dep))
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(spp); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 12; sc.render.resolution_x, sc.render.resolution_y = map(int, res.split('x')); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
def studio():
    """Белая студия с мягкими светильниками: видно форму и материал, как на витринных рендерах."""
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); se = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'
    nt.links.new(tc.outputs['Generated'], se.inputs[0]); nt.links.new(se.outputs[2], mr.inputs[0]); mr.inputs[1].default_value = -.1; mr.inputs[2].default_value = .9; mr.inputs[3].default_value = .16; mr.inputs[4].default_value = .62; nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs[2]); mx.inputs[3].default_value = 1.9; nt.links.new(mx.outputs[0], bg.inputs[1]); bg.inputs[0].default_value = (1, 1, 1, 1)
    for loc, size, en, col in (((15, -11, 15), 9, 5200, (1, .97, .92)), ((10, 15, 9), 9, 1900, (.92, .96, 1)), ((-17, -5, 13), 10, 3600, (1, 1, 1)), ((-1, 0, 19), 12, 2300, (1, 1, 1))):
        a = bpy.data.lights.new('a', 'AREA'); a.size = size; a.energy = en; a.color = col; ob = bpy.data.objects.new('a', a); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = (V((0, 0, 1.5)) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    me = bpy.data.meshes.new('g'); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new('g', me); sc.collection.objects.link(g); g.is_shadow_catcher = True; sc.view_settings.look = 'AgX - High Contrast'; sc.view_settings.exposure = -.15


def day():
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sk = nt.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in [i.identifier for i in sk.bl_rna.properties['sky_type'].enum_items] else 'HOSEK_WILKIE'
    sk.sun_elevation = math.radians(38); sk.sun_rotation = math.radians(48); sk.sun_disc = False; hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .62; nt.links.new(sk.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .085
    az = math.atan2(co.matrix_world.translation.y, co.matrix_world.translation.x) + math.radians(float(next((q[4:] for q in sys.argv if q.startswith('sun=')), -42)))          # солнце сбоку от камеры
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 4.2; s.angle = .012; s.color = (1, .94, .85); so = bpy.data.objects.new('s', s); so.rotation_euler = (math.radians(50), 0, az + math.pi / 2); sc.collection.objects.link(so)
    me = bpy.data.meshes.new('g'); n = 90; me.from_pydata([(x * 1.5 - 67, y * 1.5 - 67, 0) for y in range(n) for x in range(n)], [], [(y * n + x, y * n + x + 1, y * n + n + x + 1, y * n + n + x) for y in range(n - 1) for x in range(n - 1)]); go = bpy.data.objects.new('ground', me); sc.collection.objects.link(go)
    mf = bpy.data.meshes.new('far'); mf.from_pydata([(-4e3, -4e3, -.04), (4e3, -4e3, -.04), (4e3, 4e3, -.04), (-4e3, 4e3, -.04)], [], [(0, 1, 2, 3)]); sc.collection.objects.link(bpy.data.objects.new('far', mf))
    m = bpy.data.materials.new('gm'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .95; tc = t.nodes.new('ShaderNodeNewGeometry'); n1 = t.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = .35; n1.inputs['Detail'].default_value = 12; n1.inputs['Roughness'].default_value = .72; r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .70; r.color_ramp.elements[0].color = (.155, .125, .085, 1); r.color_ramp.elements[1].color = (.36, .305, .225, 1)
    t.links.new(tc.outputs[0], n1.inputs[0]); t.links.new(n1.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs['Base Color']); n2 = t.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 9; n2.inputs['Detail'].default_value = 10; bu = t.nodes.new('ShaderNodeBump'); bu.inputs['Distance'].default_value = .05; bu.inputs['Strength'].default_value = .8; t.links.new(tc.outputs[0], n2.inputs[0]); t.links.new(n2.outputs[0], bu.inputs['Height']); t.links.new(bu.outputs[0], b.inputs['Normal']); me.materials.append(m); mf.materials.append(m)


c = bpy.data.cameras.new('c'); c.clip_end = 2e4; co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; e, a = [V(tuple(map(float, q.split(',')))) for q in (e, a)]; co.matrix_world = __import__('mathutils').Matrix.Translation(e) @ (a - e).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); c.lens = float(lens)
for q in sys.argv:                                                                             # cam=k24: камера настоящего снимка вместо заданной
    if q.startswith('cam='):
        import json, numpy as np, fitcam; from mathutils import Matrix
        p = np.array(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'refcams.json')))[q[4:]]); pos, R, f = fitcam.cam(p[:8]); c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = f * 36; c.shift_x = -f * p[8]; c.shift_y = f * p[9]
        co.matrix_world = Matrix([[R[0][i], -R[1][i], -R[2][i], pos[i]] for i in range(3)] + [[0, 0, 0, 1]])
studio() if 'studio' in sys.argv else day()
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93; sc.render.filepath = out
if 'studio' in sys.argv: sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = out + '.png'
bpy.ops.render.render(write_still=True)
if 'studio' in sys.argv: import subprocess; subprocess.run(['convert', out + '.png', '-background', '#f4f4f4', '-flatten', '-quality', '93', out]); os.remove(out + '.png')
print('готово', out)
