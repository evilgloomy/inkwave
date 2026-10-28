# SHIBA SPLASH: F2P and daily-login design (Phase 1 proposal)

Status: **design only**. No game code is changed by this document. The numbers are placeholders for review. Data tables live next to this file: `economy.json`, `achievements.json`, `weapons_proposal.json`, `skins_proposal.json`. Code findings are in `CODE_NOTES.md`.

## 0. Principles (store-policy compliance)

1. **Cosmetic-only monetisation.** Nothing sold changes gameplay. Weapons, subs, specials, stats, XP boosts and matchmaking advantages are never for sale. The 6 new weapons unlock for free through player level (section 7).
2. **No paid randomness.** There are no loot boxes, no gacha, no paid "mystery" items and no paid re-rolls. Every paid item is shown in full, at a fixed price, before purchase. The free daily "pick 1 of 3 stickers" reward shows all three choices up front: it is a choice, not a draw.
3. **No premium currency.** Real-money items are priced directly in local currency through the platform store. This avoids an obfuscated currency and the "leftover balance" problem.
4. **One soft currency: Treats.** It is earn-only. Treats cannot be bought, traded, gifted or cashed out, and have no real-world value. The icon is a dog biscuit (bone-shaped), **never a coin**.
5. **No crypto.** No tokens, NFTs, blockchain, wallets or coin symbols anywhere: art, UI or copy.
6. **Kid-friendly.** The art style skews young. Provide parental spending limits, purchase confirmation with platform authentication, no countdown pressure on paid items ("offer ends in 00:59" banners are banned), and no ads in matches.
7. **The existing modes' gameplay is unchanged.** All rewards are applied outside matches (results screen, menus).

## 1. Currency: Treats

| Property | Value |
|---|---|
| Name / icon | **Treats**, a cream dog-biscuit icon in the brand palette |
| Earned from | matches, daily and weekly challenges, login calendars, achievements, the free pass track |
| Spent on | store rotation cosmetics: stickers, titles, badge frames, emotes, weapon wraps, outfits |
| Not for sale | there is no Treats pack SKU, ever |
| Wallet cap | 30,000 (it stops hoarding-driven inflation; the UI shows "wallet full" and earnings pause). Placeholder. |

## 2. Login calendars

There are two calendars and both are claimed from the main menu. **A missed day never resets progress.** The 7-day loop pauses until the next claim. The 28-day calendar counts days logged in during the month, not consecutive days. A claim is allowed once per local calendar day. Offline clock-tamper rules are in section 8.

### 2a. 7-day loop (repeats weekly)

| Day | Reward |
|---|---|
| 1 | 50 Treats |
| 2 | Sticker (weekly rotation) |
| 3 | 75 Treats |
| 4 | Pass XP +1,000 |
| 5 | 100 Treats |
| 6 | Badge frame tint (weekly) |
| 7 | 250 Treats + pick 1 of 3 **shown** stickers |

Week total: 475 Treats, 1,000 pass XP, 2–3 cosmetics.

### 2b. 28-day monthly calendar (cumulative days in the month)

| Day | Reward | Day | Reward |
|---|---|---|---|
| 1 | 25 Treats | 15 | 50 Treats |
| 2 | Sticker: Paw Hello | 16 | Sticker: Splash Cat |
| 3 | 25 Treats | 17 | 25 Treats |
| 4 | Pass XP +500 | 18 | Pass XP +500 |
| 5 | 50 Treats | 19 | 50 Treats |
| 6 | Sticker: Sleepy Shiba | 20 | Sticker: Tail Wag |
| **7** | **Badge frame of the month** | **21** | **Emote of the month** |
| 8 | 25 Treats | 22 | 50 Treats |
| 9 | Pass XP +500 | 23 | Pass XP +500 |
| 10 | 50 Treats | 24 | 50 Treats |
| 11 | Sticker: Bone Toss | 25 | Sticker: Sakura Paw |
| 12 | 25 Treats | 26 | 75 Treats |
| 13 | Pass XP +500 | 27 | Pass XP +1,000 |
| **14** | **Title of the month** | **28** | **Outfit of the month** (one heroine, rotating) |

The month has 28 slots, so players who miss 2–3 days in a 30/31-day month still finish.

## 3. Daily and weekly challenges

Challenges are drawn from a pool by a **date seed** (hash of `YYYY-MM-DD`, or ISO week for weeklies). Everyone gets the same set, and it works offline. Each player gets 1 free reroll per day. Every challenge can be completed in any mode, including bot matches at half value, so no one is forced into online play.

**Daily (3 per day, 50 Treats + 300 pass XP each)**

| Pool id | Challenge | Tracked from |
|---|---|---|
| d_turf | Paint 3,000 turf points | `turf` event / actor.stats.turf |
| d_splat | Splat 6 opponents | `splatted` |
| d_win | Win 2 matches | `_judge()` |
| d_special | Use 4 specials | `special:use` |
| d_hero_cat / d_hero_dog | Finish 2 matches as a cat / dog heroine | `_judge()` + style.hero |
| d_zones | Play 2 Zone Control matches | result.mode |
| d_jump | Super jump 3 times | `superjump:land` |
| d_sub | Use your sub 10 times | `sub:use` |
| d_class | Finish 2 matches with a Roller/Brush (rotating class) | actor.weaponId |
| d_boss | Deal 3,000 damage to the boss | actor.stats.bossDmg |

**Weekly (3 per week, 250 Treats + 1,500 pass XP each)**

| Pool id | Challenge |
|---|---|
| w_win | Win 10 matches |
| w_turf | Paint 30,000 turf points |
| w_daily | Complete 10 daily challenges |
| w_heroes | Finish a match with 4 different heroines |
| w_weapons | Finish a match with 5 different weapons |
| w_stage | Play on 6 different stages |

## 4. Season pass ("Paw Pass")

| Item | Value |
|---|---|
| Length | 8 weeks |
| Tiers | 50, at 3,000 pass XP each (150,000 total) |
| Pass XP sources | matches (win 300 / loss 150), first win of the day 500, dailies 300, weeklies 1,500, login calendars |
| Expected | **casual (30 min/day) reaches tier 50 in about 6 weeks; a 3-days-a-week player reaches about tier 30** |
| Free track | 20 rewards: 2,000 Treats total, 2 outfits, 6 stickers, 3 titles, 2 frames, 1 emote, 1 weapon wrap, the season stage skin "preview" badge |
| Premium track | 30 rewards: 8 themed outfits (one per heroine), 6 weapon wraps, 4 emotes, 4 badge frames, 8 stickers/titles. **No Treats and no gameplay items on the premium track.** |
| Late buyers | buying premium mid-season unlocks every premium reward already passed |
| Missed seasons | premium outfits return to the paid store as bundles after 2 seasons (no permanent FOMO) |

Season themes (pairing with the stage skin concepts):
- S1 **Lantern Festival**: Lantern Festival Night stage skin, yukata and festival outfits.
- S2 **Snow Day**: Snow Day stage skin, puffer and knit outfits.

Stage skins are a personal visual setting (`settings.stageSkin`) and do not change layouts. They are **free for everyone** once a season starts, so no one ever sees a "paid map".

## 5. Store (cosmetic only)

**Treats store.** It rotates daily from a date seed: 4 daily slots plus 2 weekly featured slots. Everything is previewed on the locker pedestal (showcase.js) before buying.

| Item | Treats |
|---|---|
| Sticker | 300 |
| Title | 600 |
| Badge frame | 1,000 |
| Emote | 1,200 |
| Weapon wrap (paint pattern on a weapon, team slots untouched) | 1,500 |
| Outfit | 2,000 |
| Deluxe outfit | 3,500 |

**Paid store (placeholder tiers; final prices per platform price grid / region)**

| SKU | Placeholder price | Contents |
|---|---|---|
| Starter Supporter pack | US$1.99 | Title "Supporter", supporter frame, 2 stickers (once per account) |
| Outfit pair bundle | US$3.99 | One heroine's 2 themed outfits + sticker |
| Paw Pass (premium track) | US$4.99 | Section 4 |
| Paw Pass + 10 tiers | US$9.99 | Same pass, starts at tier 11 (cosmetic track only) |
| Season wardrobe | US$14.99 | 8 themed outfits + frame; items already owned are deducted from the price |

There are no consumables, no paid boosts and no paid currency.

## 6. Anti-grind economy

| Rule | Value / reason |
|---|---|
| Daily soft cap | full Treats for the first 15 matches per day, 50% for matches 16–30, then 0 Treats (XP and pass XP continue). This stops 10-hour farming from out-pacing normal play. |
| Bot / practice matches | 50% Treats and pass XP; they count toward the same daily cap |
| AFK guard | turf < 300 **and** no damage dealt means no reward |
| Duplicates | impossible: there is no randomness. The "pick 1 of 3" choice only offers stickers you don't own |
| Wallet cap | 30,000 Treats |
| Catch-up | the 28-day calendar is cumulative; missed weeklies roll over once |

| Player | Treats / day | Days per 2,000-Treat outfit |
|---|---|---|
| Casual (~30 min, 6 matches, 50% wins, 3 dailies, login) | ~588 | ~3.4 |
| Regular (~60 min, 12 matches) | ~858 | ~2.3 |
| Grinder (~3 h, 36 matches) | ~1,330 (capped) | ~1.5 |

A grinder plays 6× as long as a casual player but earns only about 2.3× as much. All 40 achievements together pay a one-off 4,350 Treats.

## 7. Unlock pacing (free; uses the existing `PROGRESSION.xpForLevel`)

| Level | Unlock |
|---|---|
| 1 | all 12 existing weapons (unchanged: nothing existing becomes locked) |
| 4 | Pointer Burst |
| 6 | Hydrant Hose |
| 8 | Zoomie Disc |
| 10 | Fetch Launcher |
| 12 | Squeaky Mallet |
| 14 | Suds Wand |

Online lobbies allow every weapon to everyone regardless of level, so there is no competitive gate.

## 8. Offline vs online

| Feature | Desktop offline (Electron, no server) | Needs online services |
|---|---|---|
| Profile, XP, level, weapon unlocks | yes (localStorage, existing) | optional cloud save |
| Achievements | yes (event-bus tracker) | platform achievements (Steam etc.) mirror them |
| Login calendars | yes, **local clock with tamper guard**: store `lastSeen` (monotonic max); if the clock moves back more than 1 h, claims freeze until real time passes `lastSeen`; max 1 claim per day; a claim needs at least 1 match or 5 min of play that day | server time removes the guard entirely |
| Daily / weekly challenges | yes (date-seeded pool, bundled) | live-tuned pools |
| Treats earning, Treats store | yes (seeded rotation bundled in build) | live rotation, featured items |
| Free pass track | yes (season dates bundled; offline progress) | season content drops |
| Paid items / premium pass | **no**: purchase needs the platform store (Steam microtransactions, Microsoft Store, mobile IAP) and server-side receipt validation | yes |
| Owned paid items while offline | yes: a signed entitlement cache, re-verified when online | |
| Cross-device sync, leaderboards, gifting, live events | no | yes |

Offline-earned Treats stay local unless cloud save is enabled. Online purchases never depend on them.

## 9. Save data (append-only, no change to existing keys)

`DEFAULT_PROFILE` and `inkwave.profile` stay untouched. Add **one** new key, `inkwave.progress`:

```json
{
  "v": 1,
  "treats": 0,
  "inventory": { "outfits": ["chloe:2"], "stickers": [], "titles": [], "frames": [], "emotes": [], "wraps": [] },
  "equipped": { "title": null, "frame": null, "sticker": null, "wraps": {} },
  "login": { "lastClaimDay": "2026-10-27", "loop7": 0, "month": { "id": "2026-10", "days": 0 } },
  "challenges": { "day": "2026-10-27", "daily": [], "rerolled": false, "week": "2026-W44", "weekly": [] },
  "pass": { "season": 1, "xp": 0, "premium": false, "claimedFree": [], "claimedPremium": [] },
  "achievements": { "fresh_paws": { "p": 0, "done": false } },
  "stats": { "winStreak": 0, "heroMatches": {}, "weaponWins": {}, "stagesPlayed": {} },
  "dayLog": { "date": "2026-10-27", "matches": 0 },
  "lastSeen": 0
}
```

Ids are strings and append-only, like heroine and style ids. Outfit ownership uses `hero:outfitIndex`, matching `heroOutfit` in `style`. The heroines' original outfits (index 0, and Chloe's index 1) are always owned.

## 10. New game events needed (from achievements and challenges)

- `profile:style`: emitted from the style setter in main.js.
- `splatted` carries the charger `full` flag (charge fraction).
- `brolly:block {actor, amount}`.
- The match result gets `stage` and `online` fields.
- Coverage is snapshotted when `match:oneminute` fires.
- A trigger volume on the tidewater clock-tower top.
- `profile.winStreak` (lives in `inkwave.progress.stats`).

Everything else hooks onto existing events. See `ACHIEVEMENTS.md`.
