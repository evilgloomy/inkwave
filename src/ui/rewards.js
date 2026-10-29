// Shiba expansion front end (Phase 2): the REWARDS hub screen (menus.js screen 'rewards'), the Treats chip and the
// pop-up toasts for achievements / Treats / unlocks. Installed onto the Menus class by installRewards(Menus) — the
// tabs are plain functions here so menus.js only gains a menu entry and the screen name.
import { h, clamp, fmtInt, restartAnim, safeCall } from './ui-util.js';
import { GLYPHS } from './ui-icons.js';
import { on, G } from '../core/ctx.js';
import { Progress, WALLET_CAP } from '../game/progress.js';
import { ACHIEVEMENTS, ACH_CATS, achState, achDoneCount, rewardLabel, badgeUrl } from '../game/achievements.js';
import * as F from '../game/f2p.js';
import { KIND_LABEL, itemName, FRAME_COLORS, OUTFIT_BY_ID } from '../game/cosmetics.js';

// the Treats icon: a cream dog biscuit (bone), never a coin
export const TREAT_SVG = '<svg viewBox="0 0 64 40" aria-hidden="true"><path d="M14 6a8 8 0 0 0-7.6 10.4A8 8 0 0 0 14 34a8 8 0 0 0 7.4-5h21.2a8 8 0 0 0 7.4 5 8 8 0 0 0 7.6-10.6A8 8 0 0 0 50 6a8 8 0 0 0-7.4 5H21.4A8 8 0 0 0 14 6z" fill="#f6dfb0" stroke="#7a4a22" stroke-width="3" stroke-linejoin="round"/><circle cx="25" cy="20" r="1.8" fill="#c98b4a"/><circle cx="32" cy="17" r="1.8" fill="#c98b4a"/><circle cx="39" cy="21" r="1.8" fill="#c98b4a"/></svg>';
export const treatsChip = (n = Progress.treats) => h('span', { class: 'iw-treats', title: 'Treats (earn-only, never sold)' }, h('i', { html: TREAT_SVG }), h('b', null, fmtInt(n)));

// ------------------------------------------------------------------------------------------ toasts (over everything)
let toastLayer = null;
const queue = [];
let showing = 0;
function layer() {
  if (toastLayer && toastLayer.isConnected) return toastLayer;
  toastLayer = h('div', { class: 'iw-rtoasts', 'aria-live': 'polite' });
  document.body.appendChild(toastLayer);
  return toastLayer;
}
/** a reward toast: { img | svg, kicker, title, text, kind: 'ach' | 'treats' | 'info' } */
export function rewardToast(t) {
  if (typeof document === 'undefined') return;
  queue.push(t); pump();
}
function pump() {
  if (showing >= 2 || !queue.length) return;
  const t = queue.shift(); showing++;
  const el = h('div', { class: `iw-rtoast is-${t.kind || 'info'}` },
    t.img ? h('img', { class: 'iw-rtoast__img', src: t.img, alt: '' }) : h('i', { class: 'iw-rtoast__ico', html: t.svg || TREAT_SVG }),
    h('div', { class: 'iw-rtoast__txt' },
      t.kicker ? h('div', { class: 'iw-rtoast__kick' }, t.kicker) : null,
      h('div', { class: 'iw-rtoast__title' }, t.title),
      t.text ? h('div', { class: 'iw-rtoast__sub' }, t.text) : null));
  layer().appendChild(el);
  if (t.kind === 'ach') safeCall(() => G.audio?.play('level_up', { volume: 0.5 }));
  setTimeout(() => { el.classList.add('is-out'); setTimeout(() => { el.remove(); showing--; pump(); }, 450); }, t.ms || 4200);
}
let toastsOn = false;
export function installRewardToasts() {
  if (toastsOn) return; toastsOn = true;
  on('achievement:unlock', ({ def, got, badge }) => {
    const bits = [];
    if (got.treats) bits.push(`+${got.treats} Treats`);
    for (const it of got.items) bits.push(it.label);
    rewardToast({ kind: 'ach', img: badge, kicker: 'ACHIEVEMENT UNLOCKED', title: def.name, text: bits.join(' · ') || def.desc });
  });
  on('treats:full', () => rewardToast({ kind: 'info', title: 'Wallet full', text: `Treats pause at ${fmtInt(WALLET_CAP)} — spend some in the store` }));
  on('reward:toast', (t) => rewardToast(t));
}

// ------------------------------------------------------------------------------------------ the REWARDS hub
// tabs: [id, label, icon, builder(menus, ctx) → { el, initial }]
export const REWARD_TABS = [];
export function addRewardTab(tab, at = REWARD_TABS.length) { if (!REWARD_TABS.some((t) => t.id === tab.id)) REWARD_TABS.splice(at, 0, tab); }

function scrRewards(opts = {}) {
  const tabs = REWARD_TABS;
  let cur = Math.max(0, tabs.findIndex((t) => t.id === (opts.tab || this._rewardsTab)));
  const chipSlot = h('span', { class: 'iw-rw__chip' }, treatsChip());
  const head = this._header('REWARDS', { sub: 'Treats are earned by playing — never sold' });
  head.appendChild(chipSlot);
  const body = h('div', { class: 'iw-rw__body' });
  const seg = this._seg(tabs.map((t) => [t.id, h('span', { class: 'iw-segico' }, h('i', { html: t.icon }), t.label)]), tabs[cur].id, (v) => {
    cur = Math.max(0, tabs.findIndex((t) => t.id === v)); this._rewardsTab = tabs[cur].id; render(true);
  });
  const segRow = h('div', { class: 'iw-ctl-switch iw-rw__tabs iw-in' }, seg.el);
  this._bind(segRow, { id: 'rwtabs', type: 'row', adjust: seg.adjust, accept: seg.cycle });
  let built = null;
  const ctx = {
    refresh: () => { chipSlot.replaceChildren(treatsChip()); render(false, true); },
    chip: () => chipSlot.replaceChildren(treatsChip()),
  };
  const render = (anim, keepFocus) => {
    const fid = keepFocus && this._focus?.dataset?.id;
    built = tabs[cur].build(this, ctx);
    body.replaceChildren(built.el);
    if (anim) restartAnim(body, 'is-swap');
    const f = (fid && body.querySelector(`[data-id="${CSS.escape(fid)}"]`)) || null;
    if (f) this._setFocus(f);
    else if (keepFocus && built.initial) this._setFocus(built.initial);
    else if (keepFocus === undefined && this._scr && this._scr.name === 'rewards') this._setFocus(segRow);
  };
  const off = [on('treats:change', () => ctx.chip())];
  render(false);
  const el = h('div', { class: 'iw-screen iw-rw' },
    h('div', { class: 'iw-scrim-full' }),
    head, segRow, body,
    this._prompts([[['Q', 'E'], 'LB', 'Tabs'], ['Enter', 'A', 'Claim · Select'], ['Esc', 'B', 'Back']]));
  return {
    el, initial: () => (built && built.initial) || segRow,
    onNav: (dir) => {
      if (dir === 'tab_prev' || dir === 'tab_next') { seg.adjust(dir === 'tab_next' ? 1 : -1); return true; }
      return built?.onNav ? built.onNav(dir) : false;
    },
    onFocus: (f) => built?.onFocus?.(f),
    destroy: () => off.forEach((u) => u()),
  };
}

// ---- tab: BADGES (achievements)
function buildBadges(M) {
  const done = achDoneCount();
  const detail = h('div', { class: 'iw-ach__detail iw-panel iw-in iw-in--right' });
  const show = (def) => {
    const s = achState(def.id), hidden = def.secret && !s.done;
    const p = clamp(s.p / def.goal, 0, 1);
    detail.replaceChildren(...[
      h('img', { class: 'iw-ach__big' + (s.done ? '' : ' is-locked') + (hidden ? ' is-secret' : ''), src: badgeUrl(def.id), alt: '' }),
      h('div', { class: 'iw-ach__name' }, hidden ? '???' : def.name),
      h('div', { class: 'iw-ach__cat' }, (ACH_CATS.find((c) => c[0] === def.cat) || [, ''])[1]),
      h('p', { class: 'iw-ach__desc' }, hidden ? 'A secret. Keep playing — you will know it when it happens.' : def.desc),
      def.goal > 1 && !hidden ? h('div', { class: 'iw-ach__prog' }, h('span', { class: 'iw-xpbar', style: { '--t': p.toFixed(3) } }, h('i')), h('b', null, `${fmtInt(Math.min(s.p, def.goal))} / ${fmtInt(def.goal)}`)) : null,
      h('div', { class: 'iw-ach__reward' }, h('span', null, 'REWARD'), h('b', null, hidden ? '???' : rewardLabel(def))),
      s.done ? h('div', { class: 'iw-ach__when' }, h('i', { html: GLYPHS.check }), 'Unlocked ' + new Date(s.at || Date.now()).toLocaleDateString()) : null].filter(Boolean));
  };
  const cats = ACH_CATS.map(([cid, label]) => {
    const list = ACHIEVEMENTS.filter((a) => a.cat === cid);
    const n = list.filter((a) => achState(a.id).done).length;
    return h('section', { class: 'iw-ach__sec' },
      h('div', { class: 'iw-seclabel' }, label, h('small', null, ` ${n}/${list.length}`)),
      h('div', { class: 'iw-ach__row' }, list.map((def) => {
        const s = achState(def.id), hidden = def.secret && !s.done;
        const t = h('button', { class: 'iw-ach__tile' + (s.done ? ' is-done' : '') + (hidden ? ' is-secret' : '') },
          h('img', { src: badgeUrl(def.id), alt: '', loading: 'lazy' }),
          !s.done && def.goal > 1 && !hidden ? h('i', { class: 'iw-ach__mini', style: { '--t': clamp(s.p / def.goal, 0, 1).toFixed(3) } }) : null);
        M._bind(t, { id: 'ach_' + def.id, accept: () => { M._sfx('ui_click'); show(def); } });
        t._def = def;
        return t;
      })));
  });
  const grid = h('div', { class: 'iw-ach__grid iw-in iw-in--left' }, cats);
  const first = grid.querySelector('.iw-ach__tile');
  show(ACHIEVEMENTS[0]);
  const el = h('div', { class: 'iw-ach' },
    h('div', { class: 'iw-ach__count iw-in' }, h('b', null, `${done}`), h('span', null, ` / ${ACHIEVEMENTS.length} unlocked`)),
    h('div', { class: 'iw-ach__cols' }, grid, detail));
  return { el, initial: first, onFocus: (f) => { if (f && f._def) { show(f._def); f.scrollIntoView?.({ block: 'nearest' }); } } };
}
addRewardTab({ id: 'badges', label: 'BADGES', icon: GLYPHS.star, build: buildBadges });


// ------------------------------------------------------------------------------------------ shared bits (F2P tabs)
const KIND_ICON = { outfits: 'shirt', stickers: 'sparkle', titles: 'flag', frames: 'star', emotes: 'smile', wraps: 'palette' };
const kindIcon = (k) => GLYPHS[KIND_ICON[k]] || GLYPHS.star;
const rewardChips = (r) => {
  const out = [];
  if (r.treats) out.push(h('span', { class: 'iw-rw__rc is-treats' }, h('i', { html: TREAT_SVG }), `${fmtInt(r.treats)}`));
  if (r.xp) out.push(h('span', { class: 'iw-rw__rc is-xp' }, h('i', { html: GLYPHS.bolt }), `${fmtInt(r.xp)} XP`));
  for (const [k, id] of r.items || []) out.push(h('span', { class: 'iw-rw__rc' }, h('i', { html: kindIcon(k) }), itemName(k, id)));
  if (r.pick) out.push(h('span', { class: 'iw-rw__rc' }, h('i', { html: GLYPHS.sparkle }), 'Pick 1 of 3 stickers'));
  return out;
};
function act(M, { id, label, cls = '', accept, disabled = false, sound = 'ui_confirm' }) {
  const b = h('button', { class: `iw-rw__btn ${cls}` + (disabled ? ' is-off' : '') }, label);
  M._bind(b, { id, accept: () => { if (disabled) { M._sfx('ui_error'); restartAnim(b, 'is-pick'); return; } M._sfx(sound); accept && accept(); } });
  return b;
}
const fmtMMSS = (sec) => `${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, '0')}`;

// ---- tab: DAILY (login calendars)
function buildDaily(M, ctx) {
  const st = F.loginStatus(), L = Progress.data.login;
  const why = { claimed: 'Claimed today — come back tomorrow. Missing a day never resets your progress.',
    play: `Play a match (or ${fmtMMSS(st.left || 0)} more in the game) to unlock today's claim.`,
    clock: "Your PC clock reads earlier than the last time you played, so daily rewards are paused until it catches up." }[st.why];
  const claim = act(M, { id: 'claim', label: st.ok ? "CLAIM TODAY'S REWARDS" : st.why === 'claimed' ? 'CLAIMED' : 'LOCKED', cls: 'is-big' + (st.ok ? ' is-hot' : ''), disabled: !st.ok,
    accept: () => { const r = F.claimLogin(); if (r) { rewardToast({ kind: 'treats', kicker: 'DAILY LOGIN', title: `Day ${st.day7} · Day ${st.day28}`, text: r.text }); M._burstAt(claim, { count: 14 }); } ctx.refresh(); } });
  const r7 = F.login7(st.week), done7 = L.loop7 % 7;
  const cells7 = r7.map((r, i) => h('div', { class: 'iw-cal__cell' + (i < done7 ? ' is-done' : '') + (i === done7 ? ' is-today' : '') + (i === 6 ? ' is-big' : '') },
    h('b', null, `DAY ${i + 1}`), h('div', { class: 'iw-cal__r' }, rewardChips(r)), i < done7 ? h('i', { class: 'iw-cal__tick', html: GLYPHS.check }) : null));
  const mDays = L.month.id === st.month ? L.month.days : 0;
  const r28 = F.login28(st.month);
  const cells28 = r28.map((r, i) => h('div', { class: 'iw-cal__cell is-sm' + (i < mDays ? ' is-done' : '') + (i === mDays && !st.monthDone ? ' is-today' : '') + (r.milestone ? ' is-ms' : '') },
    h('b', null, String(i + 1)), h('div', { class: 'iw-cal__r' }, rewardChips(r)), i < mDays ? h('i', { class: 'iw-cal__tick', html: GLYPHS.check }) : null));
  const pick = L.pendingPick ? h('div', { class: 'iw-cal__pick iw-panel' }, h('div', { class: 'iw-seclabel' }, 'DAY 7 BONUS — PICK ONE STICKER (all three shown, no draw)'),
    h('div', { class: 'iw-cal__picks' }, L.pendingPick.map((id) => act(M, { id: 'pick_' + id, label: itemName('stickers', id), accept: () => { F.pickSticker(id); rewardToast({ kind: 'treats', kicker: 'STICKER', title: itemName('stickers', id) }); ctx.refresh(); } })))) : null;
  const el = h('div', { class: 'iw-cal' },
    h('div', { class: 'iw-cal__top' }, claim, h('p', { class: 'iw-cal__why' + (st.why === 'clock' ? ' is-warn' : '') }, why || 'Both calendars advance with one claim a day.')),
    pick,
    h('div', { class: 'iw-seclabel' }, '7-DAY LOOP', h('small', null, ' · repeats every week · pauses (never resets) when you miss a day')),
    h('div', { class: 'iw-cal__row7' }, cells7),
    h('div', { class: 'iw-seclabel' }, `28-DAY CALENDAR · ${st.month}`, h('small', null, ` · ${mDays}/28 days this month (not consecutive)`)),
    h('div', { class: 'iw-cal__grid' }, cells28));
  return { el, initial: pick ? pick.querySelector('[data-nav]') : claim };
}

// ---- tab: CHALLENGES
function buildChallenges(M, ctx) {
  const C = F.challenges();
  const card = (c, i, daily) => {
    const goal = F.challengeGoal(c), p = clamp(c.p / goal, 0, 1), rw = daily ? F.DAILY_REWARD : F.WEEKLY_REWARD;
    const btns = [];
    if (c.done && !c.claimed) btns.push(act(M, { id: `cl_${c.id}`, label: 'CLAIM', cls: 'is-hot', accept: () => { const g = F.claimChallenge(c); if (g) rewardToast({ kind: 'treats', kicker: 'CHALLENGE', title: F.challengeText(c), text: F.gotText(g) }); ctx.refresh(); } }));
    else if (c.claimed) btns.push(h('span', { class: 'iw-rw__done' }, h('i', { html: GLYPHS.check }), 'DONE'));
    if (daily && !c.done) btns.push(act(M, { id: `rr_${i}`, label: C.rerolled ? 'REROLL USED' : 'REROLL (free, 1/day)', disabled: C.rerolled, accept: () => { F.rerollDaily(i); ctx.refresh(); } }));
    return h('div', { class: 'iw-ch' + (c.done ? ' is-done' : '') },
      h('div', { class: 'iw-ch__text' }, F.challengeText(c)),
      h('div', { class: 'iw-ach__prog' }, h('span', { class: 'iw-xpbar', style: { '--t': p.toFixed(3) } }, h('i')), h('b', null, `${fmtInt(Math.min(c.p, goal))} / ${fmtInt(goal)}`)),
      h('div', { class: 'iw-ch__foot' }, h('div', { class: 'iw-ch__rw' }, rewardChips(rw)), h('div', { class: 'iw-ch__btns' }, btns)));
  };
  const el = h('div', { class: 'iw-chs' },
    h('div', { class: 'iw-seclabel' }, `DAILY · ${C.day || '—'}`, h('small', null, ' · new set at local midnight, the same for everyone · count in bot and online matches')),
    h('div', { class: 'iw-chs__row' }, C.daily.map((c, i) => card(c, i, true))),
    h('div', { class: 'iw-seclabel' }, `WEEKLY · ${C.week || '—'}`, h('small', null, ' · new set every Monday')),
    h('div', { class: 'iw-chs__row' }, C.weekly.map((c, i) => card(c, i, false))));
  return { el, initial: el.querySelector('[data-nav]') };
}

// ---- tab: PAW PASS
function buildPass(M, ctx) {
  const P = Progress.data.pass, tier = F.passTier(), S = F.SEASON, into = (P.xp | 0) - tier * S.xpPerTier;
  const claimAll = act(M, { id: 'pass_all', label: 'CLAIM ALL', cls: 'is-hot', accept: () => { const g = F.claimAllPass(); if (g.length) rewardToast({ kind: 'treats', kicker: 'PAW PASS', title: `${g.length} reward${g.length > 1 ? 's' : ''} claimed`, text: g.map(F.gotText).join(' · ').slice(0, 140) }); ctx.refresh(); } });
  const prem = P.premium ? h('span', { class: 'iw-rw__done is-prem' }, h('i', { html: GLYPHS.crown }), 'PREMIUM TRACK ON')
    : act(M, { id: 'pass_prem', label: 'PREMIUM TRACK · US$4.99 (placeholder)', accept: () => M._openModal({
      title: 'PREMIUM TRACK (STUB)',
      text: 'There are no payments in this build. A release would sell the premium track through the platform store (Steam / Microsoft Store) with receipt checks. The premium track is cosmetic only: no Treats, no gameplay items. For testing, you can switch it on here for free.',
      buttons: [{ label: 'NOT NOW', accept: () => M._closeModal() }, { label: 'UNLOCK (TEST STUB)', cls: 'iw-btn--primary', accept: () => { F.premiumStub(); M._closeModal(); ctx.refresh(); } }],
    }) });
  const col = (t) => {
    const fr = F.PASS.free[t], pr = F.PASS.prem[t], open = t <= tier;
    const cell = (r, track) => {
      if (!r) return h('div', { class: 'iw-pt__cell is-empty' });
      const claimed = (track === 'free' ? P.claimedFree : P.claimedPremium).includes(t), locked = !open || (track === 'premium' && !P.premium);
      const c = h('button', { class: `iw-pt__cell is-${track}` + (claimed ? ' is-claimed' : '') + (locked ? ' is-locked' : ' is-ready') }, h('div', { class: 'iw-pt__r' }, rewardChips(r)),
        claimed ? h('i', { class: 'iw-cal__tick', html: GLYPHS.check }) : locked ? h('i', { class: 'iw-pt__lock', html: GLYPHS.lock }) : h('em', null, 'CLAIM'));
      M._bind(c, { id: `pt_${track}_${t}`, accept: () => { if (claimed || locked) { M._sfx('ui_error'); return; } M._sfx('ui_confirm'); const g = F.claimPass(track, t); if (g) rewardToast({ kind: 'treats', kicker: `PAW PASS · TIER ${t}`, title: F.gotText(g) || 'Claimed' }); ctx.refresh(); } });
      return c;
    };
    return h('div', { class: 'iw-pt__col' + (open ? ' is-open' : '') + (t === tier + 1 ? ' is-next' : '') }, h('b', { class: 'iw-pt__n' }, String(t)), cell(fr, 'free'), cell(pr, 'premium'));
  };
  const track = h('div', { class: 'iw-pt__track' }, h('div', { class: 'iw-pt__legend' }, h('b', null, 'TIER'), h('span', null, 'FREE'), h('span', { class: 'is-prem' }, 'PREMIUM')), Array.from({ length: S.tiers }, (_, i) => col(i + 1)));
  const el = h('div', { class: 'iw-pass' },
    h('div', { class: 'iw-pass__head iw-panel' },
      h('div', { class: 'iw-pass__title' }, h('small', null, `SEASON ${S.id} · ${F.seasonDaysLeft()} DAYS LEFT`), h('b', null, S.name.toUpperCase()), h('span', null, 'Stage skin "Lantern Night" is free for everyone this season (Settings → Stage skin)')),
      h('div', { class: 'iw-pass__tier' }, h('span', null, 'TIER'), h('b', null, `${tier}`), h('small', null, `/ ${S.tiers}`)),
      h('div', { class: 'iw-pass__xp' }, h('span', { class: 'iw-xpbar', style: { '--t': (tier >= S.tiers ? 1 : into / S.xpPerTier).toFixed(3) } }, h('i')), h('small', null, tier >= S.tiers ? 'MAX TIER' : `${fmtInt(into)} / ${fmtInt(S.xpPerTier)} PASS XP`)),
      h('div', { class: 'iw-pass__btns' }, claimAll, prem)),
    track);
  const first = track.querySelector('.iw-pt__col.is-next [data-nav], .iw-pt__cell.is-ready') || claimAll;
  return { el, initial: first, onFocus: (f) => f?.closest?.('.iw-pt__col')?.scrollIntoView?.({ inline: 'center', block: 'nearest' }) };
}

// ---- tab: STORE (Treats only, cosmetic only)
function buildStore(M, ctx) {
  const R = F.storeRotation();
  const card = (sl) => {
    const owned = Progress.owns(sl.kind, sl.id), short = Progress.treats < sl.price, o = sl.kind === 'outfits' ? OUTFIT_BY_ID[sl.id] : null;
    const c = h('button', { class: 'iw-st' + (owned ? ' is-owned' : '') + (sl.featured ? ' is-feat' : '') },
      h('i', { class: 'iw-st__ico', html: kindIcon(sl.kind) }),
      h('small', null, (sl.featured ? 'FEATURED · ' : '') + (KIND_LABEL[sl.kind] || sl.kind).toUpperCase() + (o?.deluxe ? ' · DELUXE' : '')),
      h('b', null, o ? o.label : itemName(sl.kind, sl.id)),
      owned ? h('span', { class: 'iw-rw__done' }, h('i', { html: GLYPHS.check }), 'OWNED') : h('span', { class: 'iw-st__price' + (short ? ' is-short' : '') }, h('i', { html: TREAT_SVG }), fmtInt(sl.price)));
    M._bind(c, { id: `st_${sl.kind}_${sl.id}`, accept: () => {
      if (owned) { M._sfx('ui_click'); return; }
      if (short) { M._sfx('ui_error'); M.toast(`You need ${fmtInt(sl.price - Progress.treats)} more Treats — play matches, challenges and the daily login`, { icon: GLYPHS.lock }); return; }
      M._openModal({ title: 'BUY WITH TREATS?', text: `${o ? o.label : itemName(sl.kind, sl.id)} (${KIND_LABEL[sl.kind]}) for ${fmtInt(sl.price)} Treats. Cosmetic only.`,
        buttons: [{ label: 'CANCEL', accept: () => M._closeModal() }, { label: `BUY · ${fmtInt(sl.price)}`, cls: 'iw-btn--primary', accept: () => { const r = F.buy(sl); M._closeModal(); if (r.ok) rewardToast({ kind: 'treats', kicker: 'STORE', title: o ? o.label : itemName(sl.kind, sl.id), text: o ? 'Wear it in the LOCKER' : 'Equip it in COLLECTION' }); ctx.refresh(); } }] });
    } });
    return c;
  };
  const el = h('div', { class: 'iw-store' },
    h('div', { class: 'iw-seclabel' }, 'FEATURED THIS WEEK', h('small', null, ` · ${R.week}`)), h('div', { class: 'iw-store__row is-feat' }, R.featured.map(card)),
    h('div', { class: 'iw-seclabel' }, 'TODAY', h('small', null, ` · ${R.day} · rotates daily, the same for everyone`)), h('div', { class: 'iw-store__row' }, R.daily.map(card)),
    h('p', { class: 'iw-store__note' }, 'Everything here is cosmetic and priced in Treats, which you earn by playing. Treats are never sold, traded or cashed out. No random items, ever.'));
  return { el, initial: el.querySelector('[data-nav]') };
}

// ---- tab: COLLECTION (owned cosmetics; equip a title, a badge frame and a sticker for your profile card)
function buildCollection(M, ctx) {
  const E = Progress.data.equipped, inv = Progress.data.inventory;
  const sec = (kind, label, equipKey, note) => {
    const ids = inv[kind] || [];
    return h('section', { class: 'iw-col__sec' }, h('div', { class: 'iw-seclabel' }, label, h('small', null, ` ${ids.length}`), note ? h('small', { class: 'iw-col__note' }, ` · ${note}`) : null),
      h('div', { class: 'iw-col__row' }, ids.length ? ids.map((id) => {
        const on = equipKey && E[equipKey] === id;
        const b = h('button', { class: 'iw-col__it' + (on ? ' is-on' : '') }, h('i', { html: kindIcon(kind) }), h('span', null, itemName(kind, id)), on ? h('em', null, 'EQUIPPED') : null);
        if (kind === 'frames') { const c = FRAME_COLORS[id] || ['#ffc24a', '#7a4a22']; b.style.setProperty('--fa', c[0]); b.style.setProperty('--fb', c[1]); b.classList.add('is-frame'); }
        M._bind(b, { id: `col_${kind}_${id}`, accept: () => { if (!equipKey) { M._sfx('ui_click'); M.toast(kind === 'outfits' ? 'Wear outfits in the LOCKER' : 'A collectible — its in-game use arrives in a later update', { icon: GLYPHS.sparkle }); return; } E[equipKey] = on ? null : id; Progress.save(); M._sfx('ui_confirm'); ctx.refresh(); } });
        return b;
      }) : h('p', { class: 'iw-col__empty' }, 'Nothing yet')));
  };
  const el = h('div', { class: 'iw-col' },
    sec('titles', 'TITLES', 'title'), sec('frames', 'BADGE FRAMES', 'frame'), sec('stickers', 'STICKERS', 'sticker'),
    sec('outfits', 'OUTFITS', null, 'wear them in the LOCKER'), sec('emotes', 'EMOTES', null, 'collectible for now'), sec('wraps', 'WEAPON WRAPS', null, 'collectible for now'));
  return { el, initial: el.querySelector('[data-nav]') };
}
/** the equipped profile flair (main menu card): { title, frame: [a, b] | null, sticker } */
export function profileFlair() {
  const E = Progress.data.equipped || {};
  return { title: E.title ? itemName('titles', E.title) : null, frame: E.frame ? (FRAME_COLORS[E.frame] || null) : null, sticker: E.sticker ? itemName('stickers', E.sticker) : null };
}
export const rewardsDot = () => F.hasClaimable();

addRewardTab({ id: 'daily', label: 'DAILY', icon: GLYPHS.clock, build: buildDaily }, 0);
addRewardTab({ id: 'challenges', label: 'CHALLENGES', icon: GLYPHS.target, build: buildChallenges }, 1);
addRewardTab({ id: 'pass', label: 'PAW PASS', icon: GLYPHS.crown, build: buildPass }, 2);
addRewardTab({ id: 'store', label: 'STORE', icon: GLYPHS.hanger, build: buildStore }, 3);
addRewardTab({ id: 'collection', label: 'COLLECTION', icon: GLYPHS.sparkle, build: buildCollection }, 4);

export function installRewards(MenusClass) {
  MenusClass.prototype._scr_rewards = scrRewards;
  installRewardToasts();
}
