import sys; sys.path.insert(0,'/root/work/src'); import ajax_build as A; from kit import *
def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root=bpy.data.objects.new(A.PFX+'Root',None); bpy.context.scene.collection.objects.link(root); O={}; T={}
    def put(p,o,par): T[p.name]=p.tris(); O[p.name]=p.obj(o,par); return O[p.name]
    put(A.base_frame(),(0,0,0),root); [put(q,(0,0,0),root) for q in A.base_gear()]
    for s in(1,-1): put(A.outrigger(s),A.B(0,s*.50,-.45),root)
    bm=put(A.beam_part(),A.PIV,root); rl=put(A.rail_part(),A.PIV,bm)
    p,a,e=A.cylinder(); cy=put(p,a,root); p,b=A.rod(a,e); put(p,b,cy)
    put(A.missile(),A.S(0,0,0)+V((0,3.2,0)),rl); put(A.booster(),A.S(8.8,0,0),rl)
    return root,O,T
if __name__=='__main__':
    r,O,T=make(); print(T,sum(T.values())); bpy.ops.wm.save_as_mainfile(filepath='/root/work/out/ajax_raw.blend')
