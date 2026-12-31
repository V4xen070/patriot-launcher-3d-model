import sys,os; sys.path[:0]=['/root/work/src',os.environ['VEH']+'/../buk_m1/scripts']; import clips_buk as C; import common_buk as B, numpy as np; from kit import *; from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ['VEH']+'/../../lite/XM975_Roland_lite.blend'); O={o.name:o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('XM975_')}
D={n:(np.array([v.co for v in o.data.vertices]),[list(p.vertices) for p in o.data.polygons]) for n,o in O.items()}
mv=[p+'_'+s for p in('Arm','Tube','Crank','Door') for s in 'LR']; st=['Turret','Casemate','Hull','Fittings','Search','Tracker']; k=C.CLIPS['reload'][0](1); H={}
for i in range(0,len(k['t']),6):
    W=B.world(C.at(k,i)); T={}
    for n in mv+st: v,f=D['XM975_'+n]; m=W['XM975_'+n]; T[n]=BVHTree.FromPolygons((v@m[:3,:3].T+m[:3,3]).tolist(),f)
    for a in mv:
        for b in st+[x for x in mv if x>a]:
            if len(T[a].overlap(T[b])): H.setdefault((a,b),[]).append(round(float(k['t'][i]),1))
for q,t in H.items(): print(q,min(t),'..',max(t),len(t))
