"""m109_paint.py : paints the three texture sets of the M109A6 from the baked helper maps. Desert tan of the US vehicles on the DVIDS photos, soot on the muzzle brake and behind the exhaust, worn dusty running gear. No lettering"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; from skin import wear; import m109_bake as BK
MATS=BK.MATS; OUT='/root/work/out/tex2k'
BASE=dict(green=(167,143,109),tube=(172,172,162),band=(150,58,40),steel=(120,114,104),black=(36,35,33),rubber=(42,40,37),glass=(52,60,62),lamp=(210,208,198),red=(120,22,18),canvas=(112,98,72),radome=(142,123,93),track=(88,78,66),pad=(48,46,43),bare=(112,111,104))
ROU=dict(green=.60,tube=.48,band=.55,steel=.42,black=.56,rubber=.82,glass=.14,lamp=.18,red=.25,canvas=.92,radome=.70,track=.62,pad=.86,bare=.55); MET=dict(steel=.75,track=.55,bare=.35)
MUD=(134,110,82)
def hull(X):
    """brown road dust on the lower half, splashes behind the tracks, soot at the exhaust, trodden engine deck"""
    P,ids=X['P'],X['ids']; z=P[...,2]; g=ids['green']|ids['steel']; low=1-step(z,.95,1.95); s=step(X['n2']*.55+X['n3']*.25+X['n1']*.25,.40,.72); X['C']=np.where(g[...,None],mix(X['C'],lin(MUD),low*(.22+.52*s)),X['C']); X['R']=np.where(g,X['R']+low*s*.16,X['R'])
    soot=np.exp(-((P[...,0]+1.42)/.16)**2-((z-1.68)/.20)**2)*(1-step(P[...,1],-1.30,-1.05))*step(P[...,1],-1.85,-1.25); X['C']=np.where(ids['green'][...,None],mix(X['C'],lin((52,46,39)),soot*.72),X['C']); tread(X,1.2)
def run(X):
    """dust in the recesses, rims rubbed by the track, bright wear on the shoes"""
    P,ids=X['P'],X['ids']; s=step(X['n2'],.35,.65); g=ids['green']|ids['steel']; X['C']=np.where(g[...,None],mix(X['C'],lin(MUD),.22+.40*X['conc']*s),X['C'])
    X['C']=np.where((ids['rubber']|ids['pad'])[...,None],mix(X['C'],lin((118,108,92)),.20+.30*s*step(noise(P,30,41,2),.45,.7)),X['C'])
    t=ids['track']; X['C']=np.where(t[...,None],mix(X['C'],lin((120,96,72)),.25+.45*X['conc']),X['C']); e=step(X['ed']*(.4+1.2*X['n2']),.08,.26)*t; X['C']=mix(X['C'],lin((150,146,138)),e*.6); X['M']=np.maximum(X['M'],e*.8); X['R']=np.where(t,X['R']-e*.18+.15*X['conc'],X['R'])
    turning(X)
def turning(X):
    """uneven dirt on wheels, idlers and sprockets: oil thrown from the hub, one side splashed with dried mud, a rubbed place on the tyre. Without it a clean disc looks as if it stood still"""
    P,ids=X['P'],X['ids']; g=ids['green']|ids['steel']; tyre=ids['rubber']; x=P[...,0]
    for i,(c,ro) in enumerate((((0.,.387),.305),((2.534,.568),.205),((-2.771,.595),.25))):
        m=np.abs(x-(1.395+4*i))<.6; y,z=P[...,1]-c[0],P[...,2]-c[1]; r=np.hypot(y,z)/ro; t=np.degrees(np.arctan2(z,y)); D=lambda a:np.abs((t-a+180)%360-180); n=noise(P,26,71+i,3); w=noise(P,9,75+i,3)
        f=noise(P,60,79+i,3); mud=(1-step(D(150)+46*(w-.5),42,78))*step(r+.25*(w-.5),.26,.58)*(.62+.38*step(.6*n+.4*f,.34,.58)); X['C']=np.where((g&m)[...,None],mix(X['C'],lin((72,55,38)),mud*.88),X['C']); X['R']=np.where(g&m,X['R']+mud*.12,X['R'])
        for a,h,r1,k in((28,20,.92,.82),(283,10,.72,.62)): oil=(1-step(D(a)+34*(n-.5)*r+16*(w-.5),h*.2,h*1.7))*step(r,.20,.32)*(1-step(r+.45*(f-.5),r1*.45,r1))*(.5+.5*step(f,.3,.6)); X['C']=np.where((g&m)[...,None],mix(X['C'],lin((42,36,29)),oil*k),X['C']); X['R']=np.where(g&m,X['R']-oil*.14,X['R'])
        rub=(1-step(D(205)+20*(w-.5),18,34)); X['C']=np.where((tyre&m)[...,None],mix(X['C'],lin((146,128,98)),rub*.55),X['C'])
def turret(X):
    """muzzle brake black with soot, as on most photos; greasy and trodden places on the roof"""
    P,ids=X['P'],X['ids']; g=ids['green']; brl=P[...,0]>8.5; y=-P[...,1]; f=noise(P,7,61,4); k=brl*g*step(y+.22*(f-.5),4.66,4.90); X['C']=mix(X['C'],lin((58,53,47))*(.62+.85*X['n2'][...,None]),k*.90); wr=k*step(X['ed'],.010,.09)*step(X['n3']*.6+X['n2']*.4,.35,.6); X['C']=mix(X['C'],lin((118,110,98)),wr*.6); ds=k*step(noise(P,3.1,67,4),.50,.66); X['C']=mix(X['C'],lin((112,98,78)),ds*.38); X['R']=X['R']*(1-k*.8)+k*.8*(.56+.34*(X['n2']-.5)); fade=brl*g*step(y,3.6,4.8)*step(f,.42,.70)*(1-k); X['C']=mix(X['C'],lin((70,62,52)),fade*.45)
    tread(X,2.4)
def tread(X,z0):
    """horizontal plates where the crew walks: greasy dark patches, paint polished by boots"""
    P,g=X['P'],X['ids']['green']; q=g*X['up']*(P[...,2]>z0)*(P[...,0]<5); a=step(noise(P,2.1,63,4),.52,.66)*step(X['n3'],.25,.70); X['C']=mix(X['C'],lin((92,78,58)),q*a*.42); X['R']=X['R']-q*a*.13; b=step(noise(P,3.3,64,3),.60,.72)*step(noise(P,24,65,2),.5,.7); X['C']=mix(X['C'],lin((74,69,57)),q*b*.60); X['R']=X['R']-q*b*.10
EX=dict(M109A6_Hull=hull,M109A6_Turret=turret,M109A6_Run=run)
def paint(k): wear('/root/work/out/bake_%s.npz'%k,MATS,BASE,ROU,MET,k,OUT,painted=('green','radome'),seed=3,extra=EX[k],wave=0 if k.endswith('Run') else .0032,low=(-1,-2) if k.endswith('Run') else (1.75,.45),run=.35 if k.endswith('Run') else 1.)
if __name__=='__main__':
    for k in sys.argv[1:]: paint('M109A6_'+k)
