"""roland_paint.py : paints the three texture sets of the XM975 Roland from the baked helper maps. Green of a US test vehicle, grey containers with thin red bands, worn dusty running gear. No lettering: none is legible on the pictures"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; import roland_bake as BK
MATS=BK.MATS; OUT='/root/work/out/tex2k'
BASE=dict(green=(92,98,74),tube=(172,172,162),band=(150,58,40),steel=(124,120,114),black=(34,34,32),rubber=(40,39,37),glass=(58,66,68),lamp=(206,204,194),red=(120,22,18),canvas=(116,110,84),radome=(104,110,88),track=(88,78,66),pad=(46,45,43),missile=(98,96,72))
ROU=dict(green=.62,tube=.48,band=.55,steel=.42,black=.6,rubber=.82,glass=.14,lamp=.18,red=.25,canvas=.92,radome=.70,track=.62,pad=.86,missile=.5); MET=dict(steel=.75,track=.55)
MUD=(142,128,104)
def hull(X):
    """more dust and dried splashes low on the hull, soot behind the exhaust, darker joints"""
    P,ids=X['P'],X['ids']; z=P[...,2]; low=1-step(z,.75,1.55); g=ids['green']|ids['steel']; s=step(X['n2']*.55+noise(P,22,31,3)*.45,.42,.66)
    X['C']=np.where(g[...,None],mix(X['C'],lin(MUD),low*(.16+.44*s)),X['C']); X['R']=np.where(g,X['R']+low*.10,X['R'])
    soot=np.exp(-((np.abs(P[...,0])-1.545)/.10)**2-((z-1.64)/.10)**2)*(1-step(P[...,1],-.72,-.45))*step(P[...,1],-1.15,-.72); X['C']=np.where(ids['green'][...,None],mix(X['C'],lin((44,42,38)),soot*.6),X['C'])
    foot=step(X['N'][...,2],.8,.98)*step(noise(P,2.2,33,3),.55,.75); X['C']=np.where(ids['green'][...,None],mix(X['C'],lin((74,76,58)),foot*.22),X['C'])
def run(X):
    """dust in the recesses, rims rubbed by the track, bright wear on the shoes"""
    P,ids=X['P'],X['ids']; s=step(X['n2'],.35,.65); g=ids['green']|ids['steel']; X['C']=np.where(g[...,None],mix(X['C'],lin(MUD),.22+.40*X['conc']*s),X['C'])
    X['C']=np.where((ids['rubber']|ids['pad'])[...,None],mix(X['C'],lin((118,108,92)),.20+.30*s*step(noise(P,30,41,2),.45,.7)),X['C'])
    t=ids['track']; X['C']=np.where(t[...,None],mix(X['C'],lin((120,96,72)),.25+.45*X['conc']),X['C']); e=step(X['ed']*(.4+1.2*X['n2']),.08,.26)*t; X['C']=mix(X['C'],lin((150,146,138)),e*.6); X['M']=np.maximum(X['M'],e*.8); X['R']=np.where(t,X['R']-e*.18+.15*X['conc'],X['R'])
def turret(X):
    """thin run marks on the grey containers"""
    P,ids=X['P'],X['ids']; t=ids['tube']; X['C']=np.where(t[...,None],mix(X['C'],lin((112,108,96)),step(noise(P,7,51,3,st=(1,.25,1)),.56,.76)*.30),X['C'])
EX=dict(XM975_Hull=hull,XM975_Turret=turret,XM975_Run=run); RU=dict(XM975_Hull=.40,XM975_Turret=.22,XM975_Run=.35)
def paint(k): weather('/root/work/out/bake_%s.npz'%k,MATS,BASE,ROU,MET,k,OUT,light=('tube',),painted=('green','tube','radome','band'),rust=RU[k],seed=3,extra=EX[k],chip=(132,130,118),dust=(156,148,126),dustk=.26,dirtk=.46)
if __name__=='__main__':
    for k in sys.argv[1:]: paint('XM975_'+k)
