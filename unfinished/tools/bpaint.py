"""bpaint.py SET : hit_SET.npz -> Color (green and camouflage), Normal, Roughness, Metalness of the light Buk, 2048. All patterns are own work and evaluated in 3D, so seams stay invisible.
Paint: plain Soviet protective olive with black rubber skirts and flaps, as on the machine shown at Zhukovsky in 2005; the antenna dome is grey as on the museum machine in Vinnytsia (grey measured against the white hull numbers); wear and dust were judged by eye."""
import sys,os,time,math,numpy as np
from scipy import ndimage as nd
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SET=sys.argv[1]; _=0; import sys as _s; _s.path.insert(0,'WORK/src/buk'); from var import W,PFX,NAME,OUTD,VAR,SH as VSH; OUT=os.environ.get('OUT',W+'tex/'); os.makedirs(OUT,exist_ok=True); t0=time.time(); say=lambda *a:print(SET,*a,round(time.time()-t0,1),flush=True)
Z=np.load(W+f'hit_{SET}.npz'); I=Z['I']; R_=int(Z['R']); BASE=2048; K=R_//BASE; NM=[str(x) for x in Z['names']]; MT=[str(x) for x in Z['mats']]; P=Z['pos'].astype('f4'); N=Z['nrm'].astype('f4'); GN=Z['gn'].astype('f4'); mat=Z['mat']; ao=Z['ao'].astype('f4'); ed=Z['ed'].astype('f4'); oid=Z['oid']; n_=len(I)
oi=lambda *k:np.isin(oid,[NM.index(x) for x in k if x in NM]); isM=lambda *k:np.isin(mat,[MT.index(x) for x in k])
# ---- places in the travel pose: shift of every part to vehicle coordinates (source axes, turret axes for the turret set)
SH={'Post':(-1.365,-.020,1.155),'Wheel':(0,0,.322),'Idler':(0,0,.645),'Sprocket':(0,0,.645),'Launcher':(3.440,0,2.540),'Missile':(3.4,0,3.33),'Mast':(4.205,0,2.985),'Lift_0':(2.6,0,2.4),'Lift_1':(2.6,0,2.5),'Lift_2':(2.6,0,2.6),'Link':(0,0,.10),'Roller':(0,0,.9)}
for _k in('Launcher','Missile','Mast','Lift_0','Lift_1','Lift_2'): SH[_k]=tuple(p+q for p,q in zip(SH[_k],VSH))
KUP=VAR.startswith('kup'); M3=VAR=='m3'
if M3: SH.update({'Post':(-1.365,-.020,1.155),'Launcher':(3.277,0,2.539),'Missile':(3.665,0,3.307),'Mast':(3.075,1.030,2.862),'Lift_0':(2.340,0,2.110),'Lift_1':(1.4,0,2.4)})
if KUP: SH={'Wheel':(0,0,.322),'Idler':(0,0,.645),'Sprocket':(0,0,.645),'Link':(0,0,.10),'Roller':(0,0,.9),'Post':(0,0,0),'Array':(-.491,0,2.764),'Top':(-4.7,0,2.4),'LegU':(-2.1,0,2.8),'LegL':(-.1,0,2.67),'CylB':(-1.4,0,2.8),'CylR':(-1.,0,2.9),'Lid_1':(1.845,1.572,1.694),'Lid_2':(3.28,1.552,1.952),'Lid_3':(1.83,1.369,2.403),'Rod_0':(1.3,1.185,2.66),'Wire_0':(1.3,1.185,2.66)}
TOR=VAR in('tor','tor2')
if TOR: SH={'Wheel':(0,0,.322),'Idler':(0,0,.688),'Sprocket':(0,0,.668),'Link':(0,0,.10),'Roller':(0,0,.9),'Radar':(-1.85,0,2.94),'Column':(1.82,0,3.27),'Search':(1.77,0,3.688),'Lid_1':(-.531,0,3.476),'Lid_2':(.541,0,3.476)}
S_=np.zeros((len(NM),3),'f4')
for i,n in enumerate(NM): S_[i]=SH.get(n,(0,0,0))
Q=P+S_[oid]
if KUP:      # the mast lies on the road: its own upright axis points to the rear
    ms=oi('Mast_0','Mast_1','Mast_2','Mast_3'); P[ms]=np.stack([P[ms][:,2]-2.,P[ms][:,1]+1.185,2.58-P[ms][:,0]],1); N[ms]=np.stack([N[ms][:,2],N[ms][:,1],-N[ms][:,0]],1); GN[ms]=np.stack([GN[ms][:,2],GN[ms][:,1],-GN[ms][:,0]],1); Q[ms]=P[ms]
X,Y,ZZ=Q.T
# ---- one representative per finished pixel carries the noise
cell=(I//R_//K)*BASE+(I%R_)//K; u,rep,inv=np.unique(cell,return_index=True,return_inverse=True); PN=(P[rep]+oid[rep][:,None].astype('f4')*np.array([3.71,1.93,2.57],'f4')).astype('f4'); say('texels',n_,'pixels',len(u))
rs=np.random.RandomState(7); GR=[]
for i in range(4): g=rs.rand(32,32,32).astype('f4'); g=nd.zoom(np.pad(g,4,mode='wrap'),4,order=3)[16:144,16:144,16:144]; GR.append(((g-g.mean())/g.std()).astype('f4'))
def low(f,seed=0,o=1,gain=.55,p=None):
    p=PN if p is None else p; f=np.broadcast_to(np.asarray(f,'f4'),(3,)); r=np.zeros(len(p),'f4'); a=1; s=0
    for i in range(o): c=[(p[:,j]*f[j]*2**i*4+13.7*(seed+1)*(j+1)+31.1*i)%128 for j in range(3)]; r+=a*nd.map_coordinates(GR[(seed+i)%4],c,order=1,mode='grid-wrap',prefilter=False); s+=a*a; a*=gain
    return np.clip(.5+.17*r/math.sqrt(s),0,1)
noi=lambda *a,**k:low(*a,**k)[inv]
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); lin=lambda *c:np.array([((v/255+.055)/1.055)**2.4 if v>10 else v/255/12.92 for v in c],'f4')
def smooth(a,s):
    """soften per pixel values inside the islands"""
    im=np.zeros(BASE*BASE,'f4'); w=im.copy(); im[u]=a[rep]; w[u]=1; f=lambda q:nd.gaussian_filter(q.reshape(BASE,BASE),s).ravel(); return (f(im)/np.maximum(f(w),1e-3))[u][inv]
aoL,aoM,aoS=[1-smooth(ao[:,i],s) for i,s in((0,1.2),(1,.9),(2,.6))]; cvx=smooth(ed[:,0],.45); ccv=smooth(ed[:,1],.45)
up=np.clip(N[:,2],0,1); dn=np.clip(-N[:,2],0,1); vert=1-np.abs(N[:,2])
ribs=oi('Array')&isM('paint')&(np.abs(GN[:,2])>.8)&KUP      # fine ribs of the antenna face: every rib is an edge, wear there would read as rust
slat=(oi('Search')&isM('paint')&(ZZ>4.985)) if VAR=='tor2' else np.zeros(len(oid),bool); ribs=ribs|slat      # upright slats of the small upper antenna of the Tor-M2: same reason
n1=noi(1.1,0,3); n2=noi(3.2,1,5); n3=noi(9,2,4); nf=noi(38,3,3); hz=ZZ+.042
run=oi('Wheel','Idler','Sprocket','Link','Roller'); lowz=np.where(run,.80,1-ss(.45,1.55,hz)); C=np.zeros((n_,3),'f4'); R=np.full(n_,.62,'f4'); M=np.zeros(n_,'f4'); H=np.zeros(n_,'f4')
def mix(C,col,a): return C*(1-a[:,None])+(col if col.ndim==2 else col[None])*a[:,None]
# ---- which paint lies where
GREEN=lin(83,87,51); DOME=lin(145,152,161); MISG=lin(47,84,48); NOSE=lin(216,215,208); CAM=dict(g=lin(78,90,64),l=lin(152,151,134),d=lin(60,62,64)); DOMEG=lin(84,98,74); RUB=lin(46,47,49)
if VAR!='m1': DOME=lin(106,104,68)      # flat cover: olive like the rest, a little yellower and glossier (photos of the vehicles 821 and of 2015)
if M3: DOME=lin(114,108,61); MISG=lin(84,101,95)      # measured on the photos of 2018 against the hull paint in the same light: yellowish glossy covers, cool grey-green containers
if KUP: DOME=lin(154,159,155); RUB=lin(62,62,60)      # light grey boxes on the back of the antenna, sun-bleached rubber skirts (photos)
if VAR=='tor2': SH.update(Lid_1=(0,-.704,3.474),Lid_2=(0,.704,3.474))
if TOR: DOME=lin(103,97,58); RUB=lin(66,66,64)      # yellowish glossy cover of the panel radar, sun-bleached skirts (photos 2005 and 2008)
if VAR=='tor2': DOME=(np.asarray(GREEN)*.78+np.asarray(DOME)*.22)*1.04      # covers and domes of the M2 carry nearly the vehicle's own green, a little warmer and glossier (videos 2022, photo of the moving vehicle)
paint=isM('paint','tread'); dome=isM('array'); mis=isM('orange'); nose=isM('cream')&(not KUP)&(not TOR); painted=paint|dome|mis|nose
skirt=oi('Hull')&paint&(np.abs(Y)>1.600)&(hz>.905)&(hz<1.165)&(X>-1.40)&(X<(6.20 if M3 else 5.75)); flap=oi('Hull')&paint&(X<-1.352)&(np.abs(Y)>1.075)&(np.abs(Y)<1.655)&(hz<1.145)&(hz>.70); soft_=skirt|flap
if KUP: soft_=oi('Hull')&isM('hose')&(np.abs(Y)>1.585)&(hz>.70)&(hz<1.17); painted=painted|soft_; skirt=flap=np.zeros(n_,bool)
if TOR: soft_=oi('Hull')&isM('rubber')&(np.abs(Y)>1.585)&(hz>.62)&(hz<1.20); painted=painted|soft_; skirt=flap=np.zeros(n_,bool)
def camo():
    """crisp flowing patches in three tones, taller than wide, as on the machine of 2010: own pattern of the same kind, size and share (about half green, a third light, a fifth dark)"""
    p=Q[rep].copy(); s=(SET=='turret'); p=p@np.array([[.94,.0,.34],[0,1,0],[-.26,0,.97]],'f4').T; a=low((1.30,1.05,.55),1,2,.26,p+(17.3 if s else 6.1)); b=low((1.40,1.10,.55),2,2,.26,p*1.05+(9.9 if s else 2.9)); w=paint[rep]&~oi('Wheel','Idler','Sprocket','Roller')[rep]
    ta=np.quantile(a[w],.67); c=np.zeros(len(rep),'u1'); c[a>ta]=1; k=w&(c==0); c[(b>np.quantile(b[k],1-.20/.67))&(c==0)]=2; return c[inv]
def coat(base,var,out):
    """wear on top of a coat of paint; base = colour per texel"""
    c=base*(1+(n1-.5)*.26+(n3-.5)*.12)[:,None]; rv=np.where(ribs,.55,1.); c=mix(c,base*1.16+.004,ss(.52,.80,noi(1.7,2,3))*.40*var*rv); c=mix(c,base*.80,ss(.55,.85,noi(2.3,3,4))*.42*var*rv); c=mix(c,base*1.10+.010,up*.30)
    clean=np.where(oi('Missile'),.55 if M3 else .35,np.where(dome,.60,np.where(ribs,.06,1.))); g=ss(.50,.80,n2+.05*(1-aoL)); c=mix(c,lin(52,50,38),g*(.12+.08*up)*clean)
    d=np.clip(up*(.10+.17*ss(.25,.80,n2)+.08*ss(.35,.7,n3))+lowz*(.26+.55*n2)*(.55+.45*up)+.20*ss(.45,.85,1-aoM)*ss(.35,.7,n3),0,.80)*clean; c=mix(c,lin(143,127,101),d*.72)
    st=noi((17,17,.55),1,2); sr=ss(.60,.80,st)*ss(.42,.62,noi((2.2,2.2,1.6),0,2))*vert; c=mix(c,lin(112,100,78),sr*.26*clean); c=mix(c,base*1.25+.012,ss(.66,.84,noi((34,34,.9),2,2))*vert*.16)
    cr=np.clip(ccv*1.25,0,1)*.62+np.clip(1-aoS,0,1)*.45; c=mix(c,np.where(ribs[:,None],lin(37,39,27)[None],lin(40,38,29)[None]),np.clip(cr*(.50+.8*n3)*np.where(slat,.40,1),0,.78)); c=mix(c,lin(58,52,40),np.clip((1-aoL)*.55*(.6+.8*n3),0,.5)*clean)
    edge=np.clip(cvx*2.3-.16,0,1); rub=edge*(.40+.60*ss(.42,.62,noi(.95,3,3)))*ss(.28,.6,nf); c=mix(c,base*1.55+.030,np.clip(rub*.62,0,.55)*np.where(soft_,.25,np.where(ribs,.45,1)))
    q=noi(26,1,5)*.62+.30*edge+.10*ss(.45,.65,n1)*edge; ch=ss(.640,.672,q)*ss(.12,.35,edge)*np.where(soft_|oi('Missile')|dome,0,np.where(ribs,0,1)); rc=ss(.44,.58,noi(6,3,3)); col=lin(58,52,46)[None]*(1-rc[:,None])+lin(104,70,48)[None]*rc[:,None]; c=mix(c,col*(.7+.6*nf[:,None]),ch*.85)
    sc=np.abs(noi((1.6,1.6,9),0,1)-.5); sc=(1-ss(.0008,.0024,sc))*ss(.60,.72,noi(1.9,2,2))*np.where(soft_|dome,0,1); c=mix(c,base*1.5+.02,sc*.35); out.update(d=d,g=g,ch=ch,rub=rub); return c
hot=oi('Hull')&(Y<-1.45)&(X>2.75)&(hz<1.80)&(not KUP)&(not M3)&(not TOR); hw=np.where(hot,ss(2.75,3.15,X)*(1-ss(5.0,5.5,X))*(.55+.45*ss(1.75,1.10,hz)),0)*ss(.30,.62,noi(3.1,2,4))      # brown dust round the outlet grille on the left (photos 2010)
base=np.zeros((n_,3),'f4'); base[paint]=GREEN; sight=oi('Turret')&paint&((X>-2.66)&(X<-1.93)&(Y>-.30)&(Y<.40)&(ZZ>3.14) if VAR=='m1' else (X>-3.36)&(X<-2.72)&(np.abs(Y)<.30)&(ZZ>3.49)&(ZZ<4.15) if M3 else (X>-2.66)&(X<-1.88)&(np.abs(Y)<.37)&(ZZ>3.24)); sight=sight&(not TOR); base[sight]=lin(66,70,42) if not KUP else 0; front=oi('Top')&paint&(GN[:,2]<-.8)&KUP; base[front]=lin(93,96,75); base[soft_]=RUB; base[dome]=DOME; base[mis]=MISG; base[nose]=NOSE; o={}; cg=coat(base,np.where(dome,.80,np.where(nose|mis,.45,1.)),o); cg=mix(cg,lin(112,92,64),hw*.22); C[painted]=cg[painted]
CAMO=os.environ.get('CAMO')=='1'      # the three-tone version is not part of the delivery any more
if CAMO: c3=camo(); b2=base.copy(); k=paint; b2[k]=np.array([CAM['g'],CAM['l'],CAM['d']])[c3[k]]; b2[dome]=DOMEG; b2[sight]=lin(47,51,47); inner=oi('Wheel','Idler','Sprocket','Roller'); b2[inner&paint]=CAM['g']; cc=coat(b2,np.where(dome|nose|mis,.45,1.),{}); cc=mix(cc,lin(126,97,72),hw*ss(1.62,1.18,hz)*.50); wd_=oi('Wheel','Idler')*(.34+.34*ss(.30,.62,n2)); cc=mix(cc,lin(122,99,76),(wd_*inner).astype('f4'))
else: cc=cg
say('coats')
R[painted]=np.clip(.58+.22*o['d']+.10*o['g']+(n3-.5)*.14+(nf-.5)*.08-o['rub']*.10,.3,.95)[painted]; R[dome]=np.clip(R[dome]+(.04 if VAR=='m1' else -.13),0,1); R[mis|nose]-=.12; R[dome]=np.clip(R[dome]-(.08 if M3 else 0),0,1); R[soft_]=np.clip(R[soft_]+.08,0,.95); M[painted]=(o['ch']*.35)[painted]
def setm(sel,col,rough,metal=0,dust=.35,wear=0.,wc=(150,150,150),dc=(132,116,90),var=.4):
    if not sel.any(): return
    c=lin(*col)[None]*(1+(n3[sel]-.5)*var+(n1[sel]-.5)*var*.6)[:,None]; d=np.clip((ss(.40,.75,n2[sel])*.8+(1-aoL[sel])*.45+lowz[sel]*.45+up[sel]*.30)*dust,0,.85)[:,None]; c=c*(1-d)+lin(*dc)[None]*d; w=np.clip(np.clip(cvx[sel]*2-.1,0,1)*ss(.40,.6,nf[sel])*wear,0,1)[:,None]; c=c*(1-w)+lin(*wc)[None]*w
    c*=(1-.55*np.clip(ccv[sel]*1.2,0,1))[:,None]; C[sel]=c; R[sel]=np.clip(rough+(n3[sel]-.5)*.22+d[:,0]*.30,.05,1); M[sel]=metal*(1-d[:,0]*.85)
setm(isM('dark'),(34,34,30),.80,0,.25,.15,(90,86,72)); setm(isM('black','grille'),(26,27,28),.55,0,.14,.35,(84,84,82)); setm(isM('mesh'),(30,31,29),.72,0,.22,.35,(92,90,80)); setm(isM('hose'),(24,24,25),.52,0,.12); setm(isM('soot'),(24,22,20),.90,0,.05); setm(isM('rubber')&~soft_,(41,41,43),.74,0,.40,.20,(78,76,72)); setm(isM('strap'),(158,158,154),.36,.85,.06,.2,(206,206,204)); setm(isM('glass'),(24,34,38),.12,0,.08,var=.1); setm(isM('lamp_r'),(140,20,20),.24,0,.10,var=.15); setm(isM('lamp_c'),(196,198,196),.16,0,.08,var=.1); setm(isM('white'),(212,212,206),.45,0,.12); setm(isM('red'),(150,34,28),.45,0,.15); setm(isM('chrome'),(176,180,186),.16,.95,.03)
if M3: setm(isM('red')&oi('Missile'),(163,35,43),.46,0,.20,.12,(196,110,104),var=.18)
setm(isM('yellow'),(196,136,34),.45,0,.20,.35,(120,112,96)); setm(isM('rust'),(92,64,47),.86,0,.16,var=.9)
if KUP: setm(isM('dark')&oi('Array')&(GN[:,2]<-.8),(44,46,31),.82,0,.02,var=.22)      # the plate behind the ribs: dark olive, no dust blotches
if KUP or TOR: setm(isM('cream'),(200,195,180),.48,0,.30,.25,(150,146,134)); setm(isM('white'),(184,183,177),.55,0,.30); setm(isM('soot'),(35,34,31),.86,0,.10,.20,(96,92,80),var=.6)
gr=isM('mesh')&oi('Hull')&(GN[:,2]>.7)      # wire net over the engine deck: the photo from the rear right shows light wires over a dark opening, about 48 mm from knot to knot
wd=lambda t:np.abs((t/.048)%1-.5)*.048/math.sqrt(2); wr=np.where(gr,1-ss(.0026,.0052,.5*.048/math.sqrt(2)-np.maximum(wd(X+Y),wd(X-Y))),0); C[:]=mix(C,(lin(98,101,66)*(.85+.35*n3[:,None])).astype('f4'),wr*.92); R[:]=np.where(gr,.62+.2*(1-wr),R)
tb=isM('soot')&oi('Missile'); r_=np.hypot(P[:,1],P[:,2]); setm(tb,(172,162,134),.80,0,.10); C[:]=np.where(tb[:,None],C*(.10+.90*ss(.02,.17,r_))[:,None],C)      # inside of the tails: pale paint at the rim, dark further in (photo from the front, 2010)
steel=isM('steel'); setm(steel,(112,108,100),.48,.70,.22,.5,(176,172,164))
fin=steel&oi('Missile'); setm(fin,(88,92,84) if VAR=='m1' else (112,114,108),.50,.35,.06,.4,(140,142,134) if VAR=='m1' else (160,162,156))
lk=oi('Link')&steel; setm(lk,(72,65,57),.60,.55,.62,.55,(146,138,126),(118,100,78)); w=np.where(lk,ss(.0235,.0292,P[:,2])*ss(.30,.60,nf)*.75+ss(-.085,-.120,P[:,2])*.55,0); C[:]=mix(C,lin(150,144,134),np.clip(w,0,.8)); R[:]=np.where(lk,R-.18*w,R); M[:]=np.where(lk,np.maximum(M,.75*w),M)
sp=oi('Sprocket')&steel; r_=np.hypot(P[:,0],P[:,2]); w=np.where(sp,ss(.268,.305,r_)*.7,0); C[:]=mix(C,lin(154,149,140),w*.75); R[:]-=.12*w
# ---- label on the right side of the antenna dome: the heading can be read on the photos, the small lines cannot and stay illegible here too
def label(C):
    s=oi('Turret')&dome&(Y>1.0)&(X>-3.385)&(X<-3.055)&(ZZ>2.215)&(ZZ<2.475)
    if not s.any(): return C
    q=8; im=Image.new('L',(330*q//4,260*q//4),0); d=ImageDraw.Draw(im); f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',int(17*q/4)); w=d.textlength('ВНИМАНИЕ',font=f); a=im.size[0]; d.text((a*.24,a*.018),'ВНИМАНИЕ',font=f,fill=235); rg=np.random.RandomState(3); lh=a*.0735
    L=[(0,.25,.66,.22),(0,.24,.36,.04,.30),(.0,.05,.15),(.03,.22,.22,.06,.16),(.03,.10,.22,.22,.05,.14),(0,.26,.10,.36,.04,.10),(0,.28,.34,.07,.22),(0,.26,.04,.30,.33),(0,.36)]
    L=[(0,.16,.40,.22),(0,.22,.32,.03,.32),(0,.03,.14),(.04,.20,.20,.05,.14),(.04,.12,.20,.20,.05,.12),(0,.26,.09,.32,.04,.08),(0,.27,.30,.06,.22),(0,.25,.03,.27,.30),(0,.34)]
    for i,l in enumerate(L):
        x=a*(.02+l[0]); y=a*.105+i*lh
        for wd in l[1:]:
            e=x+wd*a*.92
            while x<e-2: ww=rg.uniform(.011,.019)*a; d.rectangle((x,y,x+ww*.62,y+lh*.60),fill=int(rg.uniform(120,215))); x+=ww
            x+=a*.022
    im=np.asarray(im.filter(ImageFilter.GaussianBlur(q*.16)),'f4')/255; j=np.flatnonzero(s); px=(-3.055-X[j])/.33*im.shape[1]; py=(2.475-ZZ[j])/.26*im.shape[0]; v=nd.map_coordinates(im,[py,px],order=1,mode='constant'); C[j]=mix(C[j],lin(226,226,220),v*.88); return C
CC=C.copy()
if CAMO: CC[painted]=cc[painted]; ty=(isM('rubber')&oi('Wheel')).astype('f4'); CC=mix(CC,lin(117,95,73),ty*(.40+.34*ss(.30,.65,n2))); CC=mix(CC,lin(112,88,66),(oi('Link')*(.20+.22*ss(.35,.65,n1))).astype('f4'))      # brown dust of the test ground on tyres and shoes (photos 2010)
LABEL=VAR=='m1' and SET=='turret' and DOME.mean()<.2      # the grey domes on the photos carry no label
if LABEL:
    dk=C.copy(); s=oi('Turret')&dome; C=label(C) if DOME.mean()<.2 else C; CC=label(CC)
    if DOME.mean()>=.2:      # dark letters on the light grey dome
        a=np.zeros((n_,3),'f4'); a=label(a); v=np.clip(a.mean(1)/.72,0,1); C=mix(C,lin(38,40,44),v*.80)
if TOR and SET=='turret':      # the shallow bulge of the panel radar is always seen on the photos: brighter from the sky above, darker below. Even game light loses that, so a little of it is painted
    cap=oi('Radar')&dome&(N[:,0]<-.9)&(X<(-2.0995 if VAR=='tor2' else -2.1845))&(Y*Y+(ZZ-3.0)**2<.745**2); t_=(ZZ-3.0)/.745; C*=np.where(cap,1+np.where(t_>0,.12,.18)*t_,1)[:,None]; say(f'bulge texels {cap.sum()}')
occ=np.clip(.30+.70*(aoL*.55+aoM*.45),.34,1)*np.clip(.62+.38*aoS,.5,1); C*=occ[:,None]; CC*=occ[:,None]; C=np.clip(C,.004,.92); CC=np.clip(CC,.004,.92); R=np.clip(R,.08,.98); M=np.clip(M,0,1); say('painted')
# ---- pictures: mean over the texels of a pixel, neighbours fill the space between the islands
cnt=np.bincount(cell,minlength=BASE*BASE).astype('f4'); msk=(cnt>0).reshape(BASE,BASE); idx=nd.distance_transform_edt(~msk,return_distances=False,return_indices=True).astype('i4')
def im(a): a=a.reshape(n_,-1); o=np.stack([np.bincount(cell,weights=a[:,i],minlength=BASE*BASE) for i in range(a.shape[1])],-1)/np.maximum(cnt,1)[:,None]; o=o.reshape(BASE,BASE,-1); return o[idx[0],idx[1]]
srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.power(np.maximum(x,1e-6),1/2.4)-.055)
def save(a,fn,q=92): a=(np.clip(a,0,1)*255+.5).astype('u1')[::-1]; a=a[...,0] if a.shape[-1]==1 else a; Image.fromarray(a).save(OUT+fn,quality=q,subsampling=0 if 'Normal' in fn else 2)
save(srgb(im(C)),f'Buk_{SET}_Color.jpg',93); save(srgb(im(CC)),f'Buk_{SET}_camo_Color.jpg',93) if CAMO else None; save(im(R),f'Buk_{SET}_Roughness.jpg',90); save(im(M),f'Buk_{SET}_Metalness.jpg',90)
T=Z['tan'].astype('f4'); T=im(T); T[...,2]=np.maximum(T[...,2],.05); T/=np.linalg.norm(T,axis=2,keepdims=True); save(T*.5+.5,f'Buk_{SET}_Normal.jpg',94); say('written; mean paint sRGB',(srgb(C[paint][::37]).mean(0)*255).astype(int))
