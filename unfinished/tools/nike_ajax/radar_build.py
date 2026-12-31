"""radar_build.py : outer shell of the Nike tracking radar on its platform (two DVIDS photos of battery NY-56, rear views). Metres. The antenna looks along -Y, left +X, ground z=0.
The front of the lens, the stairs and the deck surface are not visible on the photos: assumptions."""
import sys; sys.path.insert(0,'/root/work/src'); from kit import *
PFX='NikeAjaxRadar_'; ZD=2.65; ZY=ZD+.50; ZA=ZY+.98; EL=V((0,0,ZA)); UP=V((0,0,1)); SX=V((1,0,0)); SY=V((0,1,0))
def octo(a,b,c): return [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]
DA,DB,DC=3.15,2.55,1.25; ZR=.98
def deck():
    p=Part(PFX+'Platform'); W='white'; T0=M.Translation((0,0,0)); ol=octo(DA,DB,DC)
    p.plate(ol,.012,'deck',M.Translation((0,0,ZD-.006)))
    n=len(ol)
    for i in range(n):      # fascia: rolled channel
        a,b=V((*ol[i],ZD-.155)),V((*ol[(i+1)%n],ZD-.155)); d=(b-a).normalized(); o=V((d.y,-d.x,0))
        p.box((a+b)/2+o*.006,((b-a).length+.012,.012,.33),W,M((d,-o,UP)).transposed(),bevel=.003)
        for z in(-.158,.158): p.box((a+b)/2-o*.035+UP*z,((b-a).length,.085,.014),W,M((d,-o,UP)).transposed(),bevel=.003)
        for k in range(1,int((b-a).length/.55)+1): c=a+(b-a)*(k/(int((b-a).length/.55)+1)); p.box(c-o*.035,(.010,.070,.30),W,M((d,-o,UP)).transposed(),bevel=.002)
    # screws of the deck sheets, gussets below
    for x in(-2.75,-2.15,-1.54,-.92,-.31,.31,.92,1.54,2.15,2.75):
        for y in(-2.35,-1.85,-1.32,-1.18,-.62,-.07,.07,.62,1.18,1.32,1.85,2.35):
            if abs(x)+abs(y)<DA+DB-DC-.15 and not(abs(x)<.85 and abs(y)<.85): p.bolt(V((x,y,ZD)),UP,.011,.006,'steel',washer=False)
    for i in range(n):
        a,b=V((*ol[i],ZD-.155)),V((*ol[(i+1)%n],ZD-.155)); d=(b-a).normalized(); o=V((d.y,-d.x,0)); k=int((b-a).length/.30)
        for j in range(1,k):
            for z in(-.125,.125): p.bolt(a+(b-a)*(j/k)+o*.012+UP*z,o,.009,.010,'steel',washer=True)
    # beams below the deck and sheet joints on it
    for y in(-1.7,-.75,.75,1.7): L=DA-.05-(max(0,abs(y)-(DB-DC))); p.beam(V((-L,y,ZD-.10)),V((L,y,ZD-.10)),.10,.17,W)
    for x in(-2.3,-1.2,1.2,2.3): L=DB-.05-(max(0,abs(x)-(DA-DC))); p.beam(V((x,-L,ZD-.09)),V((x,L,ZD-.09)),.08,.14,W)
    for x in(-1.86,-.62,.62,1.86): L=DB-.02-(max(0,abs(x)-(DA-DC))); p.box(V((x,0,ZD+.0015)),(.030,2*L,.003),'deck',bevel=.001)
    for y in(-1.25,0,1.25): L=DA-.02-(max(0,abs(y)-(DB-DC))); p.box(V((0,y,ZD+.0015)),(2*L,.030,.003),'deck',bevel=.001)
    # legs in pairs at the corners, H section, braces, yellow footings
    P=[(DA-DC,-DB+.14),(DA-.14,-DB+DC),(DA-.14,DB-DC),(DA-DC,DB-.14)]; P=P+[(-x,y) for x,y in P[::-1]]
    for x,y in P:
        d=V((x,y,0)).normalized(); s=V((-d.y,d.x,0)); R=M((s,d,UP)).transposed(); h0,h1=.34,ZD-.32
        p.box(V((x,y,(h0+h1)/2)),(.010,.14,h1-h0),W,R,bevel=.002)
        for k in(-1,1): p.box(V((x,y,(h0+h1)/2))+d*k*.072,(.15,.011,h1-h0),W,R,bevel=.002)
        p.box(V((x,y,h0+.010)),(.24,.24,.020),W,R,bevel=.003); p.box(V((x,y,.16)),(.34,.34,.34),'yellow',R,bevel=.018,seg=2); p.box(V((x,y,h1-.01)),(.22,.22,.016),W,R,bevel=.003)
        for a in(-1,1):
            for b in(-1,1): p.bolt(V((x,y,h0+.020))+s*a*.095+d*b*.095,UP,.012,.024,'steel')
    for i in range(8):
        a,b=V((*P[i],0)),V((*P[(i+1)%8],0))
        if (b-a).length<1.0 or i==1: continue
        o=(b-a).normalized(); q=V((o.y,-o.x,0))*.012
        for z0,z1,k in((.55,2.12,1),(2.12,.55,-1)): p.beam(a+UP*z0+o*.06+q*k,b+UP*z1-o*.06+q*k,.055,.010,W,up=q)
        p.cyl((a+b)/2+UP*1.335-q*3,(a+b)/2+UP*1.335+q*3,.075,W,n=20,bevel=.003)
    # railing, posts bolted to the fascia
    p_=p; p=Part(PFX+'Railing')
    pts=[]
    def post(c,o):
        p.cyl(c+UP*(-.27),c+UP*ZR,.022,'yellow',n=16); p.lathe([(0,.022),(.012,.018),(.018,0)],'yellow',M.Translation(c+UP*ZR),n=12)
        for z in(-.22,-.07): p.box(c+UP*z-o*.012,(.055,.055,.012) if abs(o.z)>.5 else (.050,.050,.05),'yellow',bevel=.004); p.bolt(c+UP*z+o*.022,o,.009,.012,'steel')
    G=[(-3.15,.45),(-3.15,-.45)]      # gap for the stairs on the right side
    for i in range(n):
        a,b=V((*ol[i],ZD)),V((*ol[(i+1)%n],ZD)); d=(b-a).normalized(); o=V((d.y,-d.x,0)); a=a+o*.034; b=b+o*.034; L=(b-a).length; k=max(2,round(L/1.15)); seg=[(a,b)]
        if i==6:
            c=(a+b)/2; seg=[(a,c-d*.48),(c+d*.48,b)]; k=2
        for a_,b_ in seg:
            kk=k if len(seg)==1 else 1
            for j in range(kk+1): post(a_+(b_-a_)*(j/kk),o) if (j<kk or len(seg)>1) else None
            for z,r in((ZR,.021),(.50,.018)): p.cyl(a_+UP*z,b_+UP*z,r,'yellow',n=16)
    p_,p=p,p_
    # central pier
    p.lathe([(0,.80),(ZD-.36,.72),(ZD-.36,.86),(ZD-.17,.86)],W,M.Translation((0,0,0)),n=56,caps=False)
    for a in range(16): c=V((math.cos(a*pi/8),math.sin(a*pi/8),0)); p.bolt(c*.86+UP*(ZD-.27),c,.013,.020,'steel')
    p.box(V((0,.79,1.05)),(.70,.06,1.75),W,bevel=.010); p.box(V((0,.825,1.05)),(.58,.02,1.62),W,bevel=.006); p.cyl(V((.22,.835,1.05)),V((.22,.875,1.05)),.018,'steel',n=14,bevel=.003); p.cyl(V((.22,.875,1.05)),V((.14,.875,1.05)),.011,'steel',n=12)
    for z in(.45,1.65): p.cyl(V((-.31,.835,z-.06)),V((-.31,.835,z+.06)),.014,'steel',n=12)
    for x in(-.18,.18): 
        for k in range(5): p.box(V((x*.0,.838,1.62-k*.035)),(.34,.012,.012),W,bevel=.002) if x>0 else None
    # cable duct from the ground to the mount
    p.box(V((.62,-.62,1.12)),(.22,.14,2.24),W,M.Rotation(-pi/4,3,'Z'),bevel=.006)
    for z in(.4,1.1,1.8): p.box(V((.625,-.625,z)),(.25,.155,.035),W,M.Rotation(-pi/4,3,'Z'),bevel=.003)
    p.box(V((.80,-.80,.42)),(.42,.26,.60),'gray',M.Rotation(-pi/4,3,'Z'),bevel=.010,seg=2); p.box(V((.895,-.895,.42)),(.36,.012,.52),'gray',M.Rotation(-pi/4,3,'Z'),bevel=.004)
    return p,p_
def stairs():
    p=Part(PFX+'Stairs'); G='white'; x0,x1=-DA-.03,-DA-2.30; k=12
    for s in(-1,1):
        y=s*.44; p.beam(V((x0,y,ZD-.12)),V((x1,y,.02)),.045,.20,G); p.box(V((x1-.05,y,.02)),(.26,.14,.03),G)
        for i in(0,4,8,11): t=(i+.5)/k; c=V((x0+(x1-x0)*t,y+s*.035,ZD-.12+(.02-ZD+.12)*t)); p.cyl(c-UP*.05,c+UP*.92,.021,'yellow',n=12)
        t0,t1=.5/k,11.5/k; f=lambda t,h:V((x0+(x1-x0)*t,y+s*.035,ZD-.12+(.14-ZD)*t+h)); p.tube([f(t0,.92)+V((.16,0,.02)),f(t0,.92),f(t1,.92),f(t1,.92)+V((-.12,0,-.06)),f(t1,.92)+V((-.14,0,-.20))],.021,'yellow',n=12,sub=1); p.cyl(f(t0,.47),f(t1,.47),.018,'yellow',n=12)
    for i in range(k):
        t=(i+.6)/k; c=V((x0+(x1-x0)*t,0,ZD-.10+(.14-ZD)*t)); p.box(c,(.24,.84,.012),'deck',bevel=.002); p.box(c+V((-.115,0,-.012)),(.012,.84,.036),'deck',bevel=.002); p.box(c+V((.115,0,-.012)),(.012,.84,.036),'deck',bevel=.002)
        for s in(-1,1): p.box(c+V((0,s*.412,-.03)),(.20,.012,.05),G,bevel=.002)
    return p
def mount_base():
    p=Part(PFX+'Base'); W='white'; h=ZY-ZD; p.box(V((0,0,ZD+h/2-.02)),(1.46,1.46,h-.05),W,bevel=.012,seg=2); p.box(V((0,0,ZD+.02)),(1.56,1.56,.04),W,bevel=.004)
    for x in(-1,1):
        for y in(-1,1):
            p.box(V((x*.735,y*.735,ZD+h/2-.02)),(.10,.10,h-.03),W,bevel=.006)
            for k in range(2): p.bolt(V((x*(.60+.10*k),y*.755,ZD+.04)),UP,.012,.020,'steel')
    for s in(-1,1):
        p.box(V((0,s*.733,ZD+.24)),(1.10,.014,.34),W,bevel=.004); p.box(V((s*.733,0,ZD+.24)),(.014,1.10,.34),W,bevel=.004)
        for a in range(8):
            for z in(.09,.39): p.bolt(V((-.51+a*1.02/7,s*.740,ZD+z)),(0,s,0),.007,.008,'steel',washer=False); p.bolt(V((s*.740,-.51+a*1.02/7,ZD+z)),(s,0,0),.007,.008,'steel',washer=False)
    p.box(V((-.92,.10,ZD+.23)),(.34,.62,.42),W,bevel=.010,seg=2); p.box(V((-1.10,.10,ZD+.27)),(.012,.50,.28),W,bevel=.003); p.box(V((-1.105,.22,ZD+.22)),(.008,.12,.14),'black',bevel=.002)
    p.plate([(0,0),(.12,0),(0,.12)],.58,W,T_(V((-1.09,.10,ZD+.36)),V((-1,0,0)),UP),bevel=.004); [p.box(V((-1.112,-.05,ZD+.18+k*.03)),(.010,.22,.010),W,bevel=.002) for k in range(6)]
    p.lathe([(-.03,.60),(.02,.60),(.025,.585),(.025,.52)],W,M.Translation((0,0,ZY-.045)),n=56)
    for a in range(24): c=V((math.cos(a*pi/12),math.sin(a*pi/12),0)); p.bolt(c*.555+UP*(ZY-.020),UP,.010,.014,'steel')
    p.cyl(V((.40,-.76,ZD+.12)),V((.40,-.80,ZD+.12)),.045,'steel',n=22,bevel=.004); p.cyl(V((.55,-.76,ZD+.12)),V((.55,-.80,ZD+.12)),.035,'steel',n=20,bevel=.004)
    for x,d in((.40,.10),(.55,.16)): p.tube([V((x,-.79,ZD+.12)),V((x,-.88,ZD+.11)),V((x+.03,-.98,ZD+.05)),V((x+.06,-1.10,ZD+.025)),V((x+d,-1.5,ZD+.025)),V((x+d+.05,-2.0,ZD+.025))],.020,'rubber',n=10,sub=5)
    return p
def arm_outline():
    """side view of a yoke arm around the elevation axis (y backwards, z up)"""
    top=[(.455*math.sin(a),.455*math.cos(a)) for a in [math.radians(-104+208*i/28) for i in range(29)]]
    rear=[(.425,-.24),(.375,-.38),(.335,-.52),(.325,-.64),(.350,-.76),(.400,-.87),(.430,-.95)]; front=[(-.430,-.95),(-.395,-.86),(-.375,-.74),(-.380,-.60),(-.400,-.44),(-.425,-.26)]; return top+rear+front
def inset(o,d):
    """outline moved inwards by d"""
    n=len(o); r=[]
    for i in range(n):
        a,b,c=V((*o[i-1],0)),V((*o[i],0)),V((*o[(i+1)%n],0)); e,f=(b-a).normalized(),(c-b).normalized(); m=V((e.y,-e.x,0))+V((f.y,-f.x,0)); m=m.normalized()/max(.5,math.sqrt((1+e.dot(f))/2)); q=b+m*d; r.append((q.x,q.y))
    return r
def yoke():
    p=Part(PFX+'Yoke'); W='white'; o=arm_outline(); g=p.g; T=lambda x:T_(EL+V((x,0,0)),SY,UP)
    # rim, web and the flange bead
    p.plate(o,.315,W,T(.655),holes=[inset(o,.022)],bevel=.004)
    for x in(.500,.810): p.plate(inset(o,-.012),.018,W,T(x),holes=[inset(o,.050)],bevel=.003)
    p.plate(inset(o,.012),.014,W,T(.668))
    # outside: panel over the bearing, cap, cover plates and bolts
    pan=[(.165*math.sin(a),.165*math.cos(a)+.02) for a in [math.radians(-90+180*i/14) for i in range(15)]]+[(.165,-.93),(-.165,-.93)]; p.plate(pan,.060,W,T(.700),bevel=.008)
    p.lathe([(0,.128),(.012,.128),(.018,.120),(.018,.092),(.034,.088),(.040,.080),(.040,.030),(.030,.026),(.030,0)],W,T(.730),n=40)
    for k in range(10): a=k*pi/5; p.bolt(EL+V((.744,.107*math.sin(a),.107*math.cos(a))),SX,.007,.010,'steel',washer=False)
    for z0,z1 in((-.50,-.28),(-.78,-.54)): p.plate(rrect(.27,z1-z0,.02,3,(0,(z0+z1)/2)),.012,W,T(.735),bevel=.003); [p.bolt(EL+V((.740,a*.115,(z0+z1)/2+b*((z1-z0)/2-.02))),SX,.006,.008,'steel',washer=False) for a in(-1,1) for b in(-1,0,1)]
    p.box(EL+V((.742,0,-.215)),(.020,.25,.05),W,bevel=.004)
    for s in(-1,1):
        p.box(EL+V((.690,s*.275,-.02)),(.030,.17,.024),W,bevel=.003); p.box(EL+V((.695,s*.27,-.22)),(.040,.13,.10),W,bevel=.006)
        for k in range(3): p.bolt(EL+V((.704,s*(.215+.06*k),-.02)),SX,.006,.008,'steel',washer=False)
    for i in range(0,len(o),2):      # bolts on the rim flange
        a,b=inset(o,.024)[i]; p.bolt(EL+V((.819,a,b)),SX,.0065,.008,'steel',washer=False)
    # inside: post with ribs that run to the rim, each rib with a triangular opening
    pos=[(.150*math.sin(a),.150*math.cos(a)+.05) for a in [math.radians(-90+180*i/12) for i in range(13)]]+[(.150,-.95),(-.150,-.95)]; p.plate(pos,.155,W,T(.585),bevel=.010)
    p.lathe([(0,.150),(-.030,.150),(-.036,.142),(-.036,.115),(-.075,.112),(-.080,.100)],W,T(.508),n=40)
    def reach(z,s):      # distance of the rim from the axis at height z
        q=[pt for pt in o]; best=.35
        for i in range(len(q)):
            (a,b),(c,d)=q[i-1],q[i]
            if (b-z)*(d-z)<=0 and b!=d:
                y=a+(c-a)*(z-b)/(d-b)
                if y*s>0: best=abs(y)
        return best-.02
    for s in(-1,1):
        for z in(-.80,-.67,-.54,-.41,-.28,-.14,.0,.14,.27):
            y0=.145 if z<.05 else math.sqrt(max(0,.15**2-max(0,z-.05)**2)) if z<.19 else 0; y1=reach(z,s); 
            if y1-y0<.05: continue
            L=y1-y0; R=T_(EL+V((.580,s*(y0+y1)/2,z)),V((0,s,0)),SX); w=.155; tri=[(-L/2+.03,-w/2+.03),(L/2-.06,-w/2+.03),(-L/2+.03,w/2-.04)]
            p.plate([(-L/2,-w/2),(L/2,-w/2),(L/2,w/2),(-L/2,w/2)],.012,W,R,holes=[tri] if L>.13 else [])
        for k in range(3):
            a=math.radians(30+25*k)*s; c=EL+V((.580,.30*math.sin(a),.05+.27*math.cos(a))); d=V((0,math.sin(a),math.cos(a))); p.box(c,(.155,.012,.25),W,M((SX,d.cross(SX),d)).transposed(),bevel=.002)
    # the rim of each arm runs inwards at the lower rear corner into the saddle
    def bend(c):
        q=c-EL; a=max(0,min(1,(-.30-q.z)/.62)); b=max(0,min(1,(q.y+.12)/.50)); a=a*a*(3-2*a); b=b*b*(3-2*b); w=max(0,min(1,(abs(q.x)-.50)/.30)); return V((c.x-math.copysign(.24*a*b*w,q.x),c.y,c.z))
    p.warp(bend); p.mirror(g)
    # saddle between the arms: open U, rounded
    U=[(-.50,-.955),(.50,-.955),(.50,-.40)]+[(.50*math.cos(a),-.34-.42*math.sin(a)) for a in [math.radians(6+168*i/22) for i in range(23)]]+[(-.50,-.40)]
    for y,t in((.345,.10),(-.330,.10)): p.plate(U,t,W,T_(EL+V((0,y,0)),SX,UP),bevel=.014)
    vs=[];fs=[]; n=22
    for i in range(n+1): a=math.radians(6+168*i/n); vs+=[EL+V((.50*math.cos(a),-.33,-.34-.42*math.sin(a))),EL+V((.50*math.cos(a),.345,-.34-.42*math.sin(a)))]
    for i in range(n): fs.append((2*i,2*i+1,2*i+3,2*i+2))
    b=bmesh.new(); vv=[b.verts.new(v) for v in vs]; [b.faces.new([vv[j] for j in f][::-1]) for f in fs]; b.normal_update(); p.join(b,W)
    p.box(V((0,0,ZY+.035)),(1.64,.80,.07),W,bevel=.02,seg=2); p.lathe([(-.045,.50),(.0,.50)],W,M.Translation((0,0,ZY+.0)),n=48)
    for s in(-1,1):
        for x in(-.70,-.42,-.14,.14,.42,.70): p.bolt(V((x,s*.375,ZY+.070)),UP,.012,.016,'steel')
        for x in(-.36,.0,.36): p.box(EL+V((x,s*.395 if s>0 else -.383,-.86)),(.18,.012,.11),W,bevel=.003)
    # drive housing and cables in the saddle
    p.box(EL+V((.0,.02,-.70)),(.30,.34,.10),W,bevel=.012,seg=2); p.cyl(EL+V((-.22,.05,-.62)),EL+V((.22,.05,-.62)),.070,W,n=28,bevel=.008)
    for i in range(3): p.tube([EL+V((-.10+.05*i,.22,-.70)),EL+V((-.10+.05*i,.40,-.66)),EL+V((-.08+.05*i,.47,-.52)),EL+V((-.06+.05*i,.45,-.40)),EL+V((-.05+.05*i,.36,-.36))],.012,'rubber',n=8,sub=5)
    return p
def antenna():
    p=Part(PFX+'Antenna'); W='white'; AX=M.Translation(EL)@frame(V((0,-1,0))).to_4x4()      # local z runs to the front
    # rear dome, barrel with flanges, front housing that opens to the lens
    dome=[(-.44-.30*math.cos(a),.325*math.sin(a)) for a in [math.radians(90*i/14) for i in range(15)]]; dome[0]=(dome[0][0],0)
    p.lathe(dome+[(-.42,.327),(-.36,.330),(-.355,.346),(-.335,.346),(-.33,.332),(-.27,.334)],W,AX,n=64,caps=False)
    p.lathe([(-.275,.30),(-.275,.386),(-.268,.392),(-.225,.392),(-.218,.386),(-.218,.352),(-.10,.352),(-.10,.372),(-.075,.372),(-.075,.360),(.06,.360),(.12,.366),(.20,.385),(.29,.425),(.38,.485),(.46,.555),(.53,.630),(.585,.700),(.615,.742),(.620,.752),(.620,.765),(.626,.770),(.655,.770),(.660,.764),(.760,.764),(.765,.770),(.800,.770),(.806,.764),(.806,.735),(.800,.728),(.735,.724)],W,AX,n=112,caps=False)
    for k in range(20): a=k*pi/10; c=EL+V((.369*math.cos(a),.218,.369*math.sin(a))); p.bolt(c+V((0,.055,0)),SY,.009,.014,'steel')
    for k in range(16): a=k*pi/8+.1; c=EL+V((.338*math.cos(a),.345,.338*math.sin(a))); p.bolt(c+V((0,.008,0)),SY,.006,.010,'steel',washer=False)
    for k in range(6): a=k*pi/3+.5; c=EL+V((.352*math.cos(a),.16,.352*math.sin(a))); d=V((math.cos(a),0,math.sin(a))); p.box(c+d*.012,(.09,.10,.028),W,M((d.cross(SY),SY,d)).transposed(),bevel=.004)
    # rim openings and the oval openings of the housing
    for k in range(40):
        a=k*pi/20; d=V((math.cos(a),0,math.sin(a))); t=d.cross(SY); c=EL+d*.7645+V((0,-.71,0)); p.box(c,(.030,.050,.005),'black',M((t,SY,d)).transposed(),bevel=.001); 
        if k%2==0: p.bolt(EL+d*.770+V((0,-.640,0)),d,.006,.007,'steel',washer=False); p.bolt(EL+d*.770+V((0,-.785,0)),d,.006,.007,'steel',washer=False)
    for k in range(12):
        a=k*pi/6+.26; r,y=.590,-.495; d=V((math.cos(a),0,math.sin(a))); nn=(d*.66+SY*.75).normalized(); t=d.cross(SY); q=nn.cross(t); T=M((t,q,nn)).transposed().to_4x4(); T.translation=EL+d*(r+.004)+V((0,y,0)); p.plate([(.030*math.cos(b),.044*math.sin(b)) for b in [2*pi*i/16 for i in range(16)]],.006,'black',T); p.plate([(.042*math.cos(b),.056*math.sin(b)) for b in [2*pi*i/16 for i in range(16)]],.004,W,T)
    lens=Part(PFX+'Lens'); q_=p; p=lens
    # lens: frame, parallel metal strips in two steps, dark ground behind (front not visible on the photos)
    p.lathe([(.660,0),(.660,.724)],'dark',AX,n=64,caps=False); R=.722
    for i in range(37):
        x=(i-18)*.0385; h=math.sqrt(max(0,R*R-x*x)); 
        if h<.05: continue
        zs=[-h+2*h*j/24 for j in range(25)]; dep=lambda z:(.755 if math.hypot(x,z)<.30 else .772 if math.hypot(x,z)<.52 else .790)-.035*((math.hypot(x,z)%.26)/.26)**2; ol=[(z,-.665) for z in zs]+[(z,-dep(z)) for z in zs[::-1]]; p.plate(ol,.0045,W,T_(EL+V((x,0,0)),UP,SY))
    for z in(-.52,-.26,0,.26,.52): h=math.sqrt(R*R-z*z); p.box(EL+V((0,-.690,z)),(2*h,.05,.006),W,bevel=.001)
    for r in(.30,.52): p.lathe([(.67,r-.004),(.765,r-.004),(.765,r+.004),(.67,r+.004)],W,AX,n=48,caps=False)
    p=q_
    # trunnions, box with louvres on top, small covers, cable to the yoke
    for s in(-1,1):
        p.cyl(EL+V((s*.30,0,0)),EL+V((s*.440,0,0)),.170,W,n=40,bevel=.010); p.cyl(EL+V((s*.42,0,0)),EL+V((s*.475,0,0)),.115,W,n=36,bevel=.004)
        for k in range(8): a=k*pi/4; p.bolt(EL+V((s*.440,.148*math.sin(a),.148*math.cos(a))),(s,0,0),.008,.010,'steel',washer=False)
    c=EL+V((0,-.02,.415)); p.box(c,(.26,.20,.13),W,bevel=.010,seg=2); p.box(c+V((0,.115,.0)),(.20,.05,.10),W,bevel=.004); [p.box(c+V((-.08+.032*k,.143,.0)),(.010,.012,.08),'gray',bevel=.001) for k in range(6)]; p.box(c+V((0,-.02,-.06)),(.32,.26,.03),W,bevel=.006)
    p.box(EL+V((0,.08,-.375)),(.24,.26,.06),W,bevel=.008,seg=2); p.cyl(EL+V((.0,.20,-.40)),EL+V((.0,.30,-.40)),.030,'steel',n=18,bevel=.003)
    for s in(-1,1): p.tube([EL+V((s*.20,.18,-.345)),EL+V((s*.26,.26,-.36)),EL+V((s*.36,.27,-.28)),EL+V((s*.43,.22,-.16)),EL+V((s*.46,.15,-.10))],.013,'rubber',n=8,sub=5)
    return p,lens
