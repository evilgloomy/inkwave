// Shiba expansion front end (Phase 2): the REWARDS hub screen (menus.js screen 'rewards'), the Treats chip and the
// pop-up toasts for achievements / Treats / unlocks. Installed onto the Menus class by installRewards(Menus) — the
// tabs are plain functions here so menus.js only gains a menu entry and the screen name.
import { h, clamp, fmtInt, restartAnim, safeCall } from './ui-util.js';
import { GLYPHS } from './ui-icons.js';
import { on, G } from '../core/ctx.js';
import { Progress, WALLET_CAP } from '../game/progress.js';
import { ACHIEVEMENTS, ACH_CATS, achState, achDoneCount, rewardLabel, badgeUrl } from '../game/achievements.js';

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

export function installRewards(MenusClass) {
  MenusClass.prototype._scr_rewards = scrRewards;
  installRewardToasts();
}
