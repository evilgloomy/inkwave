// Shiba expansion F2P (Phase 2, step 5) — all offline, all cosmetic: match Treats (with the daily soft cap and the AFK
// guard), the 7-day and 28-day login calendars (PC-clock guard in progress.js), date-seeded daily / weekly challenges,
// the Paw Pass (free + premium tracks; the premium purchase is a STUB — no payments exist in this build) and the
// Treats store rotation. Numbers: tools/expansion/DESIGN.md / economy.json placeholders.
import { on as onRaw, emit } from '../core/ctx.js';
import { WEAPONS } from '../config.js';
import { HERO_BY_ID } from './heroines.js';
import { Progress, seeded, dayId } from './progress.js';
import { STICKERS, TITLES, FRAMES, EMOTES, WRAPS, OUTFITS, STORE_OUTFITS, STORE_POOL, PRICES, monthOutfit, itemLabel, OUTFIT_BY_ID } from './cosmetics.js';

const on = (name, fn) => onRaw(name, (p) => { try { fn(p || {}); } catch (e) { console.warn('[f2p]', name, e); } });
const D = () => Progress.data;

// ------------------------------------------------------------------------------------------ rewards
// a reward: { treats?, xp?, items?: [[kind, id]], pick?: [stickerId ×3] }
export function rewardText(r) {
  const out = [];
  if (r.treats) out.push(`${r.treats} Treats`);
  if (r.xp) out.push(`Pass XP +${r.xp.toLocaleString()}`);
  for (const [k, id] of r.items || []) out.push(itemLabel(k, id));
  if (r.pick) out.push('pick 1 of 3 stickers');
  return out.join(' + ');
}
/** pay a reward; an item already owned turns into 100 Treats (no duplicates). Returns what landed. */
export function grantReward(r, why = '') {
  const got = { treats: 0, xp: 0, items: [] };
  let treats = r.treats || 0;
  for (const [k, id] of r.items || []) { if (Progress.grant(k, id)) got.items.push(itemLabel(k, id)); else treats += 100; }
  if (treats) got.treats = Progress.addTreats(treats, why);
  if (r.xp) got.xp = addPassXp(r.xp);
  Progress.save();
  return got;
}
const gotText = (g) => [g.treats ? `+${g.treats} Treats` : '', g.xp ? `+${g.xp.toLocaleString()} Pass XP` : '', ...g.items].filter(Boolean).join(' · ');
const toast = (title, text, kicker = 'REWARD') => emit('reward:toast', { kind: 'treats', kicker, title, text });

// ------------------------------------------------------------------------------------------ login calendars
const pickOf = (rnd, list) => list[Math.floor(rnd() * list.length) % list.length];
const STICKER_ROT = ['puddle_pup', 'zoomies', 'biscuit_stack', 'ink_paw', 'boop_nose', 'sunny_bay', 'lantern_pup', 'paper_fish', 'firework_pop', 'snow_shiba', 'cocoa_cup', 'mitten_paw'];
const TINTS = ['tint_tangerine', 'tint_cobalt', 'tint_mint', 'tint_bubblegum', 'tint_lemon', 'tint_grape'];
const MONTH_FRAMES = ['month_ribbon', 'lantern', 'sakura', 'biscuit', 'wave', 'star'];
const MONTH_TITLES = ['night_lantern', 'snow_runner', 'lantern_keeper', 'paw_patroller', 'good_pup', 'splash_star'];
const MONTH_EMOTES = ['paw_wave', 'zoomie_spin', 'lantern_bow', 'happy_hop'];
const monthIdx = (m) => { const [y, mo] = String(m).split('-').map(Number); return y * 12 + mo; };
const weekIdx = (w) => { const [y, n] = String(w).split('-W').map(Number); return y * 53 + n; };

/** the 7-day loop (economy.json login7); week = the ISO week the claim happens in (weekly rotations) */
export function login7(week) {
  const r = seeded('l7' + week), wi = weekIdx(week);
  const pool = STICKER_ROT.filter((s) => !Progress.owns('stickers', s));
  const three = []; const src = pool.length >= 3 ? pool : STICKER_ROT;
  for (let i = 0; three.length < 3 && i < 50; i++) { const s = pickOf(r, src); if (!three.includes(s)) three.push(s); }
  return [
    { treats: 50 }, { items: [['stickers', STICKER_ROT[wi % STICKER_ROT.length]]] }, { treats: 75 }, { xp: 1000 }, { treats: 100 },
    { items: [['frames', TINTS[wi % TINTS.length]]] }, { treats: 250, pick: three },
  ];
}
/** the 28-day monthly calendar (economy.json login28) */
export function login28(month) {
  const mi = monthIdx(month), o = monthOutfit(month);
  const T = (n) => ({ treats: n }), X = (n) => ({ xp: n }), S = (id) => ({ items: [['stickers', id]] });
  return [T(25), S('paw_hello'), T(25), X(500), T(50), S('sleepy_shiba'), { items: [['frames', MONTH_FRAMES[mi % MONTH_FRAMES.length]]], milestone: true },
    T(25), X(500), T(50), S('bone_toss'), T(25), X(500), { items: [['titles', MONTH_TITLES[mi % MONTH_TITLES.length]]], milestone: true },
    T(50), S('splash_cat'), T(25), X(500), T(50), S('tail_wag'), { items: [['emotes', MONTH_EMOTES[mi % MONTH_EMOTES.length]]], milestone: true },
    T(50), X(500), T(50), S('sakura_paw'), T(75), X(1000), { items: [['outfits', o.id]], milestone: true }];
}
/** can today's login be claimed? → { ok, why, day7, day28 } */
export function loginStatus() {
  const L = D().login, today = Progress.today(), month = Progress.thisMonth(), week = Progress.thisWeek();
  const day7 = (L.loop7 % 7) + 1;
  const mDays = L.month.id === (month || Progress.shownMonth()) ? L.month.days : 0;
  const base = { day7, day28: Math.min(28, mDays + 1), monthDone: mDays >= 28, week: week || Progress.shownWeek(), month: month || Progress.shownMonth() };
  if (!today) return { ...base, ok: false, why: 'clock' };
  if (L.lastClaimDay === today) return { ...base, ok: false, why: 'claimed' };
  const dl = Progress.day();
  if (!(dl.matches >= 1 || dl.playSec >= 300)) return { ...base, ok: false, why: 'play', left: Math.max(0, 300 - (dl.playSec | 0)) };
  return { ...base, ok: true };
}
/** claim both calendars for today. Returns { got7, got28, pick } or null */
export function claimLogin() {
  const st = loginStatus();
  if (!st.ok) return null;
  const L = D().login;
  const r7 = login7(st.week)[st.day7 - 1];
  const got7 = grantReward(r7, 'login7');
  L.loop7 = (L.loop7 | 0) + 1;
  let got28 = null;
  if (L.month.id !== st.month) L.month = { id: st.month, days: 0 };
  if (L.month.days < 28) { got28 = grantReward(login28(st.month)[L.month.days], 'login28'); L.month.days++; }
  L.lastClaimDay = Progress.today();
  if (r7.pick) L.pendingPick = r7.pick;
  Progress.save();
  emit('f2p:change', { what: 'login' });
  return { got7, got28, pick: r7.pick || null, text: [gotText(got7), got28 ? gotText(got28) : ''].filter(Boolean).join(' · ') };
}
export function pickSticker(id) {
  const L = D().login;
  if (!L.pendingPick || !L.pendingPick.includes(id)) return false;
  Progress.grant('stickers', id); delete L.pendingPick; Progress.save(); emit('f2p:change', { what: 'pick' });
  return true;
}

// ------------------------------------------------------------------------------------------ challenges
// pool: id → { text, goal, ev: how it counts }. Everyone gets the same set (date seed); works offline.
const CLASS_ROT = [['roller', 'Roller'], ['brush', 'Brush'], ['charger', 'Charger'], ['shooter', 'Shooter'], ['slosher', 'Bucket'], ['spinner', 'Spinner']];
export const DAILY_POOL = {
  d_turf: { text: 'Paint 3,000 turf points', goal: 3000 },
  d_splat: { text: 'Splat 6 opponents', goal: 6 },
  d_win: { text: 'Win 2 matches', goal: 2 },
  d_special: { text: 'Use 4 specials', goal: 4 },
  d_hero_cat: { text: 'Finish 2 matches as a cat heroine', goal: 2 },
  d_hero_dog: { text: 'Finish 2 matches as a dog heroine', goal: 2 },
  d_zones: { text: 'Play 2 Zone Control matches', goal: 2 },
  d_jump: { text: 'Super jump 3 times', goal: 3 },
  d_sub: { text: 'Use your sub 10 times', goal: 10 },
  d_class: { text: 'Finish 2 matches with a {class}', goal: 2 },
  d_boss: { text: 'Deal 3,000 damage to the boss', goal: 3000 },
};
export const WEEKLY_POOL = {
  w_win: { text: 'Win 10 matches', goal: 10 },
  w_turf: { text: 'Paint 30,000 turf points', goal: 30000 },
  w_daily: { text: 'Complete 10 daily challenges', goal: 10 },
  w_heroes: { text: 'Finish matches with 4 different heroines', goal: 4 },
  w_weapons: { text: 'Finish matches with 5 different weapons', goal: 5 },
  w_stage: { text: 'Play on 6 different stages', goal: 6 },
};
export const DAILY_REWARD = { treats: 50, xp: 300 }, WEEKLY_REWARD = { treats: 250, xp: 1500 };
const drawIds = (pool, seed, n, not = []) => {
  const r = seeded(seed), ids = Object.keys(pool).filter((k) => !not.includes(k)), out = [];
  while (out.length < n && ids.length) out.push(ids.splice(Math.floor(r() * ids.length) % ids.length, 1)[0]);
  return out;
};
const mk = (id) => ({ id, p: 0, done: false, claimed: false, seen: [] });
/** roll the day / week over (null while the clock is rewound: nothing advances) */
export function challenges() {
  const C = D().challenges, day = Progress.today(), week = Progress.thisWeek();
  if (day && C.day !== day) { C.day = day; C.daily = drawIds(DAILY_POOL, 'd' + day, 3).map(mk); C.rerolled = false; C.classOf = CLASS_ROT[seeded('c' + day)() * CLASS_ROT.length | 0][0]; Progress.save(); }
  if (week && C.week !== week) { C.week = week; C.weekly = drawIds(WEEKLY_POOL, 'w' + week, 3).map(mk); C.dailyDoneWeek = 0; Progress.save(); }
  return C;
}
export function challengeText(c) {
  const P = DAILY_POOL[c.id] || WEEKLY_POOL[c.id];
  if (!P) return c.id;
  const cls = CLASS_ROT.find((x) => x[0] === D().challenges.classOf) || CLASS_ROT[0];
  return P.text.replace('{class}', cls[1]);
}
export const challengeGoal = (c) => (DAILY_POOL[c.id] || WEEKLY_POOL[c.id] || { goal: 1 }).goal;
function bumpC(id, n = 1, uniq = null) {
  const C = challenges();
  for (const c of [...C.daily, ...C.weekly]) {
    if (c.id !== id || c.done) continue;
    if (uniq != null) { c.seen = c.seen || []; if (c.seen.includes(uniq)) continue; c.seen.push(uniq); c.p = c.seen.length; } else c.p += n;
    if (c.p >= challengeGoal(c)) { c.p = challengeGoal(c); c.done = true; toast('Challenge complete', challengeText(c), 'CHALLENGE'); emit('f2p:change', { what: 'challenge' }); }
  }
  Progress.save();
}
export function claimChallenge(c) {
  if (!c || !c.done || c.claimed) return null;
  c.claimed = true;
  const daily = !!DAILY_POOL[c.id];
  const got = grantReward(daily ? DAILY_REWARD : WEEKLY_REWARD, 'challenge:' + c.id);
  if (daily) { D().challenges.dailyDoneWeek = (D().challenges.dailyDoneWeek | 0) + 1; bumpC('w_daily'); }
  Progress.save(); emit('f2p:change', { what: 'claim' });
  return got;
}
/** the one free reroll a day: swap a daily that isn't done for a fresh one */
export function rerollDaily(i) {
  const C = challenges();
  const c = C.daily[i];
  if (!c || c.done || C.rerolled) return false;
  const [n] = drawIds(DAILY_POOL, 'r' + C.day + i, 1, C.daily.map((x) => x.id));
  if (!n) return false;
  C.daily[i] = mk(n); C.rerolled = true; Progress.save(); emit('f2p:change', { what: 'reroll' });
  return true;
}

// ------------------------------------------------------------------------------------------ Paw Pass (season 1)
export const SEASON = { id: 1, name: 'Lantern Festival', start: '2026-10-26', end: '2026-12-21', tiers: 50, xpPerTier: 3000, skin: 'shiba_lantern' };
function buildPass() {
  const free = {}, prem = {};
  // free track: 20 rewards — 2,000 Treats, 2 outfits, 5 stickers, 3 titles, 2 frames, 1 emote, 1 wrap
  const F = [[1, { treats: 250 }], [3, { items: [['stickers', 'lantern_pup']] }], [5, { items: [['titles', 'lantern_keeper']] }], [7, { treats: 300 }],
    [12, { items: [['stickers', 'paper_fish']] }], [15, { items: [['frames', 'lantern']] }], [17, { treats: 300 }], [20, { items: [['stickers', 'firework_pop']] }],
    [22, { items: [['emotes', 'lantern_bow']] }], [25, { treats: 350 }], [27, { items: [['titles', 'night_lantern']] }], [32, { items: [['stickers', 'sakura_paw']] }],
    [35, { treats: 400 }], [38, { items: [['wraps', 'lantern']] }], [41, { items: [['frames', 'sakura']] }], [44, { items: [['stickers', 'sunny_bay']] }],
    [47, { items: [['titles', 'paw_patroller']] }], [50, { treats: 400 }]];
  for (const o of OUTFITS) if (o.src === 'pass' && o.track === 'free') F.push([o.tier, { items: [['outfits', o.id]] }]);
  for (const [t, r] of F) free[t] = r;
  // premium track: 30 cosmetic rewards — 8 outfits, 6 wraps, 4 emotes, 4 frames, 8 stickers/titles (no Treats, no gameplay)
  for (const o of OUTFITS) if (o.src === 'pass' && o.track === 'premium') prem[o.tier] = { items: [['outfits', o.id]] };
  const rest = [['wraps', 'paws'], ['stickers', 'mitten_paw'], ['emotes', 'paw_wave'], ['frames', 'star'], ['titles', 'splash_star'], ['wraps', 'sakura'], ['stickers', 'cocoa_cup'],
    ['emotes', 'zoomie_spin'], ['frames', 'wave'], ['wraps', 'snow'], ['titles', 'top_fetcher'], ['stickers', 'snow_shiba'], ['emotes', 'happy_hop'], ['wraps', 'gingham'],
    ['frames', 'biscuit'], ['stickers', 'boop_nose'], ['wraps', 'stripes'], ['emotes', 'tail_wag'], ['titles', 'fresh_ink'], ['frames', 'month_ribbon'], ['wraps', 'paws'], ['stickers', 'zoomies']];
  const free_t = Object.keys(prem).map(Number);
  let k = 0;
  const open = []; for (let t = 1; t <= 50; t++) if (!free_t.includes(t)) open.push(t);
  for (let i = 0; i < rest.length; i++) prem[open[Math.round(i * (open.length - 1) / (rest.length - 1))]] = { items: [rest[i]] };
  return { free, prem };
}
export const PASS = buildPass();
export const passTier = () => Math.min(SEASON.tiers, Math.floor((D().pass.xp | 0) / SEASON.xpPerTier));
export function addPassXp(n) {
  const P = D().pass, before = passTier();
  P.xp = Math.min(SEASON.tiers * SEASON.xpPerTier, (P.xp | 0) + Math.max(0, Math.round(n)));
  Progress.save();
  const after = passTier();
  if (after > before) { toast(`Paw Pass tier ${after}!`, 'New rewards to claim in REWARDS · PAW PASS', 'PAW PASS'); emit('f2p:change', { what: 'tier' }); }
  return n;
}
export function claimPass(track, tier) {
  const P = D().pass, list = track === 'free' ? P.claimedFree : P.claimedPremium, R = (track === 'free' ? PASS.free : PASS.prem)[tier];
  if (!R || list.includes(tier) || tier > passTier() || (track === 'premium' && !P.premium)) return null;
  list.push(tier);
  const got = grantReward(R, `pass:${track}:${tier}`);
  emit('f2p:change', { what: 'pass' });
  return got;
}
export function claimAllPass() {
  const out = [];
  for (const t of Object.keys(PASS.free).map(Number)) { const g = claimPass('free', t); if (g) out.push(g); }
  for (const t of Object.keys(PASS.prem).map(Number)) { const g = claimPass('premium', t); if (g) out.push(g); }
  return out;
}
/** PREMIUM PURCHASE STUB: there are no payments in this build. A real build would go through the platform store with
 *  server-side receipt validation (DESIGN.md §8); this only flips the flag so the premium track can be tested. */
export function premiumStub() { D().pass.premium = true; Progress.save(); emit('f2p:change', { what: 'premium' }); return true; }
export const seasonDaysLeft = () => Math.max(0, Math.ceil((new Date(SEASON.end + 'T00:00:00') - Progress.now()) / 86400000));

// ------------------------------------------------------------------------------------------ Treats store
/** today's rotation: 4 daily slots (stickers / titles / frames) + 2 weekly featured outfits; same for everyone */
export function storeRotation() {
  const day = Progress.today() || D().challenges.day || dayId(Progress.now()), week = Progress.thisWeek() || D().challenges.week || 'x';
  const r = seeded('s' + day), kinds = ['stickers', 'stickers', 'titles', 'frames'];
  const daily = []; for (const k of kinds) { const pool = STORE_POOL[k]; let id = pool[Math.floor(r() * pool.length)]; for (let n = 0; n < 8 && daily.some((d) => d.kind === k && d.id === id); n++) id = pool[Math.floor(r() * pool.length)]; daily.push({ kind: k, id, price: PRICES[k] }); }
  // no duplicates within the four
  const seen = new Set(); for (const s of daily) { const pool = STORE_POOL[s.kind]; let n = 0; while (seen.has(s.kind + s.id) && n++ < 20) s.id = pool[Math.floor(r() * pool.length)]; seen.add(s.kind + s.id); }
  const rw = seeded('f' + week), outs = STORE_OUTFITS.slice(), feat = [];
  while (feat.length < 2 && outs.length) { const o = outs.splice(Math.floor(rw() * outs.length), 1)[0]; feat.push({ kind: 'outfits', id: o.id, price: o.price, featured: true }); }
  return { daily, featured: feat, day, week };
}
export function buy(slot) {
  if (!slot || !slot.kind || !slot.id || !(slot.price > 0)) return { ok: false, why: 'bad' };
  if (Progress.owns(slot.kind, slot.id)) return { ok: false, why: 'owned' };
  if (Progress.treats < slot.price) return { ok: false, why: 'short' };
  if (!Progress.spend(slot.price, `store:${slot.kind}:${slot.id}`)) return { ok: false, why: 'short' };
  Progress.grant(slot.kind, slot.id); Progress.save(); emit('f2p:change', { what: 'buy' });
  return { ok: true };
}

// ------------------------------------------------------------------------------------------ match earnings
export const EARN = { win: 60, loss: 30, xpWin: 300, xpLoss: 150, firstWin: 100, xpFirstWin: 500, boss: 80, xpBoss: 400, botK: 0.5, fullMatches: 15, halfMatches: 30, afkTurf: 300 };
function onResults(R) {
  const { won, local, data, mode, online, practice } = R;
  if (practice || !local) return;
  const st = local.stats || {}, dl = Progress.day();
  dl.matches++; if (won) dl.wins++;
  const afk = (st.turf || 0) < EARN.afkTurf && !(st.splats > 0) && !((st.bossDmg || 0) > 0);
  const kOnline = online ? 1 : EARN.botK;
  const kCap = dl.matches <= EARN.fullMatches ? 1 : dl.matches <= EARN.halfMatches ? 0.5 : 0;
  const parts = [];
  let t = 0, x = 0;
  if (!afk) {
    if (mode === 'boss' && won && (dl.bossClears = (dl.bossClears | 0) + 1) <= 3) { t += EARN.boss; x += EARN.xpBoss; parts.push(['BOSS CLEAR', EARN.boss]); }
    else { const b = won ? EARN.win : EARN.loss; t += b; x += won ? EARN.xpWin : EARN.xpLoss; parts.push([won ? 'WIN' : 'MATCH', b]); }
    if (won && !dl.firstWin) { dl.firstWin = true; t += EARN.firstWin; x += EARN.xpFirstWin; parts.push(['FIRST WIN TODAY', EARN.firstWin]); }
    t = Math.round(t * kOnline * kCap); x = Math.round(x * kOnline);
  }
  const gotT = t ? Progress.addTreats(t, 'match') : 0;
  if (x) addPassXp(x);
  if (data) data.treats = { gained: gotT, passXp: x, afk, capped: kCap < 1, bot: !online, parts };
  toast(afk ? 'No reward (idle match)' : `+${gotT} Treats`, afk ? 'Paint 300p or splat someone to earn' : [`+${x.toLocaleString()} Pass XP`, !online ? 'bot match ×½' : '', kCap < 1 ? (kCap ? 'daily cap ×½' : 'daily Treats cap reached') : ''].filter(Boolean).join(' · '), 'MATCH REWARD');
  // challenges
  const hero = R.hero && HERO_BY_ID[R.hero];
  bumpC('d_turf', Math.round(st.turf || 0)); bumpC('w_turf', Math.round(st.turf || 0));
  if (won) { bumpC('d_win'); bumpC('w_win'); }
  if (hero) { bumpC(hero.kind === 'cat' ? 'd_hero_cat' : 'd_hero_dog'); bumpC('w_heroes', 1, hero.id); }
  if (mode === 'zones') bumpC('d_zones');
  const kind = WEAPONS[local.weaponId]?.kind;
  if (kind && kind === D().challenges.classOf) bumpC('d_class');
  if (local.weaponId) bumpC('w_weapons', 1, local.weaponId);
  if (R.stage) bumpC('w_stage', 1, R.stage);
  if (mode === 'boss') bumpC('d_boss', Math.round(st.bossDmg || 0));
  Progress.save();
}

let installed = false;
export function installF2P() {
  if (installed) return; installed = true;
  challenges();
  on('match:results', onResults);
  const me = (a) => a && a.isLocal && !a.isBot && !a.remote;
  on('splatted', ({ victim, attacker }) => { if (me(attacker) && victim && victim.team !== attacker.team) bumpC('d_splat'); });
  on('special:use', ({ actor }) => { if (me(actor)) bumpC('d_special'); });
  on('superjump:land', ({ actor }) => { if (me(actor)) bumpC('d_jump'); });
  on('sub:use', (p) => { if (me(p.actor || p.a || p.owner)) bumpC('d_sub'); });
  on('progress:tick', ({ dt }) => { const dl = Progress.day(); dl.playSec = (dl.playSec || 0) + (dt || 0.25); });
  // menu time counts toward the 5 minutes a login claim needs (a 10 s heartbeat while the window is visible)
  if (typeof setInterval !== 'undefined') setInterval(() => { if (typeof document === 'undefined' || document.visibilityState === 'visible') { const dl = Progress.day(); dl.playSec = (dl.playSec || 0) + 10; if ((dl.playSec | 0) % 60 === 0) Progress.save(); } }, 10000);
}
/** something to claim? (the REWARDS menu dot) */
export function hasClaimable() {
  try {
    if (loginStatus().ok || D().login.pendingPick) return true;
    const C = challenges(); if ([...C.daily, ...C.weekly].some((c) => c.done && !c.claimed)) return true;
    const t = passTier(), P = D().pass;
    for (const k of Object.keys(PASS.free)) if (+k <= t && !P.claimedFree.includes(+k)) return true;
    if (P.premium) for (const k of Object.keys(PASS.prem)) if (+k <= t && !P.claimedPremium.includes(+k)) return true;
  } catch { /* keep the menu up */ }
  return false;
}
export { gotText, STICKERS, TITLES, FRAMES, EMOTES, WRAPS, OUTFIT_BY_ID };
