"""quick looks: python look.py module angle name [view ...]"""
import sys; sys.path.insert(0,'/root/work/src'); import importlib; from kit import *
def setup(res=(1200,760),samples=10,thr=2):
    S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.samples=samples; S.cycles.use_denoising=True; S.render.resolution_x,S.render.resolution_y=res; S.render.threads_mode='FIXED'; S.render.threads=thr; S.cycles.max_bounces=3
    W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; W.node_tree.nodes['Background'].inputs[0].default_value=(.62,.72,.85,1); W.node_tree.nodes['Background'].inputs[1].default_value=.8
    L=bpy.data.lights.new('s','SUN'); L.energy=3.2; L.angle=.02; l=bpy.data.objects.new('s',L); S.collection.objects.link(l); l.rotation_euler=(.75,.25,.9)
    me=bpy.data.meshes.new('g'); me.from_pydata([(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)],[],[(0,1,2,3)]); g=bpy.data.objects.new('ground',me); S.collection.objects.link(g); m=bpy.data.materials.new('ground'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.30,.29,.26,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.95; me.materials.append(m); return S
def flat(cols):
    for n,q in cols.items():
        t=bpy.data.materials.get(n)
        if t: t.use_nodes=True; b=t.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*(q if isinstance(q,tuple) else (q,q,q)),1); b.inputs['Roughness'].default_value=.6
def cam(p,t,lens=50):
    S=bpy.context.scene; c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); S.collection.objects.link(o); o.location=p; o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler(); c.lens=lens; c.clip_start=.02; S.camera=o; return o
def shot(f): bpy.context.scene.render.filepath=f; bpy.ops.render.render(write_still=True)
COL=dict(white=.78,gray=(.27,.29,.28),bgray=(.29,.30,.30),steel=.40,dark=.03,black=.02,rubber=.03,rust=(.16,.07,.03),glass=.1,plate=.7,chrome=.7,yellow=(.75,.45,.02))
