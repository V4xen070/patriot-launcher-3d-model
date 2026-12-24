"""Собирает готовую С-300ПС из запечённых атласов. assemble(папка, размер карт) -> объекты."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, numpy as np
from mathutils import Vector as V, Matrix as M
import lib, ps, maz, launcher
ATL = ('cab', 'f3s', 'chassis', 'boom', 'tube', 'wheel')


def material(a, d, camo=False):
    m = bpy.data.materials.new('M_' + a); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    def im(f, cs):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f); n.image.colorspace_settings.name = cs; return n
    c = f'{d}/{a}_color' + ('_camo' if camo and os.path.exists(f'{d}/{a}_color_camo.png') else '') + '.png'
    nt.links.new(im(c, 'sRGB').outputs[0], b.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(im(f'{d}/{a}_orm.png', 'Non-Color').outputs[0], s.inputs[0])
    nt.links.new(s.outputs[1], b.inputs['Roughness']); nt.links.new(s.outputs[2], b.inputs['Metallic']); n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(im(f'{d}/{a}_normal.png', 'Non-Color').outputs[0], n.inputs['Color']); nt.links.new(n.outputs[0], b.inputs['Normal']); return m


def glass():
    m = bpy.data.materials.new('M_glass'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.03, .055, .05, 1); b.inputs['Roughness'].default_value = .04; b.inputs['Alpha'].default_value = .38; m.surface_render_method = 'BLENDED'; return m


def lens():
    """Стекло фар: почти прозрачное, рифление даёт блики."""
    m = glass(); m.name = 'M_lens'; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.85, .9, .9, 1); b.inputs['Alpha'].default_value = .16; b.inputs['Roughness'].default_value = .06; return m


def mesh(name, v, f, n, uv, mat):
    me = bpy.data.meshes.new(name); u, i = np.unique(f, return_inverse=True); me.from_pydata(v[u].tolist(), [], i.reshape(-1, 3).tolist()); me.polygons.foreach_set('use_smooth', [True] * len(f))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', uv.ravel().astype('f4')); me.normals_split_custom_set(n.reshape(-1, 3).tolist()); me.materials.append(mat); return me


def build(d, camo=False):
    ps.build(); src = lib.finish(hi=False); D = {a: np.load(f'{d}/{a}.npz') for a in ATL if os.path.exists(f'{d}/{a}.npz')}; mats = {a: material(a, d, camo) for a in D}; gm = glass()
    dg = bpy.context.evaluated_depsgraph_get(); new = {}
    def put(name, me): new[name] = me
    for a, z in D.items():
        v, f, n, uv, o = z['v'], z['f'], z['n'], z['uv'].reshape(-1, 3, 2), z['o']
        for i, nm in enumerate(z['names']):
            nm = str(nm); k = o == i
            if a == 'tube': continue
            off = np.array(lib.PARTS[nm].pivot if a != 'wheel' else (0, 0, 0)); bm = nm in ('Boom', 'Boom_Rig')
            vv = v - np.array(maz.PV) if bm else v
            if nm.startswith('Lift_'):                                      # эти детали запекались уже повёрнутыми: возврат в свои оси
                w = LIFT[nm].inverted(); w = np.array(w); vv = v @ w[:3, :3].T + w[:3, 3]; put(nm, mesh(nm, vv, f[k], n[k] @ w[:3, :3].T, uv[k], mats[a])); continue
            put(nm, mesh(nm, vv - (0 if bm else off), f[k], n[k], uv[k], mats[a]))
    if 'tube' in D:                                                         # четыре трубы делят одну развёртку
        z = D['tube']; keep, uv = z['keep'], z['uv'].reshape(-1, 3, 2); nt = None
        for t in range(1, 5):
            c = 0
            for i, nm in enumerate((f'Tube_{t}', f'Tube_{t}_Cap')):
                me = src[nm].evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); q = len(me.loop_triangles); v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v); f = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('vertices', f); l = np.empty(q * 3, 'i4'); me.loop_triangles.foreach_get('loops', l); cn = np.empty(len(me.loops) * 3, 'f4'); me.corner_normals.foreach_get('vector', cn)
                kk = keep[c:c + q]; j = int(keep[:c].sum()); put(nm, mesh(nm, v.reshape(-1, 3), f.reshape(-1, 3)[kk], cn.reshape(-1, 3)[l].reshape(-1, 3, 3)[kk], uv[j:j + int(kk.sum())], mats['tube'])); c += q
    for nm, me in new.items(): src[nm].modifiers.clear(); src[nm].data = me
    for k, m in (('Cab_Glass', gm), ('Lamp_Glass', lens())): src[k].data.materials.clear(); src[k].data.materials.append(m)
    ps.assemble(src); return src


def lift_mats():
    """Положение цилиндра и штока в походной позе, как при запекании."""
    T = M.Translation(maz.PV); b = maz.PV + maz.LB; tip = T @ launcher.CYL_BOOM; return {'Lift_Cyl': M.Translation(b), 'Lift_Rod': M.Translation(tip)}


LIFT = lift_mats()
