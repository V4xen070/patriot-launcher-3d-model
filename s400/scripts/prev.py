"""Быстрые серые кадры: prev.py <модуль> <папка> [LITE 0|1] [кадры через запятую]"""
import sys, os; from common400 import *; import importlib, shot, time
mod, out, lite = sys.argv[1], sys.argv[2], sys.argv[3] == '1'; t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); lib.LITE = lite
m = importlib.import_module(mod); m.build(); o = finish(hi=False); m.place(o) if hasattr(m, 'place') else None
T = {n: tris(x) for n, x in o.items()}; print(T, 'всего', sum(T.values()), 'сборка %.0f с' % (time.time() - t)); g = shot.setup((1500, 900), 10); shot.clay(o.values())
want = sys.argv[4].split(',') if len(sys.argv) > 4 else list(m.SHOTS)
for k in want: e, a, l = m.SHOTS[k][:3]; shot.shoot(f'{out}/{mod}_{k}.jpg', e, a, l); print(k, round(time.time() - t))
