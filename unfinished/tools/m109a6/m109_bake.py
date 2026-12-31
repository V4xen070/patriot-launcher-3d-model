"""m109_bake.py Hull|Turret|Run : unwraps and bakes the helper maps of one texture set of the M109A6"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; from cull import cull; from skin import fine; import m109_make as K, m109_build as B
SETS=dict(M109A6_Hull=['Hull','Fittings','Lock'],M109A6_Turret=['Turret','Gun','Barrel'],M109A6_Run=['Wheel_L4','Idler_L','Sprocket_L','Link'])
MATS=['green','tube','band','steel','black','rubber','glass','lamp','red','canvas','radome','track','pad','bare']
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
    R=bake(ob,MATS,ao=40,dist=.35 if run else .7,bev=.011); R.update(fine(ob,MATS,near=.03 if run else .05,rad=.005 if run else .010)); R['dens']=d; np.savez('/root/work/out/bake_%s.npz'%k,**R); swatches(ob,S,MATS)
    if run:
        for i,o in enumerate(ob): o.location.x-=4*i
    bpy.ops.wm.save_as_mainfile(filepath='/root/work/out/uv_%s.blend'%k)      # finish.py takes only the meshes of this file; print('DONE',k,flush=True)
