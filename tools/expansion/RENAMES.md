# Phase 2 renames (Splatoon-adjacent terms → original names)

The rename is automated by `tools/expansion/rename_terms.py`, which is idempotent and touches tracked `src/ docs/ styles/ server/src tools/botlab electron`. Gameplay numbers are unchanged; only names and ids changed.

## Player-facing names

| Old | New | Where |
|---|---|---|
| Splat Bomb (sub `bomb`) | **Bark Bomb** | SUBS.bomb.name, tips, blurbs, comments |
| Splat Bomb Barrage (special `barrage`) | **Bark Bomb Barrage** | SPECIALS.barrage.name / blurb |
| Bubble Blower (special `blower`) | **Foam Globes** | SPECIALS.blower.name, icons, comments |
| Ink Jet (special `jetpack`) | **Hover Pack** | SPECIALS.jetpack.name, HUD prompt "Hover Pack! Fire with LMB" |
| Crab Rig (special `crab`) | **Shell Walker** | SPECIALS.crab.name, comments |
| emote label "BOOYAH!" (already shown as "CHEER!") | CHEER! | unchanged label |
| package.json / README tagline "Splatoon-style" | "4v4 paint turf-war shooter" | metadata only. The README's "not affiliated with Nintendo" notice, the MIT licence and the credits are kept verbatim. |

## Internal ids (migration map)

| Kind | Old id | New id | Migration |
|---|---|---|---|
| special | `booyah` | `cheerorb` | `LEGACY_IDS.special` in src/config.js. It is applied by `legacyId()` on profile load (`inkwave.profile.special`), in the loadout setter, and in `session.js` `specialOf()` for lobby peers on older builds. |
| emote | `booyah` | `cheer` | `LEGACY_IDS.emote`, applied to incoming relay `emote` messages (session.js) |
| sound defs | `booyah_charge`, `booyah_cheer`, `booyah_throw`, `booyah_blast` | `cheerorb_*` | code-only (synth defs, no files) |
| icons | `ICONS.booyah`, emote icon `booyah` | `cheerorb` | code-only |

Network safety: specials travel on the wire as an **index** into `SPECIAL_ORDER` (netmatch.js, specials.js). The renamed id keeps its index, so mixed-version matches still agree. Ids `blower`, `jetpack`, `crab` and `bomb` are plain words and keep their ids; only their display names changed.

## Not renamed (flagged for a later pass, not in the approved list)
- **Twister Zooka**: the id `zooka` and the name echo "Trizooka".
- **Zipline**: the internal id `zipcaster` is a Splatoon 3 special name.
- **Tide Torpedo / Twirl Sprinkler**: "Torpedo" and "Sprinkler" are Splatoon sub names (generic words).
- **Kraken** internal id (shown as "Undertow").
- "squidkid" wording and squid forms in the legacy character system.
