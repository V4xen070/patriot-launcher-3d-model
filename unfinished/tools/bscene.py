"""bscene.py : puts the light parts together. assemble(file, final) -> dict of objects; final=True turns everything into the game axes (front -Y, left +X, up +Z, ground z=0, origin between the tracks)"""
from bparts import *; import bpy; from mathutils import Vector as V,Matrix
MIDX=2.415 if VAR in('m3','kup3','tor','tor2') else 2.3025      # middle of the ground contact, source axes
OFF=V((-MIDX,0,-ZG))
R0=Matrix(((0,-1,0,0),(1,0,0,0),(0,0,1,0),(0,0,0,1)))          # source -> game axes: x=-y, y=x
def assemble(fn,final=True,pre='L_'):
    import lau
    with bpy.data.libraries.load(fn) as(s,d): d.meshes=[n for n in s.meshes if n.startswith(pre)]
    ME={m.name[len(pre):]:m for m in d.meshes}; col=bpy.context.scene.collection; O={}; run=json_run()
    Q=R0 if final else Matrix.Identity(4); Qi=Q.inverted()
    if final:      # root, hull and tracks have their pivot on the ground between the tracks
        for n in('Hull','Track_L','Track_R'): ME[n].transform(Matrix.Translation(OFF))
        for m in ME.values(): m.transform(Q); m.update()
    def put(n,me,loc,par=None,rot=None):
        o=bpy.data.objects.new(PFX+'_'+n,me); col.objects.link(o); O[n]=o; M=Matrix.Translation(loc)@(rot or Matrix.Identity(4)); o.matrix_basis=Q@M@Qi
        if par: o.parent=O[par]
        return o
    F=OFF if final else V((0,0,0)); put('Root',None,(0,0,0)); O['Root'].matrix_basis=Matrix.Identity(4) if final else Matrix.Translation(OFF)
    put('Hull',ME['Hull'],(0,0,0),'Root'); put('Track_L',ME['Track_L'],(0,0,0),'Root'); put('Track_R',ME['Track_R'],(0,0,0),'Root')
    for n,(k,M) in run.items(): put(n,ME[k],M.to_translation()+F,'Root',M.to_3x3().to_4x4())
    put('TravelPost',ME['Post'],PP()+F,'Root'); put('Turret',ME['Turret'],V((CX,0,0))+F,'Root',Matrix.Rotation(math.pi,4,'Z')); put('Mast',ME['Mast'],MP(),'Turret'); put('Launcher',ME['Launcher'],lau.BP,'Turret')
    for i in range(1,NMI+1): put(f'Missile_{i}',ME['Missile'],MISS[i],'Launcher',Matrix(_read()['mism'][i-1]).to_3x3().to_4x4())
    for k,M in enumerate(lau.lift_at(0)[0]): put(f'Lift_{k}',ME[f'Lift_{k}'],M.to_translation(),'Turret',M.to_3x3().to_4x4())
    return O
_c={}
def _read():
    """pivots of the modelling files"""
    if _c: return _c
    import json; f=W+'pivots.json'
    if not os.path.exists(f):
        import subprocess; subprocess.run([sys.executable,'TOOLS/bpiv.py'],check=True)
    _c.update(json.load(open(f))); return _c
def json_run(): return {n:(k,Matrix(M)) for n,k,M in _read()['run']}
PP=lambda:V(_read()['post']); MP=lambda:V(_read()['mast'])
class _M(dict):
    def __missing__(s,i): return V(_read()['mis'][i-1])
MISS=_M()
def pose_l(O,az=180,el=0,mast=0,post=0,final=True,mis=True):
    import lau; Q=R0 if final else Matrix.Identity(4); Qi=Q.inverted(); t=lambda loc,R:Q@Matrix.Translation(loc)@R@Qi; rx=lambda a:Matrix.Rotation(math.radians(a),4,'X'); ry=lambda a:Matrix.Rotation(math.radians(a),4,'Y')
    F=OFF if final else V((0,0,0)); O['Turret'].matrix_basis=t(V((CX,0,0))+F,Matrix.Rotation(math.radians(az),4,'Z')); O['Launcher'].matrix_basis=t(lau.BP,ry(el)); O['Mast'].matrix_basis=t(MP(),ry(mast)); O['TravelPost'].matrix_basis=t(PP()+F,rx(post))
    for k,M in enumerate(lau.lift_at(el)[0]): O[f'Lift_{k}'].matrix_basis=Q@M@Qi
    for i in range(1,NMI+1): O[f'Missile_{i}'].hide_render=not mis
    bpy.context.view_layer.update()
def pose_i(O,p,final=True):
    """one of the poses of bparts"""
    if KUP or TOR: pose_l(O,*p,final=final)
    else: pose_l(O,p[0],p[1],p[2]*90,p[3]*90,final=final)
if KUP:
    CHILD=('Array','LegU','LegL','CylB','CylR'); TREE={**{k:'Post' for k in CHILD},'Top':'Array','Mast_1':'Mast_0','Mast_2':'Mast_0','Mast_3':'Mast_0','Stay_B':'Mast_0'}      # everything else hangs on the root
    RODS=tuple(f'Rod_{k}' for k in range(6)) if KUP3 else (); WIRES=('Wire_0','Wire_1') if KUP3 else (); TREE.update({k:'Mast_3' for k in (*RODS,*WIRES)} if KUP3 else {})
    def locals_(p):
        """part -> matrix relative to its parent, source axes"""
        M=mats(*p); lid=_read()['lid']
        for k in LIDS: M[k]=Matrix.Translation(V(lid[k]))@M[k]
        return {k:(M[TREE[k]].inverted()@m if k in TREE else m) for k,m in M.items()}
    def pose_l(O,*p,final=True,mis=True):
        Q=R0 if final else Matrix.Identity(4); Qi=Q.inverted(); F=Matrix.Translation(OFF if final else V((0,0,0)))
        for k,m in locals_(p or POSES[0]).items(): O[k].matrix_basis=Q@(m if k in TREE else F@m)@Qi
        bpy.context.view_layer.update()
    def assemble(fn,final=True,pre='L_'):
        with bpy.data.libraries.load(fn) as(s,d): d.meshes=[n for n in s.meshes if n.startswith(pre)]
        ME={m.name[len(pre):]:m for m in d.meshes}; col=bpy.context.scene.collection; O={}; run=json_run(); Q=R0 if final else Matrix.Identity(4); Qi=Q.inverted()
        if final:
            for n in('Hull','Roof','Track_L','Track_R'): ME[n].transform(Matrix.Translation(OFF))
            for m in ME.values(): m.transform(Q); m.update()
        def put(n,me,M,par=None):
            o=bpy.data.objects.new(PFX+'_'+n,me); col.objects.link(o); O[n]=o; o.matrix_basis=Q@M@Qi
            if par: o.parent=O[par]
        I=Matrix.Identity(4); F=Matrix.Translation(OFF if final else V((0,0,0))); put('Root',None,I); O['Root'].matrix_basis=I if final else Matrix.Translation(OFF)
        for n in('Hull','Roof','Track_L','Track_R'): put(n,ME[n],I,'Root')
        for n,(k,M) in run.items(): put(n,ME[k],F@M,'Root')
        for n in(*LIDS,'Post','Array','Top','LegU','LegL','CylB','CylR','Mast_0','Mast_1','Mast_2','Mast_3','Stay_A','Stay_B',*RODS,*WIRES): put(n,ME['Rod_0' if n in RODS else 'Wire_0' if n in WIRES else n],I,TREE.get(n,'Root'))
        pose_l(O,final=final); return O


if TOR:
    TREE={'Radar':'Turret','Column':'Turret','Search':'Column','Lid_1':'Turret','Lid_2':'Turret'}
    def locals_(p):
        """part -> matrix relative to its parent, source axes"""
        M=mats(*p); return {k:(M[TREE[k]].inverted()@m if k in TREE else m) for k,m in M.items()}
    def pose_l(O,*p,final=True,mis=True):
        Q=R0 if final else Matrix.Identity(4); Qi=Q.inverted(); F=Matrix.Translation(OFF if final else V((0,0,0)))
        for k,m in locals_(p or POSES[0]).items(): O[k].matrix_basis=Q@(m if k in TREE else F@m)@Qi
        bpy.context.view_layer.update()
    def assemble(fn,final=True,pre='L_'):
        with bpy.data.libraries.load(fn) as(s,d): d.meshes=[n for n in s.meshes if n.startswith(pre)]
        ME={m.name[len(pre):]:m for m in d.meshes}; col=bpy.context.scene.collection; O={}; run=json_run(); Q=R0 if final else Matrix.Identity(4); Qi=Q.inverted()
        if final:
            for n in('Hull','Track_L','Track_R'): ME[n].transform(Matrix.Translation(OFF))
            for m in ME.values(): m.transform(Q); m.update()
        def put(n,me,M,par=None):
            o=bpy.data.objects.new(PFX+'_'+n,me); col.objects.link(o); O[n]=o; o.matrix_basis=Q@M@Qi
            if par: o.parent=O[par]
        I=Matrix.Identity(4); F=Matrix.Translation(OFF if final else V((0,0,0))); put('Root',None,I); O['Root'].matrix_basis=I if final else Matrix.Translation(OFF)
        for n in('Hull','Track_L','Track_R'): put(n,ME[n],I,'Root')
        for n,(k,M) in run.items(): put(n,ME[k],F@M,'Root')
        for n in PV: put(n,ME[n],I,TREE.get(n,'Root'))
        pose_l(O,final=final); return O
