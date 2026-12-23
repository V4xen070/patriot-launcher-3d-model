"""Общие помощники сборки деталей пуска: шум, картинки, материал, меш, камни. Используют build_assets.py (PAC-2) и build_assets_pac3.py."""
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector
from scipy.ndimage import zoom
from common import *

os.makedirs(TEX, exist_ok=True)


def fbm(shape, base=4, octaves=6, seed=0, gain=0.55):
    r = np.random.default_rng(seed); out = np.zeros(shape, np.float32); a = 1.0; tot = 0
    for o in range(octaves):
        n = min(base * 2 ** o, max(shape))
        g = r.random((min(n, shape[0]) + 1, min(n, shape[1]) + 1), np.float32)
        z = zoom(g, (shape[0] / g.shape[0], shape[1] / g.shape[1]), order=1)[:shape[0], :shape[1]]
        z = np.pad(z, ((0, shape[0] - z.shape[0]), (0, shape[1] - z.shape[1])), mode='edge')
        out += a * z; tot += a; a *= gain
    return out / tot


def save_img(name, arr, srgb=True):
    """arr: HxWx3 0..1, строка 0 внизу (как в Blender)."""
    from PIL import Image
    p = os.path.join(TEX, name)
    Image.fromarray((np.clip(arr[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)).save(p)
    im = bpy.data.images.load(p, check_existing=False); im.name = name
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    im.pack()
    return im


def pbr(name, base, orm, normal=None):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], out.inputs[0])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = base; nt.links.new(t.outputs[0], b.inputs['Base Color'])
    o = nt.nodes.new('ShaderNodeTexImage'); o.image = orm; s = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(o.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs['Roughness']); nt.links.new(s.outputs[2], b.inputs['Metallic'])
    if normal:
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = normal; nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(n.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def mesh_obj(ASSETS, name, verts, faces, uvs, mat, smooth=None):
    """uvs: на каждый угол, в порядке граней."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', np.asarray(uvs, np.float32).ravel())
    me.materials.append(mat)
    if smooth is not None: me.polygons.foreach_set('use_smooth', np.asarray(smooth, bool))
    me.validate(); me.update()
    ob = bpy.data.objects.new(name, me); ASSETS.objects.link(ob)
    return ob


def build_rocks(ASSETS, rng, n=6):
    base = np.array((.40, .31, .22), np.float32); a = fbm((512, 512), 8, 7, 31)[..., None]
    M = pbr('M_rock', save_img('rock_BaseColor.png', base * (.55 + .9 * a)), save_img('rock_ORM.png', np.dstack((np.ones((512, 512)), np.full((512, 512), .92), np.zeros((512, 512)))), False))
    for i in range(n):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5)
        cut = [(Vector(rng.normal(size=3)).normalized(), rng.uniform(.26, .42)) for _ in range(9)]; st = rng.uniform(.55, 1.0, 3)
        for v in bm.verts:
            for nrm, d in cut:
                e = v.co.dot(nrm) - d
                if e > 0: v.co -= nrm * e
            v.co = Vector((v.co.x * st[0], v.co.y * st[1], v.co.z * st[2]))
        me = bpy.data.meshes.new(f'Rock_{i + 1}'); bm.to_mesh(me); bm.free()
        ul = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co; ul.data[li].uv = (c.x + .5 + .3 * c.z, c.y + .5)
        me.materials.append(M); ASSETS.objects.link(bpy.data.objects.new(f'Rock_{i + 1}', me))
