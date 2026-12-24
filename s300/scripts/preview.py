import sys, time; sys.path.insert(0, '/home/user/patriot-launcher-3d-model/s300/scripts')
import bpy, json, math; bpy.ops.wm.read_factory_settings(use_empty=True)
from lib import *; import shot
exec(open(sys.argv[-2]).read())          # собирает модель и список кадров SHOTS
t = time.time(); o = finish(hi=HI if 'HI' in globals() else True)
post(o) if 'post' in globals() else None
print({n: tris(x) for n, x in o.items() if not n.endswith('_hi')}); print('всего', sum(tris(x) for n, x in o.items() if not n.endswith('_hi')))
g = shot.setup(RES if 'RES' in globals() else (1300, 820), SPP if 'SPP' in globals() else 10); shot.clay(o.values())
k, m = map(int, sys.argv[-1].split('/'))
for i, (nm, e, a, l) in enumerate(SHOTS):
    if i % m == k: shot.shoot(f'/tmp/claude-0/s/622706168601/scratchpad/s300/out/{nm}.jpg', e, a, l); print(nm, round(time.time() - t))
