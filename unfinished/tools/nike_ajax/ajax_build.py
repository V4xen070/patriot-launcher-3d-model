"""ajax_build.py : outer shell of the Nike Ajax launcher with the missile, from sizes measured on two DVIDS photos (battery NY-56). Metres. Nose -Y, left +X, up +Z, ground z=0.
Base points are given as (forward from the hinge, x, height over the hinge), points of beam, rail and missile as (distance from the nose tip, x, height over the missile axis)."""
import sys; sys.path.insert(0,'/root/work/src'); from kit import *
F0=2.2; HG=1.09
B=lambda f,x,h:V((x,F0-f,h+HG)); S=lambda d,x,z:V((x,d-8.071,z+1.733)); PIV=B(0,0,0)
FW,UP,SX=V((0,-1,0)),V((0,0,1)),V((1,0,0)); PFX='NikeAjax_'
def base_frame():
    p=Part(PFX+'Base'); W=.38; WF=.56; G='gray'
    g=p.g
    p.channel(B(1.34,W-.03,-.115),B(4.45,W-.03,-.115),.06,.085,.008,G,side=-1)
    p.beam(B(.40,W-.0,-.735),B(4.42,W+.02,-.735),.055,.06,G)
    # front fork: stands outside the truss on three struts
    for x in(-.030,.030): p.plate([(-.045,0),(.045,0),(.045,.13),(.028,.19),(-.028,.19),(-.045,.13)],.012,G,T_(B(4.50,WF+x,-.10),FW,UP),bevel=.002)
    p.box(B(4.50,WF,-.055),(.050,.080,.09),G); p.cyl(B(4.50,WF-.085,.055),B(4.50,WF+.045,.055),.013,'steel',n=14,bevel=.002); p.cyl(B(4.50,WF-.105,.055),B(4.50,WF-.085,.055),.024,'steel',n=16,bevel=.003); p.cyl(B(4.50,WF+.045,.055),B(4.50,WF+.058,.055),.022,'steel',n=6)
    p.beam(B(4.50,WF-.005,-.06),B(4.45,W+.035,-.725),.060,.050,G,up=SX); p.beam(B(4.46,WF-.01,.02),B(4.02,W+.015,-.13),.05,.06,G,up=UP); p.beam(B(4.48,WF-.02,-.01),B(4.43,W-.01,-.15),.075,.040,G,up=SX)
    p.beam(B(4.42,W+.0,-.72),B(4.42,W+.0,-.155),.060,.060,G,up=FW); p.box(B(4.43,W+.02,-.75),(.12,.12,.014),G)
    # rear fork: the post stands outside the truss, its lower strut runs back to the bottom chord
    for x in(-.030,.030): p.plate([(-.040,0),(.040,0),(.040,.15),(.022,.20),(-.022,.20),(-.040,.15)],.012,G,T_(B(2.36,WF+x,-.11),FW,UP),bevel=.002)
    p.cyl(B(2.36,WF-.05,.055),B(2.36,WF+.05,.055),.013,'steel',n=14,bevel=.002); p.box(B(2.36,WF,-.215),(.072,.080,.24),G); p.box(B(2.36,WF-.10,-.135),(.16,.055,.05),G)
    p.beam(B(2.355,WF-.005,-.30),B(2.30,W+.0,-.72),.065,.045,G,up=SX); p.beam(B(2.39,WF-.01,.02),B(2.92,W+.015,-.13),.045,.065,G)
    p.beam(B(2.46,W-.02,-.16),B(2.46,W-.02,-.71),.045,.05,G,up=FW)
    p.tube([B(2.31,WF,-.02),B(2.24,WF,.00),B(2.20,WF,.05),B(2.22,WF,.085),B(2.25,WF,.095)],.009,'steel',n=8)
    # low stops in the middle and the struts
    for f,x in((3.40,.235),(3.40,.300)): p.plate([(-.035,-.13),(.035,-.13),(.035,-.01),(.018,.02),(-.018,.02),(-.035,-.01)],.014,G,T_(B(f,x,0),FW,UP),bevel=.002)
    p.box(B(3.40,.29,-.125),(.17,.10,.016),G)
    p.box(B(3.387,W+.015,-.25),(.06,.135,.05),G); p.beam(B(3.387,W,-.27),B(3.387,W,-.71),.05,.06,G,up=FW)
    p.beam(B(3.42,W+.02,-.235),B(3.62,W+.01,-.13),.03,.035,G); p.beam(B(3.35,W+.02,-.235),B(3.14,W+.01,-.13),.03,.035,G)
    p.plate([(-.14,0),(.14,0),(.04,.13),(-.04,.13)],.012,G,T_(B(3.387,W+.035,-.765),FW,UP),bevel=.002)
    p.beam(B(4.36,W+.025,-.19),B(3.45,W+.025,-.72),.03,.052,G); p.beam(B(2.40,W+.025,-.15),B(3.33,W+.025,-.73),.03,.055,G)
    p.beam(B(2.27,W+.02,-.17),B(1.44,W+.02,-.665),.032,.05,G); p.beam(B(.47,W+.02,-.075),B(1.28,W+.02,-.665),.032,.05,G)
    p.beam(B(1.34,W+.0,-.15),B(1.34,W+.0,-.70),.055,.06,G,up=FW); p.plate([(-.095,0),(.095,0),(.095,-.045),(.032,-.15),(-.032,-.15),(-.095,-.045)],.014,G,T_(B(1.34,W+.028,-.10),FW,UP),bevel=.002)
    # node with the lashing eye: two triangular cheeks on a foot plate
    for x in(.022,.080): p.plate([(-.150,-.095),(.150,-.095),(.150,-.060),(.040,.085),(-.035,.085),(-.150,-.060)],.012,G,T_(B(1.35,W+x,-.735),FW,UP),holes=[circle(.020,14,(.03,-.01))],bevel=.0015)
    p.box(B(1.35,W+.050,-.836),(.095,.31,.016),G); p.cyl(B(1.34,W+.0,-.745),B(1.34,W+.105,-.745),.016,'steel',n=12,bevel=.002); p.cyl(B(1.25,W+.022,-.775),B(1.25,W+.10,-.775),.011,'steel',n=10)
    p.tube([B(1.24,W+.10,-.775),B(1.21,W+.105,-.80),B(1.205,W+.105,-.85),B(1.24,W+.10,-.885),B(1.28,W+.10,-.85),B(1.27,W+.10,-.80),B(1.245,W+.10,-.775)],.007,'steel',n=6,sub=4)
    # lifting ring lying over the chord
    p.box(B(1.36,W+.0,-.055),(.06,.09,.03),G); p.tube([B(1.42+.045*math.sin(a)-.03*math.cos(a),W-.01-.03*math.cos(a),-.005+.055*math.cos(a)) for a in [2*pi*i/12 for i in range(13)]],.0095,'steel',n=8,sub=2)
    # rear frame
    p.channel(B(.40,W-.0,-.75),B(.40,W-.0,-.03),.10,.14,.012,G,up=FW); p.plate([(-.17,0),(.12,0),(.12,.03),(.03,.22),(-.07,.22)],.012,G,T_(B(.42,W+.055,-.79),FW,UP),bevel=.002); p.box(B(.38,W+.0,-.785),(.14,.32,.018),G)
    p.beam(B(1.34,W-.03,-.085),B(.30,W-.0,-.02),.055,.07,G)      # upper chord climbs to the hinge
    for h in(-.03,-.75):
        for a in(-.05,.05): p.bolt(B(.40+a,W+.05,h+(.06 if h<-.5 else -.05)),SX,.009,.012,'steel')
    for f in(1.75,2.65,3.2,3.75,4.2): p.bolt(B(f,W-.0,-.115),SX,.008,.010,G)
    # hinge post at the rear corner: a closed box that carries the side arm
    p.box(B(.13,W+.02,-.45),(.13,.30,.72),G,bevel=.008); p.box(B(.12,W+.02,-.075),(.20,.42,.016),G)
    for h in(-.70,-.44,-.18): p.box(B(-.04,W+.085,h),(.12,.13,.09),G); 
    # hinge bearing
    p.box(B(.10,W-.14,-.09),(.09,.40,.10),G); p.cyl(B(0,W-.185,0),B(0,W-.095,0),.055,G,n=28,bevel=.005,up=UP); p.box(B(.0,W-.14,-.045),(.075,.15,.12),G)
    for a in range(4): p.bolt(B(.035*math.cos(a*pi/2+.8),W-.095,.035*math.sin(a*pi/2+.8)),SX,.006,.008,'steel',washer=False)
    p.mirror(g)
    # cross members
    for f,h,s in((.40,-.735,.07),(1.34,-.735,.055),(2.46,-.735,.055),(3.387,-.735,.055),(4.42,-.735,.06),(4.43,-.21,.06)): p.beam(B(f,-W,h),B(f,W,h),s,s,G)
    for f in(.85,1.87): p.beam(B(f-.4,-W+.02,-.735),B(f+.4,W-.02,-.735),.035,.035,G)
    # screw jack in front
    p.box(B(4.52,0,-.255),(.30,.16,.08),G); p.cyl(B(4.60,0,-.72),B(4.60,0,-.245),.052,G,n=28,bevel=.004); p.cyl(B(4.60,0,-.245),B(4.60,0,-.203),.066,G,n=28,bevel=.006); p.cyl(B(4.60,0,-1.02),B(4.60,0,-.70),.034,'steel',n=24)
    p.lathe([(0,.165),(.012,.175),(.028,.172),(.040,.120),(.052,.060),(.075,.050)],G,M.Translation(B(4.60,0,-1.09)),n=40)
    p.cyl(B(4.60,0,-.23),B(4.79,0,-.23),.012,'steel',n=12); p.cyl(B(4.78,-.13,-.23),B(4.78,.02,-.23),.009,'steel',n=10); p.cyl(B(4.77,-.13,-.23),B(4.84,-.13,-.23),.012,G,n=10,bevel=.003)
    # two boxes on the front face
    p.box(B(4.63,.18,-.56),(.30,.24,.38),G,bevel=.006); p.box(B(4.752,.18,-.56),(.27,.008,.34),G,bevel=.002); p.box(B(4.55,-.19,-.50),(.26,.16,.46),G,bevel=.006); p.box(B(4.633,-.19,-.50),(.22,.008,.40),G,bevel=.002)
    for x,f,h,w,hh in((.18,4.756,-.56,.12,.14),(-.19,4.637,-.50,.095,.17)):
        for a in(-w,w):
            for b in(-hh,hh): p.bolt(B(f,x+a,h+b),FW,.006,.006,'steel',washer=False)
    p.cyl(B(4.62,.30,-.70),B(4.62,.355,-.70),.034,G,n=18,bevel=.004); p.cyl(B(4.62,.355,-.70),B(4.62,.375,-.70),.024,'steel',n=14,bevel=.003)
    p.chain([B(4.70,.27,-.75),B(4.71,.27,-.86),B(4.71,.265,-1.0),B(4.73,.26,-1.06)],.0045,.045,'steel')
    return p
def base_gear():
    """cabinets, reservoir, pipes between the trusses: plain closed boxes"""
    p=Part(PFX+'Gear'); G='gray'
    def cab(f0,f1,h0,h1,x=.315,doors=1):
        p.box(B((f0+f1)/2,0,(h0+h1)/2),(2*x,f1-f0,h1-h0),G,bevel=.010,seg=2)
        for s in(-1,1):
            w=(f1-f0)/doors
            for i in range(doors):
                c=f0+w*(i+.5); p.plate(rrect(w-.05,h1-h0-.06,.018,3),.010,G,T_(B(c,s*(x+.005),(h0+h1)/2),FW,UP),bevel=.002)
                for e in(-1,1): p.cyl(B(c-w/2+.03,s*(x+.012),(h0+h1)/2+e*(h1-h0)*.30-.03),B(c-w/2+.03,s*(x+.012),(h0+h1)/2+e*(h1-h0)*.30+.03),.008,G,n=10)
                p.box(B(c+w/2-.055,s*(x+.018),(h0+h1)/2),(.018,.022,.07),'steel',bevel=.004); p.box(B(c+w/2-.055,s*(x+.030),(h0+h1)/2-.02),(.010,.030,.016),'steel',bevel=.003)
                for e in(-1,1):
                    for k in range(5): p.bolt(B(c-w/2+.055+(w-.11)*k/4,s*(x+.010),(h0+h1)/2+e*((h1-h0)/2-.045)),(s,0,0),.0045,.005,'steel',washer=False)
    cab(3.56,4.36,-.64,-.165,doors=1); cab(2.88,3.25,-.64,-.225); cab(2.46,2.865,-.64,-.215)
    for f0,f1,h in((3.60,3.94,-.165),(3.98,4.32,-.165),(2.92,3.21,-.225),(2.50,2.83,-.215)):
        c=B((f0+f1)/2,0,h+.004); p.plate(rrect(.54,f1-f0-.02,.02,3),.010,G,T_(c,SX,FW),bevel=.002)
        for a in(-1,0,1):
            for b in(-1,1): p.bolt(c+V((a*.245,b*((f1-f0)/2-.03),.005)),UP,.006,.006,'steel',washer=True)
        for a in(-.10,.10): p.tube([c+V((a-.04,0,.004)),c+V((a-.04,0,.022)),c+V((a+.04,0,.022)),c+V((a+.04,0,.004))],.0045,'steel',n=6,sub=2)
    for s in(-1,1):
        p.plate([(-.13,-.075),(.13,-.075),(.13,.075),(-.06,.075),(-.13,.02)],.014,G,T_(B(2.66,s*.327,-.36),FW,UP),bevel=.003)
        for i,f in enumerate((4.24,4.13,4.02)):      # three capped sockets at the foot of the front cabinet
            p.cyl(B(f,s*.323,-.545),B(f,s*.357,-.545),.040,G,n=28,bevel=.004); p.cyl(B(f,s*.357,-.545),B(f,s*.367,-.545),.031,'steel',n=24,bevel=.003); p.tube([B(f,s*.368,-.56),B(f-.01,s*.377,-.60),B(f+.02,s*.365,-.63)],.0035,'steel',n=5,sub=3)
        for f in(4.12,3.95): p.cyl(B(f,s*.323,-.30),B(f,s*.337,-.30),.018,'black',n=16,bevel=.002)
        for i in range(12): p.bolt(B(2.505,s*.321,-.62+i*.036),(s,0,0),.004,.004,'steel',washer=False)
    for i in range(7): p.box(B(4.366,0,-.24-i*.032),(.34,.012,.012),G,bevel=.002)      # louvres
    # conduits along the left and right chord
    for s in(-1,1):
        x=s*.388; p.box(B(4.03,s*.395,-.115),(.05,.075,.095),G,bevel=.006,seg=2)
        for i in range(4): h=-.085-i*.018; p.tube([B(3.99,x,h),B(3.90,x,h),B(3.72+i*.006,x,h),B(3.665+i*.012,x-s*.01,h-.008),B(3.64+i*.012,x-s*.06,h-.012)],.0055,G,n=7,sub=4)
        p.tube([B(3.20,x,-.21),B(3.10,x,-.205),B(3.0,x,-.135),B(2.9,x,-.13),B(2.45,x,-.13),B(2.40,x-s*.05,-.13),B(2.20,x-s*.05,-.13),B(1.6,x,-.10),B(1.0,x,-.075),B(.5,x,-.05)],.0065,G,n=8,sub=4)
        p.box(B(3.13,s*.385,-.19),(.045,.075,.05),G,bevel=.004); p.tube([B(3.24,s*.36,-.25),B(3.245,s*.37,-.34),B(3.28,s*.36,-.40),B(3.33,s*.33,-.41)],.010,'rubber',n=8,sub=4)
        for f in(3.85,2.75,1.85,1.2): p.box(B(f,x,-.115 if f>3 else -.10),(.020,.02,.075 if f>3 else .03),'steel',bevel=.002)
    # pressure reservoir with straps, hoses to the lifting cylinder
    c=lambda f:B(f-.07,.235,-.215); p.lathe([(0,0),(.012,.045),(.035,.075),(.075,.095),(.45,.095),(.49,.075),(.513,.045),(.525,0)],G,M.Translation(c(2.10))@frame(V((0,1,0))).to_4x4(),n=36)
    for f in(1.98,1.68): p.cyl(c(f-.012),c(f+.012),.0985,'steel',n=36,bevel=.002); p.box(B(f-.07,.235,-.335),(.05,.05,.06),G)
    p.cyl(c(1.575),c(1.54),.022,'steel',n=14,bevel=.003); p.tube([c(1.54),B(1.47,.25,-.22),B(1.44,.25,-.28),B(1.47,.24,-.36),B(1.58,.18,-.40),B(1.75,.09,-.41)],.015,'rubber',n=10,sub=6)
    p.tube([c(1.85)+V((.06,0,-.075)),c(1.83)+V((.085,0,-.055)),c(1.78)+V((.10,0,-.03))],.005,'steel',n=6,sub=4)
    p.tube([B(2.44,-.18,-.30),B(2.2,-.17,-.30),B(1.9,-.14,-.34),B(1.6,-.10,-.385)],.012,'rubber',n=10,sub=6); p.tube([B(2.44,-.10,-.42),B(2.25,-.14,-.44),B(1.9,-.13,-.45),B(1.35,-.08,-.43)],.010,'rubber',n=8,sub=6)
    # hydraulic lines along the bottom, valve block, cable looms with clips
    p0=p; p=Part(PFX+'Lines')
    for s in(-1,1):
        for i in range(3):
            x=s*(.330-.022*i); z=-.690; p.tube([B(3.50,x,z),B(3.2,x,z),B(2.7,x,z),B(2.2,x,z),B(1.7,x,z),B(1.15,x,z),B(.80,x,z),B(.72,x-s*.02,z+.03),B(.70,x-s*.03,z+.12+.03*i)],.0075,('steel','gray','rubber')[i],n=8,sub=4)
        for f in(3.1,2.65,2.1,1.65,1.05): p.box(B(f,s*.308,-.690),(.085,.022,.024),G,bevel=.003); p.bolt(B(f,s*.308,-.678),UP,.006,.008,'steel')
        for i in range(4): x=s*(.30-.017*i); p.tube([B(2.44,x,-.27-.01*i),B(2.34,x,-.28),B(2.22,x+s*.02,-.24),B(1.95,x+s*.03,-.155),B(1.6,x+s*.03,-.13),B(1.2,x+s*.02,-.12),B(.75,x,-.115),B(.45,x-s*.02,-.14),B(.30,x-s*.04,-.20)],.0065,'rubber' if i%2 else 'gray',n=7,sub=5)
        for f in(1.9,1.5,1.05,.7): p.box(B(f,s*.292,-.140 if f<1.8 else -.150),(.075,.018,.026),'steel',bevel=.003)
    p.box(B(.98,-.16,-.60),(.16,.26,.12),G,bevel=.006); p.box(B(.98,-.16,-.533),(.12,.20,.018),G)
    for i in range(3): p.cyl(B(.90+i*.08,-.16,-.53),B(.90+i*.08,-.16,-.48),.017,'steel',n=16,bevel=.003); p.cyl(B(.90+i*.08,-.16,-.48),B(.90+i*.08,-.16,-.465),.026,'black',n=18,bevel=.003)
    for i in range(3): p.tube([B(.90+i*.08,-.085,-.60),B(.90+i*.08,-.04,-.60),B(.95+i*.09,.0,-.62),B(1.1+i*.1,.05,-.62),B(1.35,.10+.03*i,-.655),B(1.8,.12+.03*i,-.665)],.009,'rubber',n=9,sub=5)
    p.box(B(1.02,.18,-.60),(.12,.20,.14),G,bevel=.006); p.cyl(B(1.12,.18,-.60),B(1.20,.18,-.60),.030,'steel',n=20,bevel=.004); p.cyl(B(1.02,.18,-.53),B(1.02,.18,-.50),.032,G,n=22,bevel=.003); p.cyl(B(1.02,.18,-.50),B(1.02,.18,-.494),.027,'plate',n=22)
    for i in range(9): p.box(B(2.875-.0,-.24+i*.06,-.43),(.012,.012,.36),G,bevel=.002)
    for s in(-1,1):      # stencilled data plates and small junction boxes on the truss
        p.box(B(3.75,s*.330,-.40),(.005,.16,.10),'plate',bevel=.001); p.box(B(3.06,s*.332,-.45),(.012,.10,.13),G,bevel=.003); p.box(B(3.06,s*.340,-.40),(.012,.05,.02),'plate',bevel=.001)
        p.box(B(1.72,s*.395,-.075),(.06,.12,.05),G,bevel=.006); [p.cyl(B(1.72+q,s*.425,-.075),B(1.72+q,s*.445,-.075),.012,'steel',n=14,bevel=.002) for q in(-.03,.03)]
    p.box(B(2.30,0,-.42),(.16,.10,.20),G,bevel=.006); p.beam(B(2.30,-.36,-.50),B(2.30,.36,-.50),.08,.06,G)
    return p0,p
def outrigger(s):
    """side arm at the rear, tapered box; measured on both photos out to 2.1 m, the end with its screw jack is assumed"""
    p=Part(PFX+'Arm_'+('L' if s>0 else 'R')); G='gray'; x0,x1=.535,2.42; t=.20; top=lambda x:-.10-.105*(x-.4); bot=lambda x:-.82+.105*(x-.4)
    T=T_(B(0,0,0),SX*s,UP); ol=[(x0,bot(x0)),(x1,bot(x1)),(x1,top(x1)),(x0,top(x0))]; p.plate(ol,t,G,T,bevel=.006)
    for k in(-1,1):      # stiffening frame and hatch on the faces
        p.plate([(x0+.06,bot(x0)+.03),(x0+.09,bot(x0)+.03),(x0+.09,top(x0)-.03),(x0+.06,top(x0)-.03)],.012,G,T@M.Translation((0,0,k*(t/2+.004))),bevel=.002)
        for xx in(1.15,1.80): p.plate([(xx-.015,bot(xx)+.02),(xx+.015,bot(xx)+.02),(xx+.015,top(xx)-.02),(xx-.015,top(xx)-.02)],.010,G,T@M.Translation((0,0,k*(t/2+.003))),bevel=.002)
        for xx,ww in((.85,.36),): p.plate(rrect(ww,.34,.03,3,(xx,-.46)),.006,G,T@M.Translation((0,0,k*(t/2+.002))),bevel=.0015); [p.bolt(T@V((xx+a*ww*.45,-.46+b*.145,k*(t/2+.005))),T.to_3x3()@V((0,0,k)),.006,.006,'steel',washer=False) for a in(-1,0,1) for b in(-1,1)]
    p.beam(B(0,s*(x0+.02),top(x0)+.006),B(0,s*x1,top(x1)+.006),t+.03,.012,G); p.beam(B(0,s*(x0+.02),bot(x0)-.006),B(0,s*x1,bot(x1)-.006),t+.03,.012,G)
    # hinge to the base
    p.cyl(B(0,s*.485,-.80),B(0,s*.485,-.07),.026,'steel',n=20,bevel=.004)
    for h in(-.70,-.44,-.18): p.cyl(B(0,s*.485,h-.04),B(0,s*.485,h+.04),.045,G,n=24,bevel=.004)
    for h in(-.57,-.31): p.cyl(B(0,s*.485,h-.085),B(0,s*.485,h+.085),.045,G,n=24,bevel=.004); p.box(B(0,s*.52,h),(.07,.08,.14),G)
    # short stubs underneath, seen at 1.74 and 1.90 m
    for xx in(1.74,1.90): p.cyl(B(0,s*xx,bot(xx)-.075),B(0,s*xx,bot(xx)),.026,G,n=16,bevel=.003)
    # end jack
    p.box(B(0,s*(x1+.045),-.47),(.09,.17,.30),G,bevel=.006); c=x1+.10; p.cyl(B(0,s*c,-.66),B(0,s*c,-.24),.052,G,n=28,bevel=.004); p.cyl(B(0,s*c,-.24),B(0,s*c,-.205),.066,G,n=28,bevel=.006); p.cyl(B(0,s*c,-1.02),B(0,s*c,-.64),.034,'steel',n=24)
    p.lathe([(0,.165),(.012,.175),(.028,.172),(.040,.120),(.052,.060),(.075,.050)],G,M.Translation(B(0,s*c,-1.09)),n=40); p.cyl(B(-.12,s*c,-.185),B(.05,s*c,-.185),.010,'steel',n=10); p.cyl(B(0,s*c,-.205),B(0,s*c,-.17),.016,'steel',n=12); p.cyl(B(-.12,s*c,-.19),B(-.12,s*c,-.125),.012,G,n=10,bevel=.003)
    return p

# ---------------------------------------------------------------- beam, rail, lifting cylinder
def sect(p,outl,x0,x1,mat,bevel=.004):
    """prism with a side outline of (d,z) points between x0 and x1 (stowed position)"""
    T=T_(S(0,(x0+x1)/2,0),V((0,1,0)),UP); p.plate(outl,abs(x1-x0),mat,T,bevel=bevel)
def tree(p,d,w,hole,sk):
    """cross-tree on the beam that carries the rail, with the outer rests that sit in the forks of the base"""
    G='gray'; p.box(S(d,0,-.525),(.86,.10,.062),G); p.box(S(d,0,-.565),(.30,w+.03,.02),G)
    for q in(-.085,.085): p.box(S(d+q*.5,0,-.590),(.22,.014,.055),G,bevel=.002)
    for s in(-1,1):
        a,b=V((s*.415,-.500)),V((s*.135,-.800)); c=(a+b)/2; e=(b-a).normalized(); L=(b-a).length
        T=T_(S(d,c.x,c.y),V((0,1,0)),V((e.x,0,e.y))); wt=.055; wb=w/2
        p.plate([(-wt,-L/2),(wt,-L/2),(wb+sk,L/2-.05),(wb+sk,L/2),(-wb+sk,L/2),(-wb+sk,L/2-.05)],.022,G,T,holes=[circle(.019,14,(0,.0))] if hole else [],bevel=.002)
        p.plate([(.13*s,-.80),(.13*s,-.555),(.40*s,-.555),(.40*s,-.52)][::s],.014,G,T_(S(d,0,0),SX,UP),bevel=.002)
        # rest block with the locking pin
        p.box(S(d,s*.425,-.445),(.075,.11,.115),G,bevel=.006,seg=2); p.box(S(d-.066,s*.425,-.440),(.060,.022,.14),G); p.box(S(d+.066,s*.425,-.440),(.060,.022,.14),G)
        p.cyl(S(d,s*.462,-.425),S(d,s*.490,-.425),.024,G,n=20,bevel=.004); p.cyl(S(d-.10,s*.425,-.395),S(d+.10,s*.425,-.395),.011,'steel',n=12); p.cyl(S(d,s*.425,-.555),S(d,s*.425,-.50),.030,'steel',n=16,bevel=.003)
        for q in(-.034,.034): p.bolt(S(d+q,s*.463,-.478),(s,0,0),.007,.008,'steel')
        p.box(S(d,s*.27,-.485),(.24,.05,.018),G)
def beam_part():
    p=Part(PFX+'Beam'); G='gray'; top=lambda d:-.62 if d<9.55 else -.62+.03*(d-9.55)/.6; bot=lambda d:-.77-.075*min(1,(d-5.82)/1.78) if d<9.35 else -.845+.125*(d-9.35)/.95
    ds=(5.82,7.60,9.35,9.55,10.20); sect(p,[(d,top(d)) for d in ds]+[(d,bot(d)) for d in ds[::-1]],-.128,.128,G,bevel=.003)
    for f,s in((top,1),(bot,-1)):      # lips of the top and bottom sheets
        for a,b in zip(ds,ds[1:]): sect(p,[(a,f(a)+s*.001),(b,f(b)+s*.001),(b,f(b)+s*.009),(a,f(a)+s*.009)],-.142,.142,G,bevel=.0015)
    for i,d in enumerate((5.94,6.268,6.47,6.728,7.06,7.39,7.735,8.170,8.60,8.984,9.21)):
        r=.062 if i<7 else .092
        for s in(-1,1):
            z=(top(d)+bot(d))/2+.006; p.cyl(S(d,s*.127,z),S(d,s*.132,z),r,G,n=28,bevel=.0015)
            for k in range(4): a=pi/4+k*pi/2; p.bolt(S(d+(r-.012)*math.cos(a),s*.131,z+(r-.012)*math.sin(a)),(s,0,0),.0045,.005,'steel',washer=False)
    tree(p,5.77,.16,True,0); tree(p,7.98,.17,False,-.03)
    p.box(S(5.815,0,-.695),(.26,.012,.16),G)
    # saddles between beam and rail
    for d in(6.36,): p.box(S(d,0,-.605),(.12,.10,.03),G); p.box(S(d,0,-.545),(.10,.07,.11),G,bevel=.006); p.cyl(S(d,-.075,-.555),S(d,.075,-.555),.016,'steel',n=14)
    for s in(-1,1): p.box(S(6.36,s*.115,-.585),(.055,.075,.075),G); p.beam(S(6.38,s*.146,-.60),S(6.33,s*.146,-.79),.012,.028,G); p.cyl(S(6.38,s*.13,-.615),S(6.38,s*.165,-.615),.013,'steel',n=12)
    # electric head at the front
    p.box(S(5.70,0,-.63),(.20,.14,.10),G,bevel=.008,seg=2); p.cyl(S(5.64,.05,-.60),S(5.40,.05,-.585),.040,G,n=24,bevel=.004); p.cyl(S(5.41,.05,-.586),S(5.33,.05,-.580),.026,'black',n=20,bevel=.003); p.cyl(S(5.64,-.07,-.60),S(5.52,-.07,-.60),.050,G,n=24,bevel=.005); p.cyl(S(5.53,-.07,-.60),S(5.47,-.07,-.60),.030,'black',n=20,bevel=.003)
    for k in range(3): p.cyl(S(5.62-k*.05,.05,-.60+.003*k),S(5.605-k*.05,.05,-.60+.003*k),.046,'steel',n=24,bevel=.002)
    p.tube([S(5.34,.05,-.58),S(5.27,.05,-.60),S(5.26,.06,-.70),S(5.33,.08,-.79),S(5.47,.10,-.80),S(5.62,.11,-.74),S(5.74,.11,-.70)],.011,'rubber',n=10,sub=6)
    p.tube([S(5.47,-.07,-.60),S(5.40,-.07,-.62),S(5.36,-.09,-.72),S(5.45,-.12,-.83),S(5.60,-.13,-.84),S(5.72,-.12,-.76)],.009,'rubber',n=8,sub=6)
    # hinge: hub, wide top sheet, crank for the lifting cylinder
    p.cyl(PIV+V((-.188,0,0)),PIV+V((.188,0,0)),.050,G,n=32,bevel=.004); p.box(S(10.09,0,-.604),(.56,.38,.014),G)
    for s in(-1,1):
        p.plate([(9.98,-.62),(10.30,-.59),(10.345,-.625),(10.345,-.70),(10.20,-.735),(9.98,-.72)],.016,G,T_(S(0,s*.150,0),V((0,1,0)),UP),bevel=.002)
        p.plate([(10.10,-.60),(10.33,-.60),(10.575,-1.0),(10.555,-1.045),(10.495,-1.05),(10.10,-.77)],.020,G,T_(S(0,s*.062,0),V((0,1,0)),UP),bevel=.003); p.cyl(S(10.521,s*.050,-1.003),S(10.521,s*.082,-1.003),.040,G,n=24,bevel=.003)
        p.box(S(9.98,s*.24,-.625),(.05,.12,.04),G)
        for k in range(4): p.bolt(S(9.95+k*.09,s*.22,-.597),UP,.008,.009,'steel')
    p.box(S(10.10,0,-.572),(.46,.40,.050),G,bevel=.008,seg=2); p.beam(S(9.88,0,-.594),S(9.62,0,-.612),.30,.010,G)
    for k in range(5):
        for s in(-1,1): p.bolt(S(9.94+k*.08,s*.205,-.548),UP,.007,.008,'steel')
    for s in(-1,1):
        for i in range(2):
            z=-.652-.022*i; q=s*.1385; dz=lambda d:.0; P=[S(5.95,q,z),S(6.6,q,z),S(7.4,q,z),S(8.4,q,z),S(9.3,q,z),S(9.62,q,z+.004),S(9.85,q+s*.02,z+.03),S(10.05,q+s*.06,z+.075),S(10.25,q+s*.07,z+.07),S(10.36,q+s*.05,z+.0),S(10.40,q+s*.03,z-.08)]; p.tube(P,.0075,'gray' if i else 'steel',n=8,sub=3)
        for d in(6.12,6.60,7.22,7.56,8.40,8.80,9.40): p.box(S(d,s*.137,-.663),(.022,.022,.058),G,bevel=.002); p.bolt(S(d,s*.148,-.663),(s,0,0),.005,.006,'steel',washer=False)
        for d in(6.05,6.85,7.55,8.35,8.80,9.10): p.box(S(d,s*.135,-.700),(.010,.012,.13),G,bevel=.002) if False else None
    for i in range(24): d=5.90+i*.165; [p.bolt(S(d,s*.1355,-.6105 if d<9.5 else -.6105),UP,.005,.006,G,washer=False) for s in(-1,1)]
    p.cyl(S(10.521,-.090,-1.003),S(10.521,.090,-1.003),.020,'steel',n=18,bevel=.002)
    return p
HF=(3.359,3.535),(3.770,4.007,4.247); HM=(5.141,5.375,5.61,6.228,6.493,6.708,6.932,7.154,7.365,7.572,7.775,8.37,8.57,8.769,8.971,9.17,9.371,9.575)
def rail_part():
    p=Part(PFX+'Rail'); G='gray'; W=.076; zt,zb,zh=-.240,-.485,-.364
    ol=[(3.12,zt),(9.79,zt),(9.79,zb),(3.30,zb),(3.12,-.42)]; hl=[circle(.053,26,(d,zh)) for d in HF[0]]+[circle(.074,28,(d,zh)) for d in HF[1]]+[circle(.070,26,(d,zh)) for d in HM]
    for s in(-1,1):
        p.plate(ol,.009,G,T_(S(0,s*(W-.0045),0),V((0,1,0)),UP),holes=hl)
        for d in(4.36,4.58,4.80,5.01): p.box(S(d,s*(W+.002),zh),(.006,.012,.20),G,bevel=.0015)
    sect(p,[(3.06,zt),(9.81,zt),(9.81,zt+.010),(3.06,zt+.010)],-.105,.105,G,bevel=.002)
    for x in(-.050,.050): p.box(S(6.45,x,zt+.016),(.018,6.55,.014),G,bevel=.002)
    sect(p,[(3.29,zb),(9.79,zb),(9.79,zb-.010),(3.29,zb-.010)],-.084,.084,G,bevel=.002)
    # sloped front sheet with two round openings
    a,b=S(3.30,0,zb-.004),S(3.015,0,-.408); T=T_((a+b)/2,SX,b-a); L=(b-a).length; p.plate([(-.084,-L/2),(.084,-L/2),(.084,L/2-.05),(.055,L/2),(-.055,L/2),(-.084,L/2-.05)],.010,G,T,holes=[circle(.036,20,(0,.045)),circle(.030,20,(0,-.075))],bevel=.0015)
    for s in(-1,1): p.plate([(3.02,-.405),(3.13,-.36),(3.13,-.43),(3.05,-.42)],.009,G,T_(S(0,s*(W-.0045),0),V((0,1,0)),UP))
    # cradle under the missile
    oval=[(.055*math.cos(2*pi*i/20),-.315+.036*math.sin(2*pi*i/20)) for i in range(20)]
    for d in(3.115,3.165): p.plate([(-.088,-.425),(.088,-.425),(.105,-.300),(.170,-.215),(.170,-.125),(.146,-.125),(.128,-.190),(.060,-.205),(-.060,-.205),(-.128,-.190),(-.146,-.125),(-.170,-.125),(-.170,-.215),(-.105,-.300)],.010,G,T_(S(d,0,0),SX,UP),holes=[oval],bevel=.0015)
    for s in(-1,1): p.box(S(3.14,s*.158,-.170),(.024,.05,.085),G); p.box(S(3.14,s*.098,-.305),(.012,.05,.12),G); p.bolt(S(3.14,s*.170,-.175),(s,0,0),.010,.012,'steel')
    p.box(S(3.14,0,-.196),(.10,.05,.014),'rubber',bevel=.003)
    # shoes for the booster
    for d in(7.215,9.60): p.box(S(d,0,-.219),(.15,.10,.026),G); [p.box(S(d,s*.066,-.200),(.018,.10,.030),G) for s in(-1,1)]
    p.box(S(9.785,0,-.36),(.15,.012,.22),G)
    for i in range(3): p.tube([S(3.35,-.035+.03*i,-.455),S(4.5,-.035+.03*i,-.460),S(6.0,-.035+.03*i,-.455),S(7.5,-.035+.03*i,-.460),S(9.6,-.035+.03*i,-.455)],.010,'rubber',n=8,sub=3)
    for d in(4.05,5.25,6.35,7.05,7.88,8.67,9.47): p.box(S(d,0,-.452),(.13,.03,.030),G,bevel=.003)
    for i in range(33):
        d=3.25+i*.2
        for s in(-1,1): p.bolt(S(d,s*.092,-.230),UP,.0065,.007,'steel')
    # shackles and the slack chain
    for d in(3.60,4.42):
        p.box(S(d,0,zb-.018),(.016,.035,.022),G); p.chain([S(d,0,zb-.022),S(d,0,zb-.125)],.0045,.045,'steel')
    p.chain([S(4.98,.03,zb-.01),S(5.02,.03,-.62),S(5.10,.03,-.71),S(5.22,.03,-.715),S(5.33,.03,-.64),S(5.44,.03,-.55),S(5.50,.03,zb-.01)],.0075,.060,'rust')
    p.tube([S(5.07,-.03,zb),S(5.10,-.03,-.57),S(5.20,-.02,-.63),S(5.33,-.05,-.62),S(5.42,-.07,-.60)],.012,'rubber',n=10,sub=6)
    # rail grips: round plate, lever with a ball, clamp bodies
    for s in(-1,1):
        for d in(6.045,8.215):
            p.cyl(S(d,s*(W+.001),zh),S(d,s*(W+.012),zh),.082,G,n=32,bevel=.002)
            for k in range(6): a=k*pi/3+.3; p.bolt(S(d+.068*math.cos(a),s*(W+.011),zh+.068*math.sin(a)),(s,0,0),.005,.005,'steel',washer=False)
            for q in(-.024,.024): p.plate([(-.012,-.055),(.012,-.055),(.012,.03),(.0,.045),(-.012,.03)],.010,G,T_(S(d+q,s*(W+.030),zh),SX,UP) if False else T_(S(d+q,s*(W+.028),zh),V((s,0,0)),UP),bevel=.0015)
            p.cyl(S(d-.036,s*(W+.032),zh),S(d+.036,s*(W+.032),zh),.009,'steel',n=12); p.beam(S(d,s*(W+.034),zh-.01),S(d+.035,s*(W+.050),zh+.085),.010,.012,'steel'); p.lathe([(0,0),(.004,.010),(.012,.0145),(.020,.010),(.024,0)],'steel',M.Translation(S(d+.037,s*(W+.052),zh+.080)),n=14)
        for d in(5.77,8.00):
            p.box(S(d,s*(W+.030),-.400),(.050,.13,.15),G,bevel=.005); p.box(S(d,s*(W+.035),-.480),(.065,.16,.026),G); p.cyl(S(d,s*(W+.052),-.395),S(d,s*(W+.080),-.395),.020,G,n=18,bevel=.003); p.box(S(d,s*.27,-.408),(.22,.045,.035),G)
            for q in(-.045,.045): p.box(S(d+q,s*(W+.058),-.40),(.012,.020,.13),G,bevel=.002)
        p.box(S(5.915,s*(W+.0035),-.33),(.003,.055,.075),'plate',bevel=.0005)
    p.box(S(7.90,-.135,-.375),(.09,.30,.115),G,bevel=.006); p.box(S(7.90,-.183,-.375),(.006,.24,.08),G)
    for k in range(6): p.bolt(S(7.80+k*.04,-.186,-.342),(-1,0,0),.004,.004,'steel',washer=False)
    return p
CP=(2.25,-.41); PIN=(-.25,-.36)      # cylinder end on the base, crank pin on the lowered beam
def cylinder():
    p=Part(PFX+'Cylinder'); a,b=B(CP[0],0,CP[1]),B(PIN[0],0,PIN[1]); e=(b-a).normalized(); T=M.Translation(a)@frame(e).to_4x4(); G='gray'
    p.lathe([(.05,0),(.055,.055),(.075,.066),(.13,.066),(.135,.058),(1.32,.058),(1.325,.068),(1.41,.068),(1.425,.055),(1.445,.050),(1.45,.034)],G,T,n=40)
    p.cyl(a-SX*.032,a+SX*.032,.040,G,n=24,bevel=.003); p.box(a+e*.045,(.055,.07,.07),G); p.cyl(a-SX*.065,a+SX*.065,.018,'steel',n=16)
    for d in(.16,1.30): p.box(a+e*d+V((0,0,.066)),(.045,.05,.03),G); p.cyl(a+e*d+V((0,0,.075)),a+e*d+V((0,0,.110)),.014,'steel',n=12,bevel=.002)
    p.tube([a+e*.16+V((0,0,.10)),a+e*.22+V((0,0,.112)),a+e*.40+V((0,0,.092)),a+e*1.05+V((0,0,.092)),a+e*1.24+V((0,0,.112)),a+e*1.30+V((0,0,.10))],.008,'steel',n=8,sub=4)
    for k in range(8): v=T.to_3x3()@V((.056*math.cos(k*pi/4),.056*math.sin(k*pi/4),0)); p.bolt(a+e*1.41+v,e,.006,.007,'steel',washer=False)
    return p,a,e
def rod(a,e):
    p=Part(PFX+'Rod'); b=B(PIN[0],0,PIN[1]); p.cyl(b-e*1.42,b-e*.05,.032,'chrome',n=28); p.cyl(b-e*.10,b-e*.03,.040,'gray',n=24,bevel=.003); p.cyl(b-SX*.048,b+SX*.048,.040,'gray',n=28,bevel=.003); return p,b

# ---------------------------------------------------------------- missile and booster (outer skin only)
RB=.1525; _rho=(1.15**2+RB**2)/(2*RB)
def rad(d):
    """outline of the missile body: pointed nose, cylinder, tapered tail"""
    if d<1.15: return max(0,math.sqrt(_rho**2-(1.15-d)**2)+RB-_rho)
    if d<5.93: return RB
    t=(d-5.93)/(6.56-5.93); return RB-(RB-.128)*t*t*(3-2*t) if t<1 else .128
def Mx(d,a,r):
    """point at distance d from the tip, angle a from up towards the left side, radius r"""
    return S(d,r*math.sin(a),r*math.cos(a))
def fin(p,ang,sec,mat,roll=0):
    """thin surface: sec is a list of (r, dLE, dTE, thickness, LE bevel, TE bevel, TE thickness) from root to tip"""
    er=V((math.sin(ang),0,math.cos(ang))); et=V((math.cos(ang),0,-math.sin(ang))); o=S(0,0,0); vs=[]
    for r,a,b,t,l,q,te in sec:
        l=min(l,(b-a)*.45); q=min(q,(b-a)*.45)
        for d,h in((a,.0006),(a+l,t/2),(b-q,t/2),(b,te/2)): vs+=[o+V((0,d,0))+er*r+et*h]
        for d,h in((b,te/2),(b-q,t/2),(a+l,t/2),(a,.0006)): vs+=[o+V((0,d,0))+er*r-et*h]
    n=8; k=len(sec); fs=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k-1) for j in range(n)]+[tuple(range(n))[::-1],tuple(range((k-1)*n,k*n))]
    p._add(vs,fs,mat)
def tunnel(p,ang,d0,d1,w,h,mat,step=None):
    """long raised cover on the body, rounded in front"""
    vs=[]; er=V((math.sin(ang),0,math.cos(ang))); et=V((math.cos(ang),0,-math.sin(ang)))
    L=[d0+x for x in(0,.006,.02,.045,.08,.13,.19,.27,.36,.43)]+[1.5,2.29]+([2.31] if True else [])+[3.225,3.235,4.4,5.65,5.93,6.05,6.15,6.25,6.35,6.45,d1]; L=[d for d in L if d<=d1]
    for d in L:
        x=d-d0; f=math.sqrt(max(0,1-max(0,1-x/.16)**2)); wd=max(.004,w*f); g=min(1,x/.33); g=g*g*(3-2*g); base=rad(d); rt=base+max(.002,h*min(1,.25+g))
        if d<1.15: rt=max(base+.002,min(rt,RB+h)); 
        e=.010 if f>.4 else .002; y=lambda u,r: S(d,0,0)+et*u+er*(math.sqrt(max(0,r*r-u*u)))
        vs+=[y(-wd,base-.006),y(-wd,base+.0035),y(-wd+e,base+.0045),y(-wd+e+.006,rt-.0015),y(-wd*.45,rt),y(0,rt),y(wd*.45,rt),y(wd-e-.006,rt-.0015),y(wd-e,base+.0045),y(wd,base+.0035),y(wd,base-.006)] if wd>.02 else [y(u*wd,base+(k)*(rt-base)) for u,k in((-1,-1),(-1,0),(-.8,.5),(-.6,1),(-.3,1),(0,1),(.3,1),(.6,1),(.8,.5),(1,0),(1,-1))]
    n=11; k=len(L); fs=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(k-1) for j in range(n-1)]+[tuple(range(n))[::-1],tuple(range((k-1)*n,k*n))]; p._add(vs,fs,mat)
Q4=[pi/4+k*pi/2 for k in range(4)]; T0=T_(S(0,0,0),SX,UP)      # local z runs from the nose to the tail after the turn below
AX=M.Translation(S(0,0,0))@frame(V((0,1,0))).to_4x4()
def missile():
    p=Part(PFX+'Missile'); W='white'; n=80
    pr=[(0,0),(.004,.0045),(.012,.0070)]+[(d,rad(d)) for d in(.03,.06,.10,.15,.20,.26,.32)]
    def ring(d): r=rad(d); return [(d-.0035,r),(d-.002,r-.0025),(d+.002,r-.0025),(d+.0035,r)]      # joint groove
    pr+=ring(.37)+[(d,rad(d)) for d in(.45,.53,.62)]+ring(.70)+[(d,rad(d)) for d in(.80,.90,1.0,1.15,1.7)]+ring(2.30)+[(2.7,RB)]+ring(3.23)+[(d,rad(d)) for d in(4.4,5.93,6.04,6.14,6.25,6.35,6.45,6.56,6.60)]
    p.lathe(pr,W,AX,n=n)
    for k in range(4): tunnel(p,k*pi/2,.72,6.52,.066,.0185,W)
    for i,a in enumerate(Q4):
        er=V((math.sin(a),0,math.cos(a))); et=V((math.cos(a),0,-math.sin(a)))
        # movable canard on its fairing
        fin(p,a,[(.160,.905,1.500,.030,.16,.05,.004),(.250,1.195,1.4925,.018,.10,.03,.003),(.338,1.478,1.4855,.004,.003,.002,.002)],W)
        p.plate([(.93,-.021),(1.02,-.026),(1.55,-.026),(1.62,-.018),(1.62,.018),(1.55,.026),(1.02,.026),(.93,.021)],.014,W,T_(S(0,0,0)+er*(RB+.001),V((0,1,0)),et),bevel=.003)
        for s in(-1,1):
            for q in(-.016,.016): c=S(1.27+q,0,0)+er*.180+et*s*.011; p.cyl(c,c+et*s*.006,.0085,W,n=12,bevel=.001); p.cyl(c+et*s*.006,c+et*s*.0065,.005,'dark',n=8,caps='top')
        # small aft fin with its round base and the rounded tip
        fin(p,a,[(.145,2.00,2.305,.016,.10,.02,.006),(.180,2.13,2.305,.012,.06,.02,.006),(.214,2.262,2.302,.010,.01,.008,.006)],W)
        c=S(2.265,0,0)+er*.214; p.lathe([(0,0),(.006,.006),(.016,.0085),(.052,.0085),(.058,.006),(.060,0)],W,M.Translation(S(2.255,0,0)+er*.216)@frame(V((0,1,0))).to_4x4(),n=12)
        p.lathe([(-.004,.050),(.0015,.050),(.0025,.047),(.0025,0)],W,M.Translation(S(2.20,0,0)+er*(RB-.001))@frame(er,(0,1,0)).to_4x4(),n=28)
        for k in range(4): b=k*pi/2+.5; q=S(2.20+.038*math.cos(b),0,0)+et*.038*math.sin(b); q+=er*(math.sqrt(RB**2-(.038*math.sin(b))**2)+.0005); p.cyl(q,q+er*.002,.0045,'dark',n=8,caps='top')
        # round window behind the joint
        p.lathe([(-.004,.036),(.002,.036),(.003,.033),(.003,.026)],W,M.Translation(S(2.48,0,0)+er*(RB-.0005))@frame(er,(0,1,0)).to_4x4(),n=28,caps=False); p.lathe([(-.002,.027),(.0018,.026),(.0022,0)],'glass',M.Translation(S(2.48,0,0)+er*(RB-.0002))@frame(er,(0,1,0)).to_4x4(),n=24)
        # main wing: pure delta with the control strip at the trailing edge
        fin(p,a,[(.140,3.64,5.570,.040,.42,.0,.040),(.42,4.678,5.570,.026,.24,.0,.026),(.664,5.580,5.5925,.009,.006,.0,.008)],W)
        fin(p,a,[(.150,5.5725,5.652,.038,.001,.055,.006),(.42,5.5725,5.667,.0245,.001,.055,.005),(.664,5.595,5.682,.0085,.001,.05,.004),(.684,5.660,5.683,.005,.008,.01,.003)],W)
        p.plate([(3.66,-.012),(3.80,-.032),(5.55,-.036),(5.64,-.030),(5.64,.030),(5.55,.036),(3.80,.032),(3.66,.012)],.018,W,T_(S(0,0,0)+er*(RB+.001),V((0,1,0)),et),bevel=.004)
        for s in(-1,1):
            for k in range(8): d=3.98+k*.21; c=S(d,0,0)+er*(RB+.022)+et*s*.0175; p.cyl(c,c+et*s*.0045,.0055,'dark',n=8,caps='top')
            for d in(5.60,): p.box(S(d,0,0)+er*.20+et*s*.020,(.030,.05,.012),W,R=M((et,V((0,1,0)),er)).transposed(),bevel=.003); p.box(S(d,0,0)+er*.40+et*s*.014,(.022,.04,.010),W,R=M((et,V((0,1,0)),er)).transposed(),bevel=.002)
        # access covers between the tunnels
        for d,l,wd in((1.76,.20,.075),(3.42,.24,.085),(6.12,.20,.080)):
            m=4; r=rad(d)+.0012; vs=[]; 
            for k in range(m+1): b=a+(k/m-.5)*wd*2/r; vs+=[Mx(d-l/2,b,rad(d-l/2)+.0012),Mx(d+l/2,b,rad(d+l/2)+.0012),Mx(d-l/2,b,rad(d-l/2)-.004),Mx(d+l/2,b,rad(d+l/2)-.004)]
            f=[(k*4,k*4+1,k*4+5,k*4+4) for k in range(m)]+[(k*4,k*4+4,k*4+6,k*4+2) for k in range(m)]+[(k*4+1,k*4+3,k*4+7,k*4+5) for k in range(m)]+[(0,2,3,1),(m*4,m*4+1,m*4+3,m*4+2)]; p._add(vs,f,W)
            for e in(-1,1):
                for k in(0,1,2): b=a+(k/2-.5)*(wd*2-.024)/r; q=Mx(d+e*(l/2-.012),b,rad(d+e*(l/2-.012))+.001); p.cyl(q,q+(q-S(d+e*(l/2-.012),0,0)).normalized()*.0012,.004,'dark',n=6,caps='top')
    # screws of the tunnels
    for k in range(4):
        for s in(-1,1):
            for i in range(26): d=1.25+i*.205; u=s*.0605; r=rad(d)+.004; a=k*pi/2+u/r; q=Mx(d,a,r-.0008); p.cyl(q,q+(q-S(d,0,0)).normalized()*.0018,.0038,'dark',n=6,caps='top')
    p.lathe([(6.40,.1335),(6.405,.1365),(6.50,.1325),(6.505,.130)],W,AX,n=n,caps=False)
    return p
def booster():
    p=Part(PFX+'Booster'); G='bgray'; n=88
    # coupling collar and cone
    p.lathe([(6.530,.150),(6.530,.186),(6.537,.194),(6.560,.197),(6.585,.194),(6.600,.176),(6.630,.156),(6.80,.142),(7.02,.128),(7.035,.126),(7.035,.112),(7.01,.106),(6.66,.110)],G,AX,n=n,caps=False)
    p.lathe([(6.66,.142),(6.665,.08),(6.665,0)],'dark',AX,n=32,caps=False)
    for a in Q4:
        er=V((math.sin(a),0,math.cos(a))); et=V((math.cos(a),0,-math.sin(a))); o=S(0,0,0); T=T_(o,V((0,1,0)),er)
        p.plate([(6.575,.145),(6.575,.192),(7.235,.200),(7.235,.150),(7.18,.150),(7.075,.122),(7.02,.108),(6.75,.125)],.012,G,T,bevel=.002)
        p.plate([(6.575,-.016),(6.90,-.022),(7.20,-.034),(7.245,-.026),(7.245,.026),(7.20,.034),(6.90,.022),(6.575,.016)],.012,G,T_(o+er*.196+V((0,0,0)),V((0,1,0)),et),bevel=.002)
        c=o+V((0,7.205,0))+er*.200; [p.bolt(c+et*s*.017,er,.007,.009,'steel') for s in(-1,1)]
    # motor body
    p.lathe([(7.215,0),(7.215,.100),(7.205,.108),(7.205,.120),(7.215,.128),(7.225,.176),(7.150,.182),(7.142,.188),(7.142,.200),(7.150,.207),(7.262,.207),(7.270,.2095),(7.285,.2095),(7.292,.205),(7.355,.205),(7.359,.2035),(7.363,.205),(9.770,.205),(9.773,.2025),(9.777,.2025),(9.780,.2065),(9.80,.2065),(9.805,.205),(10.35,.205),(10.395,.202),(10.418,.194),(10.421,.180),(10.40,.176),(10.38,.118),(10.36,.085),(10.30,0)],G,AX,n=n)
    p.lathe([(10.36,.084),(10.41,.128),(10.455,.152),(10.460,.152),(10.460,.146),(10.41,.120),(10.34,.075),(10.33,0)],'dark',AX,n=40)
    p.box(S(8.55,0,.2058),(.012,2.40,.004),G,bevel=.0012)
    for s in(-1,1): p.box(S(7.215,s*.10,-.196),(.03,.10,.04),G)
    # three fins
    for a in(0,2*pi/3,4*pi/3):
        er=V((math.sin(a),0,math.cos(a))); et=V((math.cos(a),0,-math.sin(a)))
        fin(p,a,[(.195,FN[0],FN[1],.034,.26,.24,.004),(.62,FN[0]+(FN[2]-FN[0])*.5,FN[1]+(FN[3]-FN[1])*.5,.022,.17,.16,.003),(FN[4],FN[2],FN[3],.010,.09,.09,.002)],G)
        for s in(-1,1):
            p.plate([(FN[0]+.12,-.012),(FN[1]-.10,-.012),(FN[1]-.10,.012),(FN[0]+.12,.012)],.022,G,T_(S(0,0,0)+er*.212+et*s*.021,V((0,1,0)),et),bevel=.003)
            for k in range(7): c=S(FN[0]+.17+k*.09,0,0)+er*.222+et*s*.024; p.bolt(c,er,.0055,.006,'steel',washer=False)
            for k in range(10): f=k/9; r=.26+.72*f; d=(FN[0]+FN[1])/2*(1-(r-.2)/.85)+(FN[2]+FN[3])/2*(r-.2)/.85; t=.034-(.024)*(r-.195)/.855; c=S(d,0,0)+er*r+et*s*(t/2-.0005); p.cyl(c,c+et*s*.0015,.0055,G,n=8,caps='top')
    return p
FN=[9.51,10.355,9.83,10.075,1.055]
