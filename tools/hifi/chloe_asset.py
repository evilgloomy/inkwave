"""Chloe outfit A — authored asset build (Blender ≥ 4.2, run headless):

    blender -b --factory-startup -P tools/hifi/chloe_asset.py -- [stage …]

Stages: body (cage → loops → subdivision → conform), preview (Workbench check renders). Later stages add clothing,
UVs, textures, rig, weights, shape keys, LODs and export. The quad cages come from tools/hifi/chloe_model.py.
Kid space (+Y up, +Z front) ↔ Blender (+Z up, −Y front): K(x, y, z) = (x, −z, y)."""
import sys, os, math, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import bpy, bmesh
from mathutils import Vector, kdtree
import chloe as C
import chloe_model as CM

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(HERE, 'src')
OUT = os.path.join(ROOT, 'assets', 'characters', 'chloe')
PREV = os.environ.get('PREV', '/tmp/chloe_asset')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
os.makedirs(PREV, exist_ok=True)


def K(P): P = np.asarray(P, float); return np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)
def KI(P): P = np.asarray(P, float); return np.stack([P[..., 0], P[..., 2], -P[..., 1]], -1)


def log(*a): print('[chloe]', *a, flush=True)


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


def build_body(level=1):
    t0 = time.time()
    M = CM.build_body()
    ob = obj_from('body_cage', M['v'], M['f'])
    recalc_normals(ob)
    face_loops(ob, M['tag'])
    tags = tag_by_nearest(ob, M['v'], M['tag'])
    keys = [CM.region_key(t, x) for t, x in zip(tags, verts_k(ob)[:, 0])]
    # game LOD body: the cage itself, conformed (no subdivision)
    lod = ob.copy(); lod.data = ob.data.copy(); lod.name = 'body_game'; bpy.context.scene.collection.objects.link(lod)
    set_verts_k(lod, CM.conform(verts_k(lod), keys, edges_of(lod), relax=2))
    # hero body: Catmull-Clark × level, then conform
    m = ob.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = level; m.quality = 3
    apply_mods(ob); ob.name = 'body'
    tags2 = tag_by_nearest(ob, M['v'], M['tag'])
    keys2 = [CM.region_key(t, x) for t, x in zip(tags2, verts_k(ob)[:, 0])]
    set_verts_k(ob, CM.conform(verts_k(ob), keys2, edges_of(ob), relax=3))
    for o in (ob, lod):
        for p in o.data.polygons: p.use_smooth = True
    log('body', mesh_stats(ob), 'game', mesh_stats(lod), f'{time.time() - t0:.1f}s')
    return ob, lod, np.array(keys2)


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


def build_clothes(level='hero'):
    obs = []
    coll = bpy.data.collections.new('clothes_' + level); bpy.context.scene.collection.children.link(coll)
    for pc in CC.all_pieces():
        ob = obj_from(pc['name'], pc['v'], pc['f'], coll)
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
            elif pc['name'] in ('blouse', 'skirt', 'cardigan') or pc['name'].startswith('sock'):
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
            m = ob.modifiers.new('solid', 'SOLIDIFY'); m.thickness = pc['thick']
            m.offset = 0.0 if pc['name'] == 'skirt' else -1.0
            m.use_even_offset = False; m.use_quality_normals = False; m.use_rim = True
            apply_mods(ob)
        else:
            recalc_normals(ob)
        ob.data.materials.append(material(pc['mat']))
        for p in ob.data.polygons: p.use_smooth = True
        ob['part'] = pc['mat']
        obs.append(ob)
    log('clothes', len(obs), 'pieces', sum(len(o.data.polygons) for o in obs), 'faces')
    return obs


# ------------------------------------------------------------------------------------------------ preview
VIEWS = dict(front=0, q34=25, side=80, back=180)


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


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


if __name__ == '__main__':
    reset()
    body, lod, keys = build_body()
    body.data.materials.append(material('body'))
    bpy.data.objects.remove(lod)
    if 'preview' in ARGS:
        preview([body], 'body')
        preview([body], 'bodyhead', frame='head')
    clothes = build_clothes()
    if 'preview' in ARGS:
        preview([body] + clothes, 'dressed', wire=False, color='material')
        preview([body] + clothes, 'dtorso', wire=False, color='material', frame='torso')
        preview([body] + clothes, 'dfeet', wire=False, color='material', frame='feet')
