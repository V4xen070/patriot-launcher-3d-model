"""ajax_paint.py : paints both texture sets of the Nike Ajax launcher from the baked helper maps"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; import ajax_bake as BK
MATS=BK.MATS; OUT='/root/work/out/tex2k'
BASE=dict(white=(226,226,220),gray=(126,132,129),bgray=(138,142,142),steel=(118,116,112),dark=(34,33,32),black=(30,30,30),rubber=(34,33,31),rust=(88,56,38),glass=(92,92,90),plate=(196,194,186),chrome=(176,176,174))
ROU=dict(white=.42,gray=.58,bgray=.55,steel=.45,dark=.8,black=.5,rubber=.75,rust=.85,glass=.25,plate=.5,chrome=.16); MET=dict(steel=.75,chrome=1.0)
def text(P,R):
    """black U.S. ARMY in the four quarters, reads left to right for each viewer"""
    F=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',220); s='U.S. ARMY'; bb=F.getbbox(s); im=Image.new('L',(bb[2]-bb[0]+8,bb[3]-bb[1]+8),0); ImageDraw.Draw(im).text((4-bb[0],4-bb[1]),s,font=F,fill=255); T=np.asarray(im).astype(np.float32)/255; H,W=T.shape
    d=P[...,1]+8.071; x=P[...,0]; z=P[...,2]-1.733; a=np.arctan2(x,z); r=np.hypot(x,z); m=np.zeros(d.shape,np.float32); L,h,c=.62,.100,2.845
    for k in range(4):
        a0=np.pi/4+k*np.pi/2; e=(a-a0+np.pi)%(2*np.pi)-np.pi; left=k in(0,1); u=((d-c) if left else (c-d))/L+.5; v=(e if left else -e)*r/h+.5; q=(np.abs(u-.5)<.5)&(np.abs(v-.5)<.5)&(np.abs(r-.1525)<.004); m[q]=np.maximum(m[q],map_coordinates(T,[v[q]*(H-1),u[q]*(W-1)],order=1))
    return m
def marks(X):
    """lettering, dirt in the sheet joints and soot at the tail of the booster"""
    P,ids,n1,n2=X['P'],X['ids'],X['n1'],X['n2']; w=ids['white']; T=text(P,None)*w; T=T*(1-.55*step(noise(P,40,12,3),.68,.80)); C=mix(X['C'],lin((30,30,32)),T*.94); d=P[...,1]+8.071
    for q in(.37,.70,2.30,3.23): C=np.where((w&(np.abs(d-q)<.006))[...,None],mix(C,lin((96,90,80)),.45*np.exp(-((d-q)/.0028)**2)),C)
    soot=ids['bgray']*step(d,10.05,10.42); C=mix(C,lin((58,55,52)),soot*.55*step(n2+.3*n1,.35,.8)); X['C']=np.where(w[...,None],mix(C,lin((150,136,112)),step(noise(P,3.2,13,4,st=(1,.35,1)),.60,.78)*.22),C)
def paint(k):
    m='Missile' in k; weather('/root/work/out/bake_%s.npz'%k,MATS,BASE,ROU,MET,k,OUT,rust=.12 if m else 1.0,extra=marks if m else None)
if __name__=='__main__':
    for k in(sys.argv[1:] if sys.argv[0].endswith('paint.py') and len(sys.argv)>1 else BK.SETS): paint(k)
