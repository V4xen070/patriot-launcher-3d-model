import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; from cull import cull; import ajax_make as K,json
SETS=dict(NikeAjax_Launcher=['Base','Gear','Lines','Arm_L','Arm_R','Beam','Rail','Cylinder','Rod'],NikeAjax_Missile=['Missile','Booster']); MATS=['white','gray','bgray','steel','dark','black','rubber','rust','glass','plate','chrome']
if __name__=='__main__':
    k=sys.argv[-1]; r,O,T=K.make(); G=lambda *n:[O['NikeAjax_'+q] for q in n]; print('before',T)
    if 'Launcher' in k: cull(G('Base','Gear','Lines')); [cull(G(n)) for n in('Arm_L','Arm_R','Cylinder','Rod')]; cull(G('Beam','Rail'))
    else: cull(G('Missile')); cull(G('Booster'))
    ob=G(*SETS[k]); S=layout(ob,margin=.0007 if 'Launcher' in k else .0012); d,u=density(ob,2048); print(k,'px per m %.0f, filled %.2f'%(d,u),{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in ob},flush=True)
    for n,o in O.items():      # the other set stays in the scene for the shade of the neighbours, but not the missile on the launcher (it flies away)
        if o not in ob: o.hide_render=True
    R=bake(ob,MATS); R['dens']=d; np.savez('/root/work/out/bake_%s.npz'%k,**R); swatches(ob,S,MATS); bpy.ops.wm.save_as_mainfile(filepath='/root/work/out/uv_%s.blend'%k)
