"""buk_beauty.py M1|M2|M3 view w h spp out [blend] : pictures of the light Buk in the daylight of the S-400 pictures. Views in the axes of the file: nose -Y, left side +X"""
import sys,math,os; sys.path.insert(0,'/root/work/src'); import bpy; from mathutils import Vector as V; import importlib.util as iu
v,n,X,Y,spp,od=sys.argv[1],sys.argv[2],*[int(q) for q in sys.argv[3:6]],sys.argv[6]; f=sys.argv[7] if len(sys.argv)>7 else '/root/work/dist/buk/lite/Buk_%s_lite.blend'%v
# position, target, field of view, turn of the sun
VW={'01_hero':((10.3,10.9,3.7),(.35,.10,2.02),41,None),'02_front':((9.8,-10.8,3.9),(.30,-.35,1.98),41,None),'03_side':((25.5,-.45,2.7),(0,-.45,2.05),24.5,None),'04_nose':((4.3,-7.7,2.6),(-.05,-2.9,1.35),42,None),'05_rear':((-6.6,9.3,3.0),(.05,2.7,1.75),42,None),'06_top':((8.6,-10.6,14.8),(.15,-.35,1.75),36,None),'07_track':((5.6,-4.9,1.25),(1.4,-1.35,.80),42,None),'08_road':((-11.4,-8.4,1.70),(-.35,.10,2.12),46,None)}
if v=='M3': VW['01_hero']=((10.6,11.2,3.8),(-.45,.25,1.98),42,None); VW['05_rear']=((-7.7,10.6,3.4),(.05,2.35,2.15),42,None)
cp,ct,fov,_=VW[n]; bpy.ops.wm.open_mainfile(filepath=f); S=bpy.context.scene
for o in list(S.objects):
    if o.type in('LIGHT','CAMERA'): bpy.data.objects.remove(o)
c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); S.collection.objects.link(o); o.location=cp; o.rotation_euler=(V(ct)-V(cp)).to_track_quat('-Z','Y').to_euler(); c.lens_unit='FOV'; c.angle=math.radians(fov); c.clip_start=.05; c.clip_end=2e4; S.camera=o
q=iu.spec_from_file_location('look400','/home/user/patriot-launcher-3d-model/s300/scripts/look.py'); k=iu.module_from_spec(q); q.loader.exec_module(k); bpy.context.view_layer.update(); k.day(S,o,{'05_rear':42.,'08_road':42.,'07_track':42.}.get(n,-42.))
S.render.engine='CYCLES'; q=S.cycles; q.samples=spp; q.use_adaptive_sampling=True; q.adaptive_threshold=.05; q.use_denoising=True; q.denoising_prefilter='ACCURATE'; q.max_bounces=4; q.diffuse_bounces=2; q.glossy_bounces=2; S.render.threads_mode='FIXED'; S.render.threads=int(os.environ.get('THR','2')); S.render.resolution_x,S.render.resolution_y=X,Y; S.render.resolution_percentage=100; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.25
os.makedirs(od,exist_ok=True); S.render.image_settings.file_format='JPEG'; S.render.image_settings.quality=94; S.render.filepath='%s/buk%s_%s.jpg'%(od,'' if v=='M1' else '_'+v.lower(),n); bpy.ops.render.render(write_still=True)
