# Achievements proposal (40)

Source of truth: `achievements.json`. Badges: `concepts/expansion/achievements/badges/ach_<id>.png`. Rewards are Treats (earn-only) or cosmetic unlocks. **New hook** = event/field that must be added (null = trackable today).

## First Steps

| id | Name | Condition | Reward | Tracked from | New hook |
|---|---|---|---|---|---|
| `fresh_paws` | Fresh Paws | Finish your first match. | 50 Treats | _judge()/_bossResults() result for the local player | - |
| `good_dog` | Good Dog! | Win your first match. | 100 Treats | _judge(): result.winner === local team | - |
| `first_splash` | First Splash | Splat an opponent. | 50 Treats | 'splatted' {attacker.isLocal} (actor.js:233) | - |
| `big_moment` | Big Moment | Use a special. | 50 Treats | 'special:use' {actor.isLocal} | - |
| `dressed_up` | Dressed Up | Change your heroine or outfit in the locker. | Sticker: Mirror Paw | profile style setter (main.js ~532-543) | emit('profile:style') from the style setter |

## Weapons

| id | Name | Condition | Reward | Tracked from | New hook |
|---|---|---|---|---|---|
| `toy_box` | Toy Box | Win a match with each of the 12 weapons. | 300 Treats + Title 'Toy Collector' | _judge() win + local actor.weaponId -> profile set | - |
| `eagle_eye` | Eagle Eye | 3 full-charge splats with the Glint Charger in one match. | 150 Treats | 'splatted' attacker.weaponId === 'charger' | add charge fraction to the charger shot so 'splatted' can carry {full:true} |
| `clean_cut` | Clean Cut | 10 heavy-slash splats with the Brine Cutlass. | 150 Treats | 'blade:hit' {heavy} followed by 'splatted' of the same victim | - |
| `full_draw` | Full Draw | Fully draw the Tideline Bow 200 times. | 150 Treats | 'bow:ring' {ring:2, actor.isLocal} (ring 2 = full draw) | - |
| `rain_check` | Rain Check | Block 2,000 damage with the Canopy Brolly canopy. | 150 Treats | canopy hp loss | emit('brolly:block', {actor, amount}) when the canopy absorbs damage |

## Heroines

| id | Name | Condition | Reward | Tracked from | New hook |
|---|---|---|---|---|---|
| `full_house` | Full House | Play a match as each of the 8 heroines. | 200 Treats + Badge frame 'Octet' | _judge() + profile.style.hero -> profile set | - |
| `best_friend` | Best Friend | Play 25 matches as the same heroine. | Heroine nameplate (per heroine) | _judge() + profile.style.hero counter | - |
| `fashionista` | Fashionista | Own 10 outfits. | 200 Treats | profile.inventory outfit count | profile.inventory (new, see DESIGN.md) |
| `cat_crew` | Cat Crew | Win 5 matches as a cat heroine. | Sticker: Whisker Wink | _judge() win + HERO_BY_ID[hero].kind === 'cat' | - |
| `dog_pack` | Dog Pack | Win 5 matches as a dog heroine. | Sticker: Happy Tail | _judge() win + HERO_BY_ID[hero].kind === 'dog' | - |

## Maps

| id | Name | Condition | Reward | Tracked from | New hook |
|---|---|---|---|---|---|
| `tourist` | Tourist | Play on all 10 Shiba stages. | 200 Treats + Title 'Tourist' | _judge() + current stage id -> profile set | pass stage id into the result object (main.js knows it; result does not) |
| `local_hero` | Local Hero | Win 10 matches on one stage. | Stage sticker (per stage) | as Tourist, per-stage win counter | same stage id field |
| `night_owl` | Night Owl | Win a match at dusk. | 100 Treats | _judge() win + main.time === 'dusk' | - |
| `wall_crawler` | Wall Crawler | Climb painted walls 300 times. | 100 Treats | 'actor:climb' {on:true, actor.isLocal} count (actor.js:730) | - |
| `home_turf` | Home Turf | Paint 100,000 turf points in total. | 300 Treats + Badge frame 'Painter' | profile.totalTurf (exists) | - |

## Modes

| id | Name | Condition | Reward | Tracked from | New hook |
|---|---|---|---|---|---|
| `turf_tactician` | Turf Tactician | Win 10 Turf matches. | 150 Treats | _judge() result.mode !== 'zones' and win | - |
| `zone_keeper` | Zone Keeper | Win a Zone Control match by knockout. | 150 Treats | 'zones:end' {reason:'knockout', winner: local team} (zones.js:274/367) | - |
| `overtime_hero` | Overtime Hero | Win a Zone Control match that went to overtime. | 150 Treats | 'zones:overtime' seen, then 'zones:end' winner = local team | - |
| `giant_tamer` | Giant Tamer | Defeat the boss. | 200 Treats + Title 'Giant Tamer' | 'boss:defeat' (boss.js:181) | - |
| `weak_spot` | Weak Spot | 20 weak-point hits in one boss fight. | 150 Treats | local actor.stats.weakHits at _bossResults() | - |

## Social & Match

| id | Name | Condition | Reward | Tracked from | New hook |
|---|---|---|---|---|---|
| `photo_finish` | Photo Finish | Win a PHOTO FINISH match (under 3% margin). | 100 Treats | MATCH_TAGS 'close' (menu-art.js) + win | - |
| `landslide` | Landslide | Win by 20% or more. | 100 Treats | MATCH_TAGS 'landslide' + win | - |
| `say_hi` | Say Hi! | Use 10 emotes. | Emote: Tail Wag | 'emote' {id === myId} | - |
| `squad_up` | Squad Up | Finish 5 online matches. | 150 Treats | _judge() while a net session is active | result.online flag (net session known in main.js) |
| `squad_hop` | Squad Hop | Super jump to a teammate 30 times. | Sticker: Hop Hop | 'superjump:land' {actor.isLocal} count (actor.js:831) | - |

## Mastery

| id | Name | Condition | Reward | Tracked from | New hook |
|---|---|---|---|---|---|
| `turf_king` | Turf Champion | Earn the Turf King award 10 times. | Title 'Turf Champion' | computeAwards() 'turf' for local player | - |
| `untouchable` | Untouchable | Win a match with 0 deaths. | 200 Treats | local actor.stats.deaths === 0 at _judge() | - |
| `top_dog` | Top Dog | Reach player level 20. | Badge frame 'Top Dog' | profile.level (exists) | - |
| `hot_streak` | Hot Streak | Win 5 matches in a row. | 250 Treats | _judge() win/lose sequence | profile.winStreak field |
| `paint_storm` | Paint Storm | 10 splats in a single match. | 200 Treats | local actor.stats.splats at _judge() | - |

## Secret

| id | Name | Condition | Reward | Tracked from | New hook |
|---|---|---|---|---|---|
| `doggy_paddle` | Doggy Paddle | Fall into the water 10 times. | Sticker: Life Ring | 'splatted' {victim.isLocal, cause:'water'} (actor.js:233) | - |
| `midnight_snack` | Midnight Snack | Finish a match between midnight and 4 am. | Sticker: Moon Biscuit | local clock at _judge() | - |
| `boop` | Boop! | Splat an opponent with a Sponge Mitts leap landing. | 100 Treats | 'mitts:land' then 'splatted' (attacker local) within 0.2 s | - |
| `clock_watcher` | Clock Watcher | Stand on top of the Shiba Bay clock tower. | Title 'Clock Watcher' | position check on tidewater | trigger volume on the tidewater clock tower top |
| `comeback_pup` | Comeback Pup | Win after trailing at the one-minute mark. | 200 Treats | 'match:oneminute' (match.js:210) + coverage snapshot, then win | snapshot coverage when 'match:oneminute' fires (paint.coverage() exists) |
