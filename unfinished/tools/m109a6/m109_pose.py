import sys; sys.path.insert(0,'/root/work/src'); from look import *; import m109_build as B
i,el,lk,az,v=int(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]
bpy.ops.wm.open_mainfile(filepath='/root/work/out/m109_raw.blend'); setup((1000,640),8,1); flat(dict(green=(.42,.32,.19),black=.02,bare=(.30,.30,.28),rubber=.03,steel=.3,glass=.04,lamp=.8,red=(.4,.02,.02),canvas=(.22,.17,.1),track=.08,pad=.03))
O=lambda n:bpy.data.objects['M109A6_'+n]; O('Gun').rotation_euler=(-math.radians(el-B.GR),0,0); O('Lock').rotation_euler=(math.radians(lk),0,0); O('Turret').rotation_euler=(0,0,math.radians(az))
VW=dict(q=((5.4,-6.6,4.2),(.1,-.7,2.1),40),l=((4.5,-1.6,2.6),(0,-.4,2.3),50),f=((1.6,-6.8,2.0),(0,-2.5,1.5),48),t=((3.0,-3.6,6.0),(0,-.2,2.3),50),r=((-7,8.5,4.5),(0,.6,1.9),42),s=((-14,.0,2.3),(0,-.6,2.2),50)); cam(*VW[v]); shot('/root/work/out/ps%d.png'%i)
