"""buk_finish.py M1|M2|M3 : puts the new maps into the finished files of the light Buk: GLB, BLEND, USDZ, animation GLB, 1K maps. Only pictures are exchanged"""
import sys,os,io,zipfile,struct,subprocess; from PIL import Image
v=sys.argv[1]; S='/root/work/out/tex2k'; A='/root/work/buk'; D='/root/work/dist/buk'; [os.makedirs(D+q,exist_ok=True) for q in('/lite/textures','/lite/textures_1K','/anim')]; K=['Buk%s_%s'%(v,s) for s in('hull','turret')]; Q=('Color','Normal','Roughness','Metalness')
for k in K:
    for q in Q:
        b=open('%s/%s_%s.jpg'%(S,k,q),'rb').read(); open('%s/lite/textures/%s_%s.jpg'%(D,k,q),'wb').write(b); I=Image.open(io.BytesIO(b)); I.resize((1024,1024),Image.LANCZOS).save('%s/lite/textures_1K/%s_%s.jpg'%(D,k,q),quality=92,subsampling=0)
P=sys.executable; T=D+'/lite/textures'
subprocess.run([P,'-I','/root/work/src/glbtex.py','%s/lite/Buk_%s_lite.glb'%(A,v),'%s/lite/Buk_%s_lite.glb'%(D,v),T,'90'],check=True); subprocess.run([P,'-I','/root/work/src/glbtex.py','%s/anim/Buk_%s_anim.glb'%(A,v),'%s/anim/Buk_%s_anim.glb'%(D,v),T,'86','84'],check=True)
# USDZ: stored without compression, every file starts at a multiple of 64 bytes
src=zipfile.ZipFile('%s/lite/Buk_%s_lite_iPad.usdz'%(A,v)); out='%s/lite/Buk_%s_lite_iPad.usdz'%(D,v)
with zipfile.ZipFile(out,'w',zipfile.ZIP_STORED) as z:
    for i in src.infolist():
        b=src.read(i.filename); n=os.path.basename(i.filename)
        if n.endswith('.jpg'): b=open('%s/%s'%(T,n),'rb').read()
        zi=zipfile.ZipInfo(i.filename,(2026,12,31,0,0,0)); pos=z.fp.tell()+30+len(i.filename.encode()); pad=(-pos)%64; pad+=64 if 0<pad<4 else 0; zi.extra=struct.pack('<HH',0x1986,pad-4)+b'\0'*(pad-4) if pad else b''; z.writestr(zi,b)
z=zipfile.ZipFile(out); f=open(out,'rb')
for i in z.infolist(): f.seek(i.header_offset+26); a,b=struct.unpack('<HH',f.read(4)); assert (i.header_offset+30+a+b)%64==0,i.filename
assert z.testzip() is None
import bpy; bpy.ops.wm.open_mainfile(filepath='%s/lite/Buk_%s_lite.blend'%(A,v)); X='/root/work/out/buk_orm'; os.makedirs(X,exist_ok=True)
for im in list(bpy.data.images):
    n=im.name.split('.')[0]; s,q=n.rsplit('_',1) if '_' in n else ('','')
    if q not in('Color','Normal','ORM'): continue
    if q=='ORM': r,m=[Image.open('%s/%s_%s.jpg'%(T,s,x)).convert('L') for x in('Roughness','Metalness')]; p='%s/%s.jpg'%(X,n); Image.merge('RGB',(Image.new('L',r.size,255),r,m)).save(p,quality=90,subsampling=0)
    else: p='%s/%s.jpg'%(T,n)
    if im.packed_file: im.unpack(method='REMOVE')
    im.filepath=p; im.reload(); im.pack(); print('packed',im.name,tuple(im.size))
for i in bpy.data.images: i.filepath='//textures/'+os.path.basename(i.filepath) if i.filepath else ''
bpy.ops.wm.save_as_mainfile(filepath='%s/lite/Buk_%s_lite.blend'%(D,v),compress=True,relative_remap=False); print({f:round(os.path.getsize(D+f)/1e6,2) for f in('/lite/Buk_%s_lite.glb'%v,'/lite/Buk_%s_lite.blend'%v,'/lite/Buk_%s_lite_iPad.usdz'%v,'/anim/Buk_%s_anim.glb'%v)},flush=True)
