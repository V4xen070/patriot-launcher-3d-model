"""bpiv.py : reads the pivots of the light modelling files -> pivots.json"""
from bparts import *; import bpy,json; bpy.ops.wm.read_factory_settings(use_empty=True); scene('l_'); pose(*POSES[0]); D=bpy.data.objects; m=lambda M:[list(r) for r in M]; run=[]
for o in D:
    n=o.name
    if n.startswith(('Buk_Wheel_','Buk_Idler_','Buk_Sprocket_')): k=n.split('_')[1]; run.append((n[4:],k,m(o.matrix_world)))
if KUP or TOR: json.dump(dict(run=sorted(run),lid={k:list(D[PIV[k]].location) for k in LIDS}),open(W+'pivots.json','w')); print({k:[round(x,3) for x in D[PIV[k]].location] for k in LIDS}); print([(n,k,[round(M[i][3],3) for i in range(3)],[round(M[i][i],2) for i in range(3)]) for n,k,M in sorted(run)]); sys.exit()
json.dump(dict(run=sorted(run),post=list(D['Buk_TravelPost'].location),mast=list(D['Buk_Mast'].location),mis=[list(D[f'Buk_Missile_{i}'].location) for i in range(1,NMI+1)],mism=[m(D[f'Buk_Missile_{i}'].matrix_local) for i in range(1,NMI+1)]),open(W+'pivots.json','w')); print('missile pitch',[round(math.degrees(D[f'Buk_Missile_{i}'].matrix_local.to_euler()[1]),3) for i in range(1,NMI+1)]); print([(n,k,[round(x,3) for x in (M[0][3],M[1][3],M[2][3])],[round(M[i][i],2) for i in range(3)]) for n,k,M in sorted(run)])
