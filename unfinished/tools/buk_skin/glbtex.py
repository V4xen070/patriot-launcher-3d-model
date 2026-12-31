"""glbtex.py in.glb out.glb dir [q_orm] [q_normal] : puts new maps into a finished GLB. Shape, parts, clips and materials stay byte for byte; only the pictures are exchanged. dir holds NAME_Color.jpg, NAME_Normal.jpg, NAME_Roughness.jpg, NAME_Metalness.jpg. Without dir it lists the pictures"""
import sys,json,struct,io,os; from PIL import Image
def read(p):
    b=open(p,'rb').read(); assert b[:4]==b'glTF'; n=struct.unpack('<I',b[12:16])[0]; J=json.loads(b[20:20+n]); o=20+n; m=struct.unpack('<I',b[o:o+4])[0]; return J,b[o+8:o+8+m]
def write(p,J,B):
    j=json.dumps(J,separators=(',',':'),ensure_ascii=False).encode(); j+=b' '*(-len(j)%4); B+=b'\0'*(-len(B)%4); open(p,'wb').write(b'glTF'+struct.pack('<II',2,28+len(j)+len(B))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(B))+b'BIN\0'+B)
if __name__=='__main__':
    J,B=read(sys.argv[1]); im={i['bufferView']:i for i in J.get('images',[])}
    if len(sys.argv)<4: print(os.path.basename(sys.argv[1]),round(os.path.getsize(sys.argv[1])/1e6,2),'MB',J['asset'],[(i.get('name'),Image.open(io.BytesIO(B[J['bufferViews'][k].get('byteOffset',0):][:J['bufferViews'][k]['byteLength']])).size,J['bufferViews'][k]['byteLength']) for k,i in im.items()],'clips',len(J.get('animations',[]))); sys.exit()
    D=sys.argv[3]; qo=int(sys.argv[4]) if len(sys.argv)>4 else 90; qn=int(sys.argv[5]) if len(sys.argv)>5 else 0; new=b''
    for k,v in enumerate(J['bufferViews']):
        a=v.get('byteOffset',0); d=B[a:a+v['byteLength']]
        if k in im:
            n=im[k]['name']; size=Image.open(io.BytesIO(d)).size; s,q=n.rsplit('_',1)
            if q=='ORM' : r,m=[Image.open('%s/%s_%s.jpg'%(D,s,x)).convert('L') for x in('Roughness','Metalness')]; I=Image.merge('RGB',(Image.new('L',r.size,255),r,m)); sv=dict(quality=qo,subsampling=0)
            else: I=Image.open('%s/%s_%s.jpg'%(D,s,q)); sv=dict(quality=qn,subsampling=0) if qn and q=='Normal' else None
            if I.size!=size: I=I.resize(size,Image.LANCZOS); sv=sv or dict(quality=91,subsampling=0)
            if sv: f=io.BytesIO(); I.save(f,'JPEG',optimize=True,**sv); d=f.getvalue()
            else: d=open('%s/%s_%s.jpg'%(D,s,q),'rb').read()
        new+=b'\0'*(-len(new)%4); v['byteOffset']=len(new); v['byteLength']=len(d); new+=d
    J['buffers'][0]['byteLength']=len(new); write(sys.argv[2],J,new); print(os.path.basename(sys.argv[2]),round(os.path.getsize(sys.argv[2])/1e6,2),'MB')
