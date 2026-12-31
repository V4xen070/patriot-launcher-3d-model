"""боковая проекция модели поверх снимка 1853828: масштаб и положение по семи каткам"""
import bpy, math, sys
from mathutils import Vector as V, Matrix as M
bpy.ops.wm.open_mainfile(filepath='/home/user/patriot-launcher-3d-model/lite/M109A6_lite.blend')
S=bpy.context.scene; O=bpy.data.objects
W=[O['M109A6_Wheel_R%d'%i].matrix_world.translation for i in range(1,8)]
ys=sorted(w.y for w in W); wz=W[0].z
ppm=(685-208)/(ys[-1]-ys[0]); print('M wheels y',[round(y,2) for y in ys],'z',round(wz,2),'px/m',round(ppm,1))
el=12.6; O['M109A6_Gun'].rotation_euler[0]=math.radians(4.6-el); O['M109A6_Lock'].rotation_euler[0]=math.radians(165)
# в кадре перёд (-Y) справа; передний каток x=685 px, центр катков y=505 px; снимок 1000x594
from PIL import Image, ImageDraw
bpy.context.view_layer.update(); L=Image.new('L',(1500,594),0); d=ImageDraw.Draw(L)
for o in S.objects:
    if o.type!='MESH': continue
    P=[o.matrix_world@v.co for v in o.data.vertices]
    for p in o.data.polygons: d.polygon([(935-(P[i].y-ys[0])*ppm,505-(P[i].z-wz)*ppm) for i in p.vertices],fill=255)
ph=Image.new('RGB',(1500,594),(40,40,40)); ph.paste(Image.open('/root/work/ref/m109b/1853828.jpg').convert('RGB'),(250,0))
E=L.filter(__import__('PIL.ImageFilter',fromlist=['x']).FIND_EDGES); ph.paste((255,0,0),mask=E.point(lambda v:255 if v>60 else 0))
ph.save('/root/work/out/ortho2.jpg')
for n in ('M109A6_Barrel','M109A6_Turret'):
    q=[O[n].matrix_world@v.co for v in O[n].data.vertices]; print('M',n,'px',round(685-(max(p.y for p in q)-ys[0])*ppm),round(685-(min(p.y for p in q)-ys[0])*ppm))
