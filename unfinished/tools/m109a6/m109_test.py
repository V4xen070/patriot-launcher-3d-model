import sys; sys.path.insert(0,'/root/work/src'); from kit import *; from mathutils.bvhtree import BVHTree; import m109_build as B
bpy.ops.wm.open_mainfile(filepath='/root/work/out/m109_raw.blend'); U=V((0,0,.03)); O={n:bpy.data.objects['M109A6_'+n] for n in('Hull','Fittings','Lock','Turret','Gun','Barrel')}; W={n:([o.matrix_world@v.co for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons]) for n,o in O.items()}
YC=V((0,B.YC,0)); TR=B.TRUN+U; LK=B.LOCK+U; about=lambda c,a,ax:M.Translation(c)@M.Rotation(math.radians(a),4,ax)@M.Translation(-c)
def tree(n,m): v,f=W[n]; return BVHTree.FromPolygons([m@q for q in v],f)
def hit(a,b): return len(a.overlap(b))
I=M.Identity(4); st={n:tree(n,I) for n in('Hull','Fittings')}; tu=tree('Turret',I)
def gun(el,rec=0): m=about(TR,-(el-B.GR),'X'); e=math.radians(B.GR); return m,m@M.Translation(V((0,rec*math.cos(e),-rec*math.sin(e))))
print('LOCK fold vs hull/fit',[(a,hit(tree('Lock',about(LK,a,'X')),st['Hull']),hit(tree('Lock',about(LK,a,'X')),st['Fittings'])) for a in(0,-20,-40,-60,-70,-74,-78,-82,-86,-90)])
for el in(-3,0,4.6,10,20,30,45,60,75):
    m,b=gun(el); g=tree('Gun',m); bb=tree('Barrel',b); r=tree('Barrel',gun(el,.7)[1]); print('EL',el,'gun-turret',hit(g,tu),'gun-lock',hit(g,tree('Lock',I)),'barrel-turret',hit(bb,tu),'barrel-lockup',hit(bb,tree('Lock',I)),'gun-hull',hit(g,st['Hull']),'barrel-hull',hit(bb,st['Hull']),'recoil-turret',hit(r,tu),'recoil-gun',hit(r,g))
low=about(LK,-78,'X'); lk=tree('Lock',low)
for el in(10,14,20): print('FOLD at',el,[(a,hit(tree('Barrel',gun(el)[1]),tree('Lock',about(LK,-a,'X'))),hit(tree('Gun',gun(el)[0]),tree('Lock',about(LK,-a,'X')))) for a in range(0,79,6)])
for az in range(0,360,15):
    z=about(YC,az,'Z'); t=tree('Turret',z); q=[]
    for el in(0,5): m,b=gun(el); g=tree('Gun',z@m); bb=tree('Barrel',z@b); q+=[hit(g,st['Hull']),hit(bb,st['Hull']),hit(bb,st['Fittings']),hit(bb,lk)]
    print('AZ',az,'turret-hull',hit(t,st['Hull']),'turret-fit',hit(t,st['Fittings']),q)
