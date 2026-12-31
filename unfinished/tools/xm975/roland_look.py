import sys; sys.path.insert(0,'/root/work/src'); from look import *
bpy.ops.wm.open_mainfile(filepath='/root/work/out/roland_raw.blend'); setup((1100,700),12,2); COL.update(green=(.085,.105,.055),tube=(.45,.46,.43),band=(.45,.10,.04),pad=.035,track=(.11,.095,.08),lamp=.75,red=(.45,.02,.02),canvas=(.16,.15,.09),radome=(.12,.14,.09)); flat(COL)
VW=dict(front=((-6.2,-8.6,3.6),(0,-.1,1.75),50),side=((-14.5,.45,1.9),(0,.45,1.85),62),rear=((6.4,9.4,4.3),(0,.4,1.7),50),top=((-5.2,-6.2,8.2),(0,.2,1.8),48),face=((0,-13.5,2.1),(0,0,1.9),68),turret=((-3.6,-4.4,4.5),(0,.5,3.05),50))
for n in sys.argv[1:]: cam(*VW[n]); shot('/root/work/out/rl_%s.png'%n)
