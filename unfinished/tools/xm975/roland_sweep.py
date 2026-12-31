"""which parts touch each other over the range of the turret, arms and antennas"""
import sys; sys.path.insert(0,'/root/work/src'); from kit import *; from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath='/root/work/dist/lite/XM975_Roland_lite.blend'); O={o.name[6:]:o for o in bpy.data.objects if o.name.startswith('XM975_')}; r=math.radians
def tree(n): o=O[n]; mw=o.matrix_world; return BVHTree.FromPolygons([mw@v.co for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons])
def pose(az,arm,dr,an):
    O['Turret'].rotation_euler[2]=r(az); O['Arm_L'].rotation_euler[0]=O['Arm_R'].rotation_euler[0]=-r(arm); O['Tracker'].rotation_euler[0]=-r(dr); O['Search'].rotation_euler[2]=r(an); bpy.context.view_layer.update()
A=['Arm_L','Tube_L','Arm_R','Tube_R']; print('elevation: pairs that touch')
for e in(-5,0,20,40,60,70,80):
    pose(0,e,e,0); T={n:tree(n) for n in A+['Tracker','Turret','Search','Casemate']}; print(e,{a+'/'+b:len(T[a].overlap(T[b])) for a in A+['Tracker'] for b in('Turret','Search','Tracker','Casemate') if a!=b and T[a].overlap(T[b])})
print('search antenna turning, arms at 0/30/60')
for e in(0,30,60):
    out={}
    pose(0,e,e,0); T={n:tree(n) for n in A+['Tracker','Turret']}
    for an in range(0,360,20):
        pose(0,e,e,an); s=tree('Search')
        for n in T:
            k=len(s.overlap(T[n])); 
            if k: out.setdefault(n,[]).append((an,k))
    print(e,out)
print('turret turning, arms -5 and 0, against the hull')
pose(0,0,0,0); H={n:tree(n) for n in('Casemate','Hull','Fittings')}; out={}
for e in(-5,0):
    for az in range(0,360,20):
        pose(az,e,e,0)
        for n in A+['Tracker','Turret']:
            t=tree(n)
            for h in H:
                k=len(t.overlap(H[h]))
                if k: out.setdefault((e,n,h),[]).append((az,k))
print({k:(len(v),max(q for _,q in v)) for k,v in out.items()})
