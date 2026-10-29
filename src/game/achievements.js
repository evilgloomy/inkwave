// Shiba expansion achievements (Phase 2, step 3): the 40 from tools/expansion/achievements.json, tracked offline from
// the game's event bus and saved in `inkwave.progress` (progress.js). Each unlock pays its reward once (Treats and/or
// a cosmetic) and emits 'achievement:unlock' for the toast (ui/rewards.js).
//
// Hooks listened to (core/ctx.js bus): splatted · special:use · bow:ring · brolly:block · actor:climb · superjump:land ·
// blade:hit · mitts:land · weapon:fire (charger charge) · player:emote · profile:style · zones:overtime · zones:end · boss:defeat ·
// match:state · match:oneminute · match:results (main.js _judge/_bossResults) · progress:tick (main loop, 4 Hz).
import { on as onRaw, emit, G } from '../core/ctx.js';
// listeners on gameplay events must never throw into the game: log and carry on
const on = (name, fn) => onRaw(name, (p) => { try { fn(p || {}); } catch (e) { console.warn('[achievements]', name, e); } });
import { WEAPON_ORDER } from '../config.js';
import { HEROINES, HERO_BY_ID } from './heroines.js';
import { Progress } from './progress.js';

const T = (n) => ({ treats: n });
const STAGE_IDS = ['tidewater', 'kelpline', 'halyard', 'saltpan', 'crossmarket', 'lockgate', 'terraces', 'harbour', 'rainline', 'cargo'];

// goal: the number shown as "p / goal" on the badge card. reward.items: [kind, id, label] ('*' ids are per heroine / stage)
export const ACHIEVEMENTS = [
  // ---- first steps
  { id: 'fresh_paws', cat: 'first', name: 'Fresh Paws', desc: 'Finish your first match.', goal: 1, reward: T(50) },
  { id: 'good_dog', cat: 'first', name: 'Good Dog!', desc: 'Win your first match.', goal: 1, reward: T(100) },
  { id: 'first_splash', cat: 'first', name: 'First Splash', desc: 'Splat an opponent.', goal: 1, reward: T(50) },
  { id: 'big_moment', cat: 'first', name: 'Big Moment', desc: 'Use a special.', goal: 1, reward: T(50) },
  { id: 'dressed_up', cat: 'first', name: 'Dressed Up', desc: 'Change your heroine or outfit in the locker.', goal: 1, reward: { items: [['stickers', 'mirror_paw', 'Sticker: Mirror Paw']] } },
  // ---- weapons
  { id: 'toy_box', cat: 'weapons', name: 'Toy Box', desc: `Win a match with each of the ${WEAPON_ORDER.length} weapons.`, goal: WEAPON_ORDER.length, reward: { treats: 300, items: [['titles', 'toy_collector', "Title: Toy Collector"]] } },
  { id: 'eagle_eye', cat: 'weapons', name: 'Eagle Eye', desc: '3 full-charge splats with the Glint Charger in one match.', goal: 3, reward: T(150), perMatch: true },
  { id: 'clean_cut', cat: 'weapons', name: 'Clean Cut', desc: '10 heavy-slash splats with the Brine Cutlass.', goal: 10, reward: T(150) },
  { id: 'full_draw', cat: 'weapons', name: 'Full Draw', desc: 'Fully draw the Tideline Bow 200 times.', goal: 200, reward: T(150) },
  { id: 'rain_check', cat: 'weapons', name: 'Rain Check', desc: 'Block 2,000 damage with the Canopy Brolly canopy.', goal: 2000, reward: T(150) },
  // ---- heroines
  { id: 'full_house', cat: 'heroines', name: 'Full House', desc: 'Play a match as each of the 8 heroines.', goal: 8, reward: { treats: 200, items: [['frames', 'octet', "Badge frame: Octet"]] } },
  { id: 'best_friend', cat: 'heroines', name: 'Best Friend', desc: 'Play 25 matches as the same heroine.', goal: 25, reward: { items: [['frames', 'nameplate_*', 'Heroine nameplate']] } },
  { id: 'fashionista', cat: 'heroines', name: 'Fashionista', desc: 'Own 10 outfits.', goal: 10, reward: T(200) },
  { id: 'cat_crew', cat: 'heroines', name: 'Cat Crew', desc: 'Win 5 matches as a cat heroine.', goal: 5, reward: { items: [['stickers', 'whisker_wink', 'Sticker: Whisker Wink']] } },
  { id: 'dog_pack', cat: 'heroines', name: 'Dog Pack', desc: 'Win 5 matches as a dog heroine.', goal: 5, reward: { items: [['stickers', 'happy_tail', 'Sticker: Happy Tail']] } },
  // ---- stages
  { id: 'tourist', cat: 'maps', name: 'Tourist', desc: 'Play on all 10 Shiba stages.', goal: 10, reward: { treats: 200, items: [['titles', 'tourist', 'Title: Tourist']] } },
  { id: 'local_hero', cat: 'maps', name: 'Local Hero', desc: 'Win 10 matches on one stage.', goal: 10, reward: { items: [['stickers', 'stage_*', 'Stage sticker']] } },
  { id: 'night_owl', cat: 'maps', name: 'Night Owl', desc: 'Win a match at dusk.', goal: 1, reward: T(100) },
  { id: 'wall_crawler', cat: 'maps', name: 'Wall Crawler', desc: 'Climb painted walls 300 times.', goal: 300, reward: T(100) },
  { id: 'home_turf', cat: 'maps', name: 'Home Turf', desc: 'Paint 100,000 turf points in total.', goal: 100000, reward: { treats: 300, items: [['frames', 'painter', 'Badge frame: Painter']] } },
  // ---- modes
  { id: 'turf_tactician', cat: 'modes', name: 'Turf Tactician', desc: 'Win 10 Turf matches.', goal: 10, reward: T(150) },
  { id: 'zone_keeper', cat: 'modes', name: 'Zone Keeper', desc: 'Win a Zone Control match by knockout.', goal: 1, reward: T(150) },
  { id: 'overtime_hero', cat: 'modes', name: 'Overtime Hero', desc: 'Win a Zone Control match that went to overtime.', goal: 1, reward: T(150) },
  { id: 'giant_tamer', cat: 'modes', name: 'Giant Tamer', desc: 'Defeat the boss.', goal: 1, reward: { treats: 200, items: [['titles', 'giant_tamer', 'Title: Giant Tamer']] } },
  { id: 'weak_spot', cat: 'modes', name: 'Weak Spot', desc: '20 weak-point hits in one boss fight.', goal: 20, reward: T(150), perMatch: true },
  // ---- social
  { id: 'photo_finish', cat: 'social', name: 'Photo Finish', desc: 'Win a PHOTO FINISH match (under 3% margin).', goal: 1, reward: T(100) },
  { id: 'landslide', cat: 'social', name: 'Landslide', desc: 'Win by 20% or more.', goal: 1, reward: T(100) },
  { id: 'say_hi', cat: 'social', name: 'Say Hi!', desc: 'Use 10 emotes.', goal: 10, reward: { items: [['emotes', 'tail_wag', 'Emote: Tail Wag']] } },
  { id: 'squad_up', cat: 'social', name: 'Squad Up', desc: 'Finish 5 online matches.', goal: 5, reward: T(150) },
  { id: 'squad_hop', cat: 'social', name: 'Squad Hop', desc: 'Super jump to a teammate 30 times.', goal: 30, reward: { items: [['stickers', 'hop_hop', 'Sticker: Hop Hop']] } },
  // ---- mastery
  { id: 'turf_king', cat: 'mastery', name: 'Turf Champion', desc: 'Earn the Turf King award 10 times.', goal: 10, reward: { items: [['titles', 'turf_champion', 'Title: Turf Champion']] } },
  { id: 'untouchable', cat: 'mastery', name: 'Untouchable', desc: 'Win a match with 0 deaths.', goal: 1, reward: T(200) },
  { id: 'top_dog', cat: 'mastery', name: 'Top Dog', desc: 'Reach player level 20.', goal: 20, reward: { items: [['frames', 'top_dog', 'Badge frame: Top Dog']] } },
  { id: 'hot_streak', cat: 'mastery', name: 'Hot Streak', desc: 'Win 5 matches in a row.', goal: 5, reward: T(250) },
  { id: 'paint_storm', cat: 'mastery', name: 'Paint Storm', desc: '10 splats in a single match.', goal: 10, reward: T(200), perMatch: true },
  // ---- secret (hidden until unlocked)
  { id: 'doggy_paddle', cat: 'secret', name: 'Doggy Paddle', desc: 'Fall into the water 10 times.', goal: 10, reward: { items: [['stickers', 'life_ring', 'Sticker: Life Ring']] }, secret: true },
  { id: 'midnight_snack', cat: 'secret', name: 'Midnight Snack', desc: 'Finish a match between midnight and 4 am.', goal: 1, reward: { items: [['stickers', 'moon_biscuit', 'Sticker: Moon Biscuit']] }, secret: true },
  { id: 'boop', cat: 'secret', name: 'Boop!', desc: 'Splat an opponent with a Sponge Mitts leap landing.', goal: 1, reward: T(100), secret: true },
  { id: 'clock_watcher', cat: 'secret', name: 'Clock Watcher', desc: 'Stand on top of the Shiba Bay clock tower.', goal: 1, reward: { items: [['titles', 'clock_watcher', 'Title: Clock Watcher']] }, secret: true },
  { id: 'comeback_pup', cat: 'secret', name: 'Comeback Pup', desc: 'Win after trailing at the one-minute mark.', goal: 1, reward: T(200), secret: true },
];
export const ACH_BY_ID = Object.fromEntries(ACHIEVEMENTS.map((a) => [a.id, a]));
export const ACH_CATS = [['first', 'FIRST STEPS'], ['weapons', 'WEAPONS'], ['heroines', 'HEROINES'], ['maps', 'STAGES'], ['modes', 'MODES'], ['social', 'SOCIAL'], ['mastery', 'MASTERY'], ['secret', 'SECRET']];
export const badgeUrl = (id) => `assets/ui/badges/ach_${id}.png`;

/** the label of a reward ("+150 Treats · Title: Tourist") */
export function rewardLabel(def) {
  const r = def.reward || {}, out = [];
  if (r.treats) out.push(`+${r.treats} Treats`);
  for (const [, , label] of r.items || []) out.push(label);
  return out.join(' · ');
}

const rec = (id) => { const A = Progress.data.achievements; return A[id] || (A[id] = { p: 0, done: false, at: 0 }); };
export const achState = (id) => Progress.data.achievements[id] || { p: 0, done: false, at: 0 };
export const achDoneCount = () => ACHIEVEMENTS.filter((a) => achState(a.id).done).length;

function unlock(def, ctx = {}) {
  const r = rec(def.id);
  if (r.done) return false;
  r.done = true; r.at = Progress.now(); r.p = Math.max(r.p, def.goal);
  const got = { treats: 0, items: [] };
  const rw = def.reward || {};
  for (const [kind, id0, label] of rw.items || []) {
    const id = id0.endsWith('*') ? id0.slice(0, -1) + (ctx.per || 'any') : id0;
    if (Progress.grant(kind, id)) got.items.push({ kind, id, label: ctx.perLabel ? `${label} (${ctx.perLabel})` : label });
  }
  Progress.save();
  if (rw.treats) got.treats = Progress.addTreats(rw.treats, 'achievement:' + def.id);
  emit('achievement:unlock', { def, got, badge: badgeUrl(def.id) });
  return true;
}
/** set progress to max(p, value); unlock at the goal */
function setP(id, value, ctx) {
  const def = ACH_BY_ID[id]; if (!def) return;
  const r = rec(id);
  if (r.done) return;
  if (value > r.p) { r.p = Math.min(value, def.goal); Progress.save(); }
  if (value >= def.goal) unlock(def, ctx);
}
const add = (id, n = 1, ctx) => setP(id, achState(id).p + n, ctx);

// ------------------------------------------------------------------------------------------ per-match scratch
const M = { charger: 0, mittsT: -9, mittsActor: null, heavy: new Map(), overtime: false, trailing: false, towerT: 0 };
const now = () => (G.time ?? performance.now() / 1000);
const isMe = (a) => !!(a && a.isLocal && !a.isBot && !a.remote);
const inMatch = () => { const m = G.match || globalThis.__inkwave?.match; return !!(m && !m.attract && !m.practice); };

let installed = false;
export function installAchievements() {
  if (installed) return; installed = true;
  on('match:state', ({ state }) => {
    if (state === 'intro' || state === 'countdown' || state === 'playing') {
      if (state !== 'playing' || M._fresh !== true) { M.charger = 0; M.heavy.clear(); M.overtime = false; M.trailing = false; M._fresh = true; }
    } else if (state === 'results') M._fresh = false;
  });
  on('splatted', ({ victim, attacker, cause }) => {
    if (!inMatch()) return;
    if (isMe(victim) && cause === 'water') add('doggy_paddle');
    if (!isMe(attacker) || !victim || victim === attacker || victim.team === attacker.team) return;
    setP('first_splash', 1);
    const t = now();
    if (attacker.weaponId === 'charger' && attacker._chargeFull && t - (attacker._chargeT || -9) < 1.5) {
      M.charger++; setP('eagle_eye', M.charger);
    }
    const hv = M.heavy.get(victim);
    if (hv !== undefined && t - hv < 0.35) { add('clean_cut'); M.heavy.delete(victim); }
    if (attacker.weaponId === 'mitts' && M.mittsActor === attacker && t - M.mittsT < 0.25) setP('boop', 1);
  });
  // the charger's own fire event carries the charge; a full one marks the next splat (Eagle Eye)
  on('weapon:fire', ({ actor, weapon, charge }) => { if (weapon === 'charger' && isMe(actor)) { actor._chargeFull = charge >= 0.999; actor._chargeT = now(); } });
  on('blade:hit', ({ actor, victim, heavy }) => { if (heavy && isMe(actor) && victim) M.heavy.set(victim, now()); });
  on('mitts:land', ({ actor }) => { if (isMe(actor)) { M.mittsT = now(); M.mittsActor = actor; } });
  on('special:use', ({ actor }) => { if (isMe(actor) && inMatch()) setP('big_moment', 1); });
  on('bow:ring', ({ actor, ring }) => { if (ring === 2 && isMe(actor) && inMatch()) add('full_draw'); });
  on('brolly:block', ({ actor, amount }) => { if (isMe(actor) && inMatch() && amount > 0) add('rain_check', Math.round(amount)); });
  on('actor:climb', ({ actor, on: up }) => { if (up && isMe(actor) && inMatch()) add('wall_crawler'); });
  on('superjump:land', ({ actor }) => { if (isMe(actor) && inMatch()) add('squad_hop'); });
  on('player:emote', () => add('say_hi'));
  on('profile:style', () => setP('dressed_up', 1));
  on('zones:overtime', () => { M.overtime = true; });
  on('boss:defeat', () => { if (inMatch()) setP('giant_tamer', 1); });
  on('match:oneminute', () => {
    const m = G.match || globalThis.__inkwave?.match;
    if (!m || !m.local || !G.paint?.coverage) return;
    const c = G.paint.coverage(), me = m.local.team;
    M.trailing = c[me] < c[1 - me];
  });
  // a 4 Hz tick from the main loop: the clock-tower trigger volume (tidewater: the tower block's roof, 3.4 m square at y 12.5)
  on('progress:tick', ({ match, stage }) => {
    const a = match?.local;
    if (stage !== 'tidewater' || !a || !a.alive || achState('clock_watcher').done) return;
    if (Math.abs(a.pos.x) < 1.9 && Math.abs(a.pos.z) < 1.9 && a.pos.y > 12.2) setP('clock_watcher', 1);
  });
  // ---- the end of a match (main.js)
  on('match:results', (R) => onResults(R));
  // things that are true outside matches (level, outfits owned)
  on('inventory:grant', ({ kind }) => { if (kind === 'outfits') checkOwned(); });
}

/** owned outfits = the 9 base looks (8 heroines + Chloe's second) + every unlocked expansion outfit */
export function checkOwned(profile) {
  const base = HEROINES.reduce((n, h) => n + (h.outfits?.length || 1), 0);
  setP('fashionista', base + Progress.count('outfits'));
  if (profile) setP('top_dog', profile.level | 0);
}

function onResults(R) {
  const { won, local, data, mode, stage, online, dusk, hero, profile, practice } = R;
  if (practice || !local) return;
  const S = Progress.data.stats, st = local.stats || {};
  setP('fresh_paws', 1);
  if (won) setP('good_dog', 1);
  // streak
  S.winStreak = won ? (S.winStreak | 0) + 1 : 0;
  setP('hot_streak', S.winStreak);
  // weapons
  if (won && local.weaponId) { S.weaponWins[local.weaponId] = (S.weaponWins[local.weaponId] | 0) + 1; }
  setP('toy_box', WEAPON_ORDER.filter((w) => S.weaponWins[w] > 0).length);
  // heroines
  if (hero && HERO_BY_ID[hero]) {
    S.heroMatches[hero] = (S.heroMatches[hero] | 0) + 1;
    if (won) S.heroWins[hero] = (S.heroWins[hero] | 0) + 1;
    setP('full_house', HEROINES.filter((h) => S.heroMatches[h.id] > 0).length);
    const best = Math.max(0, ...Object.values(S.heroMatches));
    const bestHero = Object.keys(S.heroMatches).find((k) => S.heroMatches[k] === best);
    setP('best_friend', best, { per: bestHero, perLabel: HERO_BY_ID[bestHero]?.name });
    const kindWins = (k) => HEROINES.filter((h) => h.kind === k).reduce((n, h) => n + (S.heroWins[h.id] | 0), 0);
    setP('cat_crew', kindWins('cat')); setP('dog_pack', kindWins('dog'));
  }
  // stages
  if (stage) {
    S.stagesPlayed[stage] = (S.stagesPlayed[stage] | 0) + 1;
    if (won) S.stageWins[stage] = (S.stageWins[stage] | 0) + 1;
    setP('tourist', STAGE_IDS.filter((s) => S.stagesPlayed[s] > 0).length);
    const bestN = Math.max(0, ...Object.values(S.stageWins));
    const bestS = Object.keys(S.stageWins).find((k) => S.stageWins[k] === bestN);
    setP('local_hero', bestN, { per: bestS, perLabel: data?.mapName });
  }
  if (won && dusk) setP('night_owl', 1);
  if (profile) { setP('home_turf', profile.totalTurf | 0); setP('top_dog', profile.level | 0); }
  // modes
  if (mode === 'boss') setP('weak_spot', st.weakHits | 0);
  else {
    if (won && mode !== 'zones') add('turf_tactician');
    if (won && mode === 'zones' && data?.zones?.reason === 'knockout') setP('zone_keeper', 1);
    if (won && mode === 'zones' && (M.overtime || data?.zones?.overtime)) setP('overtime_hero', 1);
    const [pa, pb] = data?.percents || [50, 50], margin = Math.abs(pa - pb);
    if (won && margin < 3) setP('photo_finish', 1);
    if (won && margin >= 20) setP('landslide', 1);
    // Turf King: most turf in the lobby (ties share the crown, like computeAwards)
    const ps = data?.players || [], mt = Math.max(0, ...ps.map((p) => p.turf | 0)), me = ps.find((p) => p.isSelf);
    if (me && mt > 0 && (me.turf | 0) === mt) add('turf_king');
    if (won && M.trailing) setP('comeback_pup', 1);
  }
  if (online) add('squad_up');
  if (won && (st.deaths | 0) === 0) setP('untouchable', 1);
  setP('paint_storm', st.splats | 0);
  const hr = new Date(Progress.now()).getHours();
  if (hr >= 0 && hr < 4) setP('midnight_snack', 1);
  checkOwned(profile);
  Progress.save();
}

/** dev / test: wipe achievement progress only */
export function resetAchievements() { Progress.data.achievements = {}; Progress.save(); }
