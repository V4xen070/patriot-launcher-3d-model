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
    turning(X)
def turning(X):
    """uneven dirt on wheels, idlers and sprockets: oil thrown from the hub, one side splashed with dried mud, a rubbed place on the tyre. Without it a clean disc looks as if it stood still"""
    P,ids=X['P'],X['ids']; g=ids['green']|ids['steel']; tyre=ids['rubber']; x=P[...,0]
    for i,(c,ro) in enumerate((((0.,.387),.305),((2.534,.568),.205),((-2.771,.595),.25))):
        m=np.abs(x-(1.395+4*i))<.6; y,z=P[...,1]-c[0],P[...,2]-c[1]; r=np.hypot(y,z)/ro; t=np.degrees(np.arctan2(z,y)); D=lambda a:np.abs((t-a+180)%360-180); n=noise(P,26,71+i,3); w=noise(P,9,75+i,3)
        f=noise(P,60,79+i,3); mud=(1-step(D(150)+46*(w-.5),42,78))*step(r+.25*(w-.5),.26,.58)*(.62+.38*step(.6*n+.4*f,.34,.58)); X['C']=np.where((g&m)[...,None],mix(X['C'],lin((92,72,50)),mud*.86),X['C']); X['R']=np.where(g&m,X['R']+mud*.12,X['R'])
        for a,h,r1,k in((28,20,.92,.72),(283,10,.72,.55)): oil=(1-step(D(a)+34*(n-.5)*r+16*(w-.5),h*.2,h*1.7))*step(r,.20,.32)*(1-step(r+.45*(f-.5),r1*.45,r1))*(.5+.5*step(f,.3,.6)); X['C']=np.where((g&m)[...,None],mix(X['C'],lin((58,49,39)),oil*k),X['C']); X['R']=np.where(g&m,X['R']-oil*.14,X['R'])
        rub=(1-step(D(205)+20*(w-.5),18,34)); X['C']=np.where((tyre&m)[...,None],mix(X['C'],lin((146,128,98)),rub*.55),X['C'])
def turret(X):
    """soot at the slots of the muzzle brake, rain marks on the upright sides"""
    P,ids=X['P'],X['ids']; g=ids['green']; far=step(-P[...,1],4.80,5.30)*(P[...,0]>8); X['C']=np.where(g[...,None],mix(X['C'],lin((66,60,52)),far*(.22+.38*step(noise(P,9,61,3),.35,.7))),X['C'])
    X['C']=np.where(g[...,None],mix(X['C'],lin((136,116,86)),step(noise(P,9,51,3,st=(1,1,.18)),.58,.80)*.28*(1-np.abs(X['N'][...,2]))),X['C'])
EX=dict(M109A6_Hull=hull,M109A6_Turret=turret,M109A6_Run=run); RU=dict(M109A6_Hull=.40,M109A6_Turret=.22,M109A6_Run=.35)
def paint(k): weather('/root/work/out/bake_%s.npz'%k,MATS,BASE,ROU,MET,k,OUT,light=('green',),painted=('green','radome'),rust=RU[k],seed=3,extra=EX[k],chip=(118,112,98),dust=(190,174,142),dustk=.26,dirtk=.46)
if __name__=='__main__':
    for k in sys.argv[1:]: paint('M109A6_'+k)
