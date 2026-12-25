"""Быстрые серые кадры формы: блендеровский Cycles, мало лучей. Аргументы задаёт вызывающий код."""
import bpy, math
from mathutils import Vector as V
GREY = {'paint': (.135, .155, .075), 'dark': (.03, .03, .03), 'rubber': (.025, .025, .025), 'steel': (.22, .21, .19), 'chrome': (.7, .7, .7), 'red': (.42, .05, .03), 'tubegrey': (.46, .48, .48), 'white': (.8, .8, .8), 'yellow': (.7, .5, .05), 'glass': (.02, .03, .03), 'lamp_w': (.8, .8, .75), 'lamp_a': (.8, .3, .03), 'lamp_r': (.6, .03, .02), 'canvas': (.2, .2, .13), 'brass': (.4, .3, .1), 'inner': (.012, .012, .012), 'cabin': (.05, .20, .15), 'seat': (.16, .06, .03), 'lamp_y': (.75, .55, .12), 'radome': (.20, .215, .12), 'sleeve': (.55, .53, .45)}


def clay(obs):
    from lib import ZONES
    m = bpy.data.materials.new('clay'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; a2 = nt.nodes.new('ShaderNodeAttribute'); a2.attribute_name = 'met'; nt.links.new(a2.outputs['Fac'], b.inputs['Metallic']); mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY_ADD'; mr.inputs[1].default_value = -.42; mr.inputs[2].default_value = .55; nt.links.new(a2.outputs['Fac'], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    # без узла AO: он вдвое замедлял черновики
    gm = bpy.data.materials.new('glass_clay'); gm.use_nodes = True; q = gm.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (.55, .72, .68, 1); q.inputs['Roughness'].default_value = .03; q.inputs['Alpha'].default_value = .22
    lens = gm.copy(); q = lens.node_tree.nodes['Principled BSDF']; q.inputs['Base Color'].default_value = (.9, .95, .95, 1); q.inputs['Alpha'].default_value = .16
    for o in obs:
        me = o.data; z = [0] * len(me.polygons); me.attributes['zone'].data.foreach_get('value', z)
        c = me.color_attributes.new('col', 'FLOAT_COLOR', 'CORNER'); buf = []
        for p in me.polygons: buf += [*GREY[ZONES[z[p.index]]], 1] * p.loop_total
        c.data.foreach_set('color', buf); mt = me.attributes.new('met', 'FLOAT', 'FACE'); mt.data.foreach_set('value', [1. if ZONES[k] in ('chrome', 'lamp_y') else 0. for k in z]); me.materials.clear(); me.materials.append(lens if 'Lamp_Glass' in o.name else gm if 'Glass' in o.name else m)


def setup(res=(1600, 1000), spp=24):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 3; sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = res; sc.view_settings.view_transform = 'AgX'; sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .70, .82, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
    s = bpy.data.lights.new('sun', 'SUN'); s.energy = 3.6; s.angle = .03; so = bpy.data.objects.new('sun', s); so.rotation_euler = (math.radians(48), 0, math.radians(-128)); sc.collection.objects.link(so)
    me = bpy.data.meshes.new('g'); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new('ground', me); sc.collection.objects.link(g)
    m = bpy.data.materials.new('gm'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.33, .31, .27, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .95; me.materials.append(m)
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); sc.collection.objects.link(co); sc.camera = co; return g


def shoot(path, eye, at, lens=50, res=None):
    sc = bpy.context.scene; c = sc.camera; c.location = eye; c.rotation_euler = (V(at) - V(eye)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = lens
    if res: sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
