"""Детали пуска: ракета, половины хомутов (М), комья земли. CAR=m|k python assetsisk.py <папка карт 2K>
М: ракета и хомуты взяты из самой модели, поэтому форма и окраска те же. К: ракета снаружи собрана отдельно, в модели её не видно внутри контейнера."""
import sys, shutil
from kisk import *
import kisk; kisk.PARTIAL = True; MAPS = sys.argv[1]; os.makedirs(TEX, exist_ok=True); import assets300 as A
from assets300 import bpy, bmesh, Matrix, pbr, AC, ASSETS


def take(name, src, mat, T):
    """Копия детали модели в осях обломков: T переводит местные координаты детали."""
    o = next(q for q in bpy.data.objects if q.name.split('.')[0] == src); me = o.data.copy(); me.name = name; me.transform(T); me.materials.clear(); me.materials.append(mat); n = bpy.data.objects.new(name, me); ASSETS.objects.link(n); return n


def maps(name, atlas, crop=None):
    from PIL import Image
    for a, b in (('color', 'BaseColor'), ('orm', 'ORM'), ('normal', 'Normal')): Image.open(os.path.join(MAPS, f'{atlas}_{a}.jpg')).convert('RGB').save(os.path.join(TEX, f'{name}_{b}.png'))
    I = [bpy.data.images.load(os.path.join(TEX, f'{name}_{b}.png')) for b in ('BaseColor', 'ORM', 'Normal')]
    for i in I[1:]: i.colorspace_settings.name = 'Non-Color'
    return pbr('M_' + name, *I)


if MM:
    F = Matrix(((-1, 0, 0, MISSILE_LEN / 2), (0, 1, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1))); take(MISSILE, 'Missile_L', maps('missile', 'im_msl'), F); B = maps('cover', 'im_arm')
    for j, k in BANDS: take(f'Band_{j}_{k}', f'Band_L{j}_{k}', B, Matrix(((-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, -1, 0), (0, 0, 0, 1))))
else: A.build_missile(); shutil.copy(os.path.join(TEX, 'missile_BaseColor.png'), os.path.join(TEX, 'cover_BaseColor.png')); shutil.copy(os.path.join(TEX, 'missile_ORM.png'), os.path.join(TEX, 'cover_ORM.png'))
AC.build_rocks(ASSETS, A.rng); A.save()
