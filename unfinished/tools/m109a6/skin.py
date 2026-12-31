"""skin.py : worn military paint after the recipe of the S-400 maps (s300/scripts/tex.py): patchy fading, dirt line round every bolt, run marks, rubbed edges with chips, dust, uneven gloss, slightly wavy sheets, rounded edges. Works on the helper maps of texkit.bake plus 'aos' and 'bn' (m109_bake.fine)"""
import sys; sys.path.insert(0,'/root/work/src'); from texkit import *
_W={}
def soft(P,f,seed):
    """noise without creases, for relief"""
    N=32
    if seed not in _W: _W[seed]=np.random.default_rng(700+seed).random((N,N,N)).astype(np.float32)
    c=[((P[...,i]*f+50.3)%N).ravel() for i in range(3)]; return map_coordinates(_W[seed],c,order=3,mode='grid-wrap').reshape(P.shape[:-1])
def wear(npz,mats,BASE,ROU,MET,name,out,painted,seed=0,extra=None,flat=None,dust=(152,130,100),low=(1.75,.45),chip=(74,69,57),cool=(196,186,164),wave=.0032,run=1.,k_dust=1.,dark=(66,55,42),pale=(198,180,148),rusty=(104,76,52),rub=(206,196,172),corner=(52,42,30),nq=90):
    t=time.time(); D=np.load(npz); P,Nn,ID,ao,aos,ed,cov,bn=[D[q] for q in('pos','nor','id','ao','aos','edge','cov','bn')]; dens=float(D['dens']); res=ID.shape[0]; s=seed*50
    C=np.zeros((res,res,3),np.float32); Rg=np.full((res,res),.6,np.float32); Mt=np.zeros((res,res),np.float32); ids={n:ID==i for i,n in enumerate(mats)}; pm=np.zeros((res,res),bool)
    for n,m in ids.items(): C[m]=lin(BASE[n]); Rg[m]=ROU[n]; Mt[m]=MET.get(n,0)
    for n in painted: pm|=ids[n]
    base=C.copy(); ao=np.clip(ao,0,1); aos=np.clip(gaussian_filter(np.where(cov,aos,1),.6),0,1); dn=np.clip(Nn[...,2],-1,1); vert=step(1-np.abs(dn),.25,.8); up=step(dn,.35,.95); z=P[...,2]
    st_=lambda q,a=1.9:np.clip((q-.5)*a+.5,0,1)      # layered noise bunches round .5: widen it
    n1,n2,n3=st_(noise(P,.85,1+s,5)),st_(noise(P,5.5,2+s,5)),st_(noise(P,38,3+s,3)); st=st_(noise(P,11,4+s,4,st=(1,1,.07))); gl=glass=ids.get('glass',pm&False)|ids.get('lamp',pm&False)|ids.get('red',pm&False)
    # paint: faded and darker fields
    v=1+(n1-.5)*.30+(n2-.5)*.17+(n3-.5)*.07; C=np.where(gl[...,None],C,C*v[...,None])
    C=mix(C,base*.55+lin(cool)*.45 if cool else base*1.09+lin((150,150,138))*.16,pm*up*(.18+.42*n1))      # bleached from above
    # run marks: dark dirt, light dust, a rare rust-coloured one
    dk=vert*step(st,.56,.86)*step(n2,.30,.62)*np.where(pm,.46,.25)*run*~gl; C=mix(C,lin(dark),dk)
    C=mix(C,lin(pale),vert*pm*step(st,.40,.16)*step(n1,.40,.65)*.26*run)
    rs=vert*pm*step(st_(noise(P,16,5+s,2,st=(1,1,.05))),.86,.97)*step(noise(P,1.7,6+s,2),.60,.72)*run; C=mix(C,lin(rusty),rs*.42)
    # rubbed edges, chips down to the old dark coat
    e=step(ed,.012,.10)*step(aos,.62,.92); ch=n3*.60+n2*.45; scuff=pm*e*step(ch,.42,.66); C=mix(C,np.clip(base*1.18,0,1)*.7+lin(rub)*.3,scuff*.55)
    cp=pm*np.maximum(step(e*ch,.50,.60),step(n3,.86,.93)*step(n2,.60,.78)*.75); C=mix(C,lin(chip)*(.80+.5*n2[...,None]),cp*.88)
    # dirt line in every corner, round every bolt
    cav=(1-step(aos,.40,.96))*(.50+.42*step(n2,.25,.60)); C=mix(C,lin(corner),np.where(gl,.3,1)*cav*np.where(pm,.80,.55))
    # dust
    lo=step(-z,-low[0],-low[1])*step(n2+n1*.45,.48,1.02)*.52; top=up*step(n1,.36,.72)*.32; cor=up*(1-step(ao,.35,.85))*.50; du=np.maximum(lo,np.maximum(top,cor))*np.where(gl,.35,1)*k_dust; C=mix(C,lin(dust)*(.82+.34*n2[...,None]),du)
    h=(soft(P,2.6,s)-.5)*wave*2*pm if wave else np.zeros((res,res),np.float32); h=h+(n3-.5)*.00030-cp*.00045
    Rg=Rg+(n2-.5)*.20+(n3-.5)*.10+dk*.22-scuff*.13-cp*.10; Rg=np.where(gl,np.minimum(Rg,.34),Rg); Rg=Rg*(1-du)+du*.93; Mt=np.maximum(Mt*(1-.5*cav),cp*.35)*(1-du)
    X=dict(P=P,N=Nn,ids=ids,C=C,R=Rg,M=Mt,h=h,n1=n1,n2=n2,n3=n3,cov=cov,ao=ao,aos=aos,conc=step(1-ao,.35,.95),ed=ed,seed=s,paintd=pm,up=up,vert=vert,base=base,st=st)
    if extra: extra(X); C,Rg,Mt,h=X['C'],X['R'],X['M'],X['h']
    C=np.clip(C*(.50+.50*step(ao,-.10,.92))[...,None],0,1); Rg=np.clip(Rg,.12,1); n=int(round(SW*res)); rng=np.random.default_rng(3); xy=np.stack(np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,n)),-1)
    N1=np.random.default_rng(17+seed).normal(size=(res,res)).astype(np.float32); N1=gaussian_filter(N1,.7); N1/=N1.std(); h=h+N1*.022/dens*pm      # matt grain, about one degree
    nh=normal_from(np.where(cov,h,0),cov,dens); er=distance_transform_edt(cov)<1.5; nh[er]=(0,0,1); b=bn*2-1; b[~cov]=(0,0,1); b/=np.maximum(np.linalg.norm(b,axis=-1,keepdims=True),1e-6); N=np.stack([b[...,0]+nh[...,0],b[...,1]+nh[...,1],np.maximum(b[...,2],.05)],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True)
    for i,q in enumerate(mats):      # cells for bolts, handles and thin rods: they collect dirt, so darker and browner than the sheet
        s_=(slice(0,n),slice(i*n,(i+1)*n)); g=gaussian_filter(rng.random((n,n)),4); g=(g-g.min())/(np.ptp(g)+1e-6); k=0 if q in('glass','lamp','red') else 1; c=lin(BASE[q])*(.74+.30*g[...,None]) if k else lin(BASE[q])*np.ones((n,n,1)); C[s_]=c*(1-.20*k)+lin((92,76,56))*.20*k; Rg[s_]=ROU[q]+(.16*(g-.4) if k else 0); Mt[s_]=MET.get(q,0); cov[s_]=True; N[s_]=(0,0,1)
    d,(i,j)=distance_transform_edt(~cov,return_indices=True); C,Rg,Mt,N=[q[i,j] for q in(C,Rg,Mt,N)]; save(out,name,C.astype(np.float32),Rg,Mt,N,q=91); Image.fromarray(np.clip((N*.5+.5)*255+.5,0,255).astype('uint8')[::-1]).save('%s/%s_Normal.jpg'%(out,name),quality=nq,subsampling=0); L=C.mean(2)[pm]; print(name,'painted %.0f s, light spread %.3f, rough %.2f+-%.3f'%(time.time()-t,L.std()/L.mean(),Rg[pm].mean(),Rg[pm].std()),flush=True)
def fine(ob,MATS,near,rad,res=2048,only=('aos','bn')):
    """two more maps, as on the S-400: shade of the last few centimetres (dirt line round every bolt and hatch) and the normal of softly rounded edges"""
    S=bpy.context.scene; W=S.world; R={}
    for m in bpy.data.materials:
        if m.name in MATS and m.use_nodes:
            nt=m.node_tree; out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]; df=nt.nodes.new('ShaderNodeBsdfDiffuse'); bv=nt.nodes.new('ShaderNodeBevel'); bv.samples=8; bv.inputs['Radius'].default_value=rad; nt.links.new(bv.outputs[0],df.inputs['Normal']); nt.links.new(df.outputs[0],out.inputs[0])
    for k,typ,smp in(('aos','AO',32),('bn','NORMAL',10)):
        if k not in only: continue
        im=bpy.data.images.new('bk_'+k,res,res,alpha=True,float_buffer=True,is_data=True); S.cycles.samples=smp; W.light_settings.distance=near
        for m in bpy.data.materials:
            if m.name in MATS and m.use_nodes: ti=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE'][0]; ti.image=im; m.node_tree.nodes.active=ti
        bpy.ops.object.bake(type=typ); a=np.empty(res*res*4,np.float32); im.pixels.foreach_get(a); a=a.reshape(res,res,4)[...,:3].copy(); R[k]=a[...,0] if k=='aos' else a; bpy.data.images.remove(im); print('bake',k,flush=True)
    return R
def turning(X,wheels=(((0.,.387),.305),((2.534,.568),.205),((-2.771,.595),.25))):
    """uneven dirt on wheels, idlers and sprockets: oil thrown from the hub, one side splashed with dried mud, a rubbed place on the tyre. Without it a clean disc looks as if it stood still"""
    P,ids=X['P'],X['ids']; g=ids['green']|ids['steel']; tyre=ids['rubber']; x=P[...,0]
    for i,(c,ro) in enumerate(wheels):
        m=np.abs(x-(1.395+4*i))<.6; y,z=P[...,1]-c[0],P[...,2]-c[1]; r=np.hypot(y,z)/ro; t=np.degrees(np.arctan2(z,y)); D=lambda a:np.abs((t-a+180)%360-180); n=noise(P,26,71+i,3); w=noise(P,9,75+i,3)
        f=noise(P,60,79+i,3); mud=(1-step(D(150)+46*(w-.5),42,78))*step(r+.25*(w-.5),.26,.58)*(.62+.38*step(.6*n+.4*f,.34,.58)); X['C']=np.where((g&m)[...,None],mix(X['C'],lin((72,55,38)),mud*.88),X['C']); X['R']=np.where(g&m,X['R']+mud*.12,X['R'])
        for a,h,r1,k in((28,20,.92,.82),(283,10,.72,.62)): oil=(1-step(D(a)+34*(n-.5)*r+16*(w-.5),h*.2,h*1.7))*step(r,.20,.32)*(1-step(r+.45*(f-.5),r1*.45,r1))*(.5+.5*step(f,.3,.6)); X['C']=np.where((g&m)[...,None],mix(X['C'],lin((42,36,29)),oil*k),X['C']); X['R']=np.where(g&m,X['R']-oil*.14,X['R'])
        rub=(1-step(D(205)+20*(w-.5),18,34)); X['C']=np.where((tyre&m)[...,None],mix(X['C'],lin((146,128,98)),rub*.55),X['C'])
