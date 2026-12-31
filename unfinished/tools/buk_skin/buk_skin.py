"""buk_skin.py M1|M2|M3 [hull turret] : lays the worn paint of skin.py (recipe of the S-400) over the finished maps of the light Buk. Shape, unwrapping, lettering and relief stay, colour loses its toy brightness, orange edges turn into old dark coat and bare metal, sheets get fading, run marks, chips, dust, matt grain and uneven gloss"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *; from skin import soft
T='/root/work/buk/lite/textures/'; OUT='/root/work/out/tex2k'
def rd(k,q): return np.asarray(Image.open(T+'%s_%s.jpg'%(k,q)).convert('RGB' if q in('Color','Normal') else 'L'))[::-1].astype(np.float32)/255
def hsv(C): mx,mn=C.max(-1),C.min(-1); d=mx-mn+1e-6; r,g,b=C[...,0],C[...,1],C[...,2]; h=np.where(mx==r,(g-b)/d%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))*60; return h,d/(mx+1e-6),mx
def band(x,a,b,w): return step(x,a-w,a)*(1-step(x,b,b+w))
def sat(C,k,tint=(1,1,1)): L=(C@np.array((.30,.59,.11),np.float32))[...,None]; return np.clip(L+(C-L)*k,0,1)*np.asarray(tint,np.float32)
def paint(v,part):
    t=time.time(); k='Buk%s_%s'%(v,part); D=np.load('/root/work/out/bake_%s.npz'%k); P,Nn,ao,aos,ed,cov=[D[q] for q in('pos','nor','ao','aos','edge','cov')]; dens=float(D['dens']); res=cov.shape[0]; s=300+{'M1':0,'M2':50,'M3':100}[v]
    C0,R0,M0,N0=rd(k,'Color'),rd(k,'Roughness'),rd(k,'Metalness'),rd(k,'Normal')*2-1; w=np.maximum(gaussian_filter(cov.astype(np.float32),2.5),1e-3)[...,None]; Cs=gaussian_filter(C0*cov[...,None],(2.5,2.5,0))/w; h,S_,V=hsv(Cs); h0,s0,v0=hsv(C0)
    olive=band(h,46,96,6)*step(S_,.20,.30)*step(V,.16,.24); mis=band(h,106,172,5)*step(S_,.28,.40)*(v!='M3'); box=band(h,112,212,6)*step(S_,.08,.13)*step(V,.20,.28)*(v=='M3')*(part=='hull'); dome=band(h,190,235,6)*step(V,.52,.60)*(v=='M1')*(part=='turret'); red=(1-step(np.minimum(h,360-h),14,22))*step(S_,.55,.70); white=step(V,.70,.80)*(1-step(S_,.12,.20)); cover=band(h,49,63,3)*step(V,.44,.50)*step(S_,.36,.44)*(v!='M1')*(part=='turret')
    brown=band(h0,4,38,5)*step(s0,.22,.36)*(1-red); pm=np.clip(np.maximum.reduce([olive,mis,box,dome,white,red]),0,1); pk=pm>.5; rubber=(1-pm)*(1-step(V,.34,.42)); metal=M0>.35
    # colour: the bright green of a toy goes back to a field green
    C=C0.copy()
    for m,q,tn in((olive,.76,(.97,.985,1.03)),(mis,.62,(.92,.89,.90)),(box,.80,(.98,.98,.97)),(red,.72,(.88,.92,.92)),(dome,.45,(.97,.97,.94)),(white,.6,(.90,.89,.85)),(cover,.80,(.95,.98,1.05))): C=mix(C,sat(C0,q,tn),m)
    C=mix(C,sat(C0,.42,(.86,.84,.82)),brown*.85)
    base=mix(C,sat(Cs,.62),brown); ao=np.clip(ao,0,1); aos=np.clip(gaussian_filter(np.where(cov,aos,1),.6),0,1); dn=np.clip(Nn[...,2],-1,1); vert=step(1-np.abs(dn),.25,.8); up=step(dn,.35,.95); z=P[...,2]
    st_=lambda q,a=1.9:np.clip((q-.5)*a+.5,0,1); n1,n2,n3=st_(noise(P,.85,1+s,5)),st_(noise(P,5.5,2+s,5)),st_(noise(P,38,3+s,3)); st=st_(noise(P,11,4+s,4,st=(1,1,.07))); far=P[...,0]>3.2      # parts baked apart: wheels, shoes, missiles
    glas=metal*0+((R0<.30)&~pk)
    mv=np.maximum.reduce([mis,box,white,dome]); f=np.where(pk,1-.70*mv-.12*mis,.45)*(1-glas); C=C*(1+((n1-.5)*.34+(n2-.5)*.20+(n3-.5)*.08)*f)[...,None]; C=mix(C,C*1.10+lin((142,146,122))*.15,pm*up*(.14+.36*n1)*(1-white)*(1-.6*mis))
    dk=vert*step(st,.55,.84)*step(n2,.28,.60)*np.where(pk,.42,.20)*(1-glas)*(1-.55*mv)*(1-.45*np.maximum(dome,mis)); C=mix(C,lin((44,42,31)),dk); C=mix(C,lin((146,140,116)),vert*pm*step(st,.40,.16)*step(n1,.40,.65)*.24*(1-mv))
    rs=vert*pm*step(st_(noise(P,16,5+s,2,st=(1,1,.05))),.86,.97)*step(noise(P,1.7,6+s,2),.60,.72); C=mix(C,lin((98,72,50)),rs*.38)
    e=step(ed,.012,.10)*step(aos,.60,.92); ch=n3*.60+n2*.45; scuff=pm*e*step(ch,.42,.66)*(1-white); C=mix(C,np.clip(base*1.16,0,1)*.70+lin((162,160,150))*.30,scuff*.55)
    cp=pm*np.maximum(step(e*ch,.50,.60),step(n3,.86,.93)*step(n2,.60,.78)*.75)*(1-white*.6)*(1-.85*dome); C=mix(C,lin((78,66,54))*(.80+.5*n2[...,None]),cp*.85)
    cav=(1-step(aos,.40,.96))*(.46+.42*step(n2,.25,.60)); C=mix(C,lin((38,34,26)),cav*np.where(pk,.66,.35)*(1-.6*glas))
    # dust: road mud on the lower hull, a grey-brown film on everything that lies flat, dried clods on the skirts
    f2=noise(P,17,81+s,3); low=1-step(z+.22*(n1-.5),.55,1.45); sp=step(n3*.45+f2*.40+n2*.20,.44,.66); lo=np.where(far,(.10+.20*sp)*(1-mv),low*(.16+.28*sp)); top=up*step(n1,.42,.78)*.17*(1-.5*mv); cor=up*(1-step(ao,.35,.85))*.34; du=np.maximum(lo,np.maximum(top,cor))*np.where(glas>0,.35,1.)*np.where(metal,.5,1.); C=mix(C,lin((116,108,82))*(.82+.34*n2[...,None]),du)
    tread=pm*up*(z>1.2)*(~far)*step(noise(P,2.1,63+s,4),.52,.66)*step(n3,.25,.70)*(part=='hull'); C=mix(C,lin((48,48,38)),tread*.38*(1-mv))
    hgt=(soft(P,2.6,s)-.5)*.0060*pm*(1-far)+(n3-.5)*.00030-cp*.00045; Rg=R0+(.07*olive+.05*mis+.05*box+.20*dome+.16*cover)+(n2-.5)*.20+(n3-.5)*.10*pm+dk*.20-scuff*.13-cp*.10-tread*.12; Rg=np.where(glas>0,R0,Rg); Rg=Rg*(1-du)+du*.93; Mt=np.maximum(M0*(1-.4*cav),cp*.35)*(1-du)
    if part=='hull': turning(D,P,C,Rg,pm,s,rubber)
    C=np.clip(C,0,1); Rg=np.clip(Rg,.10,1); N1=np.random.default_rng(17+s).normal(size=(res,res)).astype(np.float32); N1=gaussian_filter(N1,.7); N1/=N1.std(); hgt=hgt+N1*.020/dens*pm; nh=normal_from(np.where(cov,hgt,0),cov,dens); nh[distance_transform_edt(cov)<1.5]=(0,0,1); N=np.stack([N0[...,0]+nh[...,0],N0[...,1]+nh[...,1],np.maximum(N0[...,2],.05)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    d,(i,j)=distance_transform_edt(~cov,return_indices=True); near=d<14; C,Rg,Mt,N=[np.where(near if q.ndim==2 else near[...,None],q[i,j],b) for q,b in((C,sat(C0,.66)),(Rg,R0),(Mt,M0),(N,N0))]      # places without a face keep the old map
    save(OUT,k,C.astype(np.float32),Rg,Mt,N,q=91); Image.fromarray(np.clip((N*.5+.5)*255+.5,0,255).astype('uint8')[::-1]).save('%s/%s_Normal.jpg'%(OUT,k),quality=88,subsampling=0); L=C.mean(2)[pk&cov]; print(k,'painted %.0f s, light spread %.3f, rough %.2f+-%.3f, painted share %.2f'%(time.time()-t,L.std()/L.mean(),Rg[pk&cov].mean(),Rg[pk&cov].std(),(pk&cov).sum()/cov.sum()),flush=True)
def turning(D,P,C,Rg,pm,s,rubber):
    """uneven dirt on wheels, idlers and sprockets, so that they can be seen turning"""
    for i,q in enumerate(D['away']):
        n_,cx,cy,cz=q[0],*[float(x) for x in q[1:]]
        if n_ not in('Wheel','Idler','Sprocket'): continue
        ro=dict(Wheel=.31,Idler=.30,Sprocket=.27)[n_]; m=np.abs(P[...,0]-cx)<.8; y,z=P[...,1]-cy,P[...,2]-cz; r=np.hypot(y,z)/ro; a=np.degrees(np.arctan2(z,y)); dd=lambda b:np.abs((a-b+180)%360-180); w=noise(P,9,75+i+s,3); n=noise(P,26,71+i+s,3); f=noise(P,60,79+i+s,3)
        mud=(1-step(dd(150)+46*(w-.5),42,78))*step(r+.25*(w-.5),.22,.55)*(.62+.38*step(.6*n+.4*f,.34,.58))*m*pm; C[:]=mix(C,lin((96,82,60)),mud*.78); Rg+=mud*.12
        for b,h,r1,k in((28,20,.92,.82),(283,10,.72,.62)): oil=(1-step(dd(b)+34*(n-.5)*r+16*(w-.5),h*.2,h*1.7))*step(r,.16,.28)*(1-step(r+.45*(f-.5),r1*.45,r1))*(.5+.5*step(f,.3,.6))*m*pm; C[:]=mix(C,lin((34,31,26)),oil*k); Rg-=oil*.14
        rub=(1-step(dd(205)+20*(w-.5),18,34))*m*rubber; C[:]=mix(C,lin((128,114,90)),rub*.50)
if __name__=='__main__':
    for p in(sys.argv[2:] or('hull','turret')): paint(sys.argv[1],p)
