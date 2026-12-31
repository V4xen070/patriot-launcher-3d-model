"""buk_bake.py M1|M2|M3 hull|turret : helper maps (place, direction, shade of 60 cm and of 5 cm, edges) for the finished light Buk files. Shape and unwrapping stay untouched, nothing is saved but the maps"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; import skin
v,s=sys.argv[-2:]; P='Buk%s_'%v; k='Buk%s_%s'%(v,s); bpy.ops.wm.open_mainfile(filepath='/root/work/buk/lite/Buk_%s_lite.blend'%v); O={o.name:o for o in bpy.data.objects if o.type=='MESH'}
first={}      # one object per mesh, all copies share the maps
for n in sorted(O): first.setdefault(O[n].data.name,O[n])
ob=[o for m,o in first.items() if o.data.materials[0].name==k and not m.endswith('Track_R')]; away=[o for o in ob if any(q in o.name for q in('Wheel','Idler','Sprocket','Track','Missile'))]
for o in O.values():
    if o not in ob: o.hide_render=s=='hull' and any(q in o.name for q in('Wheel','Idler','Sprocket','Track','Missile'))
TR=[o for o in ob if 'Track' in o.name]
for o in TR:      # all shoes lie on the same place of the map: keep one face per place
    o.data=o.data.copy(); me=o.data; uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); uv=uv.reshape(-1,2); ls=np.array([p.loop_start for p in me.polygons]); ln=np.array([p.loop_total for p in me.polygons]); c=np.array([uv[a:a+b].mean(0) for a,b in zip(ls,ln)]); _,i=np.unique(np.round(c*4096).astype(int),axis=0,return_index=True)
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); keep=set(i.tolist()); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in keep],context='FACES'); bm.to_mesh(me); bm.free(); print('shoe faces',len(me.polygons),flush=True)
C={}
for i,o in enumerate(away): mw=o.matrix_world.copy(); x=mw.translation.x; o.parent=None; mw.translation.x=(1.345 if 'Track' not in o.name and 'Missile' not in o.name else x)+5*(i+1); o.matrix_world=mw; C[o.name]=[float(q) for q in mw.translation]
bpy.context.view_layer.update(); mats=[k]; R=bake(ob,mats,ao=32,dist=.6,bev=.010); f=skin.fine(ob,mats,near=.05,rad=.008,only=('aos',)); R.update(f)
A=sum(p.area for o in ob for p in o.data.polygons); R['dens']=float(np.sqrt(R['cov'].sum()/max(A,1e-6))); R['away']=np.array([[o.name.split('_')[1]]+[str(q) for q in C[o.name]] for o in away]); np.savez('/root/work/out/bake_%s.npz'%k,**R); print('DONE',k,'px per m %.0f'%R['dens'],[(o.name,len(o.data.polygons)) for o in ob],flush=True)
