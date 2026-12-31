import sys; sys.path.insert(0,'/root/work/src'); import roland_make as K; from kit import *; from mathutils.bvhtree import BVHTree; import roland_turret as U
r,O,T,I=K.make(tracks=False); O={k[6:]:v for k,v in O.items()}; print('TOTAL w/o tracks',sum(T.values()),{k[6:]:v for k,v in T.items() if 'Door' in k or 'Crank' in k or 'Case' in k})
bpy.context.view_layer.update(); R0={n:O[n].location.copy() for n in O}
def pose(sw,dr,door):
    a=math.radians(sw); r=U.PIVOT-U.AX; y,z=r.y*math.cos(-a)-r.z*math.sin(-a),r.y*math.sin(-a)+r.z*math.cos(-a); d=V((0,U.AX.y+y-U.PIVOT.y,U.AX.z+z-U.PIVOT.z)); g=min(1,sw/25); dx=U.SHIFT*g*g*(3-2*g)
    for s,q in((1,'L'),(-1,'R')): O['Arm_'+q].location=R0['Arm_'+q]+d+V((s*dx,0,0)); O['Tube_'+q].location=R0['Tube_'+q]+V((0,0,-.32*dr)); O['Crank_'+q].rotation_euler[0]=-a; O['Door_'+q].rotation_euler[1]=s*math.radians(door)
    bpy.context.view_layer.update()
def tree(n): o=O[n]; return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons])
if __name__=='__main__':
    ob=['Arm','Tube','Crank']; st=['Turret','Casemate','Door_L','Door_R','Search','Tracker','Hull']
    for sw,dr in [(x,0) for x in range(0,181,10)]+[(180,.5),(180,1)]:
        pose(sw,dr,115); S={n:tree(n) for n in st}; h={}
        for q in 'LR':
            for a in ob:
                t=tree(a+'_'+q)
                for n in st:
                    k=len(t.overlap(S[n])); 
                    if k: h[a+'_'+q+'/'+n]=k
        print(sw,dr,h)
    for d in range(0,116,23): pose(0,0,d); C={n:tree(n) for n in('Casemate','Arm_L','Tube_L')}; print('door',d,{n:len(tree('Door_L').overlap(C[n])) for n in C},len(tree('Door_R').overlap(C['Casemate'])))
