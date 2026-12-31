"""roland_build.py : outer shell of the XM975 Roland (M109 chassis). Sizes: chassis from three DVIDS photos of the M109, casemate and turret from pictures of the vehicle. Metres, front -Y, left +X, up +Z.
Heights are written from the solved photos, UPZ lifts everything so that the track pads stand on z=0. Outside only: tubes are plain pipes, antennas plain shells."""
import sys; sys.path.insert(0,'/root/work/src'); from kit import *
PFX="M109A6_"; UPZ=.03; ROOF=2.70; G='green'; SX=V((1,0,0)); SY=V((0,1,0)); SZ=V((0,0,1))
YZ=lambda x:T_((x,0,0),SY,SZ)      # plate drawn in (y,z), thickness along x
XZ=lambda y:T_((0,y,0),SX,SZ)
XY=lambda z:T_((0,0,z),SX,SY)
WY=[-1.997+.6657*i for i in range(7)]; WZ=.357; WR=.305; WX=1.395; SPR=(-2.771,.565); IDL=(2.534,.538); RI=.205
up=lambda p:p.warp(lambda c:c+V((0,0,UPZ)))
def ring(p,c,n,r0,r1,h,mat,seg=24):
    """flat ring lying on a surface"""
    p.lathe([(0,r1),(h,r1),(h,r0),(0,r0)],mat,M.Translation(V(c))@frame(n).to_4x4(),n=seg,caps=False)
def bolts(p,pts,n,r=.009,h=.010,mat=G):
    for q in pts: p.bolt(q,n,r,h,mat,washer=False)
def row(a,b,n): a,b=V(a),V(b); return [a.lerp(b,i/(n-1)) for i in range(n)]
def hull():
    p=Part(PFX+'Hull')
    # lower hull with the rounded nose
    nose=[(-3.05,1.19),(-3.06,.90),(-3.045,.78),(-3.0,.68),(-2.92,.58),(-2.80,.49),(-2.62,.43),(-2.40,.41)]
    p.plate(nose+[(2.50,.41),(2.50,1.58),(-1.70,1.58),(-1.86,1.375)],2.30,G,YZ(0),bevel=.012)
    # upper hull over the tracks
    a=[(1.575,-1.566,1.60),(1.575,-2.858,1.243),(1.575,-2.94,1.215),(1.25,-1.72,1.62),(1.25,-1.86,1.385),(1.25,-3.05,1.19),(1.575,2.43,1.61),(1.575,2.43,.99),(1.575,-2.94,.95),(1.14,-2.94,.95),(1.14,2.43,.99),(1.14,-3.0,1.19)]
    n=len(a); vs=a+[(-x,y,z) for x,y,z in a]; f=[(0,3,4),(0,4,1),(1,4,5),(1,5,2),(0,1,2,8),(0,8,7,6),(2,5,11,9,8),(7,8,9,10)]; F=f+[tuple(n+i for i in q[::-1]) for q in f]
    F+=[(3,n+3,n+4,4),(4,n+4,n+5,5),(0,6,n+6,n+0,n+3,3),(6,7,10,n+10,n+7,n+6)]; p._add(vs,F,G,bevel=.010,ang=.35)
    g=p.g
    # side plates: two panels with the lower edge stepped
    p.plate([(-.855,.965),(1.80,.975),(1.86,1.02),(2.425,1.025),(2.425,1.60),(-.855,1.60)],.012,G,YZ(1.578),bevel=.003)
    p.plate([(-.865,.965),(-1.80,.955),(-1.90,.99),(-2.93,.965),(-2.93,1.205),(-2.85,1.235),(-1.56,1.585),(-.865,1.595)],.012,G,YZ(1.578),bevel=.003)
    for y,z in((-.80,1.52),(-.80,1.05),(2.36,1.52),(2.36,1.10),(-.92,1.52),(-.92,1.05),(-2.86,1.17),(-2.86,1.02),(-1.62,1.51)): p.bolt((1.584,y,z),SX,.011,.008,G)
    for y in(0.05,.95,1.85): 
        for d in(-.035,.035): p.box((1.588,y+d,1.33),(.010,.016,.040),G,bevel=.002)
    # rear mud flap
    p.plate([(1.16,.0),(1.575,.0),(1.575,-.30),(1.20,-.30)],.010,G,T_((0,2.43,1.02),SX,V((0,-.62,.78))),bevel=.002); p.box((1.36,2.45,1.05),(.44,.05,.06),G)
    # under the deck: inner wall ribs behind the track
    for y in(-1.3,.3,1.6): p.box((1.17,y,.98),(.05,.06,.30),G,bevel=.004)
    # final drive with its bolted cover, swing arm stubs, bump stops
    p.lathe([(0,.300),(.05,.305),(.055,.285),(.10,.280),(.13,.20),(.16,.185)],G,M.Translation(V((1.06,*SPR)))@frame(SX).to_4x4(),n=36,caps=False)
    for k in range(14): a_=2*pi*k/14; p.bolt((1.112,SPR[0]+.292*math.cos(a_),SPR[1]+.292*math.sin(a_)),SX,.012,.014,G)
    for i,y in enumerate(WY): p.beam((1.20,y-.02,WZ),(1.20,y-.30 if i<6 else y+.02,WZ+.13),.06,.10,G,bevel=.01); p.cyl((1.13,y-.30 if i<6 else y,WZ+.13),(1.23,y-.30 if i<6 else y,WZ+.13),.085,G,n=18,bevel=.006); p.box((1.19,y+.05,.86),(.07,.10,.09),'rubber',bevel=.01)
    p.cyl((1.12,IDL[0],IDL[1]),(1.26,IDL[0],IDL[1]),.07,'steel',n=16); p.mirror(g)
    # deck: weld strips, plates and bolts between the casemate and the step
    p.box((0,-1.73,1.622),(2.44,.035,.012),G,bevel=.003)
    # driver's hatch and three periscopes on the left
    c=V((.93,-1.13,1.61)); ring(p,c,SZ,.28,.335,.035,G,32); p.lathe([(.03,.0),(.05,.05),(.052,.24),(.045,.285),(.012,.29)],G,M.Translation(c),n=32,caps=False); p.box(c+V((.0,.31,.030)),(.24,.06,.05),G,bevel=.008); p.cyl(c+V((-.15,.33,.036)),c+V((.15,.33,.036)),.018,G,n=10); p.tube([c+V((-.07,-.06,.05)),c+V((-.07,-.06,.085)),c+V((.07,-.06,.085)),c+V((.07,-.06,.05))],.009,G,n=6,sub=1)
    for x,y,a_ in((.70,-1.50,.30),(.93,-1.545,0),(1.16,-1.46,-.38)):
        R=M.Rotation(a_,3,'Z'); q=V((x,y,1.655)); p.box(q,(.19,.095,.10),G,R,bevel=.012); p.box(q+R@V((0,-.050,.012)),(.150,.006,.050),'glass',R,bevel=.001); p.box(q+V((0,0,.055)),(.205,.115,.014),G,R,bevel=.004)
    # cooling air grille in the step and the slatted covers on the right half of the deck
    for x0,x1,m in((-1.20,-.98,'black'),(-.95,-.70,G)): p.box(((x0+x1)/2,-1.80,1.49),(x1-x0,.13,.21),m,bevel=.006)
    p.plate([(-1.225,1.39),(-.675,1.39),(-.675,1.615),(-1.225,1.615)],.02,G,XZ(-1.868),holes=[[(-1.20,1.41),(-.98,1.41),(-.98,1.59),(-1.20,1.59)]],bevel=.003)
    for k in range(5): p.box((-1.09,-1.862,1.432+.034*k),(.22,.028,.006),G,M.Rotation(.6,3,'X'),bevel=.001)
    for x0,x1 in((-1.18,-.66),(-.60,-.08)):
        w=x1-x0; p.plate([(x0,-1.62),(x1,-1.62),(x1,-.78),(x0,-.78)],.022,G,XY(1.628),holes=[[(x0+.05,-1.57),(x1-.05,-1.57),(x1-.05,-.83),(x0+.05,-.83)]],bevel=.003); p.box(((x0+x1)/2,-1.20,1.617),(w-.09,.75,.004),'black',bevel=0)
        for k in range(17): p.box(((x0+x1)/2,-1.55+k*.0435,1.630),(w-.10,.022,.006),G,M.Rotation(-.55,3,'X'),bevel=0)
        for s in(0,1): bolts(p,row((x0+.025+s*(w-.05),-1.58,1.639),(x0+.025+s*(w-.05),-.82,1.639),6),SZ,.008,.007)
    # glacis: engine cover with hinges, handles, seam lines
    g0=V((0,-3.05,1.193)); d=V((0,1.19,.185)).normalized(); nn=V((0,-.185,1.19)).normalized(); gl=lambda x,t,h=0:g0+V((x,0,0))+d*t+nn*h
    def gp(o,t,mat=G,h=0,**k): p.plate(o,t,mat,T_(gl(0,0,h),SX,d),**k)
    gp([(-1.16,.10),(-.06,.10),(-.06,1.10),(-1.16,1.10)],.024,h=.006,bevel=.006); gp([(.06,.10),(1.16,.10),(1.16,1.10),(.06,1.10)],.024,h=.006,bevel=.006)
    for x in(-1.02,-.24,.24,1.02): p.box(gl(x,.095,.022),(.11,.075,.022),G,M((SX,d,nn)).transposed(),bevel=.004); p.cyl(gl(x-.05,.055,.026),gl(x+.05,.055,.026),.014,G,n=10)
    for x in(-.85,-.40,.40,.85): p.tube([gl(x-.06,.82,.018),gl(x-.06,.82,.055),gl(x+.06,.82,.055),gl(x+.06,.82,.018)],.008,G,n=6,sub=1)
    for x in(-1.11,-.11,.11,1.11): bolts(p,row(gl(x,.18,.018),gl(x,1.05,.018),7),nn,.009,.008)
    ring(p,gl(-.22,.42,.018),nn,.0,.075,.014,G,20); p.cyl(gl(.62,.52,.018),gl(.62,.52,.040),.055,G,n=18,bevel=.005)
    # towing cable on the glacis
    p.tube([gl(-1.05,.30,.036),gl(-.6,.345,.036),gl(0,.33,.040),gl(.6,.345,.036),gl(1.05,.30,.036)],.015,'steel',n=8,sub=6)
    for s in(-1,1): ring(p,gl(s*1.10,.295,.020),nn,.022,.048,.028,'steel',14)
    return p
def front():
    """front and rear fittings"""
    p=Part(PFX+'Fittings'); g=p.g
    # headlamp group in its bent guard, rubber flap
    c=V((1.40,-3.10,1.12)); o=[(-.195,-.14),(.195,-.14)]+[(.195*math.cos(a),.0+.165*math.sin(a)) for a in [math.radians(4+172*i/16) for i in range(17)]]; inn=[(x*.93,y*.93+(.004 if y>0 else 0)) for x,y in o]
    vs=[]; k=len(o)
    for q,dy in((o,-.13),(o,.12),(inn,.12),(inn,-.13)): vs+=[c+V((x,dy,z)) for x,z in q]
    f=[(a*k+i,a*k+(i+1)%k,((a+1)%4)*k+(i+1)%k,((a+1)%4)*k+i) for a in range(4) for i in range(k)]; p._add(vs,f,G,bevel=0)
    p.plate([(x,z) for x,z in inn],.02,G,T_(c+V((0,.07,0)),SX,SZ)); p.box(c+V((0,.10,-.02)),(.30,.10,.22),G,bevel=.01)
    p.lathe([(0,.0),(.0,.125),(.02,.135),(.10,.13)],G,M.Translation(c+V((0,-.035,.0)))@frame((0,1,0)).to_4x4()@M.Diagonal((1.2,.85,1,1)),n=28,caps=False)
    for x,m in((.065,'lamp'),(-.065,'glass')): p.lathe([(.02,0),(.013,.030),(.0,.047),(.012,.052),(.03,.053)],m,M.Translation(c+V((x,-.062,.005)))@frame((0,1,0)).to_4x4(),n=22,caps=False)
    p.box(c+V((0,-.045,-.062)),(.045,.02,.022),'black',bevel=.003)
    p.box((1.345,-3.00,.965),(.50,.16,.022),G,bevel=.005); p.plate([(1.09,.825),(1.585,.825),(1.585,.95),(1.09,.95)],.014,'rubber',XZ(-3.08),bevel=.002); p.box((1.34,-3.075,.955),(.50,.03,.03),G,bevel=.003); p.box((1.47,-2.975,1.09),(.20,.12,.24),G,bevel=.010)
    # lifting eye, towing eyes with shackle, bolts on the nose edge
    p.plate(circle(.075,22,(-3.115,1.123))+[],.045,G,YZ(.883),holes=[circle(.032,16,(-3.115,1.123))],bevel=.004); p.box((.883,-3.05,1.115),(.055,.05,.14),G,bevel=.006)
    p.plate([(-3.15,.80),(-3.05,.72),(-3.0,.72),(-3.0,.94),(-3.05,.94),(-3.15,.87)],.040,G,YZ(.86),holes=[circle(.022,12,(-3.105,.835))],bevel=.003); p.plate([(-3.15,.80),(-3.05,.72),(-3.0,.72),(-3.0,.94),(-3.05,.94),(-3.15,.87)],.040,G,YZ(.76),holes=[circle(.022,12,(-3.105,.835))],bevel=.003); p.cyl((.72,-3.105,.835),(.90,-3.105,.835),.020,'steel',n=12); p.tube([(.775,-3.105,.835),(.775,-3.17,.80),(.81,-3.20,.72),(.845,-3.17,.80),(.845,-3.105,.835)],.016,'steel',n=8,sub=4)
    bolts(p,row((.12,-3.058,1.155),(1.05,-3.058,1.155),8),(0,-1,0),.010,.010)
    # rear: tail lamp, lifting eye, step, towing eye
    p.box((1.36,2.475,1.42),(.20,.07,.13),G,bevel=.010); 
    for x,m in((1.41,'red'),(1.32,'red')): p.cyl((x,2.505,1.42),(x,2.522,1.42),.030,m,n=16,bevel=.004)
    p.plate(circle(.075,20,(2.55,1.50)),.045,G,YZ(1.05),holes=[circle(.032,14,(2.55,1.50))],bevel=.004)
    for z in(.72,.98,1.24): p.tube([(.88,2.50,z),(.88,2.60,z),(1.06,2.60,z),(1.06,2.50,z)],.012,G,n=8,sub=1)
    for x in(.70,.80): p.plate([(2.50,.58),(2.62,.60),(2.66,.65),(2.62,.70),(2.50,.76)],.030,G,YZ(x),holes=[circle(.022,12,(2.615,.65))],bevel=.003)
    p.mirror(g)
    # rear door, hinges, handle, pintle
    p.plate([(-.55,.62),(.55,.62),(.55,1.42),(-.55,1.42)],.035,G,XZ(2.512),bevel=.008); [p.cyl((-.62,2.53,z-.07),(-.62,2.53,z+.07),.024,G,n=12) or p.box((-.52,2.535,z),(.16,.018,.08),G,bevel=.003) for z in(.80,1.22)]; p.beam((.18,2.56,1.0),(.42,2.56,.90),.022,.030,'steel'); p.cyl((.18,2.52,1.0),(.18,2.58,1.0),.028,'steel',n=12); bolts(p,[(x,2.530,z) for x in(-.5,.5) for z in(.68,.92,1.15,1.37)],SY,.010,.010)
    p.box((0,2.53,.52),(.30,.05,.14),G,bevel=.008); p.cyl((0,2.55,.52),(0,2.68,.52),.036,'steel',n=16,bevel=.005); p.plate(circle(.055,18,(2.70,.52)),.04,'steel',YZ(0),holes=[circle(.025,12,(2.70,.52))],bevel=.003)
    return p
def road_wheel():
    p=Part(PFX+'Wheel'); T=frame(SX).to_4x4(); r=WR; TT='rubber'
    for s,full in((1,True),(-1,False)):
        U=M.Diagonal((1,1,s,1)); A=T@U
        p.lathe([(.040,r-.030),(.040,r-.006),(.046,r),(.119,r),(.125,r-.006),(.125,r-.034)],TT,A,n=32,caps=False)
        if full: p.lathe([(.125,r-.034),(.129,r-.050),(.118,r-.066),(.085,r-.080),(.052,r-.105),(.046,.140),(.050,.100),(.075,.090),(.078,.062),(.112,.058),(.118,.050),(.118,.030),(.126,.026),(.126,0)],G,A,n=24,caps=False); p.lathe([(.040,r-.030),(.040,.10)],G,A,n=16,caps=False)
        else: p.lathe([(.125,r-.034),(.118,r-.055),(.070,r-.090),(.055,.12),(.055,0)],G,A,n=16,caps=False); p.lathe([(.040,r-.030),(.040,.10)],G,A,n=16,caps=False)
    p.cyl((-.05,0,0),(.05,0,0),.10,G,n=16,caps=False)
    for k in range(10): a=2*pi*k/10; p.bolt((.046,.128*math.cos(a),.128*math.sin(a)),SX,.012,.014,G,washer=False)
    for k in range(0): a=2*pi*k/6; p.bolt((.076,.076*math.cos(a),.076*math.sin(a)),SX,.007,.008,G,washer=False)
    return p
def idler():
    p=Part(PFX+'Idler'); T=frame(SX).to_4x4(); r=RI
    for s in(1,-1):
        A=T@M.Diagonal((1,1,s,1)); p.lathe([(.040,.09),(.040,r-.004),(.046,r),(.114,r),(.120,r-.006),(.120,r-.030),(.105,r-.040),(.075,r-.060),(.066,.105),(.066,.085),(.092,.075),(.098,.050),(.098,0)],G,A,n=36,caps=False)
        for k in range(8): a=2*pi*(k+.5)/8; p.cyl((s*.0655,.125*math.cos(a),.125*math.sin(a)),(s*.068,.125*math.cos(a),.125*math.sin(a)),.012,'black',n=8)
    p.cyl((-.05,0,0),(.05,0,0),.09,G,n=20,caps=False)
    for k in range(8): a=2*pi*k/8; p.bolt((.066,.095*math.cos(a),.095*math.sin(a)),SX,.009,.012,G,washer=False)
    return p
NT=11
def sprocket(pitch):
    p=Part(PFX+'Sprocket'); rp=pitch*NT/2/pi; o=[]
    for k in range(NT):
        a=2*pi*k/NT
        for da,r in((-.50,rp-.030),(-.30,rp-.026),(-.18,rp-.002),(-.08,rp+.024),(.08,rp+.024),(.18,rp-.002),(.30,rp-.026)): b=a+da*2*pi/NT; o.append((r*math.cos(b),r*math.sin(b)))
    for s in(1,-1):
        p.plate(o,.024,G,YZ(s*.150),holes=[circle(.150,28)],bevel=.003)
        for k in range(NT): a=2*pi*(k+.5)/NT; p.bolt((s*.162,.188*math.cos(a),.188*math.sin(a)),(s,0,0),.012,.012,G,washer=False)
    T=frame(SX).to_4x4(); p.lathe([(-.162,.150),(-.162,.165),(-.13,.170),(.13,.170),(.162,.165),(.162,.150),(.130,.135),(.105,.120),(.105,.085),(.120,.075),(.122,.040),(.122,0)],G,T,n=36,caps=False)
    for k in range(10): a=2*pi*k/10; p.bolt((.105,.103*math.cos(a),.103*math.sin(a)),SX,.009,.012,G,washer=False)
    return p
def link(pitch):
    """one shoe: origin on its front pin, y runs along the chain to the next pin, +z looks into the loop"""
    p=Part(PFX+'Link'); P=pitch; m='track'
    p.box((0,P/2,.004),(.360,P*.70,.036),m,bevel=.005)
    o=[(-.155,P*.50-.055),(-.125,P*.50-.068),(.125,P*.50-.068),(.155,P*.50-.055),(.155,P*.50+.055),(.125,P*.50+.068),(-.125,P*.50+.068),(-.155,P*.50+.055)]; p.plate(o,.036,'pad',XY(-.031),bevel=.005)
    p.cyl((-.166,0,0),(.166,0,0),.021,m,n=6,caps=False)
    for s in(-1,1): p.box((s*.180,0,.0),(.032,.052,.046),m,bevel=.007)
    p.plate([(P*.5-.040,.020),(P*.5+.040,.020),(P*.5+.018,.085),(P*.5-.018,.085)],.030,m,YZ(0),bevel=0)
    return p
