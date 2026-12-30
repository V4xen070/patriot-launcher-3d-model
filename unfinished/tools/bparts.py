"""bparts.py : shared pieces of the light Buk pipeline: names of the parts, poses, loading"""
import sys,math,os; sys.path[:0]=['TOOLS','WORK/src/lite','WORK/src','WORK/src/buk']
from var import W,PFX,NAME,OUTD,VAR; CX=1.637; ZG=-.0418
SETS=dict(hull=('Hull','Post','Wheel','Idler','Sprocket','Track_L','Track_R','Launcher','Missile','Lift_0','Lift_1','Lift_2'),turret=('Turret','Mast'))      # texture set -> meshes
#        turret deg, beams deg, mast up, post folded, missiles
POSES=[(180,0,0,0,1),(0,45,1,1,1),(90,62,1,1,1),(238,24,1,1,1),(0,45,1,1,0),(180,0,0,0,0),(300,10,1,1,0)]
def group(n):
    """object name of the modelling scripts -> part of the light model"""
    n=n.split('.')[0]
    for a,b in(('Buk_TravelPost','Post'),('Buk_Wheel','Wheel'),('Buk_Idler','Idler'),('Buk_Sprocket','Sprocket'),('Buk_Link_L','Track_L'),('Buk_Link_R','Track_R'),('Buk_Hull','Hull'),('Buk_Hatch','Hull'),('Buk_Suspension','Hull'),('Buk_Roller','Hull'),('Buk_Turret','Turret'),('Buk_Dome','Turret'),('Buk_Mast','Mast'),('Buk_Launcher','Launcher'),('Buk_Missile','Missile'),('Buk_Lift_0','Lift_0'),('Buk_Lift_1','Lift_1'),('Buk_Lift_2','Lift_2')):
        if n.startswith(a): return b
def scene(pre=''):
    """link the four groups (pre='' detailed, pre='l_' light) and hang turret and beams on their pivots"""
    import bpy; sc=bpy.context.scene.collection; G={}
    for p in('hull','run','tur','lau'):
        with bpy.data.libraries.load(W+pre+p+'.blend') as(s,d): d.objects=s.objects
        G[p]=[o for o in d.objects if o]; [sc.objects.link(o) for o in G[p]]
    for m in list(bpy.data.materials):
        b=m.name.split('.')[0]
        if b!=m.name and b in bpy.data.materials: m.user_remap(bpy.data.materials[b])
    piv=bpy.data.objects.new('Piv',None); sc.objects.link(piv)
    for p in('tur','lau'):
        for o in G[p]:
            if o.parent is None: o.parent=piv
    return G
def pose(az,el,mast,post,mis):
    import bpy,lau; D=bpy.data.objects; D['Piv'].location=(CX,0,0); D['Piv'].rotation_euler=(0,0,math.radians(az)); b=[o for o in D if o.name.startswith('Buk_BeamPivot')][0]; b.rotation_euler=(0,math.radians(el),0); D['Buk_Mast'].rotation_euler=(0,math.radians(90 if mast else 0),0); D['Buk_TravelPost'].rotation_euler=(math.radians(90 if post else 0),0,0)
    for k,M in enumerate(lau.lift_at(el)[0]): D['Buk_Lift_%d'%k].matrix_basis=M
    for i in range(1,NMI+1): D['Buk_Missile_%d'%i].hide_render=not mis
    bpy.context.view_layer.update()
PIV={'Wheel':'Buk_Wheel_L1','Idler':'Buk_Idler_L','Sprocket':'Buk_Sprocket_L','Missile':'Buk_Missile_1','Post':'Buk_TravelPost','Turret':'Piv','Mast':'Buk_Mast','Launcher':'Buk_BeamPivot','Lift_0':'Buk_Lift_0','Lift_1':'Buk_Lift_1','Lift_2':'Buk_Lift_2'}      # part -> object that carries its axes
CNT=dict(Wheel=12,Idler=2,Sprocket=2,Missile=4); MOV=('Hull','Post','Turret','Mast','Launcher','Lift_0','Lift_1','Lift_2'); LIFT=('Hull','Post','Turret','Mast','Launcher'); VISP=((180,0,0,0),(0,45,90,90)); STATIC=('Hull',)
NMI=4; NLI=3; M3=VAR=='m3'
if M3:      # six closed containers, two lift tubes, seven wheels a side
    NMI=6; NLI=2; SETS=dict(hull=('Hull','Post','Wheel','Idler','Sprocket','Track_L','Track_R','Launcher','Missile','Lift_0','Lift_1'),turret=('Turret','Mast')); CNT=dict(Wheel=14,Idler=2,Sprocket=2,Missile=6); MOV=('Hull','Post','Turret','Mast','Launcher','Lift_0','Lift_1'); PIV.pop('Lift_2')
    POSES=[(180,0,0,0,1),(0,45,1,1,1),(90,62,1,1,1),(238,24,1,1,1),(0,0,0,1,1),(300,45,0,1,1),(35,10,1,1,1)]
KUP=VAR.startswith('kup'); KUP3=VAR=='kup3'
if KUP:
    import kpose; CX=kpose.CX
    SETS=dict(hull=('Hull','Roof','Wheel','Idler','Sprocket','Track_L','Track_R','Lid_1','Lid_2','Lid_3','Mast_0','Mast_1','Mast_2','Mast_3','Stay_A','Stay_B'),antenna=('Post','Array','Top','LegU','LegL','CylB','CylR'))
    _K={'Kup_Roof':'Roof','Kup_Lid_1':'Lid_1','Kup_Lid_2':'Lid_2','Kup_Lid_3':'Lid_3','Kup_MastS0':'Mast_0','Kup_MastS1':'Mast_1','Kup_MastS2':'Mast_2','Kup_MastS3':'Mast_3','Kup_StayA':'Stay_A','Kup_StayB':'Stay_B','Kup_Post':'Post','Kup_Array':'Array','Kup_Top':'Top','Kup_LegU':'LegU','Kup_LegL':'LegL','Kup_CylB':'CylB','Kup_CylR':'CylR'}
    #      antenna turned (180 = to the rear, on the road), tilt, upper panel folded, mast upright, mast drawn out, flaps open
    POSES=[(180,0,1,0,0,0),(0,kpose.OPEN,0,0,0,1),(90,kpose.OPEN,0,0,0,1),(230,kpose.OPEN,0,1,1,1),(0,45,1,0,0,0),(310,80,.5,.5,0,.5),(180,0,1,1,.4,0)]
    LIDS={'Lid_1':49.,'Lid_2':31.,'Lid_3':71.}      # opening angle of the flaps on the right side (photos of the working machine)
    PIV={**{b:a for a,b in _K.items() if b!='Roof'},'Wheel':'Buk_Wheel_L1','Idler':'Buk_Idler_L','Sprocket':'Buk_Sprocket_L'}; CNT=dict(Wheel=12,Idler=2,Sprocket=2); MOV=('Hull',)+tuple(_K.values()); LIFT=MOV; VISP=(POSES[0],POSES[1],POSES[3]); STATIC=('Hull','Roof')
    if KUP3:      # later vehicle: seven wheels, no flaps, four thin rods at the head of the mast
        SETS=dict(hull=tuple(k for k in SETS['hull'] if not k.startswith('Lid'))+('Rod_0','Wire_0'),antenna=SETS['antenna']); _K={a:b for a,b in _K.items() if not b.startswith('Lid')}; _K.update({f'Kup_Rod_{k}':f'Rod_{k}' for k in range(6)}); _K.update({f'Kup_Wire_{k}':f'Wire_{k}' for k in(0,1)}); LIDS={}
        PIV={**{b:a for a,b in _K.items() if b!='Roof'},'Wheel':'Buk_Wheel_L1','Idler':'Buk_Idler_L','Sprocket':'Buk_Sprocket_L'}; CNT['Wheel']=14; CNT['Rod_0']=6; CNT['Wire_0']=2; MOV=('Hull',)+tuple(_K.values()); LIFT=MOV
    _g=group
    def group(n): n=n.split('.')[0]; return 'Rod_0' if n.startswith('Kup_Rod_') else 'Wire_0' if n.startswith('Kup_Wire_') else _K.get(n) or _g(n)
    def scene(pre=''):
        import bpy; sc=bpy.context.scene.collection; G={}
        for p in('hull','run','ant','mast'):
            with bpy.data.libraries.load(W+pre+p+'.blend') as(s,d): d.objects=s.objects
            G[p]=[o for o in d.objects if o]; [sc.objects.link(o) for o in G[p]]
        for m in list(bpy.data.materials):
            b=m.name.split('.')[0]
            if b!=m.name and b in bpy.data.materials: m.user_remap(bpy.data.materials[b])
        return G
    def mats(az,th,fold,r,up,lid):
        """part -> matrix in vehicle axes"""
        from mathutils import Matrix; o={_K[k]:m for k,m in kpose.allm(az,th,fold,r,up).items()}; o.update({k:Matrix.Rotation(math.radians(a*lid),4,'X') for k,a in LIDS.items()}); return o
    def pose(*a):
        import bpy; D=bpy.data.objects; q={b:x for x,b in _K.items()}
        for k,m in mats(*a).items():
            o=D[q[k]]
            if k in LIDS: o.rotation_euler=m.to_euler()
            else: o.matrix_world=m
        bpy.context.view_layer.update()

TOR=VAR in('tor','tor2')
if TOR:      # turret, panel radar, folding column with the turning search antenna, two roof covers
    import bpy,tpose; from mathutils import Matrix as _M,Vector as _V; CX=tpose.CX
    SETS=dict(hull=('Hull','Wheel','Idler','Sprocket','Track_L','Track_R'),turret=('Turret','Radar','Column','Search','Lid_1','Lid_2'))
    _K={'Buk_Turret':'Turret','Tor_Radar':'Radar','Tor_Column':'Column','Tor_Search':'Search','Tor_Lid_1':'Lid_1','Tor_Lid_2':'Lid_2'}
    LMAX=100 if VAR=='tor2' else 92; ZA=3.688; PV={'Turret':(0,0,0),'Radar':(tpose.RX,0,tpose.RZ),'Column':(tpose.FX,0,tpose.FZ_),'Search':(tpose.AX,0,ZA),'Lid_1':(tpose.LH[1][0],0,tpose.LH[1][1]),'Lid_2':(tpose.LH[2][0],0,tpose.LH[2][1])}
    if VAR=='tor2': PV.update({'Lid_%d'%k:(0,)+tpose.LY[k] for k in(1,2)})      # covers side by side
         # joints in turret axes
    #      turret (180 = to the rear, on the road), tilt of the panel radar, turn of the search antenna, folded, covers open (degrees)
    POSES=[(180,0,180,1,0),(0,0,0,0,0),(90,10,60,0,LMAX),(230,0,120,0,0),(300,10,240,0,LMAX),(0,0,180,.5,0),(45,0,300,0,40)]
    PIV={**{k:'Piv_'+k for k in PV},'Wheel':'Buk_Wheel_L1','Idler':'Buk_Idler_L','Sprocket':'Buk_Sprocket_L'}; CNT=dict(Wheel=14,Idler=2,Sprocket=2); MOV=('Hull',)+tuple(PV); LIFT=MOV; VISP=(POSES[0],POSES[1],POSES[3]); LIDS={}
    _g=group
    def group(n): n=n.split('.')[0]; return _K.get(n) or _g(n)
    def scene(pre=''):
        import bpy; sc=bpy.context.scene.collection; G={}
        for p in('hull','run','tur','ant'):
            with bpy.data.libraries.load(W+pre+p+'.blend') as(s,d): d.objects=s.objects
            G[p]=[o for o in d.objects if o]; [sc.objects.link(o) for o in G[p]]
        for m in list(bpy.data.materials):
            b=m.name.split('.')[0]
            if b!=m.name and b in bpy.data.materials: m.user_remap(bpy.data.materials[b])
        for k in PV: sc.objects.link(bpy.data.objects.new('Piv_'+k,None))
        return G
    def mats(*a):
        """part -> matrix of its joint in vehicle axes"""
        return {_K[k]:m@_M.Translation(PV[_K[k]]) for k,m in tpose.pose(*a).items()}
    def pose(*a):
        import bpy; D=bpy.data.objects
        for k,m in tpose.pose(*a).items(): D[k].matrix_world=m; D['Piv_'+_K[k]].matrix_world=m@_M.Translation(PV[_K[k]])
        bpy.context.view_layer.update()
