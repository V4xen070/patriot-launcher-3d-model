"""m109_bake.py Hull|Turret|Run : unwraps and bakes the helper maps of one texture set of the M109A6"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; from cull import cull; import m109_make as K, m109_build as B
SETS=dict(M109A6_Hull=['Hull','Fittings','Lock'],M109A6_Turret=['Turret','Gun','Barrel'],M109A6_Run=['Wheel_L4','Idler_L','Sprocket_L','Link'])
MATS=['green','tube','band','steel','black','rubber','glass','lamp','red','canvas','radome','track','pad','bare']
def fine(ob,near,rad,res=2048):
    """two more maps, as on the S-400: shade of the last few centimetres (dirt line round every bolt and hatch) and the normal of softly rounded edges"""
    S=bpy.context.scene; W=S.world; R={}
    for m in bpy.data.materials:
        if m.name in MATS and m.use_nodes:
            nt=m.node_tree; out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]; df=nt.nodes.new('ShaderNodeBsdfDiffuse'); bv=nt.nodes.new('ShaderNodeBevel'); bv.samples=8; bv.inputs['Radius'].default_value=rad; nt.links.new(bv.outputs[0],df.inputs['Normal']); nt.links.new(df.outputs[0],out.inputs[0])
    for k,typ,smp in(('aos','AO',32),('bn','NORMAL',10)):
        im=bpy.data.images.new('bk_'+k,res,res,alpha=True,float_buffer=True,is_data=True); S.cycles.samples=smp; W.light_settings.distance=near
        for m in bpy.data.materials:
            if m.name in MATS and m.use_nodes: ti=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'][0]; ti.image=im; m.node_tree.nodes.active=ti
        bpy.ops.object.bake(type=typ); a=np.empty(res*res*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(res,res,4)[...,:3].copy(); R[k]=a[...,0] if k=='aos' else a; bpy.data.images.remove(im); print('bake',k,flush=True)
    return R
if __name__=='__main__':
    k='M109A6_'+sys.argv[-1]; run=k.endswith('Run'); r,O,T,I=K.make(tracks=False)
    if run: p=B.link(K.PITCH); O[p.name]=p.obj((3.2,0,.5),None)
    G=lambda *n:[O['M109A6_'+q] for q in n]
    if k.endswith('Hull'): cull(G('Hull','Fittings')); cull(G('Lock'))
    elif run: [cull(G(n)) for n in('Wheel_L4','Idler_L','Sprocket_L','Link')]
    else: cull(G('Turret')); cull(G('Gun')); cull(G('Barrel'))
    ob=G(*SETS[k]); S=layout(ob,margin=.0009 if not run else .0016); d,u=density(ob,2048); print(k,'px per m %.0f, filled %.2f'%(d,u),{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in ob},flush=True)
    for o in O.values():
        if o.type=='MESH' and o not in ob: o.hide_render=run or o.name=='M109A6_Track_L'
    if run:      # each running part on its own: the shade must not depend on the angle
        for i,o in enumerate(ob): o.location.x+=4*i
        bpy.context.view_layer.update()
    if k.endswith('Turret'):      # the gun group is baked apart: its shade must not depend on the elevation
        for i,n in enumerate(('Gun','Barrel')): o=O['M109A6_'+n]; mw=o.matrix_world.copy(); o.parent=None; mw.translation=V((7+3*i,0,4)); o.matrix_world=mw
        bpy.context.view_layer.update()
    R=bake(ob,MATS,ao=40,dist=.35 if run else .7,bev=.011); R.update(fine(ob,near=.03 if run else .05,rad=.005 if run else .010)); R['dens']=d; np.savez('/root/work/out/bake_%s.npz'%k,**R); swatches(ob,S,MATS)
    if run:
        for i,o in enumerate(ob): o.location.x-=4*i
    bpy.ops.wm.save_as_mainfile(filepath='/root/work/out/uv_%s.blend'%k)      # finish.py takes only the meshes of this file; print('DONE',k,flush=True)
