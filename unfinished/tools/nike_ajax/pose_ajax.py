import sys; sys.path.insert(0,'/root/work/src'); import ajax_build as A; from kit import *
def pose(O,deg):
    """beam angle, the cylinder follows the crank pin"""
    a=math.radians(deg); O['NikeAjax_Beam'].rotation_euler=(-a,0,0); f,h=A.PIN; pf,ph=f*math.cos(a)-h*math.sin(a),f*math.sin(a)+h*math.cos(a); c=A.CP; an=lambda f,h: math.atan2(h-c[1],c[0]-f); L=math.hypot(pf-c[0],ph-c[1]); L0=math.hypot(f-c[0],h-c[1])
    O['NikeAjax_Cylinder'].rotation_euler=(an(pf,ph)-an(f,h),0,0); b0=A.B(f,0,h)-A.B(*[c[0],0,c[1]]); O['NikeAjax_Rod'].location=b0*(L/L0)
