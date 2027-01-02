"""Проверка GLB: check.py файл.glb ... : треугольники, материалы, развёртка, вырожденные грани, габарит, карты"""
import io, json, struct, sys
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

CT = {5123: '<u2', 5125: '<u4', 5126: '<f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}
for path in sys.argv[1:]:
    b = open(path, 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + n]); bin_ = b[28 + n:]

    def get(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]
        return np.frombuffer(bin_, CT[a['componentType']], a['count'] * NC[a['type']], v['byteOffset']).reshape(a['count'], NC[a['type']])
    T = {}; bad = nouv = multi = badidx = 0; lo, hi = np.full(3, 9e9), np.full(3, -9e9)
    for node in J['nodes']:
        pr = J['meshes'][node['mesh']]['primitives']; multi += len(pr) != 1
        for p in pr:
            v = get(p['attributes']['POSITION']); f = get(p['indices']).reshape(-1, 3); badidx += int((f >= len(v)).sum())
            T[node['name']] = T.get(node['name'], 0) + len(f)
            nouv += 'TEXCOORD_0' not in p['attributes']
            if 'TEXCOORD_0' in p['attributes']:
                uv = get(p['attributes']['TEXCOORD_0']); nouv += bool((uv < -1e-4).any() or (uv > 1.0001).any())
            q = v[f].astype(float); bad += int((np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) < 1e-9).sum())
            R = Rotation.from_quat(node.get('rotation', [0, 0, 0, 1])).as_matrix(); w = v @ R.T + node['translation']
            lo = np.minimum(lo, w.min(0)); hi = np.maximum(hi, w.max(0))
    ims = sorted({Image.open(io.BytesIO(bin_[J['bufferViews'][i['bufferView']]['byteOffset']:][:J['bufferViews'][i['bufferView']]['byteLength']])).size for i in J['images']})
    big = max(T, key=T.get)
    print(path.split('/')[-1], '| узлов', len(T), 'разных мешей', len(J['meshes']), '| треугольников', sum(T.values()), '| самый тяжёлый', big, T[big],
          '| >20000:', [k for k in T if T[k] > 20000], '| не один материал:', multi, '| без развёртки или вне 0..1:', nouv, '| вырожденных:', bad, '| плохих индексов:', badidx,
          '| габарит (длина, высота, размах)', (hi - lo).round(2).tolist(), 'низ', round(float(lo[1]), 3), '| карты', ims)
