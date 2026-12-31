"""roland_beauty.py : adds the XM975 views to beauty.py. python roland_beauty.py view w h spp out"""
import sys; s=open('/root/work/src/beauty.py').read()
s=s.replace("radar='Nike_Ajax_Radar_lite')","radar='Nike_Ajax_Radar_lite',roland='XM975_Roland_lite')").replace("radar='nike_ajax_radar')","radar='nike_ajax_radar',roland='xm975_roland')")
s=s.replace("az,cp,ct,ln,sd=VW[w][n]","""VW['roland']={'01_hero':((0,0,0,0),(-7.6,-9.4,3.3),(0,-.15,1.95),39,(-.55,-.60,.62)),'02_rear':((0,0,0,150),(7.4,10.4,4.4),(0,.45,1.95),40,(.62,.50,.62)),'03_side':((0,0,0,20),(-16.5,.4,2.2),(0,.4,2.25),56,(-.80,-.30,.62)),'04_front':((0,0,0,0),(1.6,-14.5,2.4),(0,0,2.05),50,(.45,-.70,.62)),'05_top':((-30,20,20,-40),(-8.0,-9.6,14.0),(0,.2,1.6),42,(-.62,-.30,.72)),'06_turret':((0,0,0,172),(-4.3,-5.4,4.7),(0,.35,3.35),50,(-.50,-.62,.62)),'07_running_gear':((0,0,0,0),(-6.4,-4.4,1.5),(-1.2,-.7,.95),46,(-.80,-.42,.55)),'08_aim':((55,38,38,-60),(8.6,-9.8,3.0),(0,.1,2.5),44,(.62,-.42,.62))}
az,cp,ct,ln,sd=VW[w][n]""")
s=s.replace("else: O['NikeAjaxRadar_Yoke']","""elif w=='roland':
    r=math.radians; O['XM975_Turret'].rotation_euler[2]=r(az[0]); O['XM975_Arm_L'].rotation_euler[0]=O['XM975_Arm_R'].rotation_euler[0]=-r(az[1]); O['XM975_Tracker'].rotation_euler[0]=-r(az[2]); O['XM975_Search'].rotation_euler[2]=r(az[3])
else: O['NikeAjaxRadar_Yoke']""")
# same daylight and ground as on the S-400 pictures (s300/scripts/look.py), so the paint can be compared
a="S.render.image_settings.file_format='JPEG'"; assert s.count(a)==1
s=s.replace(a,"""bpy.data.objects.remove(fl); bpy.data.objects.remove(l); import importlib.util as iu; _q=iu.spec_from_file_location('look400','/home/user/patriot-launcher-3d-model/s300/scripts/look.py'); _k=iu.module_from_spec(_q); _q.loader.exec_module(_k); bpy.context.view_layer.update(); _k.day(S,o,SUN.get(n,-42.)); c.clip_end=2e4; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.25
"""+a); s="SUN={'02_rear':42.,'03_side':-50.,'07_running_gear':-50.}\n"+s
sys.argv=['beauty.py','roland']+sys.argv[1:]; exec(compile(s,'beauty','exec'))
