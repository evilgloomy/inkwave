"""Wireframe review sheet of an authored heroine .blend (hero + game LOD, quad flow over the baked base map).

    blender -b tools/hifi/src/<hero>_A.blend -P tools/hifi/wire_sheet.py -- <out.png> [title]

Rows: hero LOD front / 3/4 / side + head close-up; game LOD front / 3/4 / side. Workbench, texture colour, wireframe
via a Wireframe-modifier twin of every mesh (Blender's overlay wire does not render headless)."""
import sys, os, math
import bpy
from PIL import Image, ImageDraw, ImageFont
ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]; TITLE = ARGS[1] if len(ARGS) > 1 else os.path.basename(bpy.data.filepath)
TMP = os.environ.get('PREV', '/tmp/wire_sheet'); os.makedirs(TMP, exist_ok=True)
sc = bpy.context.scene
FACE = ('face', 'face_blink', 'face_smile', 'face_mouth')


def tris(objs):
    n = 0
    for o in objs: o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
    return n


meshes = [o for o in bpy.data.objects if o.type == 'MESH']
game = [o for o in meshes if o.name.endswith('_game')]
hero = [o for o in meshes if not o.name.endswith('_game')]
face = [o for o in hero if o.name in FACE]
hero_core = [o for o in hero if o.name not in FACE]
game_set = game + face                 # the game GLB carries the same face decal + cards
N = dict(hero=tris(hero), game=tris(game_set))

sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading; sh.light = 'FLAT'; sh.color_type = 'TEXTURE'; sh.show_cavity = False
sc.render.resolution_x = sc.render.resolution_y = 900
sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.color = (0.91, 0.91, 0.91)
cam = bpy.data.objects.get('cam') or bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
sc.camera = cam; cam.data.type = 'ORTHO'
wires = {}
for o in hero_core + game:
    w = o.copy(); w.data = o.data.copy(); w.name = o.name + '_wf'; sc.collection.objects.link(w)
    for md in list(w.modifiers):
        if md.type != 'ARMATURE': w.modifiers.remove(md)
    m = w.modifiers.new('wf', 'WIREFRAME'); m.thickness = 0.0006; m.use_relative_offset = False; m.offset = 1.0
    w.data.materials.clear(); wires[o.name] = w
blk = bpy.data.materials.new('wire_ink'); blk.diffuse_color = (0.06, 0.07, 0.12, 1)
for w in wires.values(): w.data.materials.append(blk)
sh.color_type = 'TEXTURE'


def show(objs):
    keep = set(o.name for o in objs) | set(wires[o.name].name for o in objs if o.name in wires)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            on = o.name in keep; o.hide_render = not on; o.hide_set(not on)


def shot(tag, az, cy, size):
    a = math.radians(az); cam.data.ortho_scale = size
    cam.location = (5 * math.sin(a), -5 * math.cos(a), cy); cam.rotation_euler = (math.radians(90), 0, a)
    p = os.path.join(TMP, tag + '.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); return p


VIEWS = (('front', 0), ('3/4', 35), ('side', 80))
rows = []
for lod, objs in (('hero', hero_core + face), ('game', game_set)):
    show(objs)
    r = [(f'{lod} {v}', shot(f'{lod}_{i}', az, 0.74, 1.55)) for i, (v, az) in enumerate(VIEWS)]
    if lod == 'hero': r.append(('hero head 3/4', shot('hero_head', 25, 1.2, 0.56)))
    rows.append((lod, r))


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


T = 600; sheet = Image.new('RGB', (T * 4, 50 + 2 * (T + 34)), (245, 245, 245)); d = ImageDraw.Draw(sheet)
d.text((10, 12), f'{TITLE} — wireframe (quad cage → Catmull-Clark hero; decimated game LOD). hero {N["hero"]:,} tris · game {N["game"]:,} tris',
       fill=(30, 30, 30), font=font(22))
for ri, (lod, r) in enumerate(rows):
    y = 50 + ri * (T + 34)
    for ci, (lab, p) in enumerate(r):
        sheet.paste(Image.open(p).convert('RGB').resize((T, T), Image.LANCZOS), (ci * T, y + 30))
        d.text((ci * T + 8, y + 6), lab, fill=(30, 30, 30), font=font(18))
sheet.save(OUT); print('WIRE wrote', OUT, N)
