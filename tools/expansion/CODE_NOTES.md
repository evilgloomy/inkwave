# Code findings for the expansion design (read-only pass, feat/shiba-expansion)

## Weapons: `src/config.js`
- `WEAPONS[id]` (line ~106) has `{ id, name, kind, class, blurb, stats:{range,damage,rate,mobility,paint} (0–1), fireInterval, damage, inkPerShot, range, moveSpeedFiring, special, specialCost, sub, ...kind-specific }`.
- `WEAPON_ORDER` lists 12: shooter, twins, brolly, blaster, spinner, charger, bow, roller, brush, blade, mitts, bucket. Retired ids map through `WEAPON_SUCCESSOR`.
- Behaviour per kind is in `src/game/weapons.js` plus `src/game/kits/*.js`. A new weapon needs a new `kind` handler; stats alone are not enough.
- `SUB_ORDER` has 15 subs and `SPECIALS` has 19. No default weapon uses the subs torpedo, scan or beacon, or the specials storm, wail, barrage or booyah. The proposals use them.
- Balance anchors: `PLAYER.hp` 100, runSpeed 6.0, swimSpeed 11.8, inkMax 100, respawn 5.5 s. Spritzer 36 dmg / 0.1 s / 12.5 m. Charger 40–160 / 27 m.
- Naming hygiene: these existing names sit close to well-known Splatoon terms and should be renamed before launch: **Splat Bomb** (+ "Splat Bomb Barrage"), **Bubble Blower**, **Ink Jet**, **Crab Rig**, and **Booyah** (internal id only).

## Cosmetics
- Heroines are in `src/game/heroines.js`. `HEROINES[i].outfits` is a names array; `style.hero` and `style.heroOutfit` (an index) travel inside `style`, so profiles and the network roster carry them with no new message. Append-only. Today Chloe has 2 outfits and everyone else has 1. A new outfit means appending a name and building the hi-fi model per `heroine-hifi.js` / `heroine-mats.js`.
- Legacy squid-kid look is in `src/game/character-style.js`: SKIN_TONES, OUTFITS (10), IRIS, HAIR_STYLE_NAMES, HATS, BROWS, PRESETS, all index-based and append-only. The locker UI is `src/ui/menus.js` (~1548–1606) and the pedestal preview is `src/game/showcase.js` `setStyle()`.
- Stage skins are in `src/world/skins.js`. `SKINS = { base, shiba }`, chosen by `settings.stageSkin` or `?skin=`. Each covered stage has `assets/skins/<skin>/<stage>/stage-theme.json` (displayName, blurb, lighting{day,sunset}, scenery, surfaces, paletteK, murals, banner, signs). Visual only.
- Team colours are applied at runtime (ART_BIBLE CS slots). Never bake them into outfits, which is why the concept art uses grey for them.

## Save and progression
- `src/main.js`: `DEFAULT_PROFILE = { name, level, xp, wins, matches, totalTurf, weapon, style }` is stored under `inkwave.profile`. Other keys are `inkwave.settings` and `inkwave.news`. There is no currency, inventory, unlock or achievement data yet.
- `PROGRESSION` (config.js) defines `xpForLevel(l) = 800 + 350*l`, win 1200, lose 500, 1 XP per turf point, 40 per splat. Zones scale turf by 0.6 and give 300 for a knockout. XP is applied in `main.js` `_judge()` and `_bossResults()` (~1140–1215).
- Per-actor `actor.stats` has turf, splats, deaths, specials, bossDmg, bossKill, weakHits and zoneTurf. Actors expose `isLocal`, `isBot` and `weaponId`.
- Results-screen awards: `src/ui/menu-art.js` `computeAwards()` (turf, inker, splats, untouchable, survivor, pure, mvp) and `MATCH_TAGS` (close < 3%, landslide ≥ 20%).

## Event bus (useful for the trackers)
`splatted {victim, attacker, cause}` (actor.js:233; cause 'weapon' | 'water'), `turf {actor, area}`, `special:use {actor,id}`, `sub:use {actor,kind}`, `superjump:land`, `actor:climb {on}`, `actor:cheer` (Cheer Orb only), `emote {id,name}` (net), `bow:ring {ring:1|2}` (charge level, not hit ring), `blade:hit {heavy}`, `mitts:land`, `brolly:break/launch`, `tracer:hit`, `zones:overtime`, `zones:end {winner,reason:'knockout'|...}`, `boss:defeat`, `match:state`, `match:oneminute`.
