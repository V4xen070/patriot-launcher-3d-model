"""link.py : the full track link of the light model with its final UV -> npz (game axes, triangles, welded corners)"""
import bpy,sys,numpy as np; OUT=sys.argv[1]; sys.path.insert(0,'WORK/src/buk'); from var import W      # variant = $BUKV
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(W+'buk_uv.blend') as(s,d): d.meshes=['P_Link','L_Track_L']
me,tr=d.meshes; print([u.name for u in me.uv_layers])
def data(me,uvn):
    me.calc_loop_triangles(); n=len(me.loop_triangles); li=np.empty(n*3,int); me.loop_triangles.foreach_get('loops',li); vi=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); nn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',nn); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[uvn].data.foreach_get('uv',uv); return co.reshape(-1,3)[vi[li]],nn.reshape(-1,3)[li],uv.reshape(-1,2)[li]
p,nr,uv=data(me,'UVMap'); tp,tn,tuv=data(tr,'UVMap'); print('uv box link',uv.min(0),uv.max(0),'track',tuv.min(0),tuv.max(0)); q=np.array([tuple(np.round(a*4096)) for a in tuv]); s={tuple(a) for a in q}; miss=[tuple(np.round(a*4096)) not in s for a in uv]; print('uv corners of the link not used by the static track',sum(miss),'of',len(uv))
R=np.array([[0,-1,0],[1,0,0],[0,0,1]],np.float32); p=p@R.T; nr=nr@R.T; key=np.round(np.c_[p*1e5,nr*1e3,uv*1e5]).astype(np.int64); u,i,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1); np.savez(OUT,p=p[i],n=nr[i],uv=uv[i],f=inv.reshape(-1,3).astype(np.uint16)); print('corners',len(p),'->',len(i),'tris',len(p)//3,p.min(0),p.max(0))
