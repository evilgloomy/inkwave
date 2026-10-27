# tools/hifi — authored hi-fi heroine assets (Blender, no paid services)

Builds a heroine as a real authored asset: quad cages with edge loops → Catmull-Clark hero LOD → decimated game LOD,
separate garments, UVs + a packed atlas, a baked cel base map and mask, the game's exact 93-bone rig with skin
weights, face decal + morph-target face cards, exported as glTF for the engine. **Chloe outfit A (v4c) is locked**; **Bluebell outfit A (v4, f5ec72a) is locked**; **Dumpling outfit A (v2, f2043a2) is locked**; **Patch outfit A (v2, cffe688) is locked**; **Mochi outfit A (v3, 2172019) is locked**; **Pip outfit A (v2, 7a79155) is locked** (Pip locked 2026-10-27);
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
`tools/hifi/heroines/<hero>.py` (see `momo.py`) that, on import, patches the reference modules (`chloe`, `chloe_model`,
`chloe_soft`, `chloe_paint`) and declares what differs. Chloe's defaults are untouched by `HERO=chloe` (fields, cage and
garments verified bit-identical).

- **head** — `head_sdf(P)` matched to her turnaround (front view first), installed as `C.head_sdf` and `CM.head_v4`;
  `HEAD_C` (`C` and `CM`); `C.FACE` (planar face decal box; keep the 0.4 × 0.2 m span and move it with `y0`, mirrored by
  `win.y0` in her `FACE_SPEC` entry in `src/game/heroine-face.js`), `C.FACE_EYE` / `C.FACE_MOUTH` (blink / mouth card
  regions; `cover` = the colour under them);
- **ears** — `C.EAR_A/B/T/R` (front triangle), `C.ear_zfront`, `C.ear_sdf_side`, `CM.ear_solid`;
- **tail** — `C.TAIL` / `TAIL_R` / `tail_sdf`, `CM.TAIL_LEAD`; **arms / legs** — `CM.ARM_REF_R`, `CM.paw_ref`,
  `chloe_soft.LEG_RS`, `C.sock_sdf`;
- **garments** — `all_pieces()` built with `chloe_clothes` helpers (`piece`, `ring_cast`, `resample`, `bow`, shoes …);
  reuse the existing part names (`blouse`, `skirt`, `sock`, `shoe`, `sole`, `hbow`, `strap`, `tank`) so `PARTS` stays the same;
- **paint** — `paint(R)` replacing `chloe_paint.paint`: fur, markings, garment colours and her team mask slots;
- **asset(G)** — overrides of `chloe_asset.py` tables: `GROUPS`, `TOPS`, `SKIRT_W`, `MAT_COL`, `DENSITY_PART`, `VIEWS` /
  `POSE_VIEWS` (match her sheet's facing: Momo's side / 3/4 face right → az −80 / −25), `GAME_INSET`;
- **rig** — `node tools/hifi/dump-rig.mjs <hero> > tools/hifi/rig-<hero>.json` (same 93 bones / order / parents; the
  engine's per-heroine ear-root and tail rests), loaded automatically when present;
- **refs** — her turnaround in `compose_v4.REFS` (image, view columns, px/m, ground row, background grey).

Then:

```bash
node .botlab/face-dump.mjs /tmp/face_<hero> <hero>          # her runtime face atlas cells
HERO=<hero> blender -b --factory-startup -P tools/hifi/chloe_asset.py -- export toon poses   # → /tmp/<hero>_asset
# add her to HIFI (+ TANK_OFFSET / HIFI_TANK) in src/game/heroine-hifi.js / heroine-geo.js
npm run check
HERO=<hero> VIEWS=front,q34:-25,side:-80 node tools/hifi/apose.mjs /tmp/<hero>_eng <hero> 1000 hero
HERO=<hero> python3 tools/hifi/compose_v4.py review concepts/ingame/hifi/<hero>_asset_v1.png "<title>" v1 /tmp/<hero>_asset
```

The review sheet prints the head silhouette IoU (head-centred, above the collar) and the body silhouette IoU per view.
