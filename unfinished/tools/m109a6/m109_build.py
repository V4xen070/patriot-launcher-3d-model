"""m109_build.py : outer shell of the M109A6 for screen display: turret, gun group, travel lock, rear fittings. The chassis is the one of the XM975 Roland (m109_hull.py).
Proportions from public DVIDS photos. Outside only: the hull and the turret are empty, the gun is a plain tube, nothing inside is modelled. Metres, front -Y, left +X, up +Z."""
import sys; sys.path.insert(0,'/root/work/src'); from m109_hull import *; import m109_hull as H; import numpy as np
YC=.867; Z0=1.672; TRUN=V((.06,-.05,2.08)); GR=4.6      # turret axis, turret underside, gun pivot, gun angle on the march
W=lambda z:1.47-(1.47-1.30)*(z-Z0)/(ROOF-Z0); SL=lambda y:2.45+.25*(y+.46)/.91      # half width of the turret, height of the sloping front roof
def quad(p,vs,mat,t=.02): p._add(vs,[tuple(range(len(vs)))],mat)
def handle(p,a,b,n,h=.04,r=.009,mat=G): a,b,n=V(a),V(b),V(n); p.tube([a,a+n*h,b+n*h,b],r,mat,n=6,sub=1)
def hinge(p,c,ax,l=.12,r=.018,mat=G): c,ax=V(c),V(ax).normalized(); p.cyl(c-ax*l/2,c+ax*l/2,r,mat,n=10)
def eye(p,c,n,mat=G): ring(p,c,n,.020,.045,.028,mat,14)
def hull():
    p=H.hull(); g=p.g
    ring(p,(0,YC,1.617),SZ,1.16,1.24,.030,G,64)
    # exhaust mouth on the right edge of the deck, tow cable eyes, fuel filler lids
    x,y,z=-1.42,-1.24,1.650; p.cyl((x,y,z),(x,y+.34,z),.075,'black',n=22,caps=False); p.lathe([(0,.075),(0,.060),(.12,.058)],'black',M.Translation(V((x,y,z)))@frame(SY).to_4x4(),n=22,caps=False); p.cyl((x,y+.10,z),(x,y+.11,z),.06,'black',n=22); p.box((x,y+.36,z-.03),(.20,.08,.11),G,bevel=.015)
    # hose from the elbow on the glacis over the right edge
    p.cyl((-1.02,-2.08,1.32),(-1.02,-2.08,1.475),.040,G,n=16,bevel=.004); p.lathe([(0,.058),(.02,.058),(.02,.036)],G,M.Translation(V((-1.02,-2.08,1.352))),n=18,caps=False); p.tube([(-1.02,-2.08,1.47),(-1.05,-2.08,1.515),(-1.10,-2.08,1.525),(-1.16,-2.08,1.527)],.043,G,n=12,sub=3); p.tube([(-1.15,-2.08,1.527),(-1.34,-2.09,1.532),(-1.52,-2.10,1.515),(-1.60,-2.105,1.455),(-1.625,-2.11,1.37)],.034,'rubber',n=12,sub=5); p.cyl((-1.185,-2.08,1.527),(-1.20,-2.08,1.528),.039,'steel',n=14)
    for x,y in((1.30,-.98),(1.30,-1.62),(-1.36,-1.70)): p.lathe([(0,.085),(.018,.085),(.026,.075),(.026,0)],G,M.Translation(V((x,y,1.612))),n=22,caps=False)
    return p
def fittings():
    """headlamps, eyes, rear door from the common chassis, then the folded spades, flaps and grab irons of the M109A6"""
    p=H.front(); g=p.g
    for f in p.bm.faces:      # the mirrored half keeps its groups below g, otherwise it would be mirrored back
        if f[p.L]>100000: f[p.L]=100000-f[p.L]
    # folded rear spades: blade, two arms, pivots, strut
    p.plate([(.70,1.08),(1.42,1.08),(1.42,1.52),(1.34,1.60),(.78,1.60),(.70,1.52)],.035,G,XZ(2.80),bevel=.006)
    p.plate([(2.56,1.50),(2.80,1.60),(2.80,1.56),(2.60,1.44)],.70,G,YZ(1.06),bevel=.004)
    for x in(.78,1.30):
        p.plate([(2.50,.46),(2.62,.44),(2.70,.52),(2.72,1.05),(2.86,1.30),(2.86,1.58),(2.78,1.62),(2.62,1.18),(2.56,.66),(2.50,.62)],.045,G,YZ(x),bevel=.005)
        p.cyl((x-.05,2.60,.53),(x+.05,2.60,.53),.052,G,n=18,bevel=.006); p.bolt((x+.05,2.60,.53),SX,.020,.016,G,washer=False)
    p.cyl((.78,2.60,.53),(1.30,2.60,.53),.026,'steel',n=12); p.beam((1.04,2.52,.98),(1.04,2.80,1.36),.05,.05,G); p.cyl((.96,2.52,.98),(1.12,2.52,.98),.035,G,n=14)
    for z in(1.18,1.46): p.beam((.74,2.822,z),(1.38,2.822,z),.035,.022,G,up=SY,bevel=.003)
    p.box((1.36,2.56,1.54),(.16,.22,.10),G,bevel=.012); p.cyl((1.46,2.60,1.42),(1.46,2.60,1.60),.030,G,n=14,bevel=.004)
    p.mirror(g)
    p.box((.02,2.55,1.515),(.95,.09,.10),G,bevel=.010); bolts(p,row((-.40,2.596,1.515),(.44,2.596,1.515),5),SY,.010,.010); handle(p,(-.16,2.532,1.28),(.10,2.532,1.32),SY,.05,.010)
    # foot of the travel lock on the nose: three gussets, a big trapezoid plate, five fingers on a pin, cheeks of the pivot
    for x in(-.17,.05,.27): p.plate([(-3.045,1.17),(-3.30,1.12),(-3.325,1.03),(-3.10,.75),(-3.03,.75)],.026,G,YZ(x),bevel=.004)
    p.beam((-.17,-3.19,.905),(.27,-3.19,.905),.030,.050,G,bevel=.004)
    p.plate([(-.275,1.06),(.375,1.06),(.375,1.10),(.175,1.40),(-.075,1.40),(-.275,1.10)],.022,G,XZ(-3.348),bevel=.004)
    for x in(-.17,-.06,.05,.16,.27): p.beam((x,-3.352,1.115),(x,-3.346,.935),.030,.024,G,bevel=.005)
    p.cyl((-.32,-3.338,1.015),(.42,-3.338,1.015),.013,'steel',n=12); [p.box((x,-3.338,1.015),(.018,.045,.045),'steel',bevel=.004) for x in(-.315,.415)]
    for x in(-.065,.165): p.plate([(-3.345,1.40),(-3.345,1.10),(-3.05,1.14),(-3.035,1.20),(-3.19,1.34)],.022,G,YZ(x),bevel=.004)
    for s in(-1,1): p.plate([(-3.35,1.33),(-3.24,1.33),(-3.235,1.44),(-3.26,1.475),(-3.32,1.475),(-3.35,1.44)],.026,G,YZ(.05+s*.200),bevel=.005); p.box((.05+s*.315,-3.285,1.372),(.21,.060,.026),G,bevel=.005)
    p.cyl((-.21,-3.29,1.425),(.31,-3.29,1.425),.022,'steel',n=14)
    for s in(-1,1):      # springs of the lock
        a=.05+s*.24; p.tube([(a+s*(.17*i/54),-3.29+.034*math.cos(i*pi/4),1.425+.034*math.sin(i*pi/4)) for i in range(55)],.0065,'steel',n=5,sub=1); p.box((a+s*.185,-3.275,1.415),(.022,.08,.10),G,bevel=.004)
    return p
LOCK=V((.05,-3.29,1.425))
def lock():
    """travel lock standing up; folds back and lies over the glacis on its own short prop, as on the photos of vehicles ready to fire"""
    p=Part(H.PFX+'Lock'); y=LOCK.y; ax=TRUN.z+(TRUN.y-y)*math.tan(math.radians(GR)); r=.145; x0=TRUN.x
    for s in(-1,1): p.plate([(s*.045,1.40),(s*.125,1.40),(s*.150,1.52),(s*.145,1.78),(s*.195,2.02),(s*.205,ax+.03),(s*.165,ax+.05),(s*r,ax+.03)]+[(s*r*math.cos(a),ax-r*math.sin(a)) for a in [math.radians(q) for q in(20,40,60,78)]]+[(s*.030,ax-r-.055),(s*.085,1.95),(s*.075,1.62)],.055,G,T_((x0-.0,y,0),SX,SZ),bevel=.006)
    p.box((x0,y,1.80),(.26,.12,.17),G,bevel=.012); p.box((x0,y,1.545),(.30,.10,.085),G,bevel=.010); p.cyl((x0,y-.02,1.88),(x0,y-.02,ax-r-.03),.036,G,n=14); p.box((x0,y,ax-r-.045),(.20,.075,.045),G,bevel=.008)
    p.cyl((x0-.16,y,1.425),(x0+.16,y,1.425),.040,G,n=16,bevel=.005)
    for s in(-1,1): p.bolt((x0+s*.10,y-.062,1.845),(0,-1,0),.012,.012,G); p.bolt((x0+s*.10,y-.062,1.755),(0,-1,0),.012,.012,G)
    p.tube([(x0-.13,y-.06,1.60),(x0-.22,y-.09,1.60),(x0-.26,y-.09,1.66)],.012,'steel',n=8,sub=1)
    # prop: points to the rear while the lock stands, rests on the engine cover when it lies
    p.plate([(y+.02,2.02),(y+.02,2.12),(y+.235,2.085),(y+.235,2.055)],.030,G,YZ(x0),bevel=.004); p.cyl((x0,y+.225,2.07),(x0,y+.250,2.07),.026,'rubber',n=12)
    return p
def body():
    """turret body as one closed block with the gun opening cut into its front"""
    def meet(*pl): A=np.array([q[:3] for q in pl],float); return tuple(np.linalg.solve(A,[q[3] for q in pl]))
    def pl(a,b,c): a,b,c=(np.array(q,float) for q in(a,b,c)); n=np.cross(b-a,c-a); return (*n,n@a)
    ZT=2.47; b0=(1.47,2.33,Z0); b1=(1.47,-.10,Z0); b2=(1.00,-.57,Z0); fr=(.84,-.47,ZT-.01)
    side=pl(b0,b1,(1.30,2.33,ROOF)); facet=pl(b1,b2,fr); front=pl(b2,(-1.0,-.57,Z0),fr); slope=pl((0,-.46,2.45),(1,-.46,2.45),(0,.45,ROOF)); roof=(0,0,1,ROOF)
    c1=meet(front,facet,slope); c2=meet(facet,side,slope); c3=meet(side,slope,roof); c4=(1.30,2.33,ROOF); L=[b0,b1,b2,c1,c2,c3,c4]; vs=L+[(-x,y,z) for x,y,z in L]; m=7
    f=[(0,1,4,5,6),(1,2,3,4)]; F=f+[tuple(m+i for i in q[::-1]) for q in f]+[(2,m+2,m+3,3),(3,m+3,m+4,m+5,5,4),(5,m+5,m+6,6),(0,6,m+6,m+0),(0,m+0,m+1,m+2,2,1)]
    q=Part('tmp_b'); q._add(vs,F,G,bevel=.016,ang=.2,seg=2); o=q.obj(); c=Part('tmp_c'); c.plate([(-.80,1.70),(.24,1.70),(.24,2.90),(-.80,2.90)],.90,G,YZ(.08),bevel=0); k=c.obj(); d=o.modifiers.new('b','BOOLEAN'); d.operation='DIFFERENCE'; d.solver='EXACT'; d.object=k
    bpy.context.view_layer.update(); b=bmesh.new(); b.from_object(o,bpy.context.evaluated_depsgraph_get()); bmesh.ops.triangulate(b,faces=b.faces[:],quad_method='BEAUTY',ngon_method='EAR_CLIP')
    for x in(k,o): bpy.data.objects.remove(x)
    return b,dict(c1=c1,c2=c2,c3=c3,side=side,facet=facet)
def turret():
    p=Part(H.PFX+'Turret'); b,K=body(); p.join(b,G); p.cyl((0,YC,1.622),(0,YC,Z0+.01),1.13,G,n=64)
    # dark lining of the opening, nothing behind it
    a0,a1,y1,z0,z1=-.366,.526,.236,1.704,2.68; q=[V((x,y,z)) for z in(z0,z1) for x,y in((a0,-.56),(a1,-.56),(a1,y1),(a0,y1))]; bb=bmesh.new(); vv=[bb.verts.new(t) for t in q]; mid=V((.08,-.1,2.2))
    for f in((0,1,2,3),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        t=bb.faces.new([vv[i] for i in f]); t.normal_update()
        if t.normal.dot(mid-t.calc_center_median())<0: t.normal_flip()
    # side linings follow the sloping roof
    for v,(y,z) in zip(vv[4:],((-.50,2.42),(-.50,2.42),(y1,2.625),(y1,2.625))): v.co.y=y; v.co.z=z
    p.join(bb,'black')
    for s,x in((1,.56),(-1,-.40)):      # bolted frame beside the opening
        n=V((0,-1,.13)).normalized(); p.beam((x+s*.03,-.578,1.70),(x+s*.03,-.482,2.43),.085,.018,G,up=n,bevel=.004); bolts(p,row((x+s*.03,-.588,1.76),(x+s*.03,-.494,2.38),6),n,.011,.010)
    nr=lambda s:V((s*(ROOF-Z0),0,1.47-1.30)).normalized(); sd=lambda s,y,z,h=0:V((s*W(z),y,z))+nr(s)*h
    def pan(s,o,t,mat=G,h=0,**k):
        n=nr(s); u=n.cross(SY)*(1 if n.cross(SY).z>0 else -1); c=V((s*W(2.2),0,2.2))+n*h; p.plate([(y,(z-2.2)*1.0137) for y,z in o],t,mat,T_(c,SY,u),**k)
    R=lambda y0,y1,z0,z1,c=.03:[(y0+c,z0),(y1-c,z0),(y1,z0+c),(y1,z1-c),(y1-c,z1),(y0+c,z1),(y0,z1-c),(y0,z0+c)]
    # right side: footman loops, pole bundle, rolled canvas, strip along the lower edge
    for z in(1.80,2.02,2.24,2.46):
        for y in(.02,.28,.54,.80,1.06): 
            if z<2.4 or y>.2: c=sd(-1,y,z,.010); p.box(c,(.022,.050,.012),G,M.Rotation(.165,3,'Y'),bevel=.003); p.box(c+nr(-1)*.012,(.010,.030,.020),G,M.Rotation(.165,3,'Y'),bevel=.002)
    for k in range(4): z=2.06+.052*k; p.cyl(sd(-1,1.28,z,.045),sd(-1,2.24,z,.045),.024,'black',n=12)
    for y in(1.45,2.05): p.box(sd(-1,y,2.14,.048),(.060,.035,.230),G,M.Rotation(.165,3,'Y'),bevel=.004)
    p.cyl(sd(-1,1.30,1.85,.075),sd(-1,2.18,1.85,.075),.070,'canvas',n=16,bevel=.018); [p.lathe([(-.012,.073),(.012,.073)],'black',M.Translation(sd(-1,y,1.85,.075))@frame(SY).to_4x4(),n=16,caps=False) for y in(1.48,1.98)]
    p.cyl(sd(-1,.95,2.56,.05),sd(-1,2.15,2.56,.05),.014,'steel',n=8); [p.box(sd(-1,y,2.56,.025),(.05,.03,.04),G,bevel=.004) for y in(1.0,1.55,2.10)]
    # left side: large door with hinges and handle, small lids, loops
    pan(1,R(.92,1.88,1.78,2.52),.030,h=.014,bevel=.005); pan(1,R(.99,1.81,1.85,2.45),.010,h=.033,bevel=.003)
    for y in(1.12,1.68): hinge(p,sd(1,y,2.545,.030),SY,.16,.020); p.box(sd(1,y,2.49,.036),(.014,.11,.07),G,M.Rotation(-.165,3,'Y'),bevel=.003)
    handle(p,sd(1,1.25,1.95,.034),sd(1,1.50,1.95,.034),nr(1),.05,.011); p.cyl(sd(1,1.76,2.10,.03),sd(1,1.76,2.10,.06),.026,'steel',n=12); p.beam(sd(1,1.76,2.10,.055),sd(1,1.62,2.08,.055),.022,.014,'steel',up=nr(1))
    pan(1,R(.08,.66,1.84,2.40,.05),.022,h=.010,bevel=.004); handle(p,sd(1,.30,2.30,.02),sd(1,.46,2.30,.02),nr(1),.04)
    for z in(1.76,2.52):
        for y in(.16,.42,.70): c=sd(1,y,z,.010); p.box(c,(.022,.050,.012),G,M.Rotation(-.165,3,'Y'),bevel=.003)
    for y in(2.05,2.20): p.beam(sd(1,y,1.80,.012),sd(1,y,2.50,.012),.028,.022,G,up=nr(1),bevel=.003)
    for s in(-1,1):
        p.beam(sd(s,-.05,Z0+.025,.004),sd(s,2.30,Z0+.025,.004),.030,.050,G,up=SZ,bevel=.005); bolts(p,[sd(s,y,2.63,.0) for y in(.62,1.0,1.4,1.8,2.2)],nr(s),.011,.009)
        for y in(.62,2.15): eye(p,(s*1.12,y,ROOF-.004),SX)
    # corner plates in front: rounded cover on the right, door with a round vent on the left
    for s in(-1,1):
        A,B_,C1,C2=V((s*1.47,-.10,Z0)),V((s*1.0,-.57,Z0)),V((s*K['c1'][0],*K['c1'][1:])),V((s*K['c2'][0],*K['c2'][1:])); n=(A-B_).cross(C1-B_).normalized(); n=n if n.y<0 else -n; u=(A-B_).normalized(); v=n.cross(u); v=v if v.z>0 else -v; c=(A+B_)/2; q=lambda a,b,h=0:c+u*a+v*b+n*h; X=T_(q(0,0),u,v)
        if s<0:
            pr=[(.22*math.cos(t)*1.05,.13*math.sin(t)) for t in [pi*i/10 for i in range(11)]]; vs=[]; 
            for z,k in((.06,.94),(.10,1),(.74,1),(.78,.94)): vs+=[q(a*k,z,.004+h*k) for a,h in pr]
            m=len(pr); fs=[(j*m+i,j*m+i+1,(j+1)*m+i+1,(j+1)*m+i) for j in range(3) for i in range(m-1)]+[(j*m+m-1,j*m,(j+1)*m,(j+1)*m+m-1) for j in range(3)]+[tuple(range(m)),tuple(range(3*m,4*m))]; p._add(vs,fs,G)
            for z in(.20,.62): p.box(q(-.255,z,.012),(.05,.03,.06),G,bevel=.004); p.box(q(.255,z,.012),(.05,.03,.06),G,bevel=.004)
        else:
            p.plate([(-.20,.07),(.22,.07),(.20,.74),(-.13,.74)],.030,G,T_(q(0,0,.014),u,v),bevel=.006); p.cyl(q(.06,.21,.02),q(.06,.21,.15),.105,G,n=30,bevel=.010); p.cyl(q(.06,.21,.148),q(.06,.21,.152),.080,'black',n=26)
            for i in range(5): p.beam(q(-.015+.0,.155+.028*i,.156),q(.135,.155+.028*i,.156),.007,.006,G,up=n,bevel=0)
            handle(p,q(-.02,.50,.03),q(.12,.52,.03),n,.035,.011); [hinge(p,q(.235,z,.03),v,.09,.016) for z in(.24,.62)]
            p.plate([(.27,.16),(.36,.14),(.33,.66),(.25,.66)],.045,'canvas',T_(q(0,0,.022),u,v),bevel=.012)
    # black poles stowed beside the driver's side of the opening
    n=V((0,-1,.13)).normalized()
    for x in(.72,.79,.86): p.cyl(V((x,-.625,1.74)),V((x,-.545,2.36)),.025,'black',n=12,bevel=.004)
    for z in(1.86,2.22): p.box((.79,-.605+(z-1.86)*.13,z),(.24,.070,.030),'black',bevel=.004)
    # roof: weld seams, front plates, raised centre block
    p.box((0,2.33,ROOF+.002),(2.60,.030,.014),G,bevel=.003); d=V((0,.91,.25)).normalized(); nn=V((0,-.25,.91)).normalized(); sl=lambda x,y,h=0:V((x,y,SL(y)))+nn*h
    for x0,x1 in((-1.02,-.50),(.66,1.06)): p.plate([(x0,-.34),(x1,-.34),(x1,.30),(x0,.30)],.018,G,T_(sl(0,0,.007),SX,d),bevel=.004); bolts(p,[sl(x,y,.016) for x in(x0+.04,x1-.04) for y in(-.28,-.02,.24)],nn,.010,.008)
    for x in(-.75,.86): eye(p,sl(x,-.36,.014),SX)
    for x in(-.24,.40): p.box(V((x,.47,ROOF+.03)),(.13,.10,.055),G,bevel=.008); hinge(p,(x,.43,ROOF+.045),SX,.17,.020)
    p.plate([(-.40,ROOF-.01),(.52,ROOF-.01),(.52,ROOF+.02),(-.40,ROOF+.02)],.10,G,XZ(.50),bevel=.006)
    vs=[(-.44,.62,ROOF-.01),(.50,.62,ROOF-.01),(.50,2.28,ROOF-.01),(-.44,2.28,ROOF-.01),(-.38,.94,2.925),(.44,.94,2.925),(.44,2.22,2.925),(-.38,2.22,2.925)]; p._add(vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],G,bevel=.016,ang=.3,seg=2)
    for x in(-.20,.26): handle(p,(x-.07,1.12,2.925),(x+.07,1.12,2.925),SZ,.045)
    p.box((.03,1.58,2.932),(.70,1.05,.020),G,bevel=.006); bolts(p,[(x,y,2.941) for x in(-.28,.34) for y in(1.12,1.42,1.74,2.04)],SZ,.010,.009); p.box((.03,.80,2.835),(.34,.035,.09),G,M.Rotation(.62,3,'X'),bevel=.008)
    # cupola on the right: drum, ring, vision blocks, flat lid, plain mount arm
    c=V((-.865,1.23,ROOF)); p.lathe([(-.01,.485),(.03,.485),(.045,.462),(.17,.455),(.185,.475),(.235,.475),(.235,.42)],G,M.Translation(c),n=48,caps=False); p.lathe([(.225,.425),(.262,.425),(.275,.41),(.282,.20),(.284,0)],G,M.Translation(c),n=40,caps=False)
    for k in range(18): a=2*pi*(k+.5)/18; p.bolt(c+V((.470*math.cos(a),.470*math.sin(a),.205)),(math.cos(a),math.sin(a),0),.010,.010,G,washer=False)
    for a in(-2.35,-1.57,-.79,.0,3.14): R_=M.Rotation(a+pi/2,3,'Z'); q=c+V((.462*math.cos(a),.462*math.sin(a),.105)); p.box(q,(.16,.05,.085),G,R_,bevel=.010); p.box(q+V((math.cos(a),math.sin(a),0))*.027,(.120,.006,.045),'glass',R_,bevel=.001)
    p.box(c+V((0,.46,.25)),(.30,.10,.07),G,bevel=.012); hinge(p,c+V((0,.47,.29)),SX,.36,.026); handle(p,c+V((-.09,-.20,.282)),c+V((.09,-.20,.282)),SZ,.05,.011)
    p.plate([(-.40,.22),(-.62,.22),(-.66,.30),(-.60,.42),(-.52,.42),(-.44,.30)],.075,G,T_(c,SY,SZ),bevel=.010); p.cyl(c+V((-.055,-.56,.375)),c+V((.055,-.56,.375)),.030,'steel',n=14)
    # hood of the sight on the left: upright half cylinder with a domed top, open to the front with a dark pane
    c=V((.965,.60,ROOF-.01)); pr=[(.185*math.cos(t),.24*math.sin(t)) for t in [pi*i/16 for i in range(17)]]; pr=[(.185,-.20),*pr,(-.185,-.20)]; vs=[]; ks=[(0,1.12),(.04,1.06),(.20,1),(.25,.96),(.285,.84),(.305,.60),(.312,.20)]
    for z,k in ks: vs+=[c+V((x*k,y*k,z)) for x,y in pr]
    m=len(pr); p._add(vs,[(j*m+i,j*m+(i+1)%m,(j+1)*m+(i+1)%m,(j+1)*m+i) for j in range(len(ks)-1) for i in range(m)]+[tuple(range(m)),tuple(range((len(ks)-1)*m,len(ks)*m))],G)
    p.box(c+V((0,-.203,.135)),(.25,.012,.15),G,bevel=.004); p.box(c+V((0,-.211,.135)),(.19,.008,.10),'glass',bevel=.002); [p.box(c+V((s*.215,.0,.02)),(.06,.10,.035),G,bevel=.006) for s in(-1,1)]
    # flat hatch on the left with hinges, handles and rests
    p.plate(R(.60,1.26,1.05,2.22,.05) if 0 else [(.62,1.05),(1.21,1.05),(1.21,2.22),(.62,2.22)],.030,G,XY(ROOF+.012),bevel=.008); p.plate([(.68,1.12),(1.15,1.12),(1.15,1.60),(.68,1.60)],.018,G,XY(ROOF+.034),bevel=.005); p.plate([(.68,1.66),(1.15,1.66),(1.15,2.15),(.68,2.15)],.018,G,XY(ROOF+.034),bevel=.005)
    for y in(1.24,1.48,1.78,2.03): hinge(p,(1.222,y,ROOF+.030),SY,.11,.018)
    for y in(1.36,1.90): handle(p,(.78,y-.07,ROOF+.04),(.78,y+.07,ROOF+.04),SZ,.045)
    p.box((.65,1.63,ROOF+.045),(.05,.12,.05),G,bevel=.008)
    # bustle: body, seams, ribs below, square vents on the right, plain covers behind
    p.plate([(2.30,1.835),(3.52,1.835),(3.52,2.655),(3.48,2.690),(2.30,2.700)],2.64,G,YZ(0),bevel=.014)
    p.plate([(2.30,1.745),(2.55,1.78),(2.80,1.835),(2.30,1.835)],1.90,G,YZ(0),bevel=.008)
    for x in(-1.0,-.5,0,.5,1.0): p.plate([(2.70,1.76),(3.46,1.80),(3.46,1.84),(2.70,1.84)],.030,G,YZ(x),bevel=.003)
    for s in(-1,1):
        bolts(p,row((s*1.325,2.42,2.63),(s*1.325,3.44,2.62),7)+row((s*1.325,2.42,1.88),(s*1.325,3.44,1.88),7),(s,0,0),.011,.010)
        for z0_ in(1.98,2.31): p.box((s*1.345,3.10,z0_+.125) if s<0 else (s*1.332,3.10,z0_+.125),(.075 if s<0 else .03,.36,.255),G,bevel=.010); [p.box((-1.384,3.10,z0_+.055+.035*i),(.006,.29,.014),'black',M.Rotation(.0,3,'Y'),bevel=0) for i in range(5) if s<0]
    for x0,x1 in((-.60,-.02),(.06,.78)): p.plate([(x0,1.92),(x1,1.92),(x1,2.58),(x0,2.58)],.022,G,XZ(3.528),bevel=.006); bolts(p,[(x,3.54,z) for x in(x0+.05,x1-.05) for z in(1.98,2.25,2.52)],SY,.011,.010); handle(p,((x0+x1)/2-.08,3.54,2.18),((x0+x1)/2+.08,3.54,2.18),SY,.045)
    # sloped cover behind the centre block
    c=V((-.02,2.80,ROOF-.012)); vs=[(x,y,0) for x,y in((-.46,-.38),(.44,-.38),(.44,.38),(-.46,.38))]+[(x,y,.20) for x,y in((-.42,-.36),(.40,-.36),(.40,.34),(-.42,.34))]+[(x,y,.32) for x,y in((-.33,-.22),(.31,-.22),(.31,.22),(-.33,.22))]; p._add([c+V(q) for q in vs],[(0,3,2,1),(8,9,10,11)]+[(j*4+i,j*4+(i+1)%4,(j+1)*4+(i+1)%4,(j+1)*4+i) for j in(0,1) for i in range(4)],G,bevel=.014,ang=.3,seg=2)
    bolts(p,[c+V((x,y,.018)) for x in(-.50,.48) for y in(-.25,0,.25)],SZ,.012,.012); p.box(c+V((-.01,-.05,.0)),(1.02,.66,.03),G,bevel=.004)
    # two baskets at the rear corners: frame, wire mesh, plain floor
    for s in(-1,1):
        x0,x1=.80,1.33; y0,y1=3.535,4.08; z0_,z1_=1.84,2.64
        def bar(a,b,r=.016): p.beam(V((s*a[0],a[1],a[2])),V((s*b[0],b[1],b[2])),2*r,2*r,G,bevel=.003)
        for x in(x0,x1):
            q=[(x,y0,z0_),(x,y1,z0_),(x,y1,z1_-.06),(x,y1-.06,z1_),(x,y0,z1_)]
            for a,b in zip(q,q[1:]+q[:1]): bar(a,b)
        for a in((y1,z0_),(y1,z1_-.06),(y0+.02,z1_),(y1-.06,z1_)): bar((x0,*a),(x1,*a))
        p.box((s*(x0+x1)/2,(y0+y1)/2,z0_),(x1-x0,y1-y0,.012),G,bevel=.002); bar((x1,y0+.26,z0_),(x1,y0+.26,z1_)); bar((x1,y0+.04,z0_+.04),(x1,y0+.24,z1_-.10),.012)
        def mesh(o,ux,uy,w,h,st=.062,r=.0035):
            o,ux,uy=V(o),V(ux),V(uy); t=ux.cross(uy)
            for dr in(1,-1):
                k=-h
                while k<w:
                    P=[(a,b) for a,b in((k if dr>0 else k,0),(k+h,h))]; (a0,b0),(a1,b1)=P
                    if a0<0: b0-=a0; a0=0
                    if a1>w: b1-=a1-w; a1=w
                    if a1-a0>.02:
                        if dr<0: a0,a1=w-a0,w-a1
                        A_,B_2=o+ux*a0+uy*b0,o+ux*a1+uy*b1; e=(B_2-A_).normalized().cross(t)*r; p._add([A_-e,A_+e,B_2+e,B_2-e],[(0,1,2,3)],G); p._add([A_-e-t*.002,B_2-e-t*.002,B_2+e-t*.002,A_+e-t*.002],[(0,1,2,3)],G); p.bm.faces.ensure_lookup_table(); p.bm.faces[-1].normal_flip() if p.bm.faces[-1].normal.dot(p.bm.faces[-2].normal)>0 else None
                    k+=st
        if s<0:
            mesh((s*x1,y0+.28,z0_+.02),SY,SZ,y1-y0-.32,z1_-z0_-.10); mesh((s*x1,y0+.03,z0_+.02),SY,SZ,.22,z1_-z0_-.04); mesh((s*x0,y0+.02,z0_+.02),SY,SZ,y1-y0-.06,z1_-z0_-.10)
        else:
            p.box((s*x1,y0+.22,(z0_+z1_)/2),(.014,.40,z1_-z0_-.02),G,bevel=.002); p.box((s*(x1+.05),y0+.20,2.38),(.09,.20,.20),G,bevel=.014); mesh((s*x1,y0+.42,z0_+.02),SY,SZ,.11,z1_-z0_-.10); mesh((s*x0,y0+.02,z0_+.02),SY,SZ,y1-y0-.06,z1_-z0_-.10)
        mesh((s*x0 if s>0 else s*x1,y1,z0_+.02),SX,SZ,x1-x0,z1_-z0_-.08)
        for z in(1.98,2.50): p.cyl((s*(x0-.02),3.535,z-.06),(s*(x0-.02),3.535,z+.06),.024,G,n=12)
    # whip antennas on the rear corners, thin sensor mast
    for x,h in((-1.13,1.70),(1.13,1.70)): q=V((x,3.38,2.68)); p.box(q+V((0,0,.02)),(.11,.13,.05),G,bevel=.006); p.cyl(q+V((0,0,.04)),q+V((0,0,.12)),.032,'black',n=14,bevel=.004); p.cyl(q+V((0,0,.12)),q+V((0,0,h)),.0085,'black',r1=.004,n=6)
    q=V((.62,3.38,2.68)); p.cyl(q,q+V((0,0,.42)),.012,'black',n=8); p.lathe([(.40,.012),(.42,.034),(.47,.040),(.50,.030),(.505,0)],'black',M.Translation(q),n=16,caps=False)
    return p
def tilt(p):
    """gun group: drawn level, turned to the march angle about the pivot"""
    R=M.Translation(TRUN)@M.Rotation(-math.radians(GR),4,'X')@M.Translation(-TRUN)
    for v in p.bm.verts: v.co=R@v.co
    return p
def gun():
    """shield that moves with the tube: drum in the opening, bolted front cover, fixed collar"""
    p=Part(H.PFX+'Gun'); x0,x1=-.352,.512; q=[]
    # rounded cover of the opening: turns with the gun, its rear part goes under the roof when the tube is raised
    ar=[(TRUN.y-.60*math.cos(t),TRUN.z+.60*math.sin(t)) for t in [math.radians(-32+160*i/24) for i in range(25)]]; p.plate([(TRUN.y,TRUN.z),*ar],x1-x0-.02,G,YZ((x0+x1)/2),bevel=.006)
    o=[(-.352,1.80),(-.27,1.735),(.512,1.735),(.512,2.42),(.44,2.50),(.06,2.50),(-.12,2.42),(-.352,2.02)]; vs=[]
    for y,k in((-.52,0),(-.92,0),(-1.10,1)): vs+=[(x,y+(z-2.08)*(.16 if k else 0)*1.0,z) for x,z in o]
    n=len(o); p._add(vs,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in(0,1) for i in range(n)]+[tuple(range(n)),tuple(range(2*n,3*n))],G,bevel=.012,ang=.3)
    fn=V((0,-1,.16)).normalized(); f=lambda x,z,h=0:V((x,-1.10+(z-2.08)*.16,z))+fn*h
    bolts(p,[f(x,z) for x,z in((-.30,1.86),(-.30,2.00),(-.20,2.20),(-.08,2.37),(.08,2.455),(.30,2.455),(.465,2.38),(.465,2.12),(.465,1.84),(-.10,1.78),(.16,1.78),(.38,1.78))],fn,.014,.013); p.beam(f(.10,1.74,.003),f(.10,1.90,.003),.014,.010,G,up=fn,bevel=.002)
    A=M.Translation(V((TRUN.x,0,TRUN.z)))@frame((0,-1,0)).to_4x4()
    p.lathe([(1.085,.215),(1.130,.215),(1.130,.150)],'black',A,n=40,caps=False); p.lathe([(1.09,.144),(1.52,.144),(1.535,.172),(1.60,.176),(1.665,.172),(1.68,.140),(1.68,.128)],G,A,n=48,caps=False)
    for k in range(8): t=2*pi*(k+.5)/8; p.bolt((TRUN.x+.165*math.cos(t),-1.675,TRUN.z+.165*math.sin(t)),(0,-1,0),.010,.010,G,washer=False)
    # small lamp on a bracket over the cut corner of the shield
    p.box((-.17,-.80,2.62),(.215,.15,.225),G,bevel=.022,seg=2); p.box((-.17,-.879,2.62),(.170,.010,.180),'lamp',bevel=.004); p.plate([(-.60,2.38),(-.72,2.53),(-.84,2.53),(-.84,2.40),(-.74,2.26),(-.60,2.26)],.09,G,YZ(-.20),bevel=.008); p.tube([(-.28,-.78,2.55),(-.34,-.78,2.42),(-.33,-.78,2.25),(-.345,-.75,2.10)],.010,'rubber',n=6,sub=4)
    return tilt(p)
def barrel():
    """plain tube with bore evacuator and slotted muzzle brake, slides back when firing"""
    p=Part(H.PFX+'Barrel'); A=M.Translation(V((TRUN.x,0,TRUN.z)))@frame((0,-1,0)).to_4x4()
    p.lathe([(.56,.126),(1.60,.126),(3.29,.120),(3.355,.120),(3.38,.176),(3.395,.186),(4.04,.186),(4.06,.176),(4.085,.118),(4.12,.106),(4.625,.099),(4.632,.126),(4.645,.137),(4.70,.137),(4.704,.131),(4.716,.131),(4.720,.137),(4.775,.137),(4.788,.124),(4.83,.118)],G,A,n=48,caps=False)
    for z in(3.475,3.96): p.lathe([(z,.1862),(z+.004,.190),(z+.026,.190),(z+.030,.1862)],G,A,n=48,caps=False)
    n=48; sec=[(4.83,.112,.112),(4.89,.150,.150),(4.99,.190,.180),(5.15,.225,.190),(5.45,.235,.190),(5.53,.225,.182),(5.55,.205,.165)]; se=lambda a,b,t:(a*math.copysign(abs(math.cos(t))**.78,math.cos(t)),b*math.copysign(abs(math.sin(t))**.86,math.sin(t)))
    vs=[(TRUN.x+x,-y,TRUN.z+z) for y,a,b in sec for x,z in [se(a,b,2*pi*i/n) for i in range(n)]]; k=len(sec); q=Part('tmp_m'); q._add(vs,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k-1) for i in range(n)]+[tuple(range(n)),tuple(range((k-1)*n,k*n))],G); o=q.obj(); C=[]
    def cut(f): c=Part('tmp_k'); f(c); C.append(c.obj()); d=o.modifiers.new('b','BOOLEAN'); d.operation='DIFFERENCE'; d.solver='EXACT'; d.object=C[-1]
    cut(lambda c:c.cyl((TRUN.x,-5.63,TRUN.z),(TRUN.x,-4.73,TRUN.z),.088,G,n=32))
    # two windows on each side, seen from the side: the rear one widens to the front, the front one is big and almost square
    def window(q,r,k=5):
        o=[]; n=len(q)
        for i in range(n):
            a,b,c=(V((*q[j%n],0)) for j in(i-1,i,i+1)); u,v=(a-b).normalized(),(c-b).normalized(); o+=[tuple((b+u*r*(1-t)**2+v*r*t*t)[:2]) for t in [m/k for m in range(k+1)]]
        return o
    for q,r in(([(4.925,.040),(4.925,-.040),(5.105,-.122),(5.105,.122)],.030),([(5.195,.138),(5.195,-.138),(5.435,-.142),(5.435,.142)],.042)): cut(lambda c:c.plate([(-y,TRUN.z+z) for y,z in window(q,r)],.70,G,YZ(TRUN.x),bevel=0))
    bpy.context.view_layer.update(); b=bmesh.new(); b.from_object(o,bpy.context.evaluated_depsgraph_get()); bmesh.ops.triangulate(b,faces=b.faces[:],quad_method='BEAUTY',ngon_method='EAR_CLIP')
    for x in C+[o]: bpy.data.objects.remove(x)
    p.join(b,G); p.lathe([(4.75,0),(4.75,.0875)],'black',A,n=32,caps=False)      # the tube is closed right behind the brake
    return tilt(p)
