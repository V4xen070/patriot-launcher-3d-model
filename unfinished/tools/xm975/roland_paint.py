"""roland_paint.py : paints the three texture sets of the XM975 Roland from the baked helper maps. Green of a US test vehicle, grey containers with thin red bands, worn dusty running gear. No lettering: none is legible on the pictures"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; from skin import wear, turning; import roland_bake as BK
MATS=BK.MATS; OUT='/root/work/out/tex2k'
BASE=dict(green=(84,88,66),tube=(166,168,162),band=(150,58,40),steel=(124,120,114),black=(34,34,32),rubber=(40,39,37),glass=(58,66,68),lamp=(206,204,194),red=(120,22,18),canvas=(116,110,84),radome=(94,99,78),track=(88,78,66),pad=(46,45,43),missile=(90,88,66))
ROU=dict(green=.57,tube=.42,band=.55,steel=.42,black=.6,rubber=.82,glass=.14,lamp=.18,red=.25,canvas=.92,radome=.70,track=.62,pad=.86,missile=.5); MET=dict(steel=.75,track=.55,tube=.16)
MUD=(114,103,80)
def tread(X,z0):
    """horizontal plates where the crew walks: greasy dark patches, paint polished by boots"""
    P,g=X['P'],X['ids']['green']; q=g*X['up']*(P[...,2]>z0)*(np.abs(P[...,0])<3); a=step(noise(P,2.1,63,4),.52,.66)*step(X['n3'],.25,.70); X['C']=mix(X['C'],lin((50,50,38)),q*a*.42); X['R']=X['R']-q*a*.12
def hull(X):
    """brown road dust on the lower half, splashes behind the tracks, soot at the exhaust, trodden engine deck"""
    P,ids=X['P'],X['ids']; z=P[...,2]; g=ids['green']|ids['steel']; low=1-step(z+.22*(X['n1']-.5),.70,1.55); f=noise(P,17,81,3); s=step(X['n3']*.45+f*.40+X['n2']*.20,.44,.66); X['C']=np.where(g[...,None],mix(X['C'],lin(MUD),low*(.16+.30*s)),X['C']); X['R']=np.where(g,X['R']+low*(.06+.12*s),X['R'])      # a film that thickens downwards, with small splashes, no big fields that would read as camouflage
    soot=np.exp(-((np.abs(P[...,0])-1.545)/.14)**2-((z-1.64)/.16)**2)*(1-step(P[...,1],-.72,-.40))*step(P[...,1],-1.25,-.72); X['C']=np.where(ids['green'][...,None],mix(X['C'],lin((36,34,30)),soot*.72),X['C']); tread(X,1.2)
def run(X):
    """dust in the recesses, rims rubbed by the track, bright wear on the shoes"""
    P,ids=X['P'],X['ids']; s=step(X['n2'],.35,.65); g=ids['green']|ids['steel']; X['C']=np.where(g[...,None],mix(X['C'],lin(MUD),.22+.40*X['conc']*s),X['C'])
    X['C']=np.where((ids['rubber']|ids['pad'])[...,None],mix(X['C'],lin((118,108,92)),.20+.30*s*step(noise(P,30,41,2),.45,.7)),X['C'])
    t=ids['track']; X['C']=np.where(t[...,None],mix(X['C'],lin((120,96,72)),.25+.45*X['conc']),X['C']); e=step(X['ed']*(.4+1.2*X['n2']),.08,.26)*t; X['C']=mix(X['C'],lin((150,146,138)),e*.6); X['M']=np.maximum(X['M'],e*.8); X['R']=np.where(t,X['R']-e*.18+.15*X['conc'],X['R'])
    turning(X)
def turret(X):
    """run marks across the grey containers, paint worn off below the clamps; soot in the rear of the containers; trodden roof"""
    P,ids=X['P'],X['ids']; t=ids['tube']; X['C']=np.where(t[...,None],mix(X['C'],lin((92,86,74)),step(noise(P,7,51,4,st=(1,.25,1)),.50,.68)*.36),X['C']); pat=t*step(noise(P,4.2,52,3),.56,.62)*step(X['n2'],.30,.55); X['C']=mix(X['C'],lin((182,180,166)),pat*.30); X['R']=np.where(t,X['R']+.16*step(noise(P,7,51,4,st=(1,.25,1)),.50,.68),X['R']); tread(X,2.1)
EX=dict(XM975_Hull=hull,XM975_Turret=turret,XM975_Run=run)
GREEN=dict(dust=(138,124,98),chip=(84,68,54),cool=None,dark=(45,41,32),pale=(142,134,108),rusty=(98,70,48),rub=(161,159,148),corner=(38,33,25))
def paint(k): r=k.endswith('Run'); wear('/root/work/out/bake_%s.npz'%k,MATS,BASE,ROU,MET,k,OUT,painted=('green','tube','radome','band','missile'),seed=3,extra=EX[k],wave=0 if r else .0032,low=(-1,-2) if r else (1.15,.35),run=.35 if r else 1.,**GREEN)
if __name__=='__main__':
    for k in sys.argv[1:]: paint('XM975_'+k)
