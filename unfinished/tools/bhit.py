"""bhit.py SET : for every texel of the light Buk a ray goes against the surface of the detailed model: place, true direction, material, contact shade at three reaches, edges and grooves -> hit_SET.npz
K=2 texels per pixel of the finished picture; shade is computed once per pixel."""
from bparts import *; import bpy,time,numpy as np,multiprocessing as mp; from mathutils import Vector as V,Matrix; from mathutils.bvhtree import BVHTree; from orient import outward
SET=sys.argv[1]; K=int(os.environ.get('K','2')); BASE=int(os.environ.get('BASE','2048')); R=BASE*K; NP=int(os.environ.get('NP','4')); ONLY=[x for x in os.environ.get('ONLY','').split(',') if x]; t0=time.time(); say=lambda *a:print(SET,*a,round(time.time()-t0,1),flush=True)
FRONT=.075; BACK=.030; MATS=['paint','dark','rubber','black','chrome','hose','glass','lamp_o','lamp_r','lamp_c','red','steel','white','grille','mesh','cream','tread','array','orange','soot','strap','yellow','rust']
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(W+'buk_uv.blend') as(a,b): b.meshes=[n for n in a.meshes if n.startswith(('L_','P_'))]
LM={m.name:m for m in b.meshes}; G=scene(''); pose(*POSES[0]); D=bpy.data.objects; done=set()
obs=[o for o in D if o.type=='MESH']
for o in obs:
    if o.data.name not in done and not o.name.startswith(('Buk_Wheel','Buk_Idler','Buk_Sprocket','Buk_Roller','Buk_Link')): done.add(o.data.name); q=outward(o.data); say('turned',o.name,q) if q[0] else None
def tris(L,P):
    """triangles of detailed objects in the axes of the pivot: corners, corner normals, material, shell"""
    v0=[];n0=[];ks=[];sh=[];b=0; Pi=np.array(P.inverted())
    for o in L:
        me=o.data; M=Pi@np.array(o.matrix_world); me.calc_loop_triangles(); T=len(me.loop_triangles); kn=np.array([MATS.index(m.name.split('.')[0]) for m in me.materials]); tm=np.zeros(T,'i4'); me.loop_triangles.foreach_get('material_index',tm); tv=np.zeros(T*3,'i4'); me.loop_triangles.foreach_get('vertices',tv); tl=np.zeros(T*3,'i4'); me.loop_triangles.foreach_get('loops',tl)
        co=np.zeros(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]; cn=np.zeros(len(me.loops)*3,'f4'); me.corner_normals.foreach_get('vector',cn); cn=cn.reshape(-1,3)@np.linalg.inv(M[:3,:3]); cn/=np.maximum(np.linalg.norm(cn,axis=1,keepdims=True),1e-9)
        ed=np.zeros(len(me.edges)*2,'i4'); me.edges.foreach_get('vertices',ed); ed=ed.reshape(-1,2); from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; q=connected_components(coo_matrix((np.ones(len(ed),'i1'),(ed[:,0],ed[:,1])),shape=(len(me.vertices),)*2),False)[1]
        tv=tv.reshape(-1,3); tl=tl.reshape(-1,3)
        if np.linalg.det(M[:3,:3])<0: tv=tv[:,::-1]; tl=tl[:,::-1]
        v0.append(co[tv]); n0.append(cn[tl]); ks.append(kn[tm]); sh.append(q[tv[:,0]]+b); b+=q.max()+1
    v=np.concatenate(v0).astype('f8'); return dict(v=v,n=np.concatenate(n0),k=np.concatenate(ks),s=np.concatenate(sh))
tree=lambda v:BVHTree.FromPolygons([tuple(x) for x in v.reshape(-1,3)],[(i*3,i*3+1,i*3+2) for i in range(len(v))])
nn=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9)
def raster(me,keep=None):
    me.uv_layers.active=me.uv_layers['UVMap']; me.calc_tangents(uvmap='UVMap'); n=len(me.loops); g=lambda c,a,k:(lambda x:(c.foreach_get(a,x),x.reshape(-1,3,k) if k>1 else x.reshape(-1,3))[1])(np.zeros(n*k,'f4')); uv=g(me.uv_layers['UVMap'].data,'uv',2)*R-.5; N=g(me.loops,'normal',3); T=g(me.loops,'tangent',3); S=g(me.loops,'bitangent_sign',1); vi=np.zeros(n,'i4'); me.loops.foreach_get('vertex_index',vi); co=np.array([q.co[:] for q in me.vertices],'f4')[vi].reshape(-1,3,3); I=[];F=[];B=[]
    for f in range(len(uv)):
        if keep is not None and not keep[f]: continue
        a,b,c=uv[f]; x0,y0=np.maximum(np.floor(uv[f].min(0)-1),0).astype(int); x1,y1=np.minimum(np.ceil(uv[f].max(0)+1),R-1).astype(int); d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-6: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); w1=((X-a[0])*(c[1]-a[1])-(Y-a[1])*(c[0]-a[0]))/d; w2=((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))/d; w0=1-w1-w2; h=abs(d); e=[1.0*math.dist(p,q)/h for p,q in((b,c),(c,a),(a,b))]; k=(w0>-e[0])&(w1>-e[1])&(w2>-e[2])
        if not k.any(): continue
        w=np.stack([w0[k],w1[k],w2[k]],1); cl=np.clip(w,0,1); cl/=cl.sum(1,keepdims=True); out=np.abs(w-cl).sum(1); I.append(Y[k]*R+X[k]); F.append(np.full(k.sum(),f)); B.append(np.concatenate([cl,out[:,None]],1))
    I=np.concatenate(I);F=np.concatenate(F);B=np.concatenate(B); o=np.lexsort((B[:,3],I)); I=I[o];F=F[o];B=B[o]; first=np.r_[True,I[1:]!=I[:-1]]; I=I[first];F=F[first];w=B[first][:,:3].astype('f4'); q=lambda A:np.einsum('ij,ijk->ik',w,A[F]); return I,q(co),nn(q(N)),nn(q(T)),S[F][:,0],F,B[first][:,3]
def classify(H,me):
    v=[tuple(q.co) for q in me.vertices]; bt=BVHTree.FromPolygons(v,[tuple(p.vertices) for p in me.polygons]); rng=np.random.default_rng(5); ns=H['s'].max()+1; cr=np.cross(H['v'][:,1]-H['v'][:,0],H['v'][:,2]-H['v'][:,0]); ar=np.linalg.norm(cr,axis=1); fn=cr/np.maximum(ar,1e-12)[:,None]; o=np.argsort(H['s'],kind='stable'); st=np.searchsorted(H['s'][o],np.arange(ns+1)); rep=np.zeros(ns,bool)
    for s in range(ns):
        t=o[st[s]:st[s+1]]
        if not len(t) or ar[t].sum()<=0: continue
        w=ar[t]; k=int(min(60,max(12,ar[t].sum()/2/.01))); p=rng.choice(t,k,p=w/w.sum()); a,b=rng.random((2,k)); a=np.sqrt(a); P=H['v'][p,0]*(1-a)[:,None]+H['v'][p,1]*(a*(1-b))[:,None]+H['v'][p,2]*(a*b)[:,None]; h=0
        for x,n in zip(P,fn[p]): l,m,i,d=bt.find_nearest(V(x),.012); h+=l is not None and m.dot(V(n))>.4
        rep[s]=h>=.42*k
    return rep
def shoot(a):
    lo,hi=a; P,N=GP[lo:hi],GN[lo:hi]; n=hi-lo; ti=np.full(n,-1,'i4'); L=np.zeros((n,3),'f4'); how=np.zeros(n,'u1')
    for i in range(n):
        p=V(P[i]); nv=V(N[i]); d=-nv; o=p+nv*FRONT; t=0.; deep=None
        for _ in range(9):
            l,m,k,s=BT.ray_cast(o+d*t,d,FRONT+.16-t)
            if l is None: break
            t+=s
            if m.dot(nv)>.12:
                e=FRONT-t
                if (e<=.026 and e>=-BACK) if GR[GS[k]] else (e>=-.09): ti[i]=k; L[i]=l; how[i]=1; break
                if deep is None and e<0: deep=(k,l)
            t+=1e-5
        if ti[i]<0:
            l,m,k,s=BT.find_nearest(p,.012)
            if l is not None and m.dot(nv)>.25: ti[i]=k; L[i]=l; how[i]=2
            elif deep: ti[i]=deep[0]; L[i]=deep[1]; how[i]=3
            else:
                l,m,k,s=BT.find_nearest(p,.10)
                if l is not None: ti[i]=k; L[i]=l; how[i]=4 if m.dot(nv)>0 else 5
    return lo,ti,L,how
NR=26; CD=[]
for i in range(NR): r=math.sqrt((i+.5)/NR); a=i*2.399963; CD.append((r*math.cos(a),r*math.sin(a),math.sqrt(1-r*r)))
CD=np.array(CD); RG=np.array([(math.cos(i*math.pi/4),math.sin(i*math.pi/4)) for i in range(8)])*.012; REACH=(.70,.19,.05)
def shade(a):
    lo,hi=a; n=hi-lo; A=np.zeros((n,3),'f4'); E=np.zeros((n,2),'f4'); rng=np.random.default_rng(lo+1)
    for i in range(n):
        p=GL[lo+i]; N=GM[lo+i]; t=np.cross(N,(1,0,0) if abs(N[0])<.8 else (0,1,0)); t/=np.linalg.norm(t); b=np.cross(N,t); a=rng.uniform(0,6.283); c,s=math.cos(a),math.sin(a); d=(CD[:,0]*c-CD[:,1]*s)[:,None]*t+(CD[:,0]*s+CD[:,1]*c)[:,None]*b+CD[:,2:]*N; o=V(p+N*.0022); oc=[0.,0.,0.]
        for q in d:
            l,m,k,h=BO.ray_cast(o,V(q),.70)
            if l is None: continue
            for j,r in enumerate(REACH):
                if h<r: oc[j]+=1-h/r
        A[i]=[x/NR for x in oc]; cv=cc=0.; dn=V(-N); o2=(RG[:,:1]*t+RG[:,1:]*b)+p+N*.014
        for q in o2:
            l,m,k,h=BT.ray_cast(V(q),dn,.028); e=(.014-h) if l is not None else -.014
            if e<0: cv+=min(1,-e/.010)
            else: cc+=min(1,e/.010)
        E[i]=cv/8,cc/8
    return lo,A,E
def pool(f,n):
    ch=max(1500,n//(NP*10)+1); J=[(i,min(n,i+ch)) for i in range(0,n,ch)]
    if n<3000: return [f(j) for j in J]
    with mp.get_context('fork').Pool(NP) as p: return p.map(f,J,chunksize=1)
JOB=[]; I4=Matrix.Identity(4)
for n in SETS[SET]:
    if n.startswith('Track'): continue
    P=[o for o in D if o.name.split('.')[0]==PIV[n]][0].matrix_world.copy() if n in PIV else I4; L=[o for o in obs if group(o.name)==n and not o.name.startswith('Buk_Roller')]
    if n in('Wheel','Idler','Sprocket','Rod_0','Wire_0'): L=[o for o in L if o.name==PIV[n]]
    if n=='Missile': L=L[:1]
    JOB.append((n,'L_'+n,P,L))
if SET=='hull':
    for n,k in(('Link','Buk_Link_L_'),('Roller','Buk_Roller')): o=[o for o in obs if o.name.startswith(k)][0]; JOB.append((n,'P_'+n,o.matrix_world.copy(),[o]))
IDX=[];OUT={k:[] for k in('pos','nrm','tan','mat','ao','ed','oid','how','gn')}
for oi,(n,mn,P,L) in enumerate(JOB):
    if ONLY and n not in ONLY: continue
    me=LM[mn]; keep=None
    if n=='Hull': a=np.zeros(len(me.polygons),'i4'); me.attributes['proto'].data.foreach_get('value',a); keep=a==0
    I,p,N,T,S,F,ex=raster(me,keep); H=tris(L,P); BT=tree(H['v']); GR=classify(H,me); GP,GN,GS=p,N,H['s']; say(n,'texels',len(I),'detail tris',len(H['v']),'shells kept/lost',int(GR.sum()),int((~GR).sum()))
    ti=np.full(len(I),-1,'i4'); X=np.zeros((len(I),3),'f4'); how=np.zeros(len(I),'u1')
    for a,x,y,z in pool(shoot,len(I)): ti[a:a+len(x)]=x; X[a:a+len(x)]=y; how[a:a+len(x)]=z
    ok=ti>=0; t=np.maximum(ti,0); tv=H['v'][t]; a_,b_,c_=tv[:,0],tv[:,1],tv[:,2]; v0,v1,v2=b_-a_,c_-a_,X-a_; d00=(v0*v0).sum(1);d01=(v0*v1).sum(1);d11=(v1*v1).sum(1);d20=(v2*v0).sum(1);d21=(v2*v1).sum(1); de=d00*d11-d01*d01; de=np.where(np.abs(de)<1e-18,1e-18,de); v_=(d11*d20-d01*d21)/de; w_=(d00*d21-d01*d20)/de; q=np.clip(np.stack([1-v_-w_,v_,w_],1),0,1); q/=np.maximum(q.sum(1,keepdims=True),1e-9); M=nn(np.einsum('ij,ijk->ik',q,H['n'][t])); fn=nn(np.cross(v0,v1)); fl=(M*fn).sum(1)<0; M[fl]=fn[fl]; M[~ok]=N[~ok]; X[~ok]=p[~ok]; k=np.where(ok,H['k'][t],0); bad=(M*N).sum(1)<.05; M[bad]=N[bad]; zz=~ok|bad|(np.linalg.norm(fn,axis=1)<.5); fn[zz]=N[zz]; say('   hits',{i:int((how==i).sum()) for i in range(6)})
    # shade: detailed neighbours of the same rigid group
    if n in STATIC:
        zd,rd=(2.545,.93) if KUP else (2.145,1.45) if TOR else (1.985,.93); nb=[o for o in obs if group(o.name) in STATIC+('Wheel','Idler','Sprocket','Track_L','Track_R')]; ov=tris(nb,P)['v']; g=[[(-30,-30,ZG),(40,-30,ZG),(40,30,ZG)],[(-30,-30,ZG),(40,30,ZG),(-30,30,ZG)]]; c=[(CX+rd*math.cos(i*math.pi/16),rd*math.sin(i*math.pi/16),zd) for i in range(32)]; g+=[[(CX,0,zd),c[(i+1)%32],c[i]] for i in range(32)]; ov=np.concatenate([ov,np.array(g)])
    elif n=='Link': M_=L[0].matrix_world; nb=sorted((o for o in obs if o.name.startswith('Buk_Link_L_')),key=lambda o:o.name); i=nb.index(L[0]); ov=tris([nb[i-1],nb[i],nb[(i+1)%len(nb)]],P)['v']
    else: ov=H['v']
    BO=tree(ov); cell=(I//R//K)*(R//K)+(I%R)//K; o=np.lexsort((ex,cell)); f=np.r_[True,cell[o][1:]!=cell[o][:-1]]; rep=o[f]; inv=np.zeros(len(I),'i4'); inv[o]=np.cumsum(f)-1; GL,GM=X[rep].astype('f8'),fn[rep].astype('f8'); A=np.zeros((len(rep),3),'f4'); E=np.zeros((len(rep),2),'f4')
    for a,x,y in pool(shade,len(rep)): A[a:a+len(x)]=x; E[a:a+len(x)]=y
    B=np.cross(N,T)*S[:,None]; q=np.stack([(M*T).sum(1),(M*B).sum(1),np.maximum((M*N).sum(1),.10)],1); q=nn(q); IDX.append(I)
    for k_,v in dict(pos=X,nrm=M.astype('f2'),tan=q.astype('f2'),mat=k.astype('u1'),ao=A[inv].astype('f2'),ed=E[inv].astype('f2'),oid=np.full(len(I),oi,'u1'),how=how,gn=N.astype('f2')).items(): OUT[k_].append(v)
    say('   shaded',len(rep))
I=np.concatenate(IDX); np.savez(W+f'hit_{SET}.npz',I=I,R=R,names=np.array([j[0] for j in JOB]),mats=np.array(MATS),**{k:np.concatenate(v) for k,v in OUT.items()}); say('saved, coverage',round(len(np.unique(I))/R/R*100))
