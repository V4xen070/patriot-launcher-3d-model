import sys; sys.path.insert(0,'/root/work/src'); from look import *
bpy.ops.wm.open_mainfile(filepath='/root/work/out/m109_raw.blend'); setup((1100,700),10,2)
VW=dict(front=((-6.4,-10.5,2.6),(0,-.6,1.75),42),side=((-17,-1.2,1.9),(0,-1.2,1.7),50),rear=((-6.6,10.4,2.3),(0,.6,1.75),42),top=((9.5,-1.,9.5),(0,-.9,1.7),50),close=((2.8,-8.2,2.8),(0,-1.5,2.0),50),left=((7.0,-6.5,3.2),(.2,-.3,2.0),46))
for n in sys.argv[1:]: cam(*VW[n]); shot('/root/work/out/m1_%s.png'%n)
