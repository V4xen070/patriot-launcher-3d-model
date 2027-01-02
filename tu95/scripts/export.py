"""Выгрузка GLB без Blender: export.py <папка карт> <файл.glb> [--pose parked|flight|strike]
Узлы лежат рядом (без цепочки), начало узла это ось вращения детали. Метры, Y вверх, нос по +X."""
import argparse, json, os, struct, sys
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tu95
from geo import trans

C = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])     # (x, y, z) -> (x, z, -y)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('maps'); ap.add_argument('out'); ap.add_argument('--pose', default='parked'); a = ap.parse_args()
    parts = tu95.build(); by = {q.name: q for q in parts}; D = tu95.pose(parts, a.pose); UV = np.load(os.path.join(a.maps, 'uv.npz'))
    J = {'asset': {'version': '2.0', 'generator': 'tu95/export.py'}, 'scene': 0, 'scenes': [{'name': a.pose, 'nodes': []}], 'nodes': [], 'meshes': [],
         'materials': [], 'textures': [], 'images': [], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}], 'accessors': [], 'bufferViews': []}
    blob = bytearray()

    def view(data, target=None):
        while len(blob) % 4: blob.append(0)
        v = {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(data)}
        if target: v['target'] = target
        blob.extend(data); J['bufferViews'].append(v); return len(J['bufferViews']) - 1

    def accessor(arr, ctype, kind, target, bounds=False):
        acc = {'bufferView': view(arr.tobytes(), target), 'componentType': ctype, 'count': len(arr), 'type': kind}
        if bounds: acc['min'] = arr.min(0).tolist(); acc['max'] = arr.max(0).tolist()
        J['accessors'].append(acc); return len(J['accessors']) - 1
    mats = {}
    for name in ('fuselage', 'wing', 'tail', 'engines', 'gear'):
        tx = {}
        for k in ('color', 'normal', 'orm'):
            data = open(os.path.join(a.maps, f'{name}_{k}.jpg'), 'rb').read()
            J['images'].append({'name': f'{name}_{k}', 'mimeType': 'image/jpeg', 'bufferView': view(data)})
            J['textures'].append({'sampler': 0, 'source': len(J['images']) - 1}); tx[k] = len(J['textures']) - 1
        mats[name] = len(J['materials'])
        J['materials'].append({'name': 'M_' + name, 'pbrMetallicRoughness': {'baseColorTexture': {'index': tx['color']}, 'metallicRoughnessTexture': {'index': tx['orm']}, 'metallicFactor': 1.0, 'roughnessFactor': 1.0},
                               'normalTexture': {'index': tx['normal']}, 'occlusionTexture': {'index': tx['orm']}})
    meshes = {}
    for q in parts:
        src = by[q.of] if q.of else q
        if src.name not in meshes:
            v, n, f, _ = src.mesh(); uv = UV[src.name]
            used = np.unique(f); remap = np.full(len(v), -1); remap[used] = np.arange(len(used)); f = remap[f]
            v = v[used] - src.pivot; n = n[used]; uv = uv[used]
            v = (v @ C[:3, :3].T).astype('<f4'); n = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12) @ C[:3, :3].T).astype('<f4')
            idx = f.reshape(-1); small = len(v) < 65535
            prim = {'attributes': {'POSITION': accessor(v, 5126, 'VEC3', 34962, True), 'NORMAL': accessor(n, 5126, 'VEC3', 34962), 'TEXCOORD_0': accessor(uv.astype('<f4'), 5126, 'VEC2', 34962)},
                    'indices': accessor(idx.astype('<u2' if small else '<u4'), 5123 if small else 5125, 'SCALAR', 34963), 'material': mats[src.atlas]}
            J['meshes'].append({'name': src.name, 'primitives': [prim]}); meshes[src.name] = len(J['meshes']) - 1
        M = C @ (D[q.name] @ q.matrix @ trans(*src.pivot)) @ C.T
        node = {'name': q.name, 'mesh': meshes[src.name], 'translation': [round(float(x), 5) for x in M[:3, 3]]}
        r = Rotation.from_matrix(M[:3, :3]).as_quat()
        if abs(r[3]) < .99999: node['rotation'] = [round(float(x), 6) for x in r]
        J['scenes'][0]['nodes'].append(len(J['nodes'])); J['nodes'].append(node)
    while len(blob) % 4: blob.append(0)
    J['buffers'] = [{'byteLength': len(blob)}]
    js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(a.out, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack('<II', len(blob), 0x004E4942)); f.write(blob)
    print('готово', a.out, f'{os.path.getsize(a.out) / 1e6:.1f} МБ, узлов {len(J["nodes"])}, мешей {len(J["meshes"])}')


if __name__ == '__main__':
    main()
