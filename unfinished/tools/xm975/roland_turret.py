"""roland_turret.py : outer shell of the Roland turret. Turret frame: origin = hull y +.264 on the roof (z 2.25), front -Y, left +X. Sizes from three photos solved together. Plain shells only."""
import sys; sys.path.insert(0,'/root/work/src'); from roland_build import *; import numpy as np
ORG=V((0,.264,ROOF)); PIVOT=V((0,.68,1.07)); DRUM=V((-.408,-.35,.93)); SAX=V((0,1.17,1.20)); TG='tube'
def turret():
    p=Part(PFX+'Turret')
    # turntable
    p.cyl((0,.15,-.005),(0,.15,.055),.86,G,n=56,bevel=.008); bolts(p,[(.80*math.cos(a),.15+.80*math.sin(a),.055) for a in [2*pi*(k+.5)/24 for k in range(24)]],SZ,.011,.010)
    # middle body: narrow wedge front, flat top, sloping back
    n0=len(p.bm.verts); p.plate([(-.74,.05),(-.74,.255),(-.41,.262),(-.355,.53),(-.10,.62),(.10,1.00),(1.00,1.00),(1.36,.72),(1.36,.05)],1.16,G,YZ(0),bevel=.014); p.bm.verts.ensure_lookup_table()
    for v in p.bm.verts[n0:]: v.co.x*=min(1,.61+.39*max(0,(v.co.y+.74)/.40))
    g=p.g
    # D-shaped cheeks
    ck=[(0,.04),(1.10,.04),(1.35,.22),(1.35,.60),(-.35,.60),(-.33,.52),(-.24,.45),(-.05,.38),(-.01,.22)]
    p.plate(ck,.13,G,YZ(.665),bevel=.012)
    bolts(p,[(.731,y,z) for y,z in((-.22,.55),(.10,.55),(.45,.55),(.80,.55),(1.15,.55),(1.29,.42),(1.25,.24),(1.02,.10),(.60,.10),(.10,.10))],SX,.011,.010)
    # trunnion housings that carry the arms
    p.plate([(.40,.60),(1.02,.60),(.94,1.02),(.80,1.20),(.56,1.20),(.44,1.02)],.16,G,YZ(.66),bevel=.012); p.cyl((.73,PIVOT.y,PIVOT.z),(.80,PIVOT.y,PIVOT.z),.150,G,n=32,bevel=.008); p.cyl((.73,AX.y,AX.z),(.798,AX.y,AX.z),.115,G,n=28,bevel=.006)
    p.mirror(g)
    # left side: round sight housing, louvre box, stowage box with bag
    p.cyl((.15,-.23,.60),(.70,-.23,.60),.17,G,n=32,bevel=.010); p.lathe([(0,.172),(.02,.172),(.045,.14),(.055,.06),(.056,0)],G,M.Translation(V((.70,-.23,.60)))@frame(SX).to_4x4(),n=32,caps=False)
    p.box((.36,-.41,.60),(.22,.05,.17),G,bevel=.010); p.box((.36,-.437,.60),(.17,.006,.12),'glass',bevel=.001)
    p.box((.80,.045,.435),(.12,.17,.23),G,bevel=.008)
    for k in range(6): p.box((.862,.045,.345+k*.036),(.012,.140,.008),'black',M.Rotation(.5,3,'Y'),bevel=0)
    p.box((.80,.405,.39),(.13,.49,.36),G,bevel=.012); [p.box((.868,y,.545),(.010,.045,.05),'steel',bevel=.002) for y in(.25,.56)]
    p.box((.80,.405,.12),(.12,.44,.17),'canvas',bevel=.030,seg=2)
    # right side box
    p.box((-.80,.295,.40),(.13,.85,.36),G,bevel=.012); bolts(p,[(-.866,y,z) for y in(-.09,.30,.68) for z in(.26,.54)],(-1,0,0),.009,.009); p.box((-.868,.30,.40),(.008,.012,.32),G,bevel=0)
    # hatch, lifting eyes, lamps on the body top
    c=V((.26,.52,1.0)); ring(p,c,SZ,.20,.255,.030,G,32); p.lathe([(.024,0),(.045,.05),(.046,.17),(.036,.205),(.01,.212)],G,M.Translation(c),n=32,caps=False); p.box(c+V((0,.23,.03)),(.16,.06,.045),G,bevel=.006)
    for a in(-.9,-.3,.3,.9): q=c+V((.31*math.sin(a),-.31*math.cos(a),.035)); R=M.Rotation(a,3,'Z'); p.box(q,(.12,.06,.075),G,R,bevel=.008); p.box(q+R@V((0,-.031,.008)),(.09,.005,.035),'glass',R,bevel=0)
    for s in(-1,1): ring(p,(s*.50,.90,1.0),SZ,.018,.040,.030,'steel',12); p.box((s*.24,-.70,.266),(.12,.05,.03),G,bevel=.006)
    bolts(p,row((-.30,-.740,.12),(.30,-.740,.12),6),(0,-1,0),.010,.010)
    # seat of the tracking antenna and foot of the search antenna mast
    p.plate([(-.42,.50),(.06,.50),(.06,.98),(-.24,1.06),(-.42,.98)],.30,G,YZ(DRUM.x),bevel=.012)
    p.cyl((0,1.17,.80),(0,1.17,1.16),.17,G,n=32,bevel=.008); p.cyl((0,1.17,1.16),(0,1.17,1.20),.205,G,n=36,bevel=.006); bolts(p,[(.185*math.cos(a),1.17+.185*math.sin(a),1.20) for a in [2*pi*k/10 for k in range(10)]],SZ,.009,.008)
    p.tube([(.10,.98,.99),(.20,1.03,1.05),(.18,1.10,1.10)],.014,'rubber',n=8,sub=4)
    return p
AX=V((0,.99,.66)); SHIFT=.08      # lower axis of the lever that carries the arm down to the roof
def crank(s):
    """plain lever between the turret and the arm, hidden behind the container when the arm is up"""
    p=Part(PFX+('Crank_L' if s>0 else 'Crank_R')); a,b=AX,PIVOT; d=(b-a).normalized(); n=V((0,-d.z,d.y)); r=.085; o=[]
    for c,k in((a,-1),(b,1)): o+=[(c+n*(r*math.cos(t)*-k)+d*(r*math.sin(t)*k)) for t in [pi*i/8 for i in range(9)]]
    p.plate([(q.y,q.z) for q in o],.058,G,YZ(s*.838),bevel=.005); p.cyl((s*.70,a.y,a.z),(s*.81,a.y,a.z),.070,'steel',n=24); p.cyl((s*.80,b.y,b.z),(s*.96,b.y,b.z),.070,'steel',n=24)
    return p
def arm(s):
    """arm above one tube; frame of the turret, pivot on the trunnion axis"""
    p=Part(PFX+('Arm_L' if s>0 else 'Arm_R')); x=1.021
    hump=[(PIVOT.y+.20*math.cos(t),PIVOT.z-.01+.19*math.sin(t)) for t in [math.radians(20+140*i/8) for i in range(9)]]
    p.plate([(-1.20,.83),(1.58,.83),(1.58,.91),(1.30,.98),(1.02,1.03)]+hump+[(.38,1.03),(.10,.96),(-1.06,.93),(-1.20,.88)],.15,G,YZ(s*x),bevel=.012)
    p.cyl((s*.80,PIVOT.y,PIVOT.z),(s*.95,PIVOT.y,PIVOT.z),.150,G,n=36,bevel=.006); p.plate(circle(.115,24,(PIVOT.y,PIVOT.z)),.014,G,YZ(s*(x+.077)),bevel=.004); bolts(p,[(s*(x+.084),PIVOT.y+.095*math.cos(a),PIVOT.z+.095*math.sin(a)) for a in [2*pi*k/8 for k in range(8)]],(s,0,0),.008,.007)
    p.box((s*x,-.10,.823),(.20,1.90,.024),'black',bevel=.004)
    for y in(-.44,1.05): p.plate([(s*x-.145,.80),(s*x-.145,.845),(s*x+.145,.845),(s*x+.145,.80)],.07,G,XZ(y),bevel=.006); [p.box((s*x+d*.142,y,.73),(.016,.060,.17),G,bevel=.003) for d in(-1,1)]
    for y in(-1.0,-.70,-.10,.25,1.42): bolts(p,[(s*(x+.075),y,.875)],(s,0,0),.010,.009)
    p.tube([(s*(x-.08),.95,.95),(s*(x-.12),.60,.93),(s*(x-.11),.10,.90),(s*(x-.10),-.40,.88)],.013,'rubber',n=8,sub=5)
    return p
TY0,TLEN,TR=-1.376,2.695,.134
def tube(s):
    """plain container, open pipe with dark inside; the round covers are separate parts"""
    p=Part(PFX+('Tube_L' if s>0 else 'Tube_R')); T=M.Translation(V((s*1.021,TY0,.70)))@frame(SY).to_4x4(); L=TLEN; r=TR
    p.lathe([(.35,r-.014),(.0,r-.014),(.0,r),(.045,r),(.050,r-.007),(L-.050,r-.007),(L-.045,r),(L,r),(L,r-.014),(L-.35,r-.014)],TG,T,n=36,caps=False)
    for y,w,m in((.646,.014,'band'),(2.296,.014,'band'),(.075,.010,'band'),(.936,.045,TG),(2.426,.045,TG)): p.lathe([(y-w/2,r-.007),(y-w/2,r-.003),(y+w/2,r-.003),(y+w/2,r-.007)],m,T,n=36,caps=False)
    for y in(.30,L-.30): p.cyl((s*1.021,TY0+y,.70),(s*1.021,TY0+y+.004,.70),r-.013,'black',n=24)
    return p
def cap(s,rear=False):
    p=Part(PFX+('CapRear_' if rear else 'Cap_')+('L' if s>0 else 'R')); T=M.Translation(V((s*1.021,TY0+(TLEN if rear else 0),.70)))@frame((0,1,0) if rear else (0,-1,0)).to_4x4(); r=TR
    p.lathe([(-.020,0),(-.020,r-.015),(.001,r-.015),(.001,r-.003),(.006,r-.002),(.007,r-.012),(.004,r-.016),(.006,0)],TG,T,n=32,caps=False); return p
def missile(s):
    """outer shape after the coloured drawing: pointed nose, four small front fins, smooth body. Length 2.4, body .163"""
    p=Part(PFX+('Missile_L' if s>0 else 'Missile_R')); T=M.Translation(V((s*1.021,TY0+.10,.70)))@frame(SY).to_4x4(); r=.0815
    p.lathe([(0,0),(.01,.006),(.06,.017),(.16,.036),(.28,.056),(.42,.072),(.56,.080),(.68,r),(2.385,r),(2.40,r-.008),(2.40,.050),(2.36,.045),(2.36,0)],'missile',T,n=24,caps=False)
    for z in(.70,.93,1.00): p.lathe([(z,r),(z+.004,r+.0025),(z+.014,r+.0025),(z+.018,r)],'missile',T,n=24,caps=False)
    for k in range(4):
        a=pi/4+k*pi/2; u=V((math.cos(a),0,math.sin(a))); o=V((s*1.021,TY0+.10,.70)); p.plate([(.20,.03),(.275,.113),(.330,.113),(.345,.03)],.006,'missile',T_(o,SY,u))
        for q in(0,): p.cyl(o+u*(r+.012)+V((0,2.20,0)),o+u*(r+.012)+V((0,2.41,0)),.014,'black',n=8)
    return p
WK=.42      # the wings lie retracted inside the container, they grow by 1/WK when the missile has left it
def wings(s):
    p=Part(PFX+('Wings_L' if s>0 else 'Wings_R')); o=V((s*1.021,TY0+.10,.70))
    for k in range(4): a=pi/4+k*pi/2; u=V((math.cos(a),0,math.sin(a))); p.plate([(1.18,.070*WK),(1.80,.245*WK),(1.865,.245*WK),(1.865,.070*WK)],.008*WK,'missile',T_(o,SY,u)); p.cyl(o+u*.215*WK+V((0,1.865,0)),o+u*.215*WK+V((0,1.95,0)),.004*WK,'missile',n=6)
    return p
def drum():
    """tracking antenna: oval flat drum on its own axis"""
    p=Part(PFX+'Tracker'); w,h=.617/2,1.247/2; cx=DRUM.x; cz=.91; k=48
    ov=lambda f,y:[V((cx+w*f*math.copysign(abs(math.cos(a))**.92,math.cos(a)),y,cz+h*(1-(1-f)*w/h)*math.copysign(abs(math.sin(a))**.92,math.sin(a)))) for a in [2*pi*i/k for i in range(k)]]
    S=[ov(.90,-.728),ov(.93,-.746),ov(.985,-.746),ov(1,-.735),ov(1,-.52),ov(.96,-.48),ov(.70,-.43)]; vs=[q for r in S for q in r]; f=[(a*k+i,a*k+(i+1)%k,(a+1)*k+(i+1)%k,(a+1)*k+i) for a in range(len(S)-1) for i in range(k)]
    p._add(vs,f+[tuple(range(k))[::-1],tuple(6*k+i for i in range(k))],G,smooth=False,bevel=0); p.plate([(q.x,q.z) for q in ov(.895,0)],.012,'radome',XZ(-.728),bevel=.003)
    bolts(p,[V((cx+w*1.0*math.cos(a),-.60,cz+h*1.0*math.sin(a))) for a in [2*pi*(i+.5)/16 for i in range(16)]],(0,-1,0),.008,.008)
    p.cyl((cx-.26,DRUM.y,DRUM.z),(cx+.26,DRUM.y,DRUM.z),.095,G,n=28,bevel=.006); p.box((cx,-.42,.91),(.34,.12,.46),G,bevel=.014)
    for s in(-1,1): p.box((cx+s*.21,DRUM.y,.90),(.05,.20,.30),G,bevel=.010)
    # small optical box on top
    p.box((cx,-.50,1.575),(.19,.26,.13),G,bevel=.012); p.cyl((cx+.03,-.632,1.58),(cx+.03,-.645,1.58),.042,G,n=20,caps=False); p.cyl((cx+.03,-.636,1.58),(cx+.03,-.638,1.58),.036,'glass',n=20); p.box((cx,-.50,1.505),(.10,.16,.04),G,bevel=.006)
    return p
def search():
    """search antenna: oval part of a paraboloid, wide post with three round holes and tapering ribs on the back, feed box low in front"""
    p=Part(PFX+'Search'); y0=1.17; ZZ=(1.375,1.40,1.46,1.55,1.61,1.74,1.86,2.0,2.12,2.24,2.30,2.335); HW=(.12,.29,.63,.755,.80,.825,.80,.70,.565,.37,.22,.05); zc=1.80
    half=lambda z:float(np.interp(z,ZZ,HW)); fy=lambda x,z:y0+.085-.26*(x/.83)**2-.24*((z-zc)/.50)**2; nx=20; zs=[1.375,1.40,1.46,1.53,1.61,1.70,1.79,1.88,1.98,2.08,2.17,2.25,2.30,2.335]; nz=len(zs)-1
    grid=lambda off:[V((half(z)*u,fy(half(z)*u,z)+off,z)) for z in zs for u in [math.sin(pi/2*(-1+2*i/nx)) for i in range(nx+1)]]
    A,B_=grid(0),grid(.020); n=len(A); id_=lambda j,i:j*(nx+1)+i; f=[]
    for j in range(nz):
        for i in range(nx): q=(id_(j,i),id_(j,i+1),id_(j+1,i+1),id_(j+1,i)); f+=[q,tuple(n+t for t in q[::-1])]
    rim=[id_(0,i) for i in range(nx+1)]+[id_(j,nx) for j in range(1,nz+1)]+[id_(nz,i) for i in range(nx-1,-1,-1)]+[id_(j,0) for j in range(nz-1,0,-1)]
    f+=[(a,n+a,n+b,b) for a,b in zip(rim,rim[1:]+rim[:1])]; p._add(A+B_,f,G,smooth=True)
    rp=[(A[i]+B_[i])/2 for i in rim]; p.tube(rp+[rp[0]],.012,G,n=6,sub=1)
    def rib(pts,w0,w1,h0,h1,m=8):
        """tapering raised rib on the back along points (x,z)"""
        pts=[V((x,0,z)) for x,z in pts]; L=[0]
        for a,b in zip(pts,pts[1:]): L.append(L[-1]+(b-a).length)
        R=[]
        for i in range(m+1):
            t=L[-1]*i/m; k=max(0,min(len(pts)-2,next((j for j in range(len(L)-1) if t<=L[j+1]+1e-9),0))); c=pts[k].lerp(pts[k+1],(t-L[k])/(L[k+1]-L[k])); d=(pts[k+1]-pts[k]).normalized(); q=V((-d.z,0,d.x)); u=i/m; w=w0+(w1-w0)*u; h=h0+(h1-h0)*u
            for e,o in((-.5,.004),(-.32,h),(.32,h),(.5,.004)): x,z=c.x+q.x*w*e,c.z+q.z*w*e; R.append(V((x,fy(x,z)+.018+o,z)))
        p._add(R,[(a*4+i,a*4+i+1,a*4+i+5,a*4+i+4) for a in range(m) for i in range(3)]+[(0,1,2,3),(4*m+3,4*m+2,4*m+1,4*m)],G,smooth=True)
    for s in(-1,1):
        rib([(s*.06,1.80),(s*.26,1.90),(s*.42,2.02),(s*.55,2.11)],.26,.05,.062,.014); rib([(s*.06,1.84),(s*.24,1.80),(s*.50,1.72),(s*.78,1.64)],.28,.05,.066,.014); rib([(s*.06,2.00),(s*.13,2.14),(s*.20,2.28)],.16,.04,.050,.012,5); rib([(s*.06,1.66),(s*.20,1.54),(s*.36,1.42)],.20,.04,.050,.012,5)
    p.plate([(-.13,1.34),(.13,1.34),(.115,1.80),(.075,2.34),(-.075,2.34),(-.115,1.80)],.070,G,XZ(y0+.150),holes=[circle(.050,18,(0,z)) for z in(1.60,1.915,2.20)],bevel=.012); p.box((0,y0+.12,1.86),(.09,.03,.86),'black',bevel=0)
    p.cyl((0,y0,1.20),(0,y0,1.34),.150,G,n=32,bevel=.008); p.box((0,y0+.09,1.345),(.27,.24,.12),G,bevel=.016)
    # feed
    p.beam((0,y0-.02,1.28),(0,y0-.50,1.33),.12,.07,G,bevel=.008); p.box((0,y0-.54,1.40),(.28,.14,.15),G,bevel=.012); p.plate([(-.06,1.47),(.06,1.47),(.13,1.55),(-.13,1.55)],.09,G,XZ(y0-.51),bevel=.006); p.box((0,y0-.62,1.40),(.20,.02,.09),'black',bevel=.003)
    # flat plate on top, thin mast
    p.box((0,y0+.06,2.385),(.36,.15,.022),G,bevel=.006); p.cyl((0,y0+.09,2.30),(0,y0+.09,2.38),.026,G,n=14); [p.cyl((x,y0+.06,2.39),(x,y0+.06,2.39+h),.007,'black',r1=.004,n=6) for x,h in((0,.21),(.045,.12))]
    return p
