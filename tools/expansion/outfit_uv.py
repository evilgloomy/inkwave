"""UV-space masks of a heroine GLB's meshes (Phase 2 outfits). Reads the locked <hero>_A(.glb|_game.glb) READ-ONLY."""
import json, struct, numpy as np
from PIL import Image, ImageDraw

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

def load_glb(path):
    b = open(path, 'rb').read()
    l0 = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + l0])
    o = 20 + l0
    l1 = struct.unpack('<I', b[o:o + 4])[0]
    bin_ = b[o + 8:o + 8 + l1]
    return j, bin_

def accessor(j, bin_, i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
    dt = CT[a['componentType']]; n = NC[a['type']]
    off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', 0)
    isz = np.dtype(dt).itemsize * n
    if stride and stride != isz:
        raw = np.frombuffer(bin_, np.uint8, count=stride * a['count'], offset=off).reshape(a['count'], stride)[:, :isz]
        return np.frombuffer(raw.tobytes(), dt).reshape(a['count'], n)
    return np.frombuffer(bin_, dt, count=a['count'] * n, offset=off).reshape(a['count'], n)

def mesh_masks(path, size):
    """name → L-mode mask (size×size) of that mesh's UV triangles"""
    j, bin_ = load_glb(path)
    out = {}
    for m in j['meshes']:
        im = out.get(m['name']) or Image.new('L', (size, size), 0)
        d = ImageDraw.Draw(im)
        for p in m['primitives']:
            if 'TEXCOORD_0' not in p['attributes'] or 'indices' not in p: continue
            uv = accessor(j, bin_, p['attributes']['TEXCOORD_0']).astype(np.float64) * size
            idx = accessor(j, bin_, p['indices']).reshape(-1, 3)
            for t in idx:
                d.polygon([tuple(uv[t[0]]), tuple(uv[t[1]]), tuple(uv[t[2]])], fill=255)
        out[m['name']] = im
    return out
