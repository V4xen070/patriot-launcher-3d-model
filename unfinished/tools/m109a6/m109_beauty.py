"""m109_beauty.py : adds the M109A6 views to beauty.py. python m109_beauty.py view w h spp out"""
import sys; s=open('/root/work/src/beauty.py').read()
s=s.replace("radar='Nike_Ajax_Radar_lite')","radar='Nike_Ajax_Radar_lite',m109='M109A6_lite')").replace("radar='nike_ajax_radar')","radar='nike_ajax_radar',m109='m109a6')")
# (башня, подъём ствола, стопор, откат), камера, цель, объектив, солнце
s=s.replace("az,cp,ct,ln,sd=VW[w][n]","""VW['m109']={'01_hero':((0,4.6,0,0),(-7.9,-10.7,2.8),(-.1,-1.25,1.75),40,(-.55,-.60,.62)),'02_rear':((0,4.6,0,0),(8.0,10.6,3.9),(0,.2,1.75),40,(.62,.50,.62)),'03_side':((0,20,-78,0),(-19.5,-2.0,2.2),(0,-2.0,2.3),52,(-.80,-.30,.62)),'04_front':((0,4.6,0,0),(2.6,-15.5,2.3),(0,-1.2,1.75),52,(.45,-.70,.62)),'05_top':((35,20,-78,0),(-9.0,-11.5,14.5),(.6,-1.2,1.4),42,(-.62,-.30,.72)),'06_turret':((0,4.6,0,0),(5.2,-5.6,3.9),(.2,-.1,2.35),46,(.50,-.62,.62)),'07_running_gear':((0,4.6,0,0),(-6.4,-4.4,1.5),(-1.2,-.7,.95),46,(-.80,-.42,.55)),'08_aim':((50,48,-78,0),(10.4,-11.4,2.2),(1.0,-1.0,3.45),37,(.62,-.42,.62))}
az,cp,ct,ln,sd=VW[w][n]""")
s=s.replace("else: O['NikeAjaxRadar_Yoke']","""elif w=='m109':
    r=math.radians; O['M109A6_Turret'].rotation_euler[2]=r(az[0]); O['M109A6_Gun'].rotation_euler[0]=r(4.6-az[1]); O['M109A6_Lock'].rotation_euler[0]=r(az[2])
else: O['NikeAjaxRadar_Yoke']""")
# same daylight and ground as on the S-400 pictures (s300/scripts/look.py), so the paint can be compared
a="S.render.image_settings.file_format='JPEG'"; assert s.count(a)==1
s=s.replace(a,"""bpy.data.objects.remove(fl); bpy.data.objects.remove(l); import importlib.util as iu; _q=iu.spec_from_file_location('look400','/home/user/patriot-launcher-3d-model/s300/scripts/look.py'); _k=iu.module_from_spec(_q); _q.loader.exec_module(_k); bpy.context.view_layer.update(); _k.day(S,o,SUN.get(n,-42.)); c.clip_end=2e4; S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=.25
"""+a); s="SUN={'02_rear':42.,'03_side':-50.,'07_running_gear':-50.}\n"+s
sys.argv=['beauty.py','m109']+sys.argv[1:]; exec(compile(s,'beauty','exec'))
