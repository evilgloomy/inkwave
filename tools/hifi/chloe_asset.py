"""Chloe outfit A — authored asset build (Blender ≥ 4.2, run headless):

    blender -b --factory-startup -P tools/hifi/chloe_asset.py -- [stage …]

Stages: body (cage → loops → subdivision → conform), preview (Workbench check renders). Later stages add clothing,
UVs, textures, rig, weights, shape keys, LODs and export. The quad cages come from tools/hifi/chloe_model.py.
Kid space (+Y up, +Z front) ↔ Blender (+Z up, −Y front): K(x, y, z) = (x, −z, y)."""
import sys, os, math, time, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import bpy, bmesh
from mathutils import Vector, kdtree
import chloe as C
import chloe_model as CM

# heroine: Chloe's modules are the shared base (locked body, rig, pipeline); another heroine's spec module
# (tools/hifi/heroines/<hero>.py) patches her head, ears, tail, fur, outfit and paint over it on import
HERO = os.environ.get('HERO', 'chloe')
HM = importlib.import_module('heroines.' + HERO) if HERO != 'chloe' else None
NAME = f'{HERO}_A'                       # outfit A
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(HERE, 'src')
OUT = os.path.join(ROOT, 'assets', 'characters', HERO)
PREV = os.environ.get('PREV', f'/tmp/{HERO}_asset')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
os.makedirs(PREV, exist_ok=True)


def K(P): P = np.asarray(P, float); return np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)
def KI(P): P = np.asarray(P, float); return np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)


def log(*a): print(f'[{HERO}]', *a, flush=True)


# ------------------------------------------------------------------------------------------------ mesh io
def obj_from(name, Vk, faces, coll=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(K(Vk).tolist(), [], [list(f) for f in faces])
    me.update()
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def verts_k(ob):
    n = len(ob.data.vertices); a = np.empty(n * 3); ob.data.vertices.foreach_get('co', a)
    return KI(a.reshape(-1, 3))


def set_verts_k(ob, Vk):
    ob.data.vertices.foreach_set('co', K(Vk).ravel()); ob.data.update()


def edges_of(ob):
    n = len(ob.data.edges); a = np.empty(n * 2, int); ob.data.edges.foreach_get('vertices', a)
    return a.reshape(-1, 2)


def recalc_normals(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data); bm.free()


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data; ob.modifiers.clear(); ob.data = me; bpy.data.meshes.remove(old)


def tag_by_nearest(ob, ref_v, ref_tags):
    kd = kdtree.KDTree(len(ref_v))
    for i, p in enumerate(ref_v): kd.insert(Vector(p), i)
    kd.balance()
    V = verts_k(ob)
    return np.array([ref_tags[kd.find(Vector(p))[1]] for p in V])


def mesh_stats(ob):
    me = ob.data
    nq = sum(1 for p in me.polygons if len(p.vertices) == 4)
    nt = sum(len(p.vertices) - 2 for p in me.polygons)
    bm = bmesh.new(); bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if not e.is_manifold); bnd = sum(1 for e in bm.edges if e.is_boundary)
    bm.free()
    return dict(verts=len(me.vertices), faces=len(me.polygons), quads=nq, tris=nt, non_manifold=nm, boundary=bnd)


def select_only(obs, active=None):
    for o in list(bpy.context.selected_objects): o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or obs[0]


def in_edit(obs, fn):
    select_only(obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try: fn()
    finally: bpy.ops.object.mode_set(mode='OBJECT')


def mark_seams(ob, pairs):
    S = {(min(a, b), max(a, b)) for a, b in pairs}
    n = 0
    for e in ob.data.edges:
        a, b = e.vertices
        if (min(a, b), max(a, b)) in S: e.use_seam = True; n += 1
    return n


def unwrap(ob, method='ANGLE_BASED'):
    if not ob.data.uv_layers: ob.data.uv_layers.new(name='UVMap')
    in_edit([ob], lambda: bpy.ops.uv.unwrap(method=method, margin=0.002))


def smart_uv(ob):
    if not ob.data.uv_layers: ob.data.uv_layers.new(name='UVMap')
    in_edit([ob], lambda: bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003))


def set_face_attr(ob, name, vals):
    a = ob.data.attributes.get(name) or ob.data.attributes.new(name, 'INT', 'FACE')
    a.data.foreach_set('value', np.broadcast_to(np.asarray(vals, int), (len(ob.data.polygons),)).copy())


def face_attr(ob, name):
    a = ob.data.attributes[name]; v = np.zeros(len(ob.data.polygons), int); a.data.foreach_get('value', v); return v


# ------------------------------------------------------------------------------------------------ body
EYE = [(0.107, 1.139), (-0.107, 1.139)]
MOUTH = (0.0, 1.045)


def face_loops(ob, tags):
    """Concentric edge loops round each eye and the mouth: inset the head faces under them twice."""
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    def pick(cx, cy, rx, ry):
        out = []
        for f in bm.faces:
            c = KI(np.array(f.calc_center_median()))
            if all(tags[v.index] == 'head' for v in f.verts) and c[2] > 0.08 and abs(c[0] - cx) < rx and abs(c[1] - cy) < ry:
                out.append(f)
        return out
    regions = [pick(x, y, 0.045, 0.04) for x, y in EYE] + [pick(MOUTH[0], MOUTH[1], 0.04, 0.02)]
    log('face loop regions (faces):', [len(r) for r in regions])
    for r in regions:
        for t in (0.012, 0.009):
            res = bmesh.ops.inset_region(bm, faces=r, thickness=t, depth=0.0, use_even_offset=True)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()


def vertex_regions(ob):
    reg = face_attr(ob, 'region'); n = len(ob.data.vertices)
    cnt = np.zeros((n, len(REGIONS)), int)
    for p, r in zip(ob.data.polygons, reg): cnt[list(p.vertices), r] += 1
    return np.array([REGIONS[i] for i in cnt.argmax(1)])


def build_body(level=1):
    t0 = time.time()
    M = CM.build_body()
    ob = obj_from('body_cage', M['v'], M['f'])
    recalc_normals(ob)
    log('cage seams marked', mark_seams(ob, M['seams']))
    face_loops(ob, M['tag'])
    unwrap(ob)
    # region per cage face (its construction region; a junction band belongs to the limb it starts), inherited by
    # every subdivided face; vertex region = majority of its faces (no nearest-point guessing near touching parts)
    tags = tag_by_nearest(ob, M['v'], M['tag'])
    vk = np.array([CM.region_key(t, x) for t, x in zip(tags, verts_k(ob)[:, 0])])
    creg = []
    for p in ob.data.polygons:
        vals, cnt = np.unique(vk[list(p.vertices)], return_counts=True)
        best = [v for v, c in zip(vals, cnt) if c == cnt.max()]
        lim = [v for v in best if v not in ('torso', 'neck')]
        creg.append(REGIONS.index(lim[0] if lim else best[0]))
    set_face_attr(ob, 'region', creg)
    keys = vertex_regions(ob)
    # game LOD body: the cage itself, conformed (no subdivision)
    lod = ob.copy(); lod.data = ob.data.copy(); lod.name = 'body_game'; bpy.context.scene.collection.objects.link(lod)
    set_verts_k(lod, CM.conform(verts_k(lod), keys, edges_of(lod), relax=2))
    # hero body: Catmull-Clark × level, then conform
    m = ob.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = level; m.quality = 3
    m.uv_smooth = 'PRESERVE_BOUNDARIES'
    apply_mods(ob); ob.name = 'body'
    keys2 = vertex_regions(ob)
    set_verts_k(ob, CM.conform(verts_k(ob), keys2, edges_of(ob), relax=3))
    for o in (ob, lod):
        for p in o.data.polygons: p.use_smooth = True
        set_face_attr(o, 'part', 0)
    log('body', mesh_stats(ob), 'game', mesh_stats(lod), f'{time.time() - t0:.1f}s')
    return ob, lod, np.array(keys2)


REGIONS = ['torso', 'neck', 'legs', 'armL', 'armR', 'tail', 'head', 'earL', 'earR']


# ------------------------------------------------------------------------------------------------ clothing
import chloe_clothes as CC
TEAM_PREVIEW = '#3fb6c8'
MAT_COL = dict(body=C.FUR, cardigan=C.CARD, cbtn=C.BTN_C, blouse=C.BLOUSE, bbtn=C.BTN_B, skirt=C.SKIRT, sock=C.SOCK,
               shoe=C.SHOE, sole=C.SOLE, hbow=TEAM_PREVIEW, tbow=TEAM_PREVIEW, strap=TEAM_PREVIEW, tank='#8a9aa6',
               whisk=C.WHISK, face='#ffffff')


def srgb_to_lin(h): return tuple(C.lin(h)) + (1.0,)


def material(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = srgb_to_lin(MAT_COL.get(name, '#ff00ff'))
    return m


def inside_ref(pc):
    """A point on the body side of a garment piece (sheets are oriented to face away from it)."""
    n = pc['name']; v = pc['v']; c = v.mean(0)
    if n.startswith('strap_shoe') or n.startswith('shoe'): return np.array([0.086 * np.sign(c[0]), 0.04, 0.03])
    if n.startswith('tbow_tail'): return C.TBOW_O - C.TBOW_F[2] * 0.05
    if n.startswith('sleeve'): return None
    return np.array([0.0, c[1], -0.004])


def orient_out(ob, ref):
    """Flip a sheet's faces so their normals face away from `ref` (or its own centroid axis for tubes)."""
    me = ob.data
    Vk = verts_k(ob)
    score = 0.0
    for p in me.polygons:
        c = Vk[list(p.vertices)].mean(0); n = KI(np.array(p.normal))
        score += float(n @ (c - (ref if ref is not None else Vk.mean(0))))
    if score < 0:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free()


PARTS = ['body', 'cardigan', 'cbtn', 'blouse', 'bbtn', 'skirt', 'sock', 'shoe', 'sole', 'hbow', 'tbow', 'strap', 'tank', 'whisk']
GROUPS = [('cardigan', ('cardigan', 'sleeve', 'cbtn')), ('blouse', ('blouse', 'placket', 'bbtn', 'collar')), ('skirt', ('skirt',)),
          ('socks', ('sock',)), ('shoes', ('shoe', 'strap_shoe', 'sbtn', 'sole')), ('hbow', ('hbow',)), ('tbow', ('tbow',)),
          ('straps', ('strapL', 'strapR')), ('tank', ('tank',)), ('whiskers', ('whisker',))]
TUBES = ('sleeve', 'blouse', 'skirt', 'sock', 'shoe')
RING_PIECES = ('blouse', 'skirt', 'cardigan')     # solidified sheets oriented out from their own axis (cardigan: open)
SKIRT_W = (0.735, 0.468)                          # skirt waistband → hem (weights: hips → thighs down the fall)
TOPS = ('cardigan',)                              # garments with set-in sleeves (weights: torso body + arm sleeves)


def uv_piece(ob, pc):
    """Garment UVs before thickness: sheets unwrap as they are; tubes get one seam down the hidden side; small solid
    props use a smart projection."""
    n = pc['name']
    if n == 'skirt':
        skirt_uv(ob, pc); return
    if n.startswith(TUBES) and not n.startswith('strap_shoe'):
        V_ = pc['v']; f0 = pc['f'][0]
        nu = f0[3] - f0[0]                                       # grid quads are (i·nu + j, …, (i + 1)·nu + j)
        row0 = V_[:nu]
        j = int(np.argmin(row0[:, 1])) if n.startswith('sleeve') else int(np.argmin(row0[:, 2]))   # underarm / back
        if n == 'skirt': j = nu // 2 + 2                          # back, inside a fold
        rows = 0
        while (rows + 1) * nu <= len(V_) and all(np.isfinite(V_[rows * nu:(rows + 1) * nu, 0])): rows += 1
        rows = min(rows, max(f[2] for f in pc['f'][:len(pc['f'])]) // nu + 1)
        pairs = [(i * nu + j, (i + 1) * nu + j) for i in range(rows - 1)]
        mark_seams(ob, pairs)
        if n.startswith('shoe'): mark_seams(ob, [(j2, (j2 + 1) % nu) for j2 in range(nu)])   # the insole is its own island
        unwrap(ob)
    elif pc['thick'] > 0 or n.startswith('collar'):
        unwrap(ob)
    else:
        smart_uv(ob)


def skirt_uv(ob, pc):
    """The skirt unrolled: u = arc length along each row (true metres, centred), v = mean distance between rows. Rows —
    incl. the two at the team stripe's edges — are straight UV lines, so the stripe and hem bake crisp (an angle-based
    unwrap of the pleats waves the rows by a few texels). One seam at the back, inside a fold."""
    V_ = pc['v']; f0 = pc['f'][0]; nu = f0[3] - f0[0]; nr = len(V_) // nu
    G = V_[:nr * nu].reshape(nr, nu, 3)
    j0 = nu // 2 + 2
    order = [(j0 + k) % nu for k in range(nu + 1)]
    seg = np.linalg.norm(np.diff(G[:, order], axis=1), axis=2)
    S = np.concatenate([np.zeros((nr, 1)), np.cumsum(seg, 1)], 1)
    S -= S[:, -1:] / 2
    vrow = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    pos = {j: k for k, j in enumerate(order[:-1])}
    me = ob.data; uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        idx = [me.loops[l].vertex_index for l in p.loop_indices]
        ks = [pos[v % nu] for v in idx]
        wrap = max(ks) - min(ks) > nu // 2
        for l, v, k in zip(p.loop_indices, idx, ks):
            i = v // nu
            if wrap and k < nu // 2: k = nu
            uv.data[l].uv = (S[i, k], -vrow[i])
    mark_seams(ob, [(i * nu + j0, (i + 1) * nu + j0) for i in range(nr - 1)])


def bevel_rims(ob, thick, segments=2):
    """Soft garment edges: bevel only the edges where a Solidify rim meets the outer / inner shell (hems, cuffs, the
    open front, collar and bow edges). Pleat creases and every other edge stay as modelled."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    sh = bm.faces.layers.int.get('shell')
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and
             sorted(f[sh] for f in e.link_faces) in ([0, 2], [1, 2])]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=thick * 0.4, offset_type='OFFSET', segments=segments, profile=0.5,
                        affect='EDGES', clamp_overlap=True)
    bm.to_mesh(ob.data); bm.free()
    return len(edges)


def split_shell_uvs(ob):
    """After Solidify: face attr 'shell' (0 outer, 1 inner, 2 rim). The rim's loops on the inner side take the UV of
    the outer vertex across the rim (zero-area rims), so each inner shell is its own UV island — no stacked UVs."""
    me = ob.data
    mi = np.zeros(len(me.polygons), int); me.polygons.foreach_get('material_index', mi)
    set_face_attr(ob, 'shell', mi)
    bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()
    inner_v = set()
    for f in bm.faces:
        if mi[f.index] == 1: inner_v.update(v.index for v in f.verts)
    for f in bm.faces:
        if mi[f.index] != 2: continue
        for l in f.loops:
            if l.vert.index not in inner_v: continue
            for l2 in (l.link_loop_next, l.link_loop_prev):
                if l2.vert.index not in inner_v: l[uvl].uv = l2[uvl].uv.copy(); break
    for f in bm.faces:
        if mi[f.index] == 1:                      # move the inside off the outside (pack brings it back into 0..1)
            for l in f.loops: l[uvl].uv.x += 3.0
        f.material_index = 0
    bm.to_mesh(me); bm.free()
    me.materials.clear()


def join_groups(obs):
    out = []; names = [o.name for o in obs]
    for name, pref in GROUPS:
        mem = [bpy.data.objects[n] for n in names if n.startswith(pref) and n in bpy.data.objects]
        if not mem: continue
        select_only(mem, mem[0]); bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active; o.name = name; o.data.name = name
        o.data.materials.clear(); out.append(o)
    return out


def build_clothes(level='hero'):
    obs = []
    coll = bpy.data.collections.new('clothes_' + level); bpy.context.scene.collection.children.link(coll)
    for pc in (HM.all_pieces() if HM and hasattr(HM, 'all_pieces') else CC.all_pieces()):
        ob = obj_from(pc['name'], pc['v'], pc['f'], coll)
        uv_piece(ob, pc)
        set_face_attr(ob, 'part', PARTS.index(pc['mat']))
        set_face_attr(ob, 'sleeve', 1 if pc['name'].startswith('sleeve') else 0)
        if pc['thick'] > 0:
            if pc['name'].startswith('sleeve'):
                # tubes: orient against their own axis (path through the ring centres)
                me = ob.data; Vk = verts_k(ob); score = 0
                for p in me.polygons:
                    c = Vk[list(p.vertices)].mean(0); n = KI(np.array(p.normal))
                    ax = C.chain(c[None], C.ARM[1 if c[0] > 0 else -1], [0.001] * 5)
                    sp = np.array(C.ARM[1 if c[0] > 0 else -1]); q = sp[np.argmin(np.linalg.norm(sp - c, axis=1))]
                    score += float(n @ (c - q))
                if score < 0:
                    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
            elif pc['name'] in RING_PIECES or pc['name'].startswith('sock'):
                orient_out(ob, None if pc['name'] != 'cardigan' else np.array([0, 0.8, -0.004]))
                if pc['name'] != 'cardigan':
                    # rings: per-face axis test is exact (centroid axis)
                    me = ob.data; Vk = verts_k(ob); score = 0
                    cx = Vk[:, [0, 2]].mean(0)
                    for p in me.polygons:
                        c = Vk[list(p.vertices)].mean(0); n = KI(np.array(p.normal))
                        score += n[0] * (c[0] - cx[0]) + n[2] * (c[2] - cx[1])
                    if score < 0:
                        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
            else:
                orient_out(ob, inside_ref(pc))
            for k in range(3): ob.data.materials.append(bpy.data.materials.get('_shell%d' % k) or bpy.data.materials.new('_shell%d' % k))
            m = ob.modifiers.new('solid', 'SOLIDIFY'); m.thickness = pc['thick']
            m.offset = 0.0 if pc['name'] == 'skirt' else -1.0
            m.use_even_offset = False; m.use_quality_normals = False; m.use_rim = True
            m.material_offset = 1; m.material_offset_rim = 2
            apply_mods(ob)
            split_shell_uvs(ob)
            bevel_rims(ob, pc['thick'])
        else:
            recalc_normals(ob)
            set_face_attr(ob, 'shell', 0)
        for p in ob.data.polygons: p.use_smooth = True
        ob['part'] = pc['mat']
        obs.append(ob)
    obs = join_groups(obs)
    log('clothes', [(o.name, len(o.data.polygons)) for o in obs])
    return obs


# ------------------------------------------------------------------------------------------------ atlas
DENSITY_REGION = dict(torso=0.35, neck=0.6, legs=0.75, armL=0.55, armR=0.55, tail=0.85, head=1.8, earL=1.2, earR=1.2)
DENSITY_PART = dict(cardigan=1.0, cbtn=0.5, blouse=0.8, bbtn=0.5, skirt=1.0, sock=0.75, shoe=0.8, sole=0.5, hbow=1.0,
                    tbow=0.9, strap=0.8, tank=0.6, whisk=0.15)


def uv_islands(ob):
    """Face islands (connected through edges whose UVs agree) → list of face-index arrays."""
    bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
    bm.faces.ensure_lookup_table()
    seen = np.zeros(len(bm.faces), bool); isl = []
    def key(l): u = l[uvl].uv; return (round(u.x, 5), round(u.y, 5))
    for f0 in bm.faces:
        if seen[f0.index]: continue
        st = [f0]; seen[f0.index] = True; cur = []
        while st:
            f = st.pop(); cur.append(f.index)
            for l in f.loops:
                e = l.edge
                for l2 in e.link_loops:
                    g = l2.face
                    if g is f or seen[g.index]: continue
                    a1, b1 = key(l), key(l.link_loop_next)
                    a2, b2 = key(l2), key(l2.link_loop_next)
                    if {a1, b1} == {a2, b2}: seen[g.index] = True; st.append(g)
        isl.append(np.array(cur))
    bm.free()
    return isl


def face_density(ob):
    if 'region' in ob.data.attributes:
        return np.array([DENSITY_REGION[REGIONS[r]] for r in face_attr(ob, 'region')])
    d = np.array([DENSITY_PART[PARTS[r]] for r in face_attr(ob, 'part')])
    return np.where(face_attr(ob, 'shell') == 1, d * 0.45, d)          # insides of garments: seldom seen


def pack_atlas(obs, margin=0.004):
    """Equalise texel density, weight it per region (the face gets the most), pack all garments into one atlas."""
    in_edit(obs, lambda: (bpy.ops.uv.select_all(action='SELECT'), bpy.ops.uv.average_islands_scale()))
    for ob in obs:
        me = ob.data; uv = me.uv_layers.active.data
        n = len(me.loops); a = np.empty(n * 2); uv.foreach_get('uv', a); a = a.reshape(-1, 2)
        dens = face_density(ob)
        lstart = np.array([p.loop_start for p in me.polygons]); ltot = np.array([p.loop_total for p in me.polygons])
        for isl in uv_islands(ob):
            k = float(np.median(dens[isl]))
            li = np.concatenate([np.arange(lstart[f], lstart[f] + ltot[f]) for f in isl])
            c = a[li].mean(0); a[li] = c + (a[li] - c) * k
        uv.foreach_set('uv', a.ravel())
    def pk():
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', margin=margin, shape_method='CONCAVE')
    in_edit(obs, pk)


def loop_uvs(ob):
    a = np.empty(len(ob.data.loops) * 2); ob.data.uv_layers.active.data.foreach_get('uv', a); return a.reshape(-1, 2)


def lod_uvs(body, lod, pre):
    """Carry the atlas packing over to the game LOD body (the cage, copied before packing). Every packing step is a
    similarity per island, so fit it per cage island from the hero body's UVs before (pre) / after packing — the
    subdivided hero keeps the cage's faces in order, n quads per coarse n-gon — and apply it to the cage's UVs."""
    post = loop_uvs(body); cu = loop_uvs(lod)
    hl = np.array([p.loop_start for p in body.data.polygons]); ht = np.array([p.loop_total for p in body.data.polygons])
    ct = np.array([p.loop_total for p in lod.data.polygons]); cl = np.array([p.loop_start for p in lod.data.polygons])
    assert ct.sum() == len(body.data.polygons), (ct.sum(), len(body.data.polygons))
    first = np.concatenate([[0], np.cumsum(ct)[:-1]])
    out = cu.copy(); err = 0.0
    for isl in uv_islands(lod):
        hf = np.concatenate([np.arange(first[f], first[f] + ct[f]) for f in isl])
        li = np.concatenate([np.arange(hl[f], hl[f] + ht[f]) for f in hf])
        zp = pre[li, 0] + 1j * pre[li, 1]; zq = post[li, 0] + 1j * post[li, 1]
        A = np.stack([zp, np.ones_like(zp)], 1); (a, b), *_ = np.linalg.lstsq(A, zq, rcond=None)
        err = max(err, float(np.abs(A @ np.array([a, b]) - zq).max()))
        cli = np.concatenate([np.arange(cl[f], cl[f] + ct[f]) for f in isl])
        z = a * (cu[cli, 0] + 1j * cu[cli, 1]) + b; out[cli, 0] = z.real; out[cli, 1] = z.imag
    lod.data.uv_layers.active.data.foreach_set('uv', out.ravel())
    log(f'game LOD body UVs re-packed (fit residual max {err:.2e})')


def uv_layout_png(obs, path, size=2048):
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (size, size), (24, 24, 28)); d = ImageDraw.Draw(im)
    cols = {}
    for ob in obs:
        me = ob.data; uv = me.uv_layers.active.data
        part = face_attr(ob, 'region') if 'region' in me.attributes else face_attr(ob, 'part') + 100
        a = np.empty(len(me.loops) * 2); uv.foreach_get('uv', a); a = a.reshape(-1, 2)
        for p, r in zip(me.polygons, part):
            pts = [(a[l, 0] * size, (1 - a[l, 1]) * size) for l in range(p.loop_start, p.loop_start + p.loop_total)]
            rng = np.random.default_rng(int(r) + 7)
            c = cols.setdefault(int(r), tuple(int(x) for x in rng.integers(60, 200, 3)))
            d.polygon(pts, fill=c, outline=(235, 235, 240))
    im.save(path)


# ------------------------------------------------------------------------------------------------ textures
import chloe_paint as CP
from PIL import Image
TEX = 2048
# .botlab/face-dump.mjs <dir> <hero> output (runtime atlas cells); Chloe's historical default is /tmp/face
FACE_CELLS = os.environ.get('FACE_CELLS') or (f'/tmp/face_{HERO}' if HERO != 'chloe' or os.path.isdir('/tmp/face_chloe') else '/tmp/face')
FACE_EYE = getattr(C, 'FACE_EYE', dict(x=0.107, y=1.139, rx=0.046, ry=0.0505))    # eye disc (her left; mirrored)
FACE_MOUTH = getattr(C, 'FACE_MOUTH', dict(x=0.0, y=1.04, rx=0.052, ry=0.024))   # open-mouth card region


def loop_tris(ob):
    me = ob.data; me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    li = np.empty(nt * 3, int); me.loop_triangles.foreach_get('loops', li)
    vi = np.empty(nt * 3, int); me.loop_triangles.foreach_get('vertices', vi)
    pi = np.empty(nt, int); me.loop_triangles.foreach_get('polygon_index', pi)
    uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    V = verts_k(ob)
    vn = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', vn); vn = KI(vn.reshape(-1, 3))
    return uv[li].reshape(-1, 3, 2), V[vi].reshape(-1, 3, 3), vn[vi].reshape(-1, 3, 3), pi


def bake_maps(obs, out_dir, size=TEX):
    t0 = time.time()
    U, Pp, Nn, PT, RG = [], [], [], [], []
    for ob in obs:
        uv, p, n, pi = loop_tris(ob)
        part = face_attr(ob, 'part')[pi]
        reg = face_attr(ob, 'region')[pi] if 'region' in ob.data.attributes else -1 - face_attr(ob, 'shell')[pi]
        U.append(uv); Pp.append(p); Nn.append(n); PT.append(part); RG.append(reg)
    R = CP.raster(np.concatenate(U), np.concatenate(Pp), np.concatenate(Nn), np.concatenate(PT), np.concatenate(RG), size)
    M = CP.paint(R)
    ok = M['ok']
    col = CP.dilate(M['col'], ok, 10)
    mask = CP.dilate(np.stack([M['team'], M['shade'], M['patent']], -1) * 255, ok, 10)
    col[~CP.dilate(ok[..., None].astype(float), ok, 10)[..., 0].astype(bool)] = CP.hex3(C.FUR)
    base_p = os.path.join(out_dir, f'{NAME}_base.png'); mask_p = os.path.join(out_dir, f'{NAME}_mask.png')
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(base_p)
    Image.fromarray(np.clip(mask, 0, 255).astype(np.uint8)).save(mask_p)
    log(f'baked {size}² base + mask, coverage {ok.mean() * 100:.1f}%  {time.time() - t0:.1f}s')
    return base_p, mask_p


def over(a, b):
    """Premultiplied-free 'over' of RGBA float images (b over a), as heroine-mats.js does."""
    o = b[..., 3:] + a[..., 3:] * (1 - b[..., 3:])
    rgb = (b[..., :3] * b[..., 3:] + a[..., :3] * a[..., 3:] * (1 - b[..., 3:])) / np.maximum(o, 1e-4)
    return np.concatenate([rgb, o], -1)


def face_frames(out_dir):
    """Static face textures from the runtime atlas cells: frame 0 (open eyes, resting mouth) for the decal, and the
    blink / happy / open-mouth overlays for the morph-target cards (2 × 2 sheet, each cell = the whole face region)."""
    cell = [np.asarray(Image.open(os.path.join(FACE_CELLS, f'cell{i}.png')).convert('RGBA'), float) / 255 for i in range(8)]
    Hc, Wc = cell[0].shape[:2]
    blush = cell[7].copy(); blush[..., 3] *= 0.55
    iris = cell[2].copy(); iris[..., 3] *= cell[1][..., 3]
    base = np.zeros_like(cell[0])
    f0 = over(over(over(over(base, blush), cell[5]), iris), cell[0])
    # coordinates of each cell pixel in kid space (planar face region)
    X = C.FACE['x0'] + (np.arange(Wc) + 0.5) / Wc * (C.FACE['x1'] - C.FACE['x0'])
    Y = C.FACE['y1'] - (np.arange(Hc) + 0.5) / Hc * (C.FACE['y1'] - C.FACE['y0'])
    XX, YY = np.meshgrid(X, Y)
    fur = np.concatenate([CP.hex3(C.FUR) / 255, [1.0]])
    eye = np.zeros((Hc, Wc), bool)
    E = FACE_EYE
    for s in (1, -1):
        eye |= ((XX - E['x'] * s) / (E['rx'] * 1.12)) ** 2 + ((YY - E['y']) / (E['ry'] * 1.12)) ** 2 < 1
    cover = np.zeros_like(cell[0]); cover[eye] = np.concatenate([CP.hex3(E['cover']) / 255, [1.0]]) if 'cover' in E else fur
    closed = over(cover, cell[3]); happy = over(cover, cell[4])
    mc = np.zeros_like(cell[0])
    Mo = FACE_MOUTH
    mreg = (np.abs(XX - Mo['x']) < Mo.get('half_w', 0.05)) & (YY < Mo['y'] + 0.022) & (YY > Mo['y'] - 0.04)
    mm = cell[5][..., 3] > 0.02
    from scipy.ndimage import binary_dilation
    mm = binary_dilation(mm, iterations=10) & mreg
    mc[mm] = np.concatenate([CP.hex3(Mo['cover']) / 255, [1.0]]) if 'cover' in Mo else fur
    mouth = over(mc, cell[6] * np.where(mreg[..., None], 1, np.array([1, 1, 1, 0.0])))
    def save(a, path, size=None):
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'RGBA')
        if size: im = im.resize(size, Image.LANCZOS)
        im.save(path); return path
    fp = save(f0, os.path.join(out_dir, f'{NAME}_face.png'))
    sheet = np.zeros((Hc * 2, Wc * 2, 4))
    sheet[:Hc, :Wc] = closed; sheet[:Hc, Wc:] = happy; sheet[Hc:, :Wc] = mouth
    fr = save(sheet, os.path.join(out_dir, f'{NAME}_face_frames.png'), (Wc, Hc))
    return fp, fr


FRAME_CELL = dict(blink=(0, 0), smile=(1, 0), mouth=(0, 1))    # (col, row) in the frames sheet (row 0 = top)


def face_decal(body, keys):
    """Face decal (iw_face): the head's front faces, 0.6 mm proud, planar UVs on the face region (as v3: the engine's
    face shader composites its runtime atlas frames through the same UVs)."""
    FC = C.FACE; me = body.data
    P = verts_k(body); vn = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', vn); N = KI(vn.reshape(-1, 3))
    keep = []
    for poly in me.polygons:
        idx = list(poly.vertices)
        if not all(keys[i] == 'head' for i in idx): continue
        c = P[idx].mean(0); n = N[idx].mean(0)
        if n[2] > FC['zmin_n'] and FC['x0'] - 0.01 < c[0] < FC['x1'] + 0.01 and FC['y0'] - 0.01 < c[1] < FC['y1'] + 0.01:
            keep.append(idx)
    used = sorted({i for f in keep for i in f}); remap = {o: k for k, o in enumerate(used)}
    V_ = P[used] + N[used] * 0.0006
    ob = obj_from('face', V_, [[remap[i] for i in f] for f in keep])
    for p in ob.data.polygons: p.use_smooth = True
    uv = ob.data.uv_layers.new(name='UVMap')
    for loop in ob.data.loops:
        p = V_[loop.vertex_index]
        uv.data[loop.index].uv = ((p[0] - FC['x0']) / (FC['x1'] - FC['x0']), (p[1] - FC['y0']) / (FC['y1'] - FC['y0']))
    return ob, P[used], N[used]


def face_cards(decal):
    """Blink / smile / open-mouth: small cards over the eyes and mouth (0.9 mm proud). Basis: collapsed onto the lid
    line (eyes) or the mouth line, so they are invisible; the shape key opens each card over the eye / mouth."""
    FC = C.FACE; me = decal.data
    P = verts_k(decal); vn = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', vn); N = KI(vn.reshape(-1, 3))
    head = CM.FIELDS['head']
    out = []
    E, Mo = FACE_EYE, FACE_MOUTH
    specs = [('blink', [(E['x'] * s, E['y'], E['rx'] * 1.25, E['ry'] * 1.25) for s in (1, -1)], 'top'),
             ('smile', [(E['x'] * s, E['y'], E['rx'] * 1.25, E['ry'] * 1.25) for s in (1, -1)], 'mid'),
             ('mouth', [(Mo['x'], Mo['y'], Mo['rx'], Mo['ry'])], 'mid')]
    for name, regs, mode in specs:
        keep = []
        for poly in me.polygons:
            c = P[list(poly.vertices)].mean(0)
            if any(((c[0] - ex) / rx) ** 2 + ((c[1] - ey) / ry) ** 2 < 1 for ex, ey, rx, ry in regs): keep.append(list(poly.vertices))
        used = sorted({i for f in keep for i in f}); remap = {o: k for k, o in enumerate(used)}
        full = P[used] + N[used] * 0.0003
        coll_ = full.copy()
        for k, p in enumerate(full):
            ex, ey, rx, ry = min(regs, key=lambda r: abs(p[0] - r[0]))
            t = max(0.0, 1 - ((p[0] - ex) / rx) ** 2)
            yl = ey + (ry * 0.8 * math.sqrt(t) if mode == 'top' else 0.0)
            q = np.array([p[0], yl, 0.4]); q = raycast_head(head, q)
            coll_[k] = q + N[used][k] * 0.0003
        ob = obj_from('face_' + name, coll_, [[remap[i] for i in f] for f in keep])
        for p in ob.data.polygons: p.use_smooth = True
        uv = ob.data.uv_layers.new(name='UVMap'); col_, row = FRAME_CELL[name]
        for loop in ob.data.loops:
            p = full[loop.vertex_index]
            u = (p[0] - FC['x0']) / (FC['x1'] - FC['x0']); v = (p[1] - FC['y0']) / (FC['y1'] - FC['y0'])
            uv.data[loop.index].uv = ((col_ + u) * 0.5, 1 - (row + 1 - v) * 0.5)
        ob.shape_key_add(name='Basis'); sk = ob.shape_key_add(name=name)
        sk.data.foreach_set('co', K(full + N[used] * 0.0003).ravel())
        out.append(ob)
    return out


def raycast_head(f, q):
    from chloe_model import raycast
    O = np.array([[q[0], q[1], 0.0]]); D = np.array([[0, 0, 1.0]])
    return raycast(f, O + np.array([[0, 0, 0.0]]), D, tmax=0.4)[0]


def image(path, colorspace='sRGB'):
    im = bpy.data.images.load(path, check_existing=True); im.colorspace_settings.name = colorspace; return im


def gltf_material(name, img, alpha=False):
    """Plain glTF-compatible material: Principled BSDF fed by one base-colour texture (no custom extensions)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Linear'
    nt.links.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.9
    if alpha:
        nt.links.new(tx.outputs['Alpha'], bsdf.inputs['Alpha'])
        m.surface_render_method = 'BLENDED' if hasattr(m, 'surface_render_method') else m.blend_method
    return m


def assign(ob, mat):
    ob.data.materials.clear(); ob.data.materials.append(mat)


# ------------------------------------------------------------------------------------------------ preview
VIEWS = dict(front=0, q34=25, side=80, back=180)
POSE_VIEWS = dict(front=0, q34=35, side=80)
SKIRT_FOLLOW = None        # heroine hook: (P, t) of the skirt → (thigh weight, left share) per vertex
GAME_INSET = None          # heroine hook: (P, N, region keys) of the game LOD body → inward offset (m) per vertex


def preview(objs, tag, wire=True, size=900, frame='full', color='object'):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'OBJECT'
    sc.display.shading.show_cavity = False
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.film_transparent = False
    sc.world = sc.world or bpy.data.worlds.new('w')
    wires = []
    if wire:
        for o in objs:
            w = o.copy(); w.data = o.data.copy(); w.name = o.name + '_wire'
            sc.collection.objects.link(w)
            mw = w.modifiers.new('wf', 'WIREFRAME'); mw.thickness = 0.0009 if frame == 'full' else 0.0005; mw.use_relative_offset = False
            mw.offset = 1.0
            w.color = (0.05, 0.05, 0.08, 1); wires.append(w)
    if color == 'material':
        sc.display.shading.color_type = 'MATERIAL'
    for o in objs: o.color = (0.8, 0.78, 0.74, 1)
    cam = bpy.data.objects.get('cam') or bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.type = 'ORTHO'
    cy, sz = {'full': (0.74, 1.55), 'head': (1.2, 0.56), 'torso': (0.84, 0.5), 'feet': (0.15, 0.4)}[frame] if isinstance(frame, str) else frame
    cam.data.ortho_scale = sz
    paths = []
    for name, az in VIEWS.items():
        a = math.radians(az)
        cam.location = (5 * math.sin(a), -5 * math.cos(a), cy)
        cam.rotation_euler = (math.radians(90), 0, a)
        p = os.path.join(PREV, f'{tag}_{name}.png'); sc.render.filepath = p
        bpy.ops.render.render(write_still=True); paths.append(p)
    for w in wires: bpy.data.objects.remove(w)
    return paths


SHADE_TINT = (0.56, 0.55, 0.66)      # cel shadow: darker, a touch cool (round-2 sheet)


TOON_LINE_K = 1.0      # review-render ink weight (per-hero hook; Mochi's sheet inks heavier)
TOON_CREASE = True     # review-render crease ink (per-hero hook)
TOON_HULL = 0.0        # review-render inverted-hull ink width in m (per-hero hook; 0 = Freestyle only, as before)
TOON_DISPLAY = None    # None: the v4 review curve (0.88 · lin^1.33); 'neutral': the engine's tone map (per-hero hook)


def _neutral_inv(t):
    """Linear grey in → the grey Khronos PBR Neutral maps onto t (bisection; greys only)."""
    def f(v):
        v = v - (v - 6.25 * v * v if v < 0.08 else 0.04)
        if v < 0.76: return v
        n = 1 - 0.0576 / (v + 0.24 - 0.76); g = 1 - 1 / (0.15 * (v - n) + 1); return n
    lo, hi = 0.0, 4.0
    for _ in range(60):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if f(mid) < t else (lo, mid)
    return lo


def toon_material(src, mask_img):
    """Review-render twin of a glTF material: 2-tone cel (N·L ramp) + forced shadow from the mask's G channel."""
    nm = src.name + '_toon'
    if nm in bpy.data.materials: return bpy.data.materials[nm]
    tx_src = next(n for n in src.node_tree.nodes if n.type == 'TEX_IMAGE')
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = tx_src.image
    alpha = src.surface_render_method == 'BLENDED' if hasattr(src, 'surface_render_method') else False
    em = nt.nodes.new('ShaderNodeEmission')
    if alpha:
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(tx.outputs['Alpha'], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(tx.outputs['Color'], em.inputs['Color']); nt.links.new(mx.outputs[0], o.inputs['Surface'])
        m.surface_render_method = 'BLENDED'
        return m
    # the engine's display of a base colour (sampled on its renders: lin_out ≈ 0.88 · lin_in^1.33 — near-black fur,
    # sheet cream / pink), so the review renders read like the game and the art instead of the raw map
    # TOON_DISPLAY 'neutral': the engine's own chain instead (light gain 0.98, then the view transform does the
    # Khronos PBR Neutral tone map exactly as three's NeutralToneMapping), so warm mid-tones read as in the game
    neutral = TOON_DISPLAY == 'neutral'
    gm = nt.nodes.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = 1.0 if neutral else 1.33
    nt.links.new(tx.outputs['Color'], gm.inputs['Color'])
    dsp = nt.nodes.new('ShaderNodeMix'); dsp.data_type = 'RGBA'; dsp.blend_type = 'MULTIPLY'; dsp.inputs['Factor'].default_value = 1.0
    kd = 0.98 if neutral else 0.88
    nt.links.new(gm.outputs['Color'], dsp.inputs['A']); dsp.inputs['B'].default_value = (kd, kd, kd, 1.0)
    col_out = dsp.outputs['Result']
    df = nt.nodes.new('ShaderNodeBsdfDiffuse'); s2r = nt.nodes.new('ShaderNodeShaderToRGB')
    nt.links.new(df.outputs[0], s2r.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'CONSTANT'
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1); ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[1].position = 0.12; ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(s2r.outputs['Color'], ramp.inputs['Fac'])
    mk = nt.nodes.new('ShaderNodeTexImage'); mk.image = mask_img
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(mk.outputs['Color'], sep.inputs[0])
    mxv = nt.nodes.new('ShaderNodeMath'); mxv.operation = 'MAXIMUM'
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    # ramp output: 1 in shadow (white element at 0) → shade = max(ramp, G)
    nt.links.new(ramp.outputs['Color'], mxv.inputs[0]); nt.links.new(sep.outputs['Green'], mxv.inputs[1])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    nt.links.new(col_out, mul.inputs['A']); mul.inputs['B'].default_value = SHADE_TINT + (1.0,)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    nt.links.new(mxv.outputs[0], mix.inputs['Factor']); nt.links.new(col_out, mix.inputs['A']); nt.links.new(mul.outputs['Result'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], em.inputs['Color']); nt.links.new(em.outputs[0], o.inputs['Surface'])
    return m


def render_toon(objs, tag, mask_path, views=None, frame='full', size=900, lines=True, bg=(0.91, 0.91, 0.91)):
    """EEVEE cel render with Freestyle ink (silhouette / border / crease), orthographic, the sheet's views."""
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.view_settings.view_transform = 'Khronos PBR Neutral' if TOON_DISPLAY == 'neutral' else 'Standard'
    sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.use_nodes = True
    bgl = tuple(C.lin('#%02x%02x%02x' % tuple(int(c * 255) for c in bg)))
    if TOON_DISPLAY == 'neutral': bgl = tuple(_neutral_inv(v) for v in bgl)    # the backdrop still lands on its grey
    sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = bgl + (1,)
    sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    mask_img = image(mask_path, 'Non-Color')
    saved = {}
    for o in objs:
        saved[o.name] = [m for m in o.data.materials]
        mats = [toon_material(m, mask_img) for m in o.data.materials]
        o.data.materials.clear()
        for m in mats: o.data.materials.append(m)
    hulls = []
    if TOON_HULL > 0:     # an inverted hull (the engine's outer ink): continuous weight round every puff / part
        ink = bpy.data.materials.get('toon_hull') or bpy.data.materials.new('toon_hull')
        ink.use_nodes = True; ink.use_backface_culling = True
        nt = ink.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); oo = nt.nodes.new('ShaderNodeOutputMaterial')
        e.inputs['Color'].default_value = (0.012, 0.011, 0.012, 1); nt.links.new(e.outputs[0], oo.inputs['Surface'])
        for o in objs:
            if o.type != 'MESH' or o.users_collection[0].name == 'face_fx' or not len(o.data.materials): continue
            if o.data.materials[0].surface_render_method == 'BLENDED': continue
            n0 = len(o.data.materials); o.data.materials.append(ink)
            md = o.modifiers.new('toon_hull', 'SOLIDIFY'); md.thickness = TOON_HULL; md.offset = 1.0
            md.use_flip_normals = True; md.use_rim = False; md.material_offset = n0
            hulls.append((o, md))
    sun = bpy.data.objects.get('sun') or bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    if sun.name not in sc.collection.objects: sc.collection.objects.link(sun)
    sun.data.energy = 3.0
    sc.render.use_freestyle = lines
    if lines:
        vl = sc.view_layers[0]; fs = vl.freestyle_settings
        ls = fs.linesets[0] if fs.linesets else fs.linesets.new('ink')
        ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = False; ls.select_crease = TOON_CREASE
        fcoll = bpy.data.collections.get('face_fx')
        if fcoll:
            ls.select_by_collection = True; ls.collection = fcoll; ls.collection_negation = 'EXCLUSIVE'
        fs.crease_angle = math.radians(120)
        if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new('ink')
        ls.linestyle.color = (0.02, 0.02, 0.025); ls.linestyle.thickness = 1.6 * size / 900 * TOON_LINE_K
        sc.render.line_thickness_mode = 'ABSOLUTE'
    cam = bpy.data.objects.get('cam') or bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera = cam; cam.data.type = 'ORTHO'
    cy, sz = {'full': (0.74, 1.55), 'head': (1.2, 0.56), 'torso': (0.84, 0.5), 'feet': (0.15, 0.4)}[frame] if isinstance(frame, str) else frame
    cam.data.ortho_scale = sz
    paths = []
    for name, az in (views or VIEWS).items():
        a = math.radians(az)
        cam.location = (5 * math.sin(a), -5 * math.cos(a), cy); cam.rotation_euler = (math.radians(90), 0, a)
        # key light from the camera's upper left (as the sheet), a little toward the front
        sun.rotation_euler = (math.radians(50), 0, a - math.radians(35))
        p = os.path.join(PREV, f'{tag}_{name}.png'); sc.render.filepath = p
        bpy.ops.render.render(write_still=True); paths.append(p)
    for o, md in hulls: o.modifiers.remove(md)
    for o in objs:
        o.data.materials.clear()
        for m in saved[o.name]: o.data.materials.append(m)
    return paths


# ------------------------------------------------------------------------------------------------ rig
import json
# the shared heroine rig (same bones, order and parents for everyone); a heroine's own dump (node tools/hifi/dump-rig.mjs
# <hero>) carries the engine's per-heroine rest overrides (ear roots, tail chain) so the bind matches the game
_rig = os.path.join(HERE, f'rig-{HERO}.json')
RIG = json.load(open(_rig if os.path.exists(_rig) else os.path.join(HERE, 'rig-chloe.json')))
REST = {b['name']: np.array(b['rest'], float) for b in RIG['bones']}
END = {'hips': 'spine', 'spine': 'chest', 'chest': 'neck', 'neck': 'head'}
for _s in 'LR':
    END.update({f'clav{_s}': f'uArm{_s}', f'uArm{_s}': f'fArm{_s}', f'fArm{_s}': f'hand{_s}', f'thigh{_s}': f'shin{_s}',
                f'shin{_s}': f'foot{_s}', f'foot{_s}': f'toe{_s}'})
for _i in range(5): END[f'tail{_i}'] = f'tail{_i + 1}'
EXTRA = {'head': [0, 0.2, 0], 'handL': [0.005, -0.075, 0.01], 'handR': [-0.005, -0.075, 0.01], 'toeL': [0, 0, 0.06],
         'toeR': [0, 0, 0.06], 'tail5': [-0.015, 0.045, 0.015], 'tank': [0, 0.06, 0], 'earL': [0.05, 0.15, -0.02],
         'earR': [-0.05, 0.15, -0.02], 'hemF': [0, -0.06, 0.02], 'hemB': [0, -0.06, -0.02]}
DEFORM = ['hips', 'spine', 'chest', 'neck', 'head', 'clavL', 'uArmL', 'fArmL', 'handL', 'clavR', 'uArmR', 'fArmR', 'handR',
          'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR', 'toeL', 'toeR', 'earL', 'earR', 'tank'] + [f'tail{i}' for i in range(6)]
SPINE = ['hips', 'spine', 'chest', 'neck']
ALLOWED = {   # bones each body region may take (keeps heat weights from bleeding across close surfaces)
    'torso': SPINE + ['clavL', 'clavR', 'uArmL', 'uArmR', 'thighL', 'thighR', 'tail0'],
    'neck': ['chest', 'neck', 'head', 'clavL', 'clavR'],
    'head': ['neck', 'head', 'earL', 'earR'],
    'earL': ['head', 'earL'], 'earR': ['head', 'earR'],
    'armL': ['chest', 'clavL', 'uArmL', 'fArmL', 'handL'], 'armR': ['chest', 'clavR', 'uArmR', 'fArmR', 'handR'],
    'legs': ['hips', 'thighL', 'shinL', 'footL', 'toeL', 'thighR', 'shinR', 'footR', 'toeR'],
    'tail': ['hips'] + [f'tail{i}' for i in range(6)],
}


def seg(b):
    a = REST[b]
    if b in END: return a, REST[END[b]]
    return a, a + np.array(EXTRA.get(b, [0, 0.02, 0]))


def build_armature():
    arm_d = bpy.data.armatures.new('rig'); arm = bpy.data.objects.new('rig', arm_d)
    bpy.context.scene.collection.objects.link(arm)
    select_only([arm]); bpy.ops.object.mode_set(mode='EDIT')
    for b in RIG['bones']:
        eb = arm_d.edit_bones.new(b['name'])
        h, t = seg(b['name'])
        if np.linalg.norm(t - h) < 0.01: t = h + np.array([0, 0.02, 0])
        eb.head = K(h).tolist(); eb.tail = K(t).tolist()
        eb.use_deform = b['name'] in DEFORM
    for b in RIG['bones']:
        if b['parent']: arm_d.edit_bones[b['name']].parent = arm_d.edit_bones[b['parent']]
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm


def get_weights(ob):
    """(n, nbones) dense weights in DEFORM order."""
    n = len(ob.data.vertices); W = np.zeros((n, len(DEFORM)))
    gi = {g.index: DEFORM.index(g.name) for g in ob.vertex_groups if g.name in DEFORM}
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group in gi: W[v.index, gi[g.group]] = g.weight
    return W


def set_weights(ob, W, limit=4):
    W = np.array(W, float)
    if limit:
        idx = np.argsort(-W, axis=1)[:, limit:]; np.put_along_axis(W, idx, 0.0, axis=1)
    W[W < 0.01] = 0
    s = W.sum(1, keepdims=True); W = np.where(s > 0, W / np.maximum(s, 1e-9), 0)
    for g in list(ob.vertex_groups): ob.vertex_groups.remove(g)
    groups = [ob.vertex_groups.new(name=b) for b in DEFORM]
    for j, g in enumerate(groups):
        nz = np.nonzero(W[:, j] > 0)[0]
        for i in nz: g.add([int(i)], float(W[i, j]), 'REPLACE')
    for g in list(ob.vertex_groups):
        if not any(True for _ in [1]): pass
    return W


def seg_dist(P, b):
    a, c = seg(b); ba = c - a; t = np.clip(((P - a) @ ba) / max(ba @ ba, 1e-12), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ba), axis=1)


def idw(P, bones, power=7.0, keep=3):
    D = np.stack([seg_dist(P, b) for b in bones], 1) + 0.004
    Wb = D ** -power
    if keep < len(bones):
        idx = np.argsort(-Wb, axis=1)[:, keep:]; np.put_along_axis(Wb, idx, 0.0, axis=1)
    Wb /= Wb.sum(1, keepdims=True)
    W = np.zeros((len(P), len(DEFORM)))
    for j, b in enumerate(bones): W[:, DEFORM.index(b)] = Wb[:, j]
    return W


def smooth_weights(ob, W, it=4, lam=0.5, mask=None):
    E = edges_of(ob); n = len(W)
    deg = np.bincount(E.ravel(), minlength=n).astype(float)[:, None]
    for _ in range(it):
        S = np.zeros_like(W); np.add.at(S, E[:, 0], W[E[:, 1]]); np.add.at(S, E[:, 1], W[E[:, 0]])
        A = S / np.maximum(deg, 1); Wn = W + lam * (A - W)
        W = Wn if mask is None else np.where(mask[:, None], Wn, W)
    return W


def weight_body(body, arm, keys):
    """Bone heat (Blender's automatic weights) over the deform bones, then clamped to each region's bones, smoothed
    across the junction loops, limited to 4 influences, normalised. Falls back to region IDW where heat failed."""
    t0 = time.time()
    select_only([body, arm], arm)
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    W = get_weights(body)
    P = verts_k(body); keys = np.asarray(keys)
    for reg, allowed in ALLOWED.items():
        m = keys == reg
        if not m.any(): continue
        keep = np.array([b in allowed for b in DEFORM])
        Wr = W[m] * keep
        # legs: a leg only takes its own side's bones (except right at the crotch)
        if reg == 'legs':
            for side, bad in ((1, 'R'), (-1, 'L')):
                ms = (P[m, 0] * side > 0.02)
                for j, b in enumerate(DEFORM):
                    if b.endswith(bad) and b != 'hips': Wr[ms, j] = 0
        if reg == 'torso':                # the upper arm only reaches the shoulder cap / armpit on the torso
            Pm = P[m]; cap = C.sstep(0.82, 0.9, Pm[:, 1]) * C.sstep(0.085, 0.115, np.abs(Pm[:, 0]))
            for b in ('uArmL', 'uArmR'): Wr[:, DEFORM.index(b)] *= cap
        bad = Wr.sum(1) < 0.05            # heat found nothing usable: region IDW
        if bad.any(): Wr[bad] = idw(P[m][bad], allowed)[:, :] * keep
        W[m] = Wr
    s = W.sum(1, keepdims=True); W = W / np.maximum(s, 1e-9)
    W = smooth_weights(body, W, it=3, lam=0.4)
    W = set_weights(body, W)
    nz = (W > 0).sum(1)
    log(f'body weights: heat + region clamp, influences max {nz.max()} mean {nz.mean():.2f}, {time.time() - t0:.1f}s')
    return W


def transfer(dst, src, srcW, src_mask=None, k=4):
    """Nearest-surface weight transfer (k nearest source vertices, inverse distance)."""
    Ps = verts_k(src); idx = np.arange(len(Ps)) if src_mask is None else np.nonzero(src_mask)[0]
    kd = kdtree.KDTree(len(idx))
    for j, i in enumerate(idx): kd.insert(Vector(Ps[i]), j)
    kd.balance()
    Pd = verts_k(dst); W = np.zeros((len(Pd), srcW.shape[1]))
    for i, p in enumerate(Pd):
        hits = kd.find_n(Vector(p), k)
        w = np.array([1.0 / (h[2] + 0.002) ** 2 for h in hits]); w /= w.sum()
        W[i] = sum(wi * srcW[idx[h[1]]] for wi, h in zip(w, hits))
    return W


def weight_clothes(clothes, body, bodyW, keys, extra):
    keys = np.asarray(keys)
    for ob in clothes:
        P = verts_k(ob); part = None
        if ob.name in TOPS:
            # body of the cardigan: torso + clavicles (raised arms never tear it); sleeves: transfer from the arms
            W = idw(P, SPINE + ['clavL', 'clavR'], 7)
            sl = np.zeros(len(P), bool)                  # sleeve vertices: from the faces of the sleeve pieces
            for poly, f in zip(ob.data.polygons, face_attr(ob, 'sleeve')):
                if f: sl[list(poly.vertices)] = True
            if sl.any():
                Wa = transfer(ob, body, bodyW, np.isin(keys, ['armL', 'armR']))
                W[sl] = Wa[sl]
            # v4c armpit: sleeve and body are separate shells (the seam smoothing below never crosses them), so with the
            # arms up the sleeve left the body side behind and the black arm showed in a wedge. Both sides of the
            # armhole now take the body's own heat weights there (torso + uArm cap + clavicle), so they move together.
            Wb = transfer(ob, body, bodyW, np.isin(keys, ['torso', 'armL', 'armR', 'neck']))
            up = C.sstep(0.78, 0.86, P[:, 1]) * C.sstep(0.06, 0.105, np.abs(P[:, 0]))
            g = np.where(sl, 0.0, up)
            for s_ in (1, -1):
                A0, A1 = C.ARM[s_][0], C.ARM[s_][1]; ax = (A1 - A0) / np.linalg.norm(A1 - A0)
                along = (P - A0) @ ax
                m = sl & (P[:, 0] * s_ > 0)
                g[m] = C.sstep(0.07, 0.0, along[m])                # sleeve cap → body weights, fading 7 cm down the arm
            W = W * (1 - g[:, None]) + Wb * g[:, None]
            # blend 1.5 cm around the sleeve cap so the set-in seam does not crease
            W = smooth_weights(ob, W, it=4, lam=0.5)
        elif ob.name == 'straps':
            W = idw(P, SPINE + ['clavL', 'clavR'], 7)
        elif ob.name == 'blouse':
            W = transfer(ob, body, bodyW, np.isin(keys, ['torso', 'neck']))
        elif ob.name == 'skirt':
            # v4c squat: the front panels follow the thighs more (0.75 → 0.96 at the front hem) and each side follows its
            # own thigh (narrower centre blend), so raised thighs no longer pass through the front of the skirt
            (y0, y1) = SKIRT_W; t = np.clip((y0 - P[:, 1]) / (y0 - y1), 0, 1); side = C.sstep(-0.035, 0.035, P[:, 0])
            front = C.sstep(-0.02, 0.09, P[:, 2]); a = np.minimum((0.72 + 0.24 * front) * t ** 1.1, 0.96)
            if SKIRT_FOLLOW: a, side = SKIRT_FOLLOW(P, t)      # heroine hook (e.g. culottes: each leg follows its thigh)
            W = np.zeros((len(P), len(DEFORM)))
            W[:, DEFORM.index('hips')] = 1 - a; W[:, DEFORM.index('thighL')] = a * side; W[:, DEFORM.index('thighR')] = a * (1 - side)
        elif ob.name == 'socks':
            W = transfer(ob, body, bodyW, keys == 'legs')
        elif ob.name == 'shoes':
            W = idw(P, ['footL', 'toeL', 'footR', 'toeR'], 6, keep=2)
        elif ob.name in ('hbow', 'whiskers'):
            W = idw(P, ['head'], 1)
        elif ob.name == 'tbow':
            W = idw(P, ['tail4', 'tail5'], 4)
        elif ob.name == 'tank':
            W = idw(P, ['tank'], 1)
        else:
            raise ValueError(ob.name)
        set_weights(ob, W)
    for ob in extra:                       # face decal + cards: rigid on the head
        set_weights(ob, idw(verts_k(ob), ['head'], 1))


def bind(objs, arm):
    for ob in objs:
        ob.parent = arm
        for md in [md for md in ob.modifiers if md.type == 'ARMATURE']: ob.modifiers.remove(md)   # ARMATURE_AUTO adds one
        m = ob.modifiers.new('arm', 'ARMATURE'); m.object = arm


POSES = {
    # bone: (axis in kid space, degrees) — rotations about the bone head, composed down the chain
    'apose': {},
    'arms_up': {'uArmL': ((0, 0, 1), 150), 'uArmR': ((0, 0, 1), -150), 'fArmL': ((0, 0, 1), 15), 'fArmR': ((0, 0, 1), -15)},
    'squat': {'hips': ((1, 0, 0), 15), 'thighL': ((1, 0, 0), -105), 'thighR': ((1, 0, 0), -105), 'shinL': ((1, 0, 0), 120),
              'shinR': ((1, 0, 0), 120), 'footL': ((1, 0, 0), -25), 'footR': ((1, 0, 0), -25), 'spine': ((1, 0, 0), 15),
              'uArmL': ((1, 0, 0), -50), 'uArmR': ((1, 0, 0), -50)},
    'run': {'thighL': ((1, 0, 0), -55), 'shinL': ((1, 0, 0), 70), 'thighR': ((1, 0, 0), 30), 'shinR': ((1, 0, 0), 45),
            'uArmL': ((1, 0, 0), 40), 'fArmL': ((1, 0, 0), -50), 'uArmR': ((1, 0, 0), -45), 'fArmR': ((1, 0, 0), -60),
            'spine': ((1, 0, 0), 10), 'tail1': ((0, 1, 0), 25)},
}


def pose(arm, name):
    from mathutils import Matrix, Quaternion
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    for b, (axis, deg) in POSES[name].items():
        pb = arm.pose.bones[b]; ml = pb.bone.matrix_local.to_3x3()
        ax = Vector(K(np.array(axis, float)).tolist())
        q = Quaternion(ax, math.radians(deg))
        pb.rotation_quaternion = (ml.inverted() @ q.to_matrix() @ ml).to_quaternion()
    if name == 'squat':
        arm.pose.bones['hips'].location = (arm.pose.bones['hips'].bone.matrix_local.to_3x3().inverted() @ Vector(K(np.array([0, -0.2, 0.0])).tolist()))
    bpy.context.view_layer.update()


# ------------------------------------------------------------------------------------------------ export
def tri_count(objs):
    n = 0
    for o in objs:
        o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    return n


def game_copies(clothes, ratio=0.42):
    """Game LOD garments: decimated copies (collapse; UVs and weights interpolate). Tiny props stay as they are."""
    out = []
    for o in clothes:
        g = o.copy(); g.data = o.data.copy(); g.name = o.name + '_game'
        bpy.context.scene.collection.objects.link(g)
        for md in list(g.modifiers): g.modifiers.remove(md)
        if len(g.data.polygons) > 400:
            m = g.modifiers.new('dec', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True
            apply_mods(g)
        out.append(g)
    return out


def export_glb(path, objs, arm):
    for o in list(bpy.context.selected_objects): o.select_set(False)
    for o in objs + [arm]: o.hide_set(False); o.hide_render = False; o.select_set(True)
    for o in objs: o.data.name = o.name
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
                              export_skins=True, export_morph=True, export_morph_normal=True, export_attributes=False,
                              export_extras=False, export_materials='EXPORT', export_image_format='AUTO',
                              export_animations=False, export_texcoords=True, export_normals=True, export_tangents=False,
                              export_all_influences=False, export_def_bones=False)
    import glb_joint_order
    glb_joint_order.reorder(path, [b['name'] for b in RIG['bones']])     # joints in the game's exact rig order
    log(f'wrote {path}: {tri_count(objs)} tris, {os.path.getsize(path) // 1024} KB')


def tree_guard():
    """The box can restart mid-run and restore /workspace from persisted state; on 2026-10-18 that restore dropped
    every tracked file inside a `build` directory (build/, vendor/three/build/ — and the same in unrelated repos) and
    wiped /tmp. Before building, put any tracked file that has gone missing back from git (never deletes anything)."""
    import subprocess
    r = subprocess.run(['git', '-C', ROOT, 'ls-files', '--deleted', '-z'], capture_output=True, text=True)
    gone = [f for f in r.stdout.split('\0') if f]
    if gone:
        subprocess.run(['git', '-C', ROOT, 'checkout', '--'] + gone, check=True)
        log(f'tree guard: restored {len(gone)} tracked file(s) missing from the checkout: {gone[:6]}')


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# the heroine's overrides of the tables above (parts, groups, colours, views, …)
if HM and hasattr(HM, 'asset'): HM.asset(globals())


if __name__ == '__main__':
    tree_guard()
    reset()
    body, lod, keys = build_body()
    body.data.materials.append(material('body'))
    lod.hide_render = True
    if 'preview' in ARGS:
        preview([body], 'body')
        preview([body], 'bodyhead', frame='head')
    clothes = build_clothes()
    pre = loop_uvs(body)
    t1 = time.time(); pack_atlas([body] + clothes); log(f'atlas packed {time.time() - t1:.1f}s')
    lod_uvs(body, lod, pre)
    uv_layout_png([body] + clothes, os.path.join(PREV, 'uv_layout.png'))
    os.makedirs(OUT, exist_ok=True)
    base_p, mask_p = bake_maps([body] + clothes, OUT)
    face_p, frames_p = face_frames(OUT)
    decal, _, _ = face_decal(body, keys)
    if GAME_INSET:
        # game LOD: the coarse cage's flat faces can sit proud of the subdivided surface in concave spots (under the face
        # decal, at sock tops) — pull those hidden vertices in along their normals
        Pl = verts_k(lod); me = lod.data; vn = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', vn)
        Nl = KI(vn.reshape(-1, 3)); kl = np.asarray(vertex_regions(lod))
        ins = GAME_INSET(Pl, Nl, kl)
        set_verts_k(lod, Pl - Nl * ins[:, None]); log(f'game LOD inset: {int((ins > 0).sum())} hidden verts')
    cards = face_cards(decal)
    fcoll = bpy.data.collections.new('face_fx'); bpy.context.scene.collection.children.link(fcoll)
    for o in [decal] + cards:
        for c in list(o.users_collection): c.objects.unlink(o)
        fcoll.objects.link(o)
    mb = gltf_material(NAME, image(base_p))
    for o in [body, lod] + clothes: assign(o, mb)
    assign(decal, gltf_material('iw_face', image(face_p), alpha=True))
    mf = gltf_material(f'{NAME}_face_frames', image(frames_p), alpha=True)
    for o in cards: assign(o, mf)
    hero = [body] + clothes + [decal] + cards
    arm = build_armature()
    bodyW = weight_body(body, arm, keys)
    weight_clothes(clothes, body, bodyW, keys, [decal] + cards)
    gkeys = tag_by_nearest(lod, verts_k(body), keys)
    set_weights(lod, transfer(lod, body, bodyW))
    bind(hero + [lod], arm)
    if 'poses' in ARGS:
        lod.hide_render = True
        for pn in ('arms_up', 'squat', 'run'):
            pose(arm, pn)
            render_toon(hero, 'pose_' + pn, mask_p, views=POSE_VIEWS, size=600)
        pose(arm, 'apose')
    pose(arm, 'apose')
    if 'export' in ARGS:
        export_glb(os.path.join(OUT, f'{NAME}.glb'), hero, arm)
        game = [lod] + game_copies(clothes) + [decal] + cards
        bind(game, arm)
        export_glb(os.path.join(OUT, f'{NAME}_game.glb'), game, arm)
        for o in game[1:len(clothes) + 1]: o.hide_render = True; o.hide_set(True)
    if 'toon' in ARGS:
        lod.hide_render = True
        render_toon(hero, 'toon', mask_p)
        render_toon(hero, 'toonhead', mask_p, frame='head')
    os.makedirs(SRC, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, f'{NAME}.blend'), compress=True)
    log('saved', os.path.join(SRC, f'{NAME}.blend'))
    if 'preview' in ARGS:
        preview([body] + clothes, 'dressed', wire=False, color='material')
        preview([body] + clothes, 'dtorso', wire=False, color='material', frame='torso')
        preview([body] + clothes, 'dfeet', wire=False, color='material', frame='feet')
