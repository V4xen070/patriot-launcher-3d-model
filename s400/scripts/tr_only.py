"""Один тягач для просмотра."""
from common400 import *; import baz
build = baz.build
def place(o):
    col = bpy.data.collections['Model']; w, sp = o.pop('T_Wheel'), o.pop('T_Spare')
    def put(q, n, c, s): x = q.copy(); x.name = n; col.objects.link(x); x.location = c; x.rotation_euler = (0, .3, 0 if s > 0 else math.pi); o[n] = x
    for i, x in enumerate(baz.AX): [put(w, f'W{i}{s}', (x, s * baz.YW, baz.RZ), s) for s in (1, -1)]
    [put(sp, f'S{i}', c, 1 if c[1] > 0 else -1) for i, c in enumerate(baz.SPARE)]; [bpy.data.objects.remove(q) for q in (w, sp)]
SHOTS = {'fr': ((9.5, -6.0, 2.6), (-1.2, 0, 1.3), 62), 'sl': ((-2.0, 16, 1.7), (-2.1, 0, 1.45), 55), 'top': ((-4.5, 4.5, 7.5), (-.9, 0, 1.7), 48), 'rr': ((-8.5, 6.5, 2.6), (-2.2, 0, 1.3), 52), 'cab': ((6.2, 3.0, 2.3), (1.4, 0, 1.75), 60)}
