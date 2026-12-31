"""Движение B-1B в GLB: python motionb1.py export | check | collide | missile. Общий код с С-400 (motion400.py): детали плоским списком под Root, одна анимация на файл, 30 к/с, без текстур (они в модели).
missile: отдельная ракета с раскрытием киля и крыльев, clip missile_start."""
import sys
MODE = sys.argv[1] if len(sys.argv) > 1 else 'export'
from kb1 import *
import clipsb1 as K, clips400 as C
C.NAMES, C.get, C.matrices, C.Rig = K.NAMES, K.get, K.matrices, K.Rig
if MODE != 'missile': sys.argv = ['x', MODE]; import motion400
else:
    import bpy, export_glb as X; from mathutils import Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(os.path.dirname(MODEL_BLEND), 'B1B_Missile_2K.glb')); O = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    for o in O.values(): w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w
    for o in list(bpy.data.objects):
        if o.name not in O: bpy.data.objects.remove(o)
    bpy.context.view_layer.update(); P = {n: np.array(o.matrix_world) for n, o in O.items()}; X.OUT = os.path.join(ANIM, 'glb', 'B1B'); os.makedirs(X.OUT, exist_ok=True); J0, B0 = X.geometry(os.path.join(CACHE, '_geo_b1m.glb')); J0.pop('animations', None); A = K.missile(P); X.write('missile_start', J0, B0, A, np.zeros(len(A['Missile_Body']))); print('missile_start', {n: m.shape for n, m in A.items()})
