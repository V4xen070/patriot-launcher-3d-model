"""bbeauty.py name[,name] w h spp [outdir suffix] : presentation renders from the delivered Buk_M1_lite.blend. Views in the axes of the file: nose -Y, left side +X, z up"""
import sys,os,math; sys.path.insert(0,'WORK/src'); import bpy
import sys as _s; _s.path.insert(0,'WORK/src/buk'); from var import W,PFX,NAME,OUTD,VAR,SH as VSH
bpy.ops.wm.open_mainfile(filepath=os.environ.get('BLEND') or OUTD+NAME+'_lite.blend')
import quick as q, look; from mathutils import Vector as V
names=sys.argv[1].split(','); w,h,spp=[int(x) for x in sys.argv[2:5]]; od=sys.argv[5] if len(sys.argv)>5 else OUTD+'renders/'; suf=sys.argv[6] if len(sys.argv)>6 else ''; os.makedirs(od,exist_ok=True)
# name: scene, position, target, fov, sun direction, set
VW={'buk_01_hero':('Travel',(10.3,10.9,3.7),(.35,.10,2.02),41,(-.62,-.38,-.62),'studio'),
 'buk_02_front':('Travel',(9.8,-10.8,3.9),(.30,-.35,1.98),41,(-.60,.50,-.62),'studio'),
 'buk_03_side':('Travel',(25.5,-.45,2.7),(0,-.45,2.05),24.5,(-.80,.30,-.62),'studio'),
 'buk_04_nose':('Travel',(4.3,-7.7,2.6),(-.05,-2.9,1.35),42,(-.50,.66,-.62),'studio'),
 'buk_05_rear':('Travel',(-6.6,9.3,3.0),(.05,2.7,1.75),42,(.52,-.62,-.60),'studio'),
 'buk_06_top':('Travel',(8.6,-10.6,14.8),(.15,-.35,1.75),36,(-.62,.30,-.72),'studio'),
 'buk_07_track':('Travel',(5.6,-4.9,1.25),(1.4,-1.35,.80),42,(-.72,.40,-.60),'studio'),
 'buk_08_road':('Travel',(-11.4,-8.4,1.70),(-.35,.10,2.12),46,(.55,.72,-.62),'road')}
if VAR=='m3': VW.update(y1=('Travel',(3.2,7.0,3.4),(.75,3.4,2.75),17,(-.62,-.38,-.62),'studio'),z1=('Travel',(3.4,-7.4,3.6),(.2,-3.0,2.2),44,(-.50,.66,-.62),'studio'),z2=('Travel',(-3.6,-7.6,3.2),(-.2,-3.0,2.0),44,(.50,.66,-.62),'studio'),z3=('Travel',(-6.4,2.4,2.4),(-.8,2.6,1.4),44,(.6,-.42,-.62),'studio'),z4=('Travel',(-5.6,-2.2,2.6),(-.8,-.6,1.6),46,(.6,.35,-.62),'studio'),z5=('Travel',(4.4,7.8,5.6),(.2,2.6,2.9),40,(-.5,-.5,-.62),'studio'),z6=('Travel',(-2.6,6.0,8.0),(-.2,1.8,2.6),40,(.4,-.4,-.72),'studio'))
if VAR=='m3': VW['buk_01_hero']=('Travel',(10.6,11.2,3.8),(-.45,.25,1.98),42,(-.62,-.38,-.62),'studio'); VW['buk_05_rear']=('Travel',(-7.7,10.6,3.4),(.05,2.35,2.15),42,(.52,-.62,-.60),'studio')
if VAR.startswith('kup'):      # radar vehicle: on the road and working
    VW={'buk_01_hero':('Work',(17.0,-17.2,2.9),(.15,-.10,3.72),41,(-.62,.42,-.62),'studio'),
     'buk_02_road':('Travel',(-11.6,-8.6,1.75),(-.30,.05,1.70),46,(.55,.72,-.62),'road'),
     'buk_03_front':('Travel',(10.3,-11.3,3.9),(.30,-.25,2.05),42,(-.60,.50,-.62),'studio'),
     'buk_04_rear':('Work',(-13.5,17.6,4.6),(.10,.25,3.80),41,(.52,-.62,-.60),'studio'),
     'buk_05_antenna':('Work',(5.4,-10.2,5.0),(.0,-.30,5.45),45,(-.50,.66,-.52),'studio'),
     'buk_06_top':('Work',(15.0,-17.5,22.5),(.15,.0,3.45),35,(-.62,.30,-.72),'studio'),
     'buk_07_mast':('Travel',(-5.4,-7.4,3.6),(-.45,-2.75,1.75),44,(.50,.62,-.62),'studio'),
     'buk_08_side':('Travel',(-25.5,.10,2.6),(0,.10,1.75),24.5,(.80,.34,-.62),'studio')}
if VAR=='kup3':      # the mast of this one is 14 m high: two views show all of it
    VW={'buk_01_hero':('Work',(17.0,-17.2,2.9),(.15,-.10,3.72),41,(-.62,.42,-.62),'studio'),
     'buk_02_road':('Travel',(-11.9,-8.8,1.75),(-.30,.25,1.85),47,(.55,.72,-.62),'road'),
     'buk_03_front':('Travel',(10.3,-11.3,3.9),(-.15,-.25,2.05),42,(-.60,.50,-.62),'studio'),
     'buk_04_rear':('Work',(-20.6,26.8,4.6),(.10,.25,6.75),43,(.52,-.62,-.60),'studio'),
     'buk_05_antenna':('Work',(5.4,-10.2,5.0),(.0,-.30,5.45),45,(-.50,.66,-.52),'studio'),
     'buk_06_top':('Work',(18.4,-21.5,27.6),(.55,.0,5.45),38,(-.62,.30,-.72),'studio'),
     'buk_07_mast':('Travel',(-5.4,-7.4,3.6),(-.45,-2.75,1.75),44,(.50,.62,-.62),'studio'),
     'buk_08_side':('Travel',(-25.5,.25,2.6),(0,.25,1.95),24.8,(.80,.34,-.62),'studio')}
if VAR in('tor','tor2'):      # on the road (antenna folded) and working
    VW={'buk_01_hero':('Work',(12.2,-12.6,2.7),(.15,-.10,2.55),40,(-.62,.42,-.62),'studio'),
     'buk_02_road':('Travel',(-11.4,-8.4,1.70),(-.35,-.05,1.95),46,(.55,.72,-.62),'road'),
     'buk_03_front':('Travel',(9.8,-10.8,3.9),(.30,-.25,1.95),41,(-.60,.50,-.62),'studio'),
     'buk_04_rear':('Work',(-11.0,13.6,3.9),(.10,.15,2.60),40,(.52,-.62,-.60),'studio'),
     'buk_05_turret':('Work',(5.4,-7.4,4.6),(.0,-.25,3.55),40,(-.50,.66,-.52),'studio'),
     'buk_06_top':('Work',(9.6,-11.8,16.0),(.15,-.20,2.35),36,(-.62,.30,-.72),'studio'),
     'buk_07_stern':('Travel',(6.6,9.3,3.0),(.05,2.5,1.75),42,(-.52,-.62,-.60),'studio'),
     'buk_08_side':('Travel',(25.5,-.15,2.7),(0,-.15,2.0),24.5,(-.80,.30,-.62),'studio')}
    if VAR=='tor2': VW['buk_06_top']=('Work',(9.6,-11.8,16.0),(.15,-.10,2.25),41,(-.62,.30,-.72),'studio')      # longer vehicle
for n in names:
    v=VW[n]; sc=bpy.data.scenes[v[0]]; bpy.context.window.scene=sc
    if len(names)==1: [bpy.data.scenes.remove(x) for x in list(bpy.data.scenes) if x is not sc]
    for o in list(sc.objects):
        if o.type=='LIGHT' or o.name.startswith(('E_','Ground')): bpy.data.objects.remove(o)
    with bpy.context.temp_override(scene=sc,view_layer=sc.view_layers[0]):
        if v[5]=='road':
            import env; el=math.degrees(math.asin(-V(v[4]).normalized().z)); env.road(el,math.degrees(math.atan2(-v[4][0],-v[4][1])),8.5,.17); S=dict(strength=5.4,angle=.55,color=(1,.935,.85)); ex=-.05
            for o in sc.objects:
                if o.name.startswith(PFX+'_Root'): o.rotation_euler=(0,0,math.pi/2*float(os.environ.get('TURN','-1')))      # the road runs along x
        else:
            look.studio(); S=dict(strength=4.15,angle=.7,color=(1,.965,.92)); ex=-.18; g=look.floor((0,0,0)); [x.collection.objects.link(g) for x in bpy.data.scenes if g.name not in x.collection.objects]
        sc.render.engine='CYCLES'; c=sc.cycles; c.samples=spp; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='ACCURATE'; c.denoising_quality='HIGH'; c.max_bounces=6; c.diffuse_bounces=3; c.glossy_bounces=4; c.use_adaptive_sampling=True; c.adaptive_threshold=.02
        sc.render.resolution_x,sc.render.resolution_y=w,h; sc.render.resolution_percentage=100; sc.view_settings.view_transform='Khronos PBR Neutral'; sc.view_settings.look='None'; sc.view_settings.exposure=ex
        q.cam_look(v[1],v[2],v[3]); sc.camera.data.clip_end=9000 if v[5]=='road' else 500; q.sun(v[4],**S); sc.view_layers[0].update()
        sc.render.filepath=od+(n if VAR=='m1' else n.replace('buk_',dict(tor='tor_m1_',tor2='tor_m2_')[VAR]) if VAR in('tor','tor2') else n.replace('buk_',dict(kup='kupol_m1_',kup3='kupol_m3_')[VAR]) if VAR.startswith('kup') else n.replace('buk_','buk_'+VAR+'_'))+suf+'.jpg'; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=94; bpy.ops.render.render(write_still=True,scene=sc.name); print('saved',n,sc.name,flush=True)
