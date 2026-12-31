"""roland_bake.py Hull|Turret|Run : unwraps and bakes the helper maps of one texture set of the XM975 Roland"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; from cull import cull; from skin import fine; import roland_make as K, roland_build as B
SETS=dict(XM975_Hull=['Hull','Fittings','Casemate','Door_L','Door_R'],XM975_Turret=['Turret','Arm_L','Arm_R','Crank_L','Crank_R','Tube_L','Tube_R','Tracker','Search','Cap_L','Cap_R','CapRear_L','CapRear_R','Missile_L','Missile_R','Wings_L','Wings_R'],XM975_Run=['Wheel_L4','Idler_L','Sprocket_L','Link'])
MATS=['green','tube','band','steel','black','rubber','glass','lamp','red','canvas','radome','track','pad','missile']
if __name__=='__main__':
    k='XM975_'+sys.argv[-1]; run=k.endswith('Run'); r,O,T,I=K.make(tracks=False)
    if run: p=B.link(K.PITCH); O[p.name]=p.obj((3.2,0,.5),None)
    G=lambda *n:[O['XM975_'+q] for q in n]
    if k.endswith('Hull'): cull(G('Hull','Fittings','Casemate'))
    elif run: [cull(G(n)) for n in('Wheel_L4','Idler_L','Sprocket_L','Link')]
    else: cull(G('Turret')); [cull(G('Arm_'+s,'Tube_'+s)) for s in 'LR']; [cull(G(n)) for n in('Missile_L','Missile_R')]; cull(G('Tracker')); cull(G('Search'))
    ob=G(*SETS[k]); S=layout(ob,margin=.0009 if not run else .0016); d,u=density(ob,2048); print(k,'px per m %.0f, filled %.2f'%(d,u),{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in ob},flush=True)
    for o in O.values():
        if o.type=='MESH' and o not in ob: o.hide_render=run or o.name=='XM975_Track_L'
    if run:      # each running part on its own: the shade must not depend on the angle
        for i,o in enumerate(ob): o.location.x+=4*i
        bpy.context.view_layer.update()
    if k.endswith('Turret'):      # missiles, covers and wings are baked apart from the container that hides them
        for i,n in enumerate(('Missile_L','Missile_R','Wings_L','Wings_R','Cap_L','Cap_R','CapRear_L','CapRear_R')): o=O['XM975_'+n]; mw=o.matrix_world.copy(); o.parent=None; mw.translation=V((6+1.0*i,0,3)); o.matrix_world=mw
        bpy.context.view_layer.update()
    if k.endswith('Hull'):      # covers baked apart so that the recess below them stays plain
        for i,n in enumerate(('Door_L','Door_R')): O['XM975_'+n].location+=V((5+i,0,1.5))
        bpy.context.view_layer.update()
    if k.endswith('Turret'):
        for i,n in enumerate(('Crank_L','Crank_R')): o=O['XM975_'+n]; mw=o.matrix_world.copy(); o.parent=None; mw.translation=V((-6-i,0,3)); o.matrix_world=mw
        bpy.context.view_layer.update()
    R=bake(ob,MATS,ao=40,dist=.35 if run else .7,bev=.011); R.update(fine(ob,MATS,near=.03 if run else .05,rad=.005 if run else .010)); R['dens']=d; np.savez('/root/work/out/bake_%s.npz'%k,**R); swatches(ob,S,MATS)
    if run:
        for i,o in enumerate(ob): o.location.x-=4*i
    bpy.ops.wm.save_as_mainfile(filepath='/root/work/out/uv_%s.blend'%k)      # finish.py takes only the meshes of this file; print('DONE',k,flush=True)
