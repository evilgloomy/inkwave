"""Blender (headless) build of a hi-fi heroine: SDF parts → marching cubes → smooth → decimate → paint + skin weights →
face decal shell → GLB (hero + game detail) in assets/characters/.

usage: blender -b --factory-startup -P tools/hifi/build.py -- chloe A
Per-vertex paint is exported as glTF custom attributes (_BASE rgb linear, _MARK rgb+signed distance, _TEAM base/mark/line
flags, _PAT u,v,pattern id,amplitude) — the same layout heroine-geo.js builds, so heroine-mats.js shades it unchanged."""
import sys, os, json, math, importlib, time
import numpy as np
import bpy, bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import sdf as S

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
HERO = argv[0] if argv else 'chloe'
OUTFIT = argv[1] if len(argv) > 1 else 'A'
ONLY = argv[2].split(',') if len(argv) > 2 else None
spec = importlib.import_module(HERO)
rig = json.load(open(os.path.join(HERE, f'rig-{HERO}.json')))
REST = {b['name']: np.array(b['rest']) for b in rig['bones']}
PARENT = {b['name']: b['parent'] for b in rig['bones']}


def K(v):      # kid → Blender coords
    v = np.asarray(v); return np.stack([v[..., 0], -v[..., 2], v[..., 1]], axis=-1)


def KI(v):     # Blender → kid
    v = np.asarray(v); return np.stack([v[..., 0], v[..., 2], -v[..., 1]], axis=-1)


# ------------------------------------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
COL = bpy.context.scene.collection


def new_obj(name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(K(verts).tolist(), [], np.asarray(faces).tolist())
    me.validate(clean_customdata=False)
    ob = bpy.data.objects.new(name, me); COL.objects.link(ob)
    return ob


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data; ob.modifiers.clear(); ob.data = me; bpy.data.meshes.remove(old)


def clean(ob, smooth_it=4, tris=None):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    # drop tiny floating islands left by the marching cubes
    bm.verts.ensure_lookup_table()
    seen = set(); islands = []
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; isl = []
        seen.add(v.index)
        while stack:
            x = stack.pop(); isl.append(x)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o.index not in seen: seen.add(o.index); stack.append(o)
        islands.append(isl)
    big = max(len(i) for i in islands)
    kill = [v for i in islands if len(i) < max(40, big * 0.02) for v in i]
    if kill: bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()
    if smooth_it:
        m = ob.modifiers.new('sm', 'LAPLACIANSMOOTH'); m.iterations = smooth_it; m.lambda_factor = 0.6; m.use_volume_preserve = True
        apply_mods(ob)
    if tris:
        n = len(ob.data.polygons)
        if n > tris:
            m = ob.modifiers.new('dec', 'DECIMATE'); m.ratio = tris / n; m.use_collapse_triangulate = True
            apply_mods(ob)
    m = ob.modifiers.new('tri', 'TRIANGULATE'); apply_mods(ob)
    for p in ob.data.polygons: p.use_smooth = True


# ------------------------------------------------------------------------------------------------ weights
END = {'hips': 'spine', 'spine': 'chest', 'chest': 'neck', 'neck': 'head'}
for s in 'LR':
    END.update({f'clav{s}': f'uArm{s}', f'uArm{s}': f'fArm{s}', f'fArm{s}': f'hand{s}', f'thigh{s}': f'shin{s}', f'shin{s}': f'foot{s}', f'foot{s}': f'toe{s}'})
for i in range(5): END[f'tail{i}'] = f'tail{i + 1}'


def seg(b):
    a = REST[b]
    if b in END: return a, REST[END[b]]
    extra = {'head': [0, 0.2, 0], 'handL': [0.005, -0.075, 0.01], 'handR': [-0.005, -0.075, 0.01], 'toeL': [0, 0, 0.06], 'toeR': [0, 0, 0.06],
             'tail5': [-0.015, 0.045, 0.015], 'tank': [0, 0.01, 0], 'earL': [0.05, 0.15, -0.02], 'earR': [-0.05, 0.15, -0.02]}.get(b, [0, 0.01, 0])
    return a, a + np.array(extra)


def dseg(P, a, b):
    ba = b - a; t = np.clip(((P - a) @ ba) / max(ba @ ba, 1e-12), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ba), axis=1)


def idw(P, bones, power=8.0, keep=3):
    D = np.stack([dseg(P, *seg(b)) for b in bones], axis=1) + 0.004
    W = D ** -power
    if keep < len(bones):
        idx = np.argsort(-W, axis=1)[:, keep:]
        np.put_along_axis(W, idx, 0.0, axis=1)
    W /= W.sum(axis=1, keepdims=True)
    return bones, W


def rigid(P, bone):
    return [bone], np.ones((len(P), 1))


SPINE = ['hips', 'spine', 'chest', 'neck']


def weights(kind, P):
    x = P[:, 0]
    if kind == 'head': return rigid(P, 'head')
    if kind in ('earL', 'earR'):
        s = 1 if kind == 'earL' else -1
        O, Wd, U, N = spec.ear_frame(s)
        v = (P - O) @ U
        k = S.sstep(0.0, 0.035, v)
        return [kind, 'head'], np.stack([k, 1 - k], axis=1)
    if kind == 'chest': return rigid(P, 'chest')
    if kind == 'torso': return idw(P, SPINE, 6)
    if kind in ('cardigan', 'straps'):
        # body of the cardigan (and the straps on it): torso + clavicles only, so raised arms never tear it —
        # the set-in sleeves carry the arm bones and their caps overlap the shoulder
        return idw(P, SPINE + ['clavL', 'clavR'], 7)
    if kind == 'sleeves':
        return idw(P, ['chest', 'clavL', 'uArmL', 'fArmL', 'handL', 'clavR', 'uArmR', 'fArmR', 'handR'], 7)
    if kind == 'skirt':
        t = np.clip((0.735 - P[:, 1]) / (0.735 - 0.468), 0, 1)
        side = S.sstep(-0.06, 0.06, x)
        a = 0.75 * t ** 1.1   # the hem follows the thighs enough that a stride never pokes the leg through
        return ['hips', 'thighL', 'thighR'], np.stack([1 - a, a * side, a * (1 - side)], axis=1)
    if kind == 'legs':
        return idw(P, ['hips', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR'], 7)
    if kind == 'feet':
        return idw(P, ['shinL', 'footL', 'toeL', 'shinR', 'footR', 'toeR'], 6)
    if kind == 'paws':
        return idw(P, ['fArmL', 'handL', 'fArmR', 'handR'], 8)
    if kind == 'tail':
        return idw(P, ['hips'] + [f'tail{i}' for i in range(6)], 6)
    if kind == 'tailbow':
        return idw(P, ['tail4', 'tail5'], 4)
    raise ValueError(kind)


def set_weights(ob, kind):
    P = KI(np.array([v.co for v in ob.data.vertices]))
    bones, W = weights(kind, P)
    W = np.asarray(W)
    for j, b in enumerate(bones):
        g = ob.vertex_groups.get(b) or ob.vertex_groups.new(name=b)
        for i in np.nonzero(W[:, j] > 1e-4)[0]:
            g.add([int(i)], float(W[i, j]), 'REPLACE')


# ------------------------------------------------------------------------------------------------ paint
def vnormals(ob):
    return KI(np.array([v.normal for v in ob.data.vertices]))


def set_paint(ob, fn, line=True):
    P = KI(np.array([v.co for v in ob.data.vertices])); N = vnormals(ob)
    r = fn(P, N); n = len(P)
    def col(c):
        if isinstance(c, str):
            return (np.ones((n, 3)) if c == 'TEAM' else np.tile(spec.lin(c), (n, 1))), np.full(n, 1.0 if c == 'TEAM' else 0.0)
        return c, np.zeros(n)
    base, tb = col(r['base'])
    if r.get('team'): tb[:] = 1.0; base = np.ones((n, 3))
    mark, tm = col(r.get('mark', r['base']))
    d = np.clip(np.broadcast_to(r.get('d', -1.0), (n,)).astype(float), -0.2, 0.2)
    pat = r.get('pat', np.zeros((n, 4)))
    attrs = {'_BASE': ('FLOAT_VECTOR', base), '_MARK': ('FLOAT_COLOR', np.concatenate([mark, d[:, None]], axis=1)),
             '_TEAM': ('FLOAT_VECTOR', np.stack([tb, tm, np.full(n, 1.0 if line else 0.0)], axis=1)), '_PAT': ('FLOAT_COLOR', pat)}
    for k, (ty, a) in attrs.items():
        at = ob.data.attributes.get(k) or ob.data.attributes.new(k, ty, 'POINT')
        at.data.foreach_set('vector' if ty == 'FLOAT_VECTOR' else 'color', np.ascontiguousarray(a, dtype=np.float32).ravel())


# ------------------------------------------------------------------------------------------------ tubes (whiskers)
def tube_mesh(pts, radii, nu=6, ns=10):
    pts = np.asarray(pts, float)
    # Catmull-Rom-ish resample
    t = np.linspace(0, 1, ns + 1)
    seg_i = np.minimum((t * (len(pts) - 1)).astype(int), len(pts) - 2)
    f = t * (len(pts) - 1) - seg_i
    C = pts[seg_i] * (1 - f)[:, None] + pts[seg_i + 1] * f[:, None]
    R = np.interp(t, np.linspace(0, 1, len(radii)), radii)
    V, F = [], []
    for i in range(ns + 1):
        tg = C[min(i + 1, ns)] - C[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        a = np.cross(tg, [0, 1, 0]); a /= np.linalg.norm(a); b = np.cross(tg, a)
        for j in range(nu):
            th = 2 * math.pi * j / nu
            V.append(C[i] + R[i] * (math.cos(th) * a + math.sin(th) * b))
    for i in range(ns):
        for j in range(nu):
            a0 = i * nu + j; a1 = i * nu + (j + 1) % nu
            F.append([a0, a1, a1 + nu]); F.append([a0, a1 + nu, a0 + nu])
    return np.array(V), np.array(F)


# ------------------------------------------------------------------------------------------------ face decal
def face_decal(head):
    FC = spec.FACE
    me = head.data
    P = KI(np.array([v.co for v in me.vertices])); N = vnormals(head)
    keep = []
    for poly in me.polygons:
        idx = list(poly.vertices)
        c = P[idx].mean(axis=0); n = N[idx].mean(axis=0)
        if n[2] > FC['zmin_n'] and FC['x0'] - 0.01 < c[0] < FC['x1'] + 0.01 and FC['y0'] - 0.01 < c[1] < FC['y1'] + 0.01:
            keep.append(idx)
    used = sorted({i for f in keep for i in f}); remap = {o: k for k, o in enumerate(used)}
    V = P[used] + N[used] * 0.0006
    ob = new_obj('face', V, [[remap[i] for i in f] for f in keep])
    for p in ob.data.polygons: p.use_smooth = True
    uv = ob.data.uv_layers.new(name='UVMap')
    Vk = V
    for loop in ob.data.loops:
        p = Vk[loop.vertex_index]
        uv.data[loop.index].uv = ((p[0] - FC['x0']) / (FC['x1'] - FC['x0']), (p[1] - FC['y0']) / (FC['y1'] - FC['y0']))
    return ob


# ------------------------------------------------------------------------------------------------ build
t0 = time.time()
objs = []
for part in spec.PARTS:
    if ONLY and part['name'] not in ONLY: continue
    t1 = time.time()
    if 'mesh' in part:      # authored low-poly panels (lofted, smooth normals): no marching cubes, no decimation
        v, f = part['mesh']()
        ob = new_obj(part['name'], v, f)
        clean(ob, 0, None)
    else:
        v, f = S.mesh(part['sdf'], part['lo'], part['hi'], part['step'])
        ob = new_obj(part['name'], v, f)
        clean(ob, part.get('smooth', 3), part['tris'])
    ob['iw_wt'] = part['wt']; ob['iw_line'] = part.get('line', True)
    ob['iw_paint'] = part['name']
    objs.append((ob, part))
    print(f"[hifi] {part['name']:9s} mc {len(f):7d} → {len(ob.data.polygons):6d} tris  {time.time() - t1:5.1f}s", flush=True)

if not ONLY or 'whiskers' in ONLY:
    VV, FF, o = [], [], 0
    for pts, r in spec.whiskers():
        v, f = tube_mesh(pts, r); VV.append(v); FF.append(f + o); o += len(v)
    wob = new_obj('whiskers', np.concatenate(VV), np.concatenate(FF))
    for p in wob.data.polygons: p.use_smooth = True
    objs.append((wob, dict(name='whiskers', paint=spec.flat(spec.WHISK), wt='head', line=False)))

# armature
arm_d = bpy.data.armatures.new('rig'); arm = bpy.data.objects.new('rig', arm_d); COL.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
for b in rig['bones']:
    eb = arm_d.edit_bones.new(b['name'])
    h = REST[b['name']]
    eb.head = K(h).tolist(); eb.tail = K(h + np.array([0, 0.02, 0])).tolist()
for b in rig['bones']:
    if b['parent']: arm_d.edit_bones[b['name']].parent = arm_d.edit_bones[b['parent']]
bpy.ops.object.mode_set(mode='OBJECT')

mat_body = bpy.data.materials.new('iw_body'); mat_face = bpy.data.materials.new('iw_face')
face_ob = None
for ob, part in objs:
    set_paint(ob, part['paint'], part.get('line', True))
    set_weights(ob, part['wt'])
    ob.data.materials.append(mat_body)
    if part.get('face'):
        face_ob = face_decal(ob)
if face_ob:
    set_weights(face_ob, 'head'); face_ob.data.materials.append(mat_face)
    set_paint(face_ob, spec.flat('#ffffff'), False)
    objs.append((face_ob, dict(name='face')))


def export(path):
    for ob, _ in objs:
        ob.parent = arm
        if not ob.modifiers.get('arm'):
            m = ob.modifiers.new('arm', 'ARMATURE'); m.object = arm
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_yup=True, export_apply=False, export_skins=True,
                              export_attributes=True, export_extras=True, export_materials='EXPORT', export_animations=False,
                              export_morph=False, export_texcoords=True, export_normals=True, export_tangents=False,
                              export_all_influences=False, export_def_bones=False)
    tris = sum(len(o.data.polygons) for o, _ in objs)
    print(f'[hifi] wrote {path}  {tris} tris  {os.path.getsize(path) // 1024} KB', flush=True)


out = os.path.join(ROOT, 'assets', 'characters')
os.makedirs(out, exist_ok=True)
export(os.path.join(out, f'{HERO}_{OUTFIT}.glb'))
# game detail: same parts at ~45 % of the triangles (face decal, whiskers and authored low-poly panels untouched)
for ob, part in objs:
    if part.get('name') in ('face', 'whiskers'): continue
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    ob.modifiers.clear()
    if part.get('game', 0.45) < 1.0:
        m = ob.modifiers.new('dec', 'DECIMATE'); m.ratio = part.get('game', 0.45); m.use_collapse_triangulate = True
        apply_mods(ob)
    for p in ob.data.polygons: p.use_smooth = True
    set_paint(ob, part['paint'], part.get('line', True)); set_weights(ob, part['wt'])
export(os.path.join(out, f'{HERO}_{OUTFIT}_game.glb'))
print(f'[hifi] done in {time.time() - t0:.1f}s')
