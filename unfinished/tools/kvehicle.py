"""kvehicle.py : what moves on the light radar vehicle «Купол» (pivots, track path, lamps, tables of the linked parts) -> anim/kupol_m1/vehicle.json. $BUKV=kup. Game axes: front -Y, left +X, up +Z, metres"""
import sys,json,math; sys.argv=['x']; sys.path[:0]=['TOOLS','WORK/src/lite','WORK/src/buk','WORK/src']
import bpy,numpy as np; from mathutils import Matrix,Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
import os,run,lkit,kpose; from bscene import R0,OFF,MIDX,_read,locals_,TREE,LIDS,CHILD; from var import VAR,NAME,PFX; K3=VAR=='kup3'
Q=np.array(R0); Qi=np.linalg.inv(Q); OUT=os.environ.get('VOUT') or 'WORK-launcher-3d-model/anim/kupol_m1/vehicle.json'; os.makedirs(os.path.dirname(OUT),exist_ok=True)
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
TB={k:tab(k,'th',0.,kpose.OPEN,111,lambda v:(180,v,1,0,0,0)) for k in CHILD}; TB['Top']=tab('Top','fold',0.,1.,100,lambda v:(180,0,v,0,0,0))
for k in('Mast_0','Stay_A','Stay_B'): TB[k]=tab(k,'r',0.,1.,90,lambda v:(180,0,1,v,0,0))
for k in('Mast_1','Mast_2','Mast_3'): TB[k]=tab(k,'up',0.,1.,4,lambda v:(180,0,1,0,v,0))
for k in LIDS: TB[k]=tab(k,'lid',0.,1.,60,lambda v:(180,0,1,0,0,v))
if K3:
    for k in('Rod_0','Rod_1','Rod_2','Rod_3','Rod_4','Rod_5','Wire_0','Wire_1'): TB[k]=tab(k,'up',0.,1.,200,lambda v:(180,0,1,0,v,0))
g=lambda p:[round(-p[1],4),round(p[0]-MIDX,4),round(p[2]-run.ZG,4)]
W=dict(name='Kupol-M1',glb=f'lite/{NAME}_lite.glb',prefix=PFX+'_',pitch=round(P,6),links=N,teeth=run.NT,track=TR,gauge=round(2*run.YC,4),
  roll=dict(Wheel=run.RW,Idler=round(run.RI+run.OFF,4),Sprocket=round(run.NT*P/2/math.pi,5)),turret=dict(part='Post',travel=180.),
  channels=dict(th=dict(rest=0.,name='наклон антенны, °',what='0 лежит на корме, 111,1 рабочее положение'),fold=dict(rest=1.,name='верхняя панель',what='1 сложена, 0 раскрыта'),lid=dict(rest=0.,name='крышки правого борта',what='0 закрыты, 1 открыты'),r=dict(rest=0.,name='подъём мачты',what='0 лежит, 1 стоит'),up=dict(rest=0.,name='выдвижение мачты',what='0 сдвинута, 1 выдвинута')),
  tables=TB,lamps=dict(red=[g((6.350,s*1.380,1.470)) for s in(-1,1)],red_r=.029,head=[g((-1.238,-1.352,2.000)),g((-1.238,1.355,2.000))],head_r=.072),title='9С18М1 «Купол-М1»',title_shot='deploy',view=dict(shadow=18,shadowR=24) if K3 else dict(shadow=13,shadowR=17),orm_q=90,**(dict(nrm_q=87) if K3 else {}))
if K3:      # later vehicle: no flaps, other rear lamps, mast part of raising the vehicle
    W.update(name='Kupol-M3',title='9С18М3 «Купол»'); W['channels'].pop('lid'); W['channels']['up']['what']='0 сдвинута, 1 выдвинута до конца, 0,65 рабочая высота; в начале хода раскрываются прутья наверху'
    W['lamps']['red']=[g((6.777,s*1.380,1.425)) for s in(-1,1)]
json.dump(W,open(OUT,'w'),ensure_ascii=False,separators=(',',':')); print(os.path.getsize(OUT)//1024,'KB',W['roll'],W['lamps'],{k:len(v['m']) for k,v in TB.items()})
