// REWARDS hub art (feedback round 2): every reward, tab and state gets a picture. The PNGs come from
// tools/expansion/make_rewards_art.py (assets/ui/rewards/; generated sticker sheets + engine outfit renders +
// procedural frames / wraps). Pure lookups + small DOM helpers — no gameplay state lives here.
import { h } from './ui-util.js';

const R = 'assets/ui/rewards';
export const ART = {
  icon: (n) => `${R}/icons/${n}.png`,
  sticker: (id) => `${R}/stickers/${id}.png`,
  emote: (id) => `${R}/emotes/${id}.png`,
  frame: (id) => `${R}/frames/${id}.png`,
  wrap: (id) => `${R}/wraps/${id}.png`,
  outfit: (id) => `${R}/outfits/${String(id).replace(':', '_')}.png`,   // outfit id 'hero:n' → hero_n.png
  art: (n, ext = 'png') => `${R}/art/${n}.${ext}`,
};
/** a Treats amount → the pile that size */
export const treatsArt = (n) => ART.icon(n <= 50 ? 'treat_1' : n <= 100 ? 'treat_s' : n <= 250 ? 'treat_m' : n <= 999 ? 'treat_l' : 'treat_sack');
/** one cosmetic item → its own art */
export function itemArt(kind, id) {
  switch (kind) {
    case 'outfits': return ART.outfit(id);
    case 'stickers': return ART.sticker(id);
    case 'emotes': return ART.emote(id);
    case 'frames': return ART.frame(id);
    case 'wraps': return ART.wrap(id);
    case 'titles': return ART.icon('title');
    case 'skins': return ART.icon('skin');
    default: return ART.icon('sparkle');
  }
}
export const KIND_ART = { outfits: 'outfit', stickers: 'sticker', titles: 'title', frames: 'frame', emotes: 'emote', wraps: 'wrap', skins: 'skin' };
/** rarity (store card frames, collection tiles) by kind / price */
export function rarityOf(kind, deluxe = false) {
  if (kind === 'outfits') return deluxe ? 'mythic' : 'legendary';
  return { stickers: 'common', titles: 'rare', frames: 'epic', emotes: 'epic', wraps: 'legendary' }[kind] || 'common';
}
export const RARITY_LABEL = { common: 'COMMON', rare: 'RARE', epic: 'EPIC', legendary: 'LEGENDARY', mythic: 'DELUXE' };
/** a reward bundle { treats, xp, items, pick } → the headline picture (items first: they are the point of a tile) */
export function rewardArt(r) {
  if (!r) return ART.icon('sparkle');
  if (r.pick) return ART.icon('gift_day7');
  const it = (r.items || [])[0];
  if (it) return itemArt(it[0], it[1]);
  if (r.treats) return treatsArt(r.treats);
  if (r.xp) return ART.icon('xp');
  return ART.icon('sparkle');
}
/** challenge id → its card art + accent */
const CH = {
  d_win: ['ch_win', 'gold'], w_win: ['ch_win', 'gold'], d_turf: ['ch_turf', 'orange'], w_turf: ['ch_turf', 'orange'],
  d_splat: ['ch_splat', 'teal'], d_jump: ['ch_move', 'mint'], d_zones: ['ch_zone', 'mint'], d_boss: ['ch_boss', 'coral'],
  d_hero_cat: ['ch_hero', 'pink'], d_hero_dog: ['ch_hero', 'pink'], w_heroes: ['ch_hero', 'pink'], d_class: ['ch_class', 'coral'],
  w_weapons: ['ch_class', 'coral'], d_sub: ['ch_splat', 'teal'], d_special: ['sparkle', 'lav'], w_stage: ['skin', 'sky'], w_daily: ['ch_weekly', 'lav'],
};
export const challengeArt = (id) => { const c = CH[id] || ['ch_time', 'sky']; return { img: ART.icon(c[0]), tone: c[1] }; };
export const img = (src, cls = '', alt = '') => h('img', { class: cls, src, alt, loading: 'lazy', draggable: 'false' });
export const tabIcon = (n) => `<img class="iw-rw__tabimg" src="${ART.icon(n)}" alt="" draggable="false">`;

// ---- celebration overlay (claims, purchases, pass tier-ups): rays, the reward popping in, sprites flying out
let celebrating = null;
export function celebrate({ img: src, title, sub = '', kind = 'claim', sprites = null } = {}) {
  if (typeof document === 'undefined') return;
  celebrating?.remove();
  const bits = (sprites || [ART.icon('sparkle'), ART.icon('treat_1'), ART.icon('sparkle'), ART.icon('treat_1')]);
  const flyers = Array.from({ length: 14 }, (_, i) => {
    const a = (i / 14) * Math.PI * 2 + Math.random() * 0.4, d = 30 + Math.random() * 22;
    return h('img', { class: 'iw-cel__fly', src: bits[i % bits.length], alt: '', style: { '--dx': `${(Math.cos(a) * d).toFixed(1)}vmin`, '--dy': `${(Math.sin(a) * d).toFixed(1)}vmin`, '--r': `${Math.round(Math.random() * 540 - 270)}deg`, '--d': `${(Math.random() * 0.15).toFixed(2)}s` } });
  });
  const el = h('div', { class: `iw-cel is-${kind}`, role: 'status' },
    h('div', { class: 'iw-cel__rays' }), h('div', { class: 'iw-cel__glow' }), ...flyers,
    h('div', { class: 'iw-cel__card' }, src ? h('img', { class: 'iw-cel__img', src, alt: '' }) : null,
      h('div', { class: 'iw-cel__title' }, title || 'CLAIMED!'), sub ? h('div', { class: 'iw-cel__sub' }, sub) : null));
  const close = () => { if (!el.isConnected) return; el.classList.add('is-out'); setTimeout(() => el.remove(), 380); };
  el.addEventListener('pointerdown', close);
  document.body.appendChild(el); celebrating = el;
  setTimeout(close, kind === 'tier' ? 2600 : 1900);
}
