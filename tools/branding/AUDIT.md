# SHIBA SPLASH branding audit — 2026-10-27 (before any branding change)

Branch `feat/shiba-splash` (off `feat/heroines-hifi` @ cda53f1). Method: the game run headless (xvfb + Chrome,
`--use-angle=swiftshader --enable-unsafe-swiftshader`, see `tools/chrome.mjs` `CHROME_EXTRA_ARGS`) on the dev server,
every stage booted with `?map=<id>&skin=base&autostart&autopilot&devstage` (`tools/branding/shots.mjs`: overview,
both spawns, each mural slot close-up; every 4xx / failed request and console error logged) and every menu screen
captured (`tools/branding/menus.mjs`). Plus a source grep for player-facing names and upstream art.
Before-screenshots: `/workspace/scratch/brand/before/` (selection copied to `concepts/branding/before/`).

## 1. Missing assets / 404s / console asset errors
| Where | Finding |
|---|---|
| all 10 stages + menus | **No missing texture, model, font or audio file.** The only 404 on every boot is the dev-only GPU beacon `/__inkwave_error/gpu…` (tools/serve.py telemetry, not an asset). No `[inkwave] skin image failed` / `skin theme missing`. |
| `cargo` | online-only stage; offline `?map=cargo` boot is slow/gated — covered by the code audit below. |
So "missing assets" in practice = **placeholder / upstream art that is still on screen**, listed below.

## 2. Player-facing "INKWAVE" (product name) — must become SHIBA SPLASH
| File | What |
|---|---|
| `index.html` | `<title>INKWAVE — Turf Riot</title>`, meta description, squid SVG favicon |
| `src/config.js` | `GAME_TITLE = 'INKWAVE'`, `GAME_SUBTITLE = 'Turf Riot'` → loading, title, main-menu, credits logos (`logoMarkup`, code-drawn letters) |
| `src/ui/menus.js` | "QUIT INKWAVE?", "The INKWAVE servers didn't answer", credits header "…behind INKWAVE" |
| `src/core/touch.js` | "INKWAVE is played in landscape." |
| `electron/main.cjs` | window title `'INKWAVE'`; window icon `build/icon.png` (not packaged → no icon at runtime) |
| `package.json` | `productName`, `build.productName`, NSIS `shortcutName`, Linux desktop `Name`; no Windows `.ico`, no installer icon |
| `build/icon.png` | 512 px orange **squid on navy** (upstream INKWAVE icon) |
| `src/world/murals.js` `drawBanner` | strip 0 "INKWAVE / TURF RIOT • TIDEWATER PLAZA" + squid — on the spawn / back walls of **every** stage without a skin banner (8 of 10) |
| `src/world/props-marina-vessels.js` 462, 1637, 1898, 1902 | "INKWAVE" painted on boat hulls / cabins (halyard, kelpline, harbour marinas) |
| `src/world/props.js` 945 | drain cover ring text "INKWAVE HARBOR · SEWER" |
| `src/game/lobbySet-tex.js` 168 | lobby shutter graffiti "INKWAVE" (online lobby) |
Kept on purpose: credits "Original game — INKWAVE by Jayden Davis · MIT License", code comments, internal ids
(`inkwave.*` localStorage keys, appId `local.inkwave.game`, `executableName`, `__inkwave`).

## 3. Upstream / squid-themed art still shown (not Shiba-branded, some Splatoon-adjacent)
| Where | What |
|---|---|
| `assets/news/lobby.webp` | What's-New card: squid-kid look-alike characters, "INK & SKATE", squid neon — **replace** |
| `assets/news/boss.webp` | What's-New boss card: "…WAVE" (INKWAVE) banner in the background — **replace** |
| `murals.js` strips 1–3 | teal chevrons, "TIDE SNACKS" kiosk with squid ice-cream, "MARLIN LINES ~ SEA FREIGHT" tentacle logo (containers, kiosks on 8 stages) |
| `murals.js` kit `squid()` | squid icon used by stage murals (tidewater, lockgate, saltpan, terraces) |
| `props.js` `squidPath`/`miniSquid` | squid mascot on team banners (emblem roundel), "LOST SQUID" poster, "INK THE TOWN … SAME SQUIDS" poster, drain cover, neon sign variant 0 |
| `props.js` 864/873 | "SQUID DOGS" food cart + chalk menu "SQUID DOG" |
| `stages/lockgate/murals.js` | mural 6 "SQUIDLEY'S INKS" brick advert |
| `lobbySet-tex.js` | "squidz" tag, "iNK·crew" signature |
| menus (loading / title / credits) | code-drawn INKWAVE ink-splat logo, generic blob background |
| results screen | generic splat behind VICTORY |
| spawn pads | already a paw emblem (decor.js) — keep, add team paw-splat |

## 4. Maps — branding coverage (base skin = what players get by default today)
Default `settings.stageSkin = 'base'`; the Shiba skin exists but covers only **tidewater** + **crossmarket** and is opt-in.
| Stage | Mural slots on boxes | Branded today? |
|---|---|---|
| tidewater | 4 5 7 8 11 | Shiba skin only (opt-in) |
| crossmarket | 4 5 6 | Shiba skin only (opt-in) |
| kelpline | (strip murals only) | no — INKWAVE banner, squid strips, INKWAVE boats |
| halyard | 4 5 6 (ferry deck / cabins) | no — "HALYARD" ferry livery, INKWAVE boats, INKWAVE banner |
| saltpan | 6 7 (+4 5 on props) | no |
| lockgate | 5 6 7 (+4 narrowboat) | no — "SQUIDLEY'S INKS" advert |
| terraces | 5 6 9 10 (+4 7) | no |
| harbour | 4–9 (bus / tram liveries) + sign boards (signArt) | no — upstream fascia signs, INKWAVE banner |
| rainline | 4 5 6 + sign boards | no — upstream neon / holo signs |
| cargo | 7 9 10 11 | no — containers "MARLIN LINES" |

## 5. Content checks
No cannabis or crypto content (no coins / tokens / crypto symbols) in source, assets or the packaged asar (checked
2026-10-27 build). Inkwave MIT notice present in credits + LICENSE.txt.

## 6. Plan (this branch)
1. Rename player-facing product → **SHIBA SPLASH** (subtitle "by Shiba Inu Company"); image logo, 1024 app icon,
   favicon, Windows .ico + installer icons; keep saves (Electron userData stays in the old INKWAVE folder).
2. Replace the upstream art above (news cards, strips, squid icons → paw / shiba head, SQUID DOGS → SHIBA DOGS …).
3. Shiba skin on **all 10 stages** and made the default (existing installs migrate once; "Classic" stays selectable).
4. Extras: loading key art, menu pattern background, results banner, team paw-splat on spawn pads.
