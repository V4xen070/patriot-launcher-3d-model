"""buk_same.py M1|M2|M3 : proves that only pictures changed in the GLB files: every other buffer view and the whole JSON are compared with the version in git; also BLEND meshes and USDZ geometry"""
import sys,json,hashlib,zipfile; sys.path.insert(0,'/root/work/src'); from glbtex import read
v=sys.argv[1]; ok=True
for a,b in(('/root/work/buk/lite/Buk_%s_lite.glb'%v,'/root/work/dist/buk/lite/Buk_%s_lite.glb'%v),('/root/work/buk/anim/Buk_%s_anim.glb'%v,'/root/work/dist/buk/anim/Buk_%s_anim.glb'%v)):
    (J,B),(K,C)=read(a),read(b); im={i['bufferView'] for i in J['images']}; g=lambda D,w:D[w.get('byteOffset',0):][:w['byteLength']]; n=0
    for i,(p,q) in enumerate(zip(J['bufferViews'],K['bufferViews'])):
        if i in im: continue
        n+=1; ok&=g(B,p)==g(C,q)
        if g(B,p)!=g(C,q): print('DIFF view',i)
    for D in(J,K):
        D.pop('buffers'); [w.pop('byteOffset',0) for w in D['bufferViews']]; [D['bufferViews'][i].pop('byteLength') for i in im]
    s=J==K; ok&=s; print(b.split('/')[-1],'одинаковых блоков',n,'описание совпадает',s,'клипов',len(K.get('animations',[])))
x,y=[zipfile.ZipFile(d+'/lite/Buk_%s_lite_iPad.usdz'%v) for d in('/root/work/buk','/root/work/dist/buk')]; n=[i for i in x.namelist() if i.endswith('.usdc')][0]; s=x.read(n)==y.read(n) and x.namelist()==y.namelist(); ok&=s; print('USDZ форма совпадает',s)
import bpy,numpy as np
def geo(p):
    bpy.ops.wm.open_mainfile(filepath=p); R={}
    for o in bpy.data.objects:
        h=hashlib.md5(np.round(np.array(o.matrix_world),6).tobytes())
        if o.type=='MESH': a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); u=np.empty(len(o.data.loops)*2,np.float32); o.data.uv_layers[0].data.foreach_get('uv',u); h.update(a.tobytes()); h.update(u.tobytes())
        R[o.name]=h.hexdigest()
    return R,[(i.name,bool(i.packed_file),tuple(i.size)) for i in bpy.data.images if i.source=='FILE']
a,_=geo('/root/work/buk/lite/Buk_%s_lite.blend'%v); b,im=geo('/root/work/dist/buk/lite/Buk_%s_lite.blend'%v); ok&=a==b and all(i[1] for i in im); print('BLEND совпадает',a==b,'карт внутри',len(im)); print('ИТОГ','ок' if ok else 'ОШИБКА')
