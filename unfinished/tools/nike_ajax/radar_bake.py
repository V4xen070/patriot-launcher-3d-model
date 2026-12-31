import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; from cull import cull; import radar_make as K
SETS=dict(NikeAjaxRadar_Platform=['Platform','Railing','Stairs','Base'],NikeAjaxRadar_Antenna=['Yoke','Antenna','Lens']); MATS=['white','yellow','deck','gray','steel','black','rubber','dark']
if __name__=='__main__':
    k=sys.argv[-1]; r,O,T=K.make(); G=lambda *n:[O['NikeAjaxRadar_'+q] for q in n]; print('before',T,sum(T.values()),flush=True); ob=G(*SETS[k])
    if 'Platform' in k: cull(ob)
    else: cull(G('Yoke')); cull(G('Antenna','Lens'))
    S=layout(ob,margin=.0009); d,u=density(ob,2048); print(k,'px per m %.0f, filled %.2f'%(d,u),{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in ob},flush=True)
    for n,o in O.items():
        if o not in ob: o.hide_render=True
    R=bake(ob,MATS); R['dens']=d; np.savez('/root/work/out/bake_%s.npz'%k,**R); swatches(ob,S,MATS); bpy.ops.wm.save_as_mainfile(filepath='/root/work/out/uv_%s.blend'%k)
