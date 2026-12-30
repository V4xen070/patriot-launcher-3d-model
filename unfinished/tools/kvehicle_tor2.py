"""kvehicle.py : what moves on the light Tor-M2 (pivots, track path, lamps, tables of the linked parts) -> anim/tor_m2/vehicle.json. $BUKV=tor2. Game axes: front -Y, left +X, up +Z, metres"""
import sys,json,math; sys.argv=['x']; sys.path[:0]=['TOOLS','WORK/src/lite','WORK/src/buk','WORK/src']
import bpy,numpy as np; from mathutils import Matrix,Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
import os,run,lkit; from bscene import R0,OFF,MIDX,_read,locals_,TREE; from var import VAR,NAME,PFX
Q=np.array(R0); Qi=np.linalg.inv(Q); OUT=os.environ.get('VOUT') or 'REPO/anim/tor_m2/vehicle.json'; os.makedirs(os.path.dirname(OUT),exist_ok=True)
CH,e=run.chain(); P=run.PITCH; N=len(CH[-1]); S0=(.012,.028,.030,.040,.018); lo,hi=0.,2.5
for _ in range(34):
    m=(lo+hi)/2; pr,e2,T=run.walk(run.path([v*m for v in S0],dx=run.STAG[1]),P,N,0.); lo,hi=(lo,m) if e2<0 else (m,hi)
K=40; TR={}; err=[]
for t,s,pa in(('L',-1,run.path()),('R',1,run.path([v*m for v in S0],dx=run.STAG[1]))):
    pa=np.array([p[:] for p in pa]); Z=np.r_[pa,pa[:1]]; d=np.hypot(*np.diff(Z,axis=0).T); L=np.r_[0,np.cumsum(d)]; TT=L[-1]
    def at(q): q=np.mod(q,TT); return np.array([np.interp(q,L,Z[:,0]),np.interp(q,L,Z[:,1])]).T
    tab=[]
    for k in range(K+1):
        s0=np.array([-P*k/K]); pins=[at(s0)[0]]; q=s0.copy()
        for i in range(N):
            a,b=q+P*.98,q+P*1.12
            for _ in range(40):
                c=(a+b)/2; near=np.hypot(*(at(c)[0]-pins[-1]))<P; a,b=(c,b) if near else (a,c)
            q=a; pins.append(at(q)[0])
        err.append(float(q[0]-s0[0]-TT)); tab.append([[round(float(x)-MIDX,5),round(float(z)-run.ZG,5)] for x,z in pins[:-1]])
    TR[t]=dict(x=-s*run.YC,pins=tab)
print('links',N,'pitch',round(P,6),'closing error over the phases, mm: %.2f .. %.2f'%(min(err)*1e3,max(err)*1e3))
F=np.eye(4); F[:3,3]=OFF
def tab(part,chan,lo,hi,n,pose):
    """matrices of a part in the axes of its parent for n+1 values of a channel between lo and hi"""
    o=[]
    for i in range(n+1): m=np.array(locals_(pose(lo+(hi-lo)*i/n))[part]); G=Q@(m if part in TREE else F@m)@Qi; o.append([[round(float(v),6) for v in r] for r in G[:3]])
    return dict(chan=chan,lo=lo,step=(hi-lo)/n,m=o)
TB={'Radar':tab('Radar','rad',0.,10.,10,lambda v:(0,v,180,0,0)),'Column':tab('Column','fold',0.,1.,105,lambda v:(0,0,180,v,0)),**{k:tab(k,'lids',0.,100.,100,lambda v:(0,0,180,0,v)) for k in('Lid_1','Lid_2')}}
g=lambda p:[round(-p[1],4),round(p[0]-MIDX,4),round(p[2]-run.ZG,4)]
W=dict(name='Tor-M2',glb=f'lite/{NAME}_lite.glb',prefix=PFX+'_',pitch=round(P,6),links=N,teeth=run.NT,track=TR,gauge=round(2*run.YC,4),
  roll=dict(Wheel=run.RW,Idler=round(run.RI+run.OFF,4),Sprocket=round(run.NT*P/2/math.pi,5)),turret=dict(part='Turret',travel=180.),
  channels=dict(rad=dict(rest=0.,name='наклон передней антенны, °',what='0 стоит прямо, 10 отклонена назад'),fold=dict(rest=1.,name='колонна верхней антенны',what='1 сложена, 0 поднята'),ant=dict(rest=0.,name='вращение верхней антенны, °',what='0 походное положение, минус по часовой стрелке, если смотреть сверху'),lids=dict(rest=0.,name='створки на крыше, °',what='0 закрыты, 100 открыты')),
  spins=dict(Search=dict(chan='ant',axis='Z',sign=1.)),
  tables=TB,lamps=dict(red=[g((6.551,-1.490,1.690)),g((6.985,.750,1.745))],red_r=.029,head=[g((-1.842,s*1.360,1.655)) for s in(-1,1)],head_r=.066),title='9А331М «Тор-М2»',title_shot='deploy',view=dict(shadow=13,shadowR=17),orm_q=90,rules=['верхнюю антенну крутить только при поднятой колонне (fold = 0)','перед складыванием дождаться конца search_stop, антенна должна вернуться в исходный поворот','антенна складывается гладкой стороной вниз: повернуть её другой стороной нельзя, заденет корму башни','крышек на крыше две, они стоят бок о бок'])
json.dump(W,open(OUT,'w'),ensure_ascii=False,separators=(',',':')); print(os.path.getsize(OUT)//1024,'KB',W['roll'],W['lamps'],{k:len(v['m']) for k,v in TB.items()})
