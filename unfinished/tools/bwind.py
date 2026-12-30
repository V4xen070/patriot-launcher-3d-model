"""bwind.py [fix] : faces of the light Buk whose turning sense disagrees with their neighbours over a shared edge (the engine would not draw them). The smaller area of a connected piece is taken as the wrong one. With 'fix' they are turned in buk_uv.blend"""
from bscene import *; import numpy as np, collections
def wrong(me):
    v=np.array([x.co[:] for x in me.vertices]); _,w=np.unique(np.round(v/1.5e-4).astype('i8'),axis=0,return_inverse=True); w=w.ravel(); E=collections.defaultdict(list); F=[[int(w[i]) for i in p.vertices] for p in me.polygons]
    for f,L in enumerate(F):
        for a,b in zip(L,L[1:]+L[:1]):
            if a!=b: E[(min(a,b),max(a,b))].append((f,a<b))
    N=collections.defaultdict(list)
    for e,l in E.items():
        if len(l)==2 and l[0][0]!=l[1][0]: (f,s),(g,t)=l; N[f].append((g,s==t)); N[g].append((f,s==t))      # same direction twice = one of them is turned
    seen={}; bad=[]; A=np.array([p.area for p in me.polygons])
    for f in range(len(F)):
        if f in seen: continue
        seen[f]=0; st=[f]; C=[f]
        while st:
            x=st.pop()
            for g,d in N[x]:
                if g not in seen: seen[g]=seen[x]^int(d); st.append(g); C.append(g)
        s=np.array([seen[x] for x in C]); a=A[C]
        if s.any() and not s.all(): m=1 if a[s==1].sum()<=a[s==0].sum() else 0; bad+=[c for c,q in zip(C,s) if q==m]
    return bad
if __name__=='__main__':
    fn=W+'buk_uv.blend'; bpy.ops.wm.open_mainfile(filepath=fn) if 'fix' in sys.argv else None
    if 'fix' not in sys.argv:
        with bpy.data.libraries.load(fn) as(a,b): b.meshes=[n for n in a.meshes if n.startswith(('L_','P_'))]
    for me in sorted(bpy.data.meshes,key=lambda m:m.name):
        if not me.name.startswith(('L_','P_')): continue
        b=wrong(me); ar=sum(me.polygons[f].area for f in b)
        if b: print(me.name,len(b),'of',len(me.polygons),'area cm2 %.1f'%(ar*1e4)); [print('    ',f,np.round(me.polygons[f].center[:],3).tolist(),[round(x,2) for x in me.polygons[f].normal],'%.1f cm2'%(me.polygons[f].area*1e4)) for f in sorted(b,key=lambda f:-me.polygons[f].area)[:int(os.environ.get('TOP','12'))]]
        if b and 'fix' in sys.argv: [me.polygons[f].flip() for f in b]; me.update(); print('turned',len(b),'left',len(wrong(me)))
    if 'fix' in sys.argv: bpy.ops.wm.save_as_mainfile(filepath=fn)
