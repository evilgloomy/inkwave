"""Reorder a GLB skin's joints to an exact bone order (the game's rig order), in place.

The glTF exporter writes skin.joints in hierarchy order; this permutes skin.joints and inverseBindMatrices and remaps
every JOINTS_n vertex attribute so joint i is bone i of the given order. Pure python (struct/json), no extensions.
usage: python3 glb_joint_order.py file.glb rig-chloe.json"""
import json, struct, sys

CT = {5121: ('B', 1), 5123: ('H', 2), 5125: ('I', 4)}


def reorder(path, order):
    d = bytearray(open(path, 'rb').read())
    jl = struct.unpack_from('<I', d, 12)[0]
    J = json.loads(bytes(d[20:20 + jl]))
    bin_off = 20 + jl + 8                                     # BIN chunk payload
    for sk in J['skins']:
        names = [J['nodes'][i]['name'] for i in sk['joints']]
        assert sorted(names) == sorted(order), 'joint set differs from the rig'
        perm_new = [names.index(n) for n in order]            # new index k ← old index perm_new[k]
        old2new = {o: k for k, o in enumerate(perm_new)}
        # inverse bind matrices
        acc = J['accessors'][sk['inverseBindMatrices']]; bv = J['bufferViews'][acc['bufferView']]
        base = bin_off + bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
        mats = [bytes(d[base + 64 * i: base + 64 * (i + 1)]) for i in range(len(names))]
        for k, o in enumerate(perm_new): d[base + 64 * k: base + 64 * (k + 1)] = mats[o]
        sk['joints'] = [sk['joints'][o] for o in perm_new]
        # JOINTS_n of every primitive skinned by this skin
        si = J['skins'].index(sk)
        done = set()
        for node in J['nodes']:
            if node.get('skin') != si or 'mesh' not in node: continue
            for prim in J['meshes'][node['mesh']]['primitives']:
                for key, ai in prim['attributes'].items():
                    if not key.startswith('JOINTS_') or ai in done: continue
                    done.add(ai)
                    acc = J['accessors'][ai]; bv = J['bufferViews'][acc['bufferView']]
                    fmt, sz = CT[acc['componentType']]
                    stride = bv.get('byteStride', 4 * sz)
                    base = bin_off + bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
                    for v in range(acc['count']):
                        for c in range(4):
                            p = base + v * stride + c * sz
                            old = struct.unpack_from('<' + fmt, d, p)[0]
                            struct.pack_into('<' + fmt, d, p, old2new[old])
    js = json.dumps(J, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    out = bytearray(d[:12]) + struct.pack('<II', len(js), 0x4E4F534A) + js + d[20 + jl:]
    struct.pack_into('<I', out, 8, len(out))
    open(path, 'wb').write(out)


if __name__ == '__main__':
    order = [b['name'] for b in json.load(open(sys.argv[2]))['bones']]
    reorder(sys.argv[1], order); print('reordered', sys.argv[1])
