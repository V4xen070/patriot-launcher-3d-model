import sys; sys.path.insert(0,'/root/work/src'); from look import *
bpy.ops.wm.open_mainfile(filepath='/root/work/dist/lite/XM975_Roland_lite.blend'); setup((1100,700),12,2)
VW=dict(front=((-6.2,-8.6,3.6),(0,-.1,1.95),46),side=((-14.5,.45,1.9),(0,.45,2.2),58),rear=((6.4,9.4,4.3),(0,.4,1.9),46),top=((-5.2,-6.2,8.2),(0,.2,2.1),44),wheel=((-5.0,-3.6,1.5),(-1.2,-1.0,.7),50),turret=((-3.6,-4.4,4.5),(0,.5,3.25),46))
for n in sys.argv[1:]: cam(*VW[n]); shot('/root/work/out/r2_%s.png'%n)
