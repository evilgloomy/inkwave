# Expansion Phase 1: concept art and design (review pack)

**Start here:** `expansion_review.png`. Section sheets are `sheet_1_concept_art.png` to `sheet_5_f2p.png`. The design docs are in `tools/expansion/`: `DESIGN.md` (F2P and login), `ACHIEVEMENTS.md`, `CODE_NOTES.md`, and the JSON data tables. The sheets are rebuilt from `_raw/` by `tools/expansion/make_*.py` (PIL only; fonts are Titan One and Rubik from `assets/fonts`).

## How the art was made
- **Generator:** the built-in image generator (free). Raw outputs are in `_raw/` (1280×720 for 16:9, 1024×768 for 4:3). Composites are made with PIL.
- **References:**
  - heroines: crops of `concepts/roster/r3b/_lineup/roster_lineup_8_heroines.png`, one per heroine;
  - stage moods: `<stage>-shiba-overview.png` screenshots of the branded maps;
  - badge style: `assets/brand/paw_splat_512.png`.
- **Style lock**, repeated in every character prompt: "flat 2D cel-shaded cartoon exactly in the style of the reference, clean even outlines, soft rounded shapes, same soft round face and proportions". Negatives: "no text, no squids, no coins".
- **Team colour:** outfit concepts paint the runtime team slot **light grey**, because ART_BIBLE CS slots are never baked. Weapon and stage art uses the example ink pairs (tangerine/cobalt, bubblegum/mint, lemon/grape).

## Self-check (faces vs the locked heroines)
| Piece | Result |
|---|---|
| keyart v1 | **Rejected.** Bluebell appeared twice (9 figures). |
| keyart v2 | Used. Exactly 8, all faces soft and round and on-model (Chloe's gold eyes and pink bow, Bluebell's mask, Dumpling's folded ears, Patch's calico split, Momo's markings, Mochi's cloud fur, Honey's ears, Pip's ears and star). |
| weapon_pointer_burst v1 | **Rejected.** Read as a realistic rifle, rainbow pellets. v2 is a toy pointer-dog launcher. |
| weapon_fetch v1 | **Rejected.** Heroine held a different prop than the side view. |
| weapon_suds_wand v1 | **Rejected.** Mochi blew rainbow paint from her mouth and held no wand. |
| outfits_honey v1 | **Rejected.** Cross emblem on the hoodie, bow missing. v2 has a life ring and her grey bow. |
| outfits_pip v1 | **Rejected.** Two star clips. v2 has one star, matching the locked model. |
| Accessory drift | Some outfits drop a signature accessory (Bluebell, Dumpling and Mochi bows) where a hat or hood takes its place. Production models should keep the bow where the head allows it. |
| Known filler | The stage mood paintings contain AI shop lettering ("TOWN HALL", "CAFE", nonsense words). That is mood only, not signage. Final signage comes from the existing shiba skin pack. |

## Prompts (verbatim cores; every character prompt also had the style lock above)
**Section 1: concept art**
- `keyart_v2`: Game key art, 16:9. EXACTLY EIGHT characters, each appearing only once, left to right: 1 Chloe (black cat, gold eyes, pink bow, cream cardigan, pink skirt) firing a pink paint blaster; 2 Bluebell (ragdoll, dark brown mask, blue eyes, frilly blouse, blue culottes) aiming a long charger; 3 Dumpling (grey tabby Scottish Fold, mustard overall shorts, striped socks) swinging a roller; 4 Patch (calico, denim jacket, mint tulle skirt) flicking a big brush; 5 Momo (Shiba, cream paw tee, dark grey skirt) jumping centre with a bucket splash; 6 Mochi (bichon, grey bow, powder-blue sailor romper) twin pistols; 7 Honey (golden retriever, green varsity, red plaid) paint umbrella; 8 Pip (fawn chihuahua, star clip, lilac knit dress) chunky blaster. Sunny seaside promenade with clock tower and cherry blossoms, arcs of orange and teal paint; calm cream sky top-left for a logo.
- `hero_banner`: 16:9, designed to crop to 3:1. Momo and Chloe back to back with toy blasters on the left; a huge orange and teal paint wave sweeping right with paw-shaped droplets; the right two thirds are clean cream for title text. The logo is composited by `make_keyart.py`.
- `stage_shiba_bay`, `stage_shibaos_market`, `stage_lockgate`: a painterly flat 2D cel mood painting matching the reference screenshot layout; desaturated environment (low saturation, per ART_BIBLE); fresh splashes of one ink pair showing two teams' turf; Shiba paw murals and pictogram signs; high angle view.

**Section 2: weapons.** Each was a three-panel sheet on cream with "absolutely no text": side view / heroine in hand / effect.
- Hydrant Hose (Honey): toy fire-hydrant sprayer, brass valve wheel, coiled hose, paw grip; continuous teal pressure beam.
- Zoomie Disc (Momo): wrist dog-bowl disc launcher with paw-print frisbees; disc ricochets off a brick wall, leaving splats at each bounce.
- Pointer Burst (Bluebell): chunky toy launcher shaped like a pointer dog stretching forward (snout barrel, ear fins, porthole sight, clear 3-pellet magazine); three cobalt pellets in a tight row.
- Fetch Launcher (Dumpling): shoulder tennis-ball tube with a hopper of fuzzy paint balls; dashed high arc, one bounce, paw-shaped splash.
- Squeaky Mallet (Patch): squeaky-toy hammer, sakura and mint head; ground slam ring shockwave.
- Suds Wand (Mochi): pistol-grip paint bottle with a paw-print bubble hoop; drifting teal bubbles, one popping.

**Section 3: skins.** 4:3, "the SAME character twice side by side, full body front view", muted neutral colours, team slot in plain light grey.
- Chloe: Drizzle Coat / Bakery Beret
- Bluebell: Library Knit / Moon Pyjamas
- Dumpling: Noodle Chef / Puffer Trek
- Patch: Garden Dungarees / Band Tee & Plaid
- Momo: Lantern Yukata / Track Day
- Mochi: Marshmallow Puffer / Ballet Studio
- Honey: Trail Scout / Beach Lifeguard
- Pip: Tiny Rockstar / Picnic Gingham

Stage skins: "Lantern Festival Night" (Shiba Bay re-themed with paper lanterns, stalls, fireworks, indigo sky) and "Snow Day" (ShibaOS Market with snow, icicles, a shiba snowman, a cocoa cart; mid-grey slush floor so the paint reads).

**Section 4: badges.** 8 images, each with "five cute game achievement icons in one single horizontal row, evenly spaced ... chunky sticker-style emblem, thick dark-brown outlines, flat cel colours (Shiba orange, cream, sakura, teal, charcoal), white sticker border, no circles, no text, no coins". The motifs per icon are in `tools/expansion/achievements.json` (`icon`). `make_achievements.py` auto-crops the motifs and frames them in a category-coloured brand ring.

## File map
```
keyart/        keyart_1600x900.png (+ _clean), hero_banner_2048x683.png, hero_banner_1920x1080.png, stage_mood_*_1600x900.png
weapons/       weapon_<name>_sheet.png x6, weapons_stat_proposal.png
skins/         outfits_lineup_16.png, outfits_<hero>.png x8, stage_skins.png, stageskin_*_1600x900.png
achievements/  achievement_badges_sheet.png, achievements_table.png, badges/ach_<id>.png x40
sheet_1..5_*.png, expansion_review.png, _raw/ (generator outputs incl. *_rejected)
```
