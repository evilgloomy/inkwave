# tools/hifi — authored hi-fi heroine assets (Blender, no paid services)

Builds a heroine as a real authored asset: quad cages with edge loops → Catmull-Clark hero LOD → decimated game LOD,
separate garments, UVs + a packed atlas, a baked cel base map and mask, the game's exact 93-bone rig with skin
weights, face decal + morph-target face cards, exported as glTF for the engine. **Chloe outfit A (v4c) is locked**;
other heroines reuse her body, rig and pipeline (see *A new heroine*).

```
assets/characters/<hero>/<hero>_A.glb        hero LOD  (≈ 30–60k tris)
assets/characters/<hero>/<hero>_A_game.glb   game LOD  (≈ 10–22k tris)
assets/characters/<hero>/<hero>_A_base.png   2048² cel base colour (sRGB)
assets/characters/<hero>/<hero>_A_mask.png   2048² mask: R team colour · G forced cel shadow · B patent shine
assets/characters/<hero>/<hero>_A_face*.png  static face decal + face-card frames (GLB viewers; the engine draws the
                                             face from its runtime atlas, src/game/heroine-face.js)
tools/hifi/src/<hero>_A.blend                Blender source (cages, rig, weights, materials, face cards)
```

## Rebuild

Needs Blender ≥ 4.2 with numpy, scipy, scikit-image and pillow in its Python; system `python3` with numpy, scipy,
pillow for the review tools; the character lab (`python3 tools/serve.py 8490`) + node `puppeteer-core` for engine
renders.

```sh
# Chloe (default heroine); stages: export (GLBs + maps), toon (Blender review renders), poses (rigged pose renders),
# preview (Workbench checks). The .blend is always saved. ≈ 8 min on the box (CPU).
blender -b --factory-startup -P tools/hifi/chloe_asset.py -- export toon poses
# another heroine: HERO selects her spec module (tools/hifi/heroines/<hero>.py)
HERO=momo blender -b --factory-startup -P tools/hifi/chloe_asset.py -- export toon poses
```

Review renders go to `$PREV` (default `/tmp/<hero>_asset`). Face textures need the runtime atlas cells first:
`node .botlab/face-dump.mjs /tmp/face_<hero> <hero>` (the build reads `FACE_CELLS`, default `/tmp/face_<hero>`).
The build first runs `tree_guard()`: if a box restore dropped tracked files (it once removed every tracked `build/`
directory) they are restored from git. Nothing in the pipeline deletes files outside its scratch dirs.

## Pipeline (chloe_asset.py)

1. **Reference fields** — `chloe.py` holds the approved v3 SDF shapes (head, ears, tail, garments, colours, face box);
   `chloe_soft.py` patches the locked soft chibi body over them (egg / pear torso, blousy cardigan, balloon sleeves,
   bell skirt, plump legs, round shoes). The fields are only used the way a sculpt is used for retopology.
2. **Body cage** — `chloe_model.py`: explicit rings + quads (torso 32 columns × 13 rings, set-in arm holes, legs split
   at the crotch, tail tube, latitude-ring head with a crown grid, swept ears), every ring placed by ray casts onto the
   fields. One watertight manifold; UV seams marked on the cage.
3. **Subdivide + conform** — Catmull-Clark level 1, then each region is Newton-projected onto its field and relaxed
   (`conform`), so the hero LOD is smooth and true to the shapes; the cage itself becomes the game-LOD body.
4. **Garments** — `chloe_clothes.py`: separate shells (cardigan + set-in sleeves, blouse, placket, collar, buttons,
   skirt with knife pleats, socks, shoes + straps + soles, bows, harness straps, tank, whiskers), each a quad grid ray
   cast onto its field, given thickness, bevelled rims and support loops.
5. **UVs + atlas** — per-part unwraps (straight-row skirt unroll so stripes bake crisp), one packed 2048² atlas;
   the game-LOD body inherits the packing (`lod_uvs`).
6. **Paint + bake** — `chloe_paint.py` paints flat cel colours and drawn details in kid space (rib bands, pleat lines,
   team stripe, inner ears, markings), rasterised through the UVs into base + mask.
7. **Rig + weights** — `rig-chloe.json` (the engine's 93-bone heroine rig, dumped with `dump-rig.mjs`): bone heat on
   the body, clamped per region, smoothed; garments by transfer / IDW per piece; armhole and sleeve cap share the
   body's weights; the skirt front follows each thigh. Shape keys for blink / smile / open mouth on the face cards.
8. **Export** — hero GLB; game copies decimated (ratio 0.42) and exported; `glb_joint_order.py` puts the joints in the
   game's exact rig order.

## Budgets and checks

| | budget | Chloe A v4c |
|---|---|---|
| hero LOD | 30–60k tris | 49,716 |
| game LOD | 10–22k tris | 20,144 |
| front head IoU vs sheet | ≥ 0.95 | 0.951 |

Height 1.45 m (ear tip / hair top), rig, bone order, mask slots, hitbox and network ids are shared by every heroine.

## Review tools

| tool | what |
|---|---|
| `silhouette_toon.py <toon dir> [--profile] [--png f]` | body silhouette IoU of the Blender toon renders vs the sheet (front / 3/4 / side), width profile per 5 cm, overlay (red art only, blue model only) |
| `headmatch.py <dir> <headprefix> <bodyprefix>` | head IoU + face landmarks (eyes, pupils, highlights, nose, mouth, blush) of engine head close-ups vs the sheet |
| `apose.mjs <out> <prefix> [ppm] [hero\|game]` | engine A-pose renders (real shaders, `FRAME=head`, `VIEWS=front,q34:35,side`, `HERO=`) + magenta key masks |
| `silhouette.py` | the same IoU on engine key renders |
| `compose_v4.py` | sheets: `review_sheet` (art \| versions … + head row + silhouette row with IoU), `turnaround` (art \| Blender \| engine, all views + poses); `set_hero()` / `HERO=` picks the reference in `REFS` |
| `wire_sheet.py` (Blender) | wireframe sheet of a .blend: hero + game LOD over the base map, head close-up |

Sheets: `concepts/ingame/hifi/<hero>_asset_*.png`.

## A new heroine

Chloe's body, rig, weights logic, UV/bake/export and review tools are shared; a heroine is a spec module
`tools/hifi/heroines/<hero>.py` that, on import, patches the reference module `chloe` (as `chloe_soft.py` does) and
declares what differs:

- **head** — `head_sdf(P)` matched to her turnaround (front view first; check with `headmatch.py`), `HEAD_C` / ring
  latitudes if her head is bigger, `FACE` (planar face decal box) and her `FACE_SPEC` entry in `src/game/heroine-face.js`
  (eyes, nose, mouth, blush, closed / happy frames);
- **ears** (`ear_front2d`, `ear_zfront`, `EAR_*`), **tail** (`TAIL` points, `tail_sdf`), **arm radii** (bare fur arms
  are fuller than Chloe's under-sleeve arms);
- **garments** — `GARMENTS()` returning garment pieces built with `chloe_clothes` helpers (`piece`, `ring_cast`,
  `cap_ring`, skirt / sock / shoe / bow builders);
- **paint** — fur, markings and garment colours, and the team mask slots from her spec;
- **refs** — her turnaround in `compose_v4.REFS` (image, view columns, px/m, ground row).

Then build with `HERO=<hero>`, add her to `HIFI` (and `TANK_OFFSET` if her sheet carries the tank differently) in
`src/game/heroine-hifi.js`, run `npm run check`, and make `concepts/ingame/hifi/<hero>_asset_v1.png` with
`compose_v4.review_sheet`.
