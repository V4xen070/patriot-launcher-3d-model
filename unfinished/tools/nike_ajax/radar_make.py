import sys; sys.path.insert(0,'/root/work/src'); import radar_build as A; from kit import *
def make():
    bpy.ops.wm.read_factory_settings(use_empty=True); root=bpy.data.objects.new(A.PFX+'Root',None); bpy.context.scene.collection.objects.link(root); O={}; T={}
    def put(p,o,par): T[p.name]=p.tris(); O[p.name]=p.obj(o,par); return O[p.name]
    [put(q,(0,0,0),root) for q in A.deck()]; put(A.stairs(),(0,0,0),root); put(A.mount_base(),(0,0,0),root); y=put(A.yoke(),(0,0,A.ZY),root); a,l=A.antenna(); an=put(a,A.EL,y); put(l,A.EL,an); return root,O,T
