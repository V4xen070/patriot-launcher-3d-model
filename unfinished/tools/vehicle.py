"""vehicle.py : what moves on the light Buk (pivots, track path, lamps) -> anim/buk_<variant>/vehicle.json, variant = $BUKV. Game axes: front -Y, left +X, up +Z, metres"""
import sys,json,math; sys.argv=['x']; sys.path[:0]=['TOOLS','WORK/src/lite','WORK/src/buk','WORK/src']
import bpy,numpy as np; from mathutils import Matrix,Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True)
import os,run,lkit,lau; from bscene import R0,OFF,MIDX,_read; from var import VAR,NAME,PFX
Q=np.array(R0); Qi=np.linalg.inv(Q); OUT=os.environ.get('VOUT') or f'REPO/anim/buk_{VAR}/vehicle.json'; os.makedirs(os.path.dirname(OUT),exist_ok=True)
# --- track: K+1 phases inside one pitch; pins in (y,z) of the game axes
CH,e=run.chain(); P=run.PITCH; N=len(CH[-1]); S0=(.012,.028,.030,.040,.018); lo,hi=0.,2.5
for _ in range(34):
    m=(lo+hi)/2; pr,e2,T=run.walk(run.path([v*m for v in S0],dx=run.STAG[1]),P,N,0.); lo,hi=(lo,m) if e2<0 else (m,hi)
K=40; TR={}; err=[]
for t,s,pa in(('L',-1,run.path()),('R',1,run.path([v*m for v in S0],dx=run.STAG[1]))):
    pa=np.array([p[:] for p in pa]); Z=np.r_[pa,pa[:1]]; d=np.hypot(*np.diff(Z,axis=0).T); L=np.r_[0,np.cumsum(d)]; TT=L[-1]
    def at(q): q=np.mod(q,TT); return np.array([np.interp(q,L,Z[:,0]),np.interp(q,L,Z[:,1])]).T
    tab=[]
    for k in range(K+1):
        s0=np.array([-P*k/K]); pins=[at(s0)[0]]; q=s0.copy()      # driving forward moves the lower run to the rear: the start goes back
        for i in range(N):
            a,b=q+P*.98,q+P*1.12
            for _ in range(40):
                c=(a+b)/2; near=np.hypot(*(at(c)[0]-pins[-1]))<P; a,b=(c,b) if near else (a,c)
            q=a; pins.append(at(q)[0])
        err.append(float(q[0]-s0[0]-TT)); tab.append([[round(float(x)-MIDX,5),round(float(z)-run.ZG,5)] for x,z in pins[:-1]])
    TR[t]=dict(x=-s*run.YC,pins=tab)
print('links',N,'pitch',round(P,6),'closing error over the phases, mm: %.2f .. %.2f'%(min(err)*1e3,max(err)*1e3))
a=np.array(TR['L']['pins']); print('phase 1 is phase 0 shifted by one link, mm:',round(float(np.abs(a[K][1:]-a[0][:-1]).max())*1e3,3))
lift=[]
for el in range(0,71):
    row=[]
    for M in lau.lift_at(float(el))[0]: G=Q@np.array(M)@Qi; row.append([[round(float(v),6) for v in r] for r in G[:3]])
    lift.append(row)
g=lambda p:[round(-p[1],4),round(p[0]-MIDX,4),round(p[2]-run.ZG,4)]
W=dict(name=NAME.replace('_','-'),glb=f'lite/{NAME}_lite.glb',prefix=PFX+'_',pitch=round(P,6),links=N,teeth=run.NT,track=TR,gauge=round(2*run.YC,4),
  roll=dict(Wheel=run.RW,Idler=round(run.RI+run.OFF,4),Sprocket=round(run.NT*P/2/math.pi,5)),
  turret=dict(travel=180.),lift=dict(what='matrices of Lift_0..2 in the axes of the turret for beam angles 0..70 deg',table=lift),mast=dict(axis='X',up=90.,sign=-1),post=dict(axis='Y',down=82.,sign=1),
  lamps=dict(red=[g((6.312,s*1.455,1.660)) for s in(-1,1)] if VAR!='m3' else [g((6.732,-1.455,1.660)),g((7.236,1.4535,1.878))],red_r=.029,head=[g((-.790,-1.208,1.580)),g((-.835,.668,1.597))],head_r=.066),title=dict(m1='Бук-М1',m2='Бук-М2',m3='Бук-М3')[VAR],title_shot='deploy',**dict(m2=dict(gap=4.)).get(VAR,{}))
json.dump(W,open(OUT,'w'),separators=(',',':')); import os; print(os.path.getsize(OUT)//1024,'KB',W['roll'],W['lamps'],'missile angle',[round(math.degrees(Matrix(M).to_euler()[1]),3) for M in _read()['mism']])
