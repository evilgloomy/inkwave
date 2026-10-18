# Stage skins

A stage skin re-themes stages that already exist. It changes how they look and never how they play: layouts, collision,
lightmaps, spawns, zones and the nav graph are always the base stage's. The code is `src/world/skins.js`.

- **Pick:** Settings › Video › *Stage skin* (`settings.stageSkin`: `base` | `shiba`), or `?skin=<id>` in the URL, which
  wins (use it for tools and screenshots). A change applies from the next stage load.
- **Registry:** `SKINS` in `skins.js` (id, display name, asset root, stages covered).
- **Files:** they ship in the build, under `assets/skins/<id>/`:
  - `skin.json`: `{ id, name, banner: { file, w, h }, stages }`
  - `<stage>/stage-theme.json`: `asset-kit/schemas/stage-theme.schema.json` plus the extra keys below
  - `<stage>/murals/*.png`
- **What a theme can change** (all optional):

| key | effect |
|---|---|
| `displayName`, `blurb` | stage-select name / blurb (`MAPS[i].baseName` keeps the original) |
| `murals { "<id>": { file, w, h } }` | the PNG replaces that mural slot (ids 4…11) inside the slot's atlas rect, so placement on the face is unchanged. Slots without a PNG keep the code-drawn art (`murals.js` / `stages/<id>/murals.js`) |
| `banner { file, w, h }` | strip 0 (2048×256) for this stage; defaults to the skin's banner. The original INKWAVE strip comes back on the base skin |
| `bannerFaces [{ tag, n }]` | layout faces (block tag + outward normal) that show strip 0 under this skin |
| `lighting { day \| sunset \| <preset>: { … } }` | `environment.js` THEMES overrides. `day` = the stage's day preset (e.g. golden on Crossmarket), `sunset` = its dusk preset |
| `surfaces { <SURF name>: { tint } }` | block colour for every layout block on that stage surface |
| `paletteK { key: hex }` | the stage prop pack's local palette. A pack opts in with `H.stagePalette('<stage>', K)` (Tidewater, Crossmarket) |

- **Known limit:** prop-pack template geometry that a pack caches with baked colours keeps the colours it was first built
  with in that session. Switching skins mid-session can leave such parts on the old palette until a restart. Murals,
  banner, lighting and block tints always switch.
