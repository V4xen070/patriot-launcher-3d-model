"""kit.py : small modelling kit for outer shells of display models (Blender as a module). A Part collects simple solids, each face knows its material name."""
import bpy,bmesh,math; from mathutils import Vector as V,Matrix as M; from mathutils.geometry import tessellate_polygon
pi=math.pi
def frame(z,up=(0,0,1)):
    """rotation whose Z axis is z"""
    z=V(z).normalized(); u=V(up)
    if abs(z.dot(u.normalized()))>.999: u=V((0,1,0)) if abs(z.y)<.9 else V((1,0,0))
    x=u.cross(z).normalized(); y=z.cross(x); return M((x,y,z)).transposed()
class Part:
    def __init__(s,name): s.name=name; s.bm=bmesh.new(); s.mats=[]; s.L=s.bm.faces.layers.int.new('grp'); s.Q=s.bm.faces.layers.int.new('sw'); s.g=0; s.flag=0
    def m(s,n):
        if n not in s.mats: s.mats.append(n)
        return s.mats.index(n)
    def _add(s,vs,fs,mat,T=None,smooth=False,bevel=0,seg=1,ang=None):
        b=bmesh.new(); vv=[b.verts.new(T@V(v) if T else V(v)) for v in vs]
        for f in fs:
            try: b.faces.new([vv[i] for i in f])
            except ValueError: pass
        bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6); bmesh.ops.recalc_face_normals(b,faces=b.faces)
        if bevel>0:
            ed=[e for e in b.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>(ang or .6)]
            bmesh.ops.bevel(b,geom=ed,offset=bevel,segments=seg,profile=.5,affect='EDGES',clamp_overlap=True)
        s.join(b,mat,smooth)
    def join(s,b,mat,smooth=False,T=None):
        mi=s.m(mat); s.g+=1; mp={}
        for v in b.verts: mp[v]=s.bm.verts.new(T@v.co if T else v.co)
        for f in b.faces:
            try: n=s.bm.faces.new([mp[v] for v in f.verts])
            except ValueError: continue
            n.material_index=mi; n.smooth=True; n[s.L]=s.g; n[s.Q]=s.flag
        b.free()
    # ---- solids
    def box(s,c,size,mat,R=None,bevel=.004,seg=1):
        x,y,z=[q/2 for q in size]; T=M.Translation(V(c))@(R.to_4x4() if R else M.Identity(4)); vs=[(i*x,j*y,k*z) for i in(-1,1) for j in(-1,1) for k in(-1,1)]
        s._add(vs,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mat,T,bevel=min(bevel,min(x,y,z)*.6),seg=seg)
    def beam(s,a,b,w,h,mat,up=(0,0,1),bevel=.004,seg=1,ext=0):
        """rectangular bar from a to b; h along up, w across"""
        a,b=V(a),V(b); d=(b-a); l=d.length+2*ext; R=frame(d,up); s.box((a+b)/2,(w,h,l),mat,R,bevel,seg)
    def channel(s,a,b,w,h,t,mat,up=(0,0,1),side=1,bevel=.0015):
        """U channel: web on the side*x, flanges top and bottom"""
        a,b=V(a),V(b); R=frame(b-a,up); X,Y=R.col[0],R.col[1]; l=(b-a).length; c=(a+b)/2
        s.box(c+X*side*(w/2-t/2),(t,h,l),mat,R,bevel)
        for k in(-1,1): s.box(c+Y*k*(h/2-t/2)-X*side*t/2,(w-t,t,l),mat,R,bevel)
    def cyl(s,a,b,r,mat,r1=None,n=24,bevel=0,seg=1,caps=True,up=(0,0,1)):
        a,b=V(a),V(b); r1=r if r1 is None else r1; T=M.Translation(a)@frame(b-a,up).to_4x4(); l=(b-a).length
        vs=[(r*math.cos(2*pi*i/n),r*math.sin(2*pi*i/n),0) for i in range(n)]+[(r1*math.cos(2*pi*i/n),r1*math.sin(2*pi*i/n),l) for i in range(n)]
        fs=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+([tuple(range(n))[::-1],tuple(range(n,2*n))] if caps is True else [tuple(range(n,2*n))] if caps=='top' else [])
        s._add(vs,fs,mat,T,bevel=bevel,seg=seg,ang=1.0)
    def lathe(s,prof,mat,T=None,n=32,a0=0,a1=2*pi,caps=True):
        """prof: (z,r) along the local Z axis"""
        T=T or M.Identity(4); full=abs(a1-a0-2*pi)<1e-6; k=n if full else n+1; vs=[]; idx=[]
        for z,r in prof:
            if r<1e-6: idx.append([len(vs)]*k); vs.append((0,0,z))
            else: idx.append([len(vs)+i for i in range(k)]); vs+=[(r*math.cos(a0+(a1-a0)*i/n),r*math.sin(a0+(a1-a0)*i/n),z) for i in range(k)]
        fs=[]
        for a,b in zip(idx,idx[1:]):
            for i in range(n):
                j=(i+1)%k; f=[a[i],a[j],b[j],b[i]]; g=[]; [g.append(x) for x in f if x not in g]
                if len(g)>2: fs.append(tuple(g))
        if caps and full:
            for e in(idx[0],idx[-1]):
                if e[0]!=e[1]: fs.append(tuple(e))
        s._add(vs,fs,mat,T)
    def tube(s,pts,r,mat,n=8,sub=6,caps=True):
        """hose or pipe through points (Catmull-Rom)"""
        P=[V(p) for p in pts]
        if sub>1 and len(P)>2:
            Q=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; O=[]
            for i in range(1,len(Q)-2):
                a,b,c,d=Q[i-1:i+3]
                for k in range(sub): t=k/sub; O.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
            P=O+[P[-1]]
        vs=[]; R=None
        for i,p in enumerate(P):
            t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()
            if R is None: R=frame(t)
            else:
                z=R.col[2]; R=(z.rotation_difference(t).to_matrix()@R)
            vs+=[p+R@V((r*math.cos(2*pi*j/n),r*math.sin(2*pi*j/n),0)) for j in range(n)]
        k=len(P); fs=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k-1) for j in range(n)]
        if caps: fs+=[tuple(range(n))[::-1],tuple(range((k-1)*n,k*n))]
        s.flag=int(r<.0135); s._add(vs,fs,mat); s.flag=0
    def plate(s,outline,t,mat,T,holes=(),bevel=0):
        """flat plate: outline and holes are 2D loops in the local XY plane, thickness along Z, centred"""
        loops=[[V((x,y,0)) for x,y in outline]]+[[V((x,y,0)) for x,y in h] for h in holes]; tri=tessellate_polygon(loops); fl=[p for l in loops for p in l]; n=len(fl)
        b=bmesh.new(); up=[b.verts.new(T@(p+V((0,0,t/2)))) for p in fl]; dn=[b.verts.new(T@(p-V((0,0,t/2)))) for p in fl]
        for a in tri:
            for vv in(up,dn[::1]):
                try: b.faces.new([vv[i] for i in a])
                except ValueError: pass
        o=0
        for l in loops:
            for i in range(len(l)): j=(i+1)%len(l); b.faces.new([up[o+i],up[o+j],dn[o+j],dn[o+i]])
            o+=len(l)
        bmesh.ops.dissolve_limit(b,angle_limit=.001,verts=b.verts,edges=[e for e in b.edges if len(e.link_faces)==2 and e.calc_face_angle(1)<1e-4]) if not holes else None
        bmesh.ops.recalc_face_normals(b,faces=b.faces)
        if bevel: bmesh.ops.bevel(b,geom=[e for e in b.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>.6],offset=bevel,segments=1,affect='EDGES',clamp_overlap=True)
        s.join(b,mat)
    def bolt(s,p,n,r,h,mat,washer=True,rot=0):
        p,n=V(p),V(n).normalized()
        if washer: s.cyl(p,p+n*h*.25,r*1.45,mat,n=10,caps='top')
        s.cyl(p+n*h*(.25 if washer else 0),p+n*h,r,mat,n=6,caps='top')
    def chain(s,pts,r,l,mat):
        """links along a line"""
        P=[V(p) for p in pts]; L=[0]
        for a,b in zip(P,P[1:]): L.append(L[-1]+(b-a).length)
        k=max(1,int(L[-1]/(l*.72)))
        for i in range(k):
            d=(i+.5)/k*L[-1]; j=max(q for q in range(len(L)-1) if L[q]<=d); a,b=P[j],P[j+1]; c=a+(b-a)*((d-L[j])/(L[j+1]-L[j])); t=(b-a).normalized(); R=frame(t,(1,0,0) if i%2 else (0,1,0)); hw=l*.30; hl=l*.5-hw
            q=[c+R@V((hw*math.cos(a_),0,(hl if math.sin(a_)>0 else -hl)+hw*math.sin(a_))) for a_ in [2*pi*(x+.5)/8 for x in range(8)]]
            vs=[];n=5
            for x in range(8):
                tt=(q[(x+1)%8]-q[x-1]).normalized(); F=frame(tt,R.col[1]); vs+=[q[x]+F@V((r*math.cos(2*pi*y/n),r*math.sin(2*pi*y/n),0)) for y in range(n)]
            s.flag=1; s._add(vs,[(x*n+y,x*n+(y+1)%n,((x+1)%8)*n+(y+1)%n,((x+1)%8)*n+y) for x in range(8) for y in range(n)],mat); s.flag=0
    def mirror(s,since):
        """copy everything built after group number since to the other side (x -> -x)"""
        fs=[f for f in s.bm.faces if f[s.L]>since]; mp={}; 
        for f in fs:
            for v in f.verts:
                if v not in mp: mp[v]=s.bm.verts.new((-v.co.x,v.co.y,v.co.z))
        for f in fs: n=s.bm.faces.new([mp[v] for v in reversed(f.verts)]); n.material_index=f.material_index; n.smooth=True; n[s.L]=f[s.L]+100000; n[s.Q]=f[s.Q]
    def warp(s,fn):
        """moves every point built so far"""
        for v in s.bm.verts: v.co=fn(v.co)
    def tris(s): return sum(len(f.verts)-2 for f in s.bm.faces)
    def obj(s,origin=(0,0,0),parent=None,sharp=35,col=None):
        """object with its pivot at origin (scene coordinates)"""
        o0=V(origin); me=bpy.data.meshes.new(s.name); bmesh.ops.triangulate(s.bm,faces=[f for f in s.bm.faces if len(f.verts)>4]); s.bm.to_mesh(me); s.bm.free()
        for n in s.mats: me.materials.append(bpy.data.materials.get(n) or bpy.data.materials.new(n))
        me.transform(M.Translation(-o0)); me.set_sharp_from_angle(angle=math.radians(sharp)); o=bpy.data.objects.new(s.name,me); (col or bpy.context.scene.collection).objects.link(o)
        o.matrix_world=M.Translation(o0)
        if parent: o.parent=parent; o.matrix_parent_inverse=M.Identity(4); o.location=o0-parent.matrix_world.translation
        bpy.context.view_layer.update(); return o
def circle(r,n=24,c=(0,0),a0=0): return [(c[0]+r*math.cos(a0+2*pi*i/n),c[1]+r*math.sin(a0+2*pi*i/n)) for i in range(n)]
def rrect(w,h,r,n=4,c=(0,0)):
    o=[]
    for cx,cy,a in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,pi/2),(-w/2+r,-h/2+r,pi),(w/2-r,-h/2+r,1.5*pi)): o+=[(c[0]+cx+r*math.cos(a+pi/2*i/n),c[1]+cy+r*math.sin(a+pi/2*i/n)) for i in range(n+1)]
    return o
def T_(p,x,y):
    """4x4 with local X along x, local Y along y, placed at p"""
    x=V(x).normalized(); z=x.cross(V(y)).normalized(); y=z.cross(x); m=M((x,y,z)).transposed().to_4x4(); return M.Translation(V(p))@m
