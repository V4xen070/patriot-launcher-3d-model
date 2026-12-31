"""m109_paint.py : paints the three texture sets of the M109A6 from the baked helper maps. Desert tan of the US vehicles on the DVIDS photos, soot on the muzzle brake and behind the exhaust, worn dusty running gear. No lettering"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; import m109_bake as BK
MATS=BK.MATS; OUT='/root/work/out/tex2k'
BASE=dict(green=(186,162,122),tube=(172,172,162),band=(150,58,40),steel=(120,114,104),black=(36,35,33),rubber=(42,40,37),glass=(52,60,62),lamp=(210,208,198),red=(120,22,18),canvas=(112,98,72),radome=(150,132,100),track=(88,78,66),pad=(48,46,43),bare=(112,111,104))
ROU=dict(green=.62,tube=.48,band=.55,steel=.42,black=.6,rubber=.82,glass=.14,lamp=.18,red=.25,canvas=.92,radome=.70,track=.62,pad=.86,bare=.55); MET=dict(steel=.75,track=.55,bare=.35)
MUD=(164,148,120)
def hull(X):
    """more dust and dried splashes low on the hull, soot behind the exhaust, darker joints"""
    P,ids=X['P'],X['ids']; z=P[...,2]; low=1-step(z,.75,1.55); g=ids['green']|ids['steel']; s=step(X['n2']*.55+noise(P,22,31,3)*.45,.42,.66)
    X['C']=np.where(g[...,None],mix(X['C'],lin(MUD),low*(.16+.44*s)),X['C']); X['R']=np.where(g,X['R']+low*.10,X['R'])
    soot=np.exp(-((P[...,0]+1.42)/.12)**2-((z-1.68)/.14)**2)*(1-step(P[...,1],-1.30,-1.10))*step(P[...,1],-1.75,-1.25); X['C']=np.where(ids['green'][...,None],mix(X['C'],lin((62,56,48)),soot*.6),X['C'])
    foot=step(X['N'][...,2],.8,.98)*step(noise(P,2.2,33,3),.55,.75); X['C']=np.where(ids['green'][...,None],mix(X['C'],lin((150,132,102)),foot*.22),X['C'])
def run(X):
    """dust in the recesses, rims rubbed by the track, bright wear on the shoes"""
    P,ids=X['P'],X['ids']; s=step(X['n2'],.35,.65); g=ids['green']|ids['steel']; X['C']=np.where(g[...,None],mix(X['C'],lin(MUD),.22+.40*X['conc']*s),X['C'])
    X['C']=np.where((ids['rubber']|ids['pad'])[...,None],mix(X['C'],lin((118,108,92)),.20+.30*s*step(noise(P,30,41,2),.45,.7)),X['C'])
    t=ids['track']; X['C']=np.where(t[...,None],mix(X['C'],lin((120,96,72)),.25+.45*X['conc']),X['C']); e=step(X['ed']*(.4+1.2*X['n2']),.08,.26)*t; X['C']=mix(X['C'],lin((150,146,138)),e*.6); X['M']=np.maximum(X['M'],e*.8); X['R']=np.where(t,X['R']-e*.18+.15*X['conc'],X['R'])
def turret(X):
    """soot at the slots of the muzzle brake, rain marks on the upright sides"""
    P,ids=X['P'],X['ids']; g=ids['green']; far=step(-P[...,1],5.35,6.05)*(P[...,0]>8); X['C']=np.where(g[...,None],mix(X['C'],lin((66,60,52)),far*(.35+.45*step(noise(P,9,61,3),.35,.7))),X['C'])
    X['C']=np.where(g[...,None],mix(X['C'],lin((136,116,86)),step(noise(P,9,51,3,st=(1,1,.18)),.58,.80)*.28*(1-np.abs(X['N'][...,2]))),X['C'])
EX=dict(M109A6_Hull=hull,M109A6_Turret=turret,M109A6_Run=run); RU=dict(M109A6_Hull=.40,M109A6_Turret=.22,M109A6_Run=.35)
def paint(k): weather('/root/work/out/bake_%s.npz'%k,MATS,BASE,ROU,MET,k,OUT,light=('green',),painted=('green','radome'),rust=RU[k],seed=3,extra=EX[k],chip=(118,112,98),dust=(190,174,142),dustk=.26,dirtk=.46)
if __name__=='__main__':
    for k in sys.argv[1:]: paint('M109A6_'+k)
