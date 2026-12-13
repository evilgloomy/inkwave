// Shiba expansion cosmetics catalog (Phase 2): every earnable / buyable look item, where it comes from and its Treats
// price (tools/expansion/DESIGN.md §5 placeholders). Cosmetic only — nothing here changes gameplay.
// Kinds (progress.inventory keys): outfits ('hero:index') · stickers · titles · frames · emotes · wraps.
import { HEROINES } from './heroines.js';
import { OUTFIT_VARIANTS } from './heroine-hifi.js';

export const PRICES = { stickers: 300, titles: 600, frames: 1000, emotes: 1200, wraps: 1500, outfits: 2000, deluxe: 3500 };
export const KIND_LABEL = { outfits: 'Outfit', stickers: 'Sticker', titles: 'Title', frames: 'Badge frame', emotes: 'Emote', wraps: 'Weapon wrap' };

// ---- outfits: track placement (proposal — listed for review in the Phase 2 report)
//   free Paw Pass track: 2 · premium track: 8 (one per heroine) · Treats store rotation: 6 (+ the 28-day calendar's
//   "outfit of the month" picks one of the store six, rotating by month)
const OUTFIT_SOURCE = {
  'momo:1': { src: 'pass', tier: 10, track: 'free' },           // Lantern Yukata — the Season 1 (Lantern Festival) look
  'chloe:2': { src: 'pass', tier: 30, track: 'free' },          // Drizzle Coat
  'chloe:3': { src: 'pass', tier: 4, track: 'premium' },        // Bakery Beret
  'bluebell:2': { src: 'pass', tier: 12, track: 'premium' },    // Moon Pyjamas
  'dumpling:1': { src: 'pass', tier: 18, track: 'premium' },    // Noodle Chef
  'patch:1': { src: 'pass', tier: 24, track: 'premium' },       // Garden Dungarees
  'mochi:2': { src: 'pass', tier: 30, track: 'premium' },       // Ballet Studio
  'honey:2': { src: 'pass', tier: 36, track: 'premium' },       // Beach Lifeguard
  'pip:2': { src: 'pass', tier: 42, track: 'premium' },         // Picnic Gingham
  'momo:2': { src: 'pass', tier: 50, track: 'premium' },        // Track Day
  'bluebell:1': { src: 'store', price: PRICES.outfits },        // Library Knit
  'dumpling:2': { src: 'store', price: PRICES.outfits },        // Puffer Trek
  'patch:2': { src: 'store', price: PRICES.outfits },           // Band Tee & Plaid
  'mochi:1': { src: 'store', price: PRICES.deluxe, deluxe: true }, // Marshmallow Puffer
  'honey:1': { src: 'store', price: PRICES.outfits },           // Trail Scout
  'pip:1': { src: 'store', price: PRICES.outfits },             // Tiny Rockstar
};
export const OUTFITS = [];
for (const hd of HEROINES) for (const o of Object.keys(OUTFIT_VARIANTS[hd.id] || {})) {
  const id = `${hd.id}:${o}`;
  OUTFITS.push({ kind: 'outfits', id, hero: hd.id, index: +o, name: hd.outfits[+o] || `Outfit ${+o + 1}`, label: `${hd.name}: ${hd.outfits[+o]}`, ...(OUTFIT_SOURCE[id] || { src: 'store', price: PRICES.outfits }) });
}
export const OUTFIT_BY_ID = Object.fromEntries(OUTFITS.map((o) => [o.id, o]));
export const STORE_OUTFITS = OUTFITS.filter((o) => o.src === 'store');
/** the calendar's outfit of the month (one of the store outfits, rotating by month index) */
export const monthOutfit = (monthId) => { const [y, m] = String(monthId || '2026-01').split('-').map(Number); return STORE_OUTFITS[((y * 12 + m) % STORE_OUTFITS.length + STORE_OUTFITS.length) % STORE_OUTFITS.length]; };
export function outfitSourceText(o) {
  if (!o) return '';
  if (o.src === 'pass') return `Paw Pass Season 1 · tier ${o.tier} (${o.track === 'free' ? 'free track' : 'premium track'})`;
  return `Treats store · ${o.price.toLocaleString()} Treats${o.deluxe ? ' (deluxe)' : ''} · or the 28-day calendar's outfit of the month`;
}

// ---- small items (id → name). Sticker art is drawn from the badge style at runtime (rewards.js stickerArt)
export const STICKERS = {
  mirror_paw: 'Mirror Paw', whisker_wink: 'Whisker Wink', happy_tail: 'Happy Tail', hop_hop: 'Hop Hop', life_ring: 'Life Ring', moon_biscuit: 'Moon Biscuit',
  paw_hello: 'Paw Hello', sleepy_shiba: 'Sleepy Shiba', bone_toss: 'Bone Toss', splash_cat: 'Splash Cat', tail_wag: 'Tail Wag', sakura_paw: 'Sakura Paw',
  puddle_pup: 'Puddle Pup', zoomies: 'Zoomies', biscuit_stack: 'Biscuit Stack', ink_paw: 'Ink Paw', boop_nose: 'Boop Nose', sunny_bay: 'Sunny Bay',
  lantern_pup: 'Lantern Pup', paper_fish: 'Paper Fish', firework_pop: 'Firework Pop', snow_shiba: 'Snow Shiba', cocoa_cup: 'Cocoa Cup', mitten_paw: 'Mitten Paw',
  stage_tidewater: 'Shiba Bay', stage_kelpline: 'Pawprint Pier', stage_halyard: 'Tailwind Marina', stage_saltpan: 'Saltpaw Flats', stage_crossmarket: 'Shiba Market',
  stage_lockgate: 'Pawlock Canals', stage_terraces: 'Hillpaw Heights', stage_harbour: 'Steppaw Harbour', stage_rainline: 'Nightpaw Junction', stage_cargo: 'Express Yard',
};
export const TITLES = {
  toy_collector: 'Toy Collector', tourist: 'Tourist', giant_tamer: 'Giant Tamer', turf_champion: 'Turf Champion', clock_watcher: 'Clock Watcher',
  good_pup: 'Good Pup', splash_star: 'Splash Star', night_lantern: 'Night Lantern', snow_runner: 'Snow Runner', treat_hunter: 'Treat Hunter',
  bay_regular: 'Bay Regular', fresh_ink: 'Fresh Ink', top_fetcher: 'Top Fetcher', lantern_keeper: 'Lantern Keeper', paw_patroller: 'Paw Patroller',
};
export const FRAMES = {
  octet: 'Octet', painter: 'Painter', top_dog: 'Top Dog', lantern: 'Lantern', sakura: 'Sakura', biscuit: 'Biscuit', wave: 'Wave', star: 'Star',
  month_ribbon: 'Ribbon (monthly)', tint_tangerine: 'Tangerine tint', tint_cobalt: 'Cobalt tint', tint_mint: 'Mint tint', tint_bubblegum: 'Bubblegum tint',
  tint_lemon: 'Lemon tint', tint_grape: 'Grape tint',
  ...Object.fromEntries(HEROINES.map((h) => [`nameplate_${h.id}`, `${h.name} nameplate`])),
};
export const EMOTES = { tail_wag: 'Tail Wag', paw_wave: 'Paw Wave', zoomie_spin: 'Zoomie Spin', lantern_bow: 'Lantern Bow', happy_hop: 'Happy Hop' };
export const WRAPS = { paws: 'Paw Prints', sakura: 'Sakura', lantern: 'Lantern Paper', snow: 'Snowflake', gingham: 'Gingham', stripes: 'Candy Stripes' };
export const CATALOG = { stickers: STICKERS, titles: TITLES, frames: FRAMES, emotes: EMOTES, wraps: WRAPS };
/** frame colours (the profile avatar ring) */
export const FRAME_COLORS = {
  octet: ['#ffb347', '#7f6bff'], painter: ['#ff8a14', '#2f5bff'], top_dog: ['#ffd34a', '#b8620f'], lantern: ['#ff6b3d', '#ffd08a'], sakura: ['#ffb7c9', '#fff1f4'],
  biscuit: ['#f6dfb0', '#7a4a22'], wave: ['#37c7d8', '#e9fbff'], star: ['#ffe66b', '#7a5cff'], month_ribbon: ['#ff7aa8', '#ffd2e1'],
  tint_tangerine: ['#ff8a14', '#ffc48a'], tint_cobalt: ['#2f5bff', '#98b0ff'], tint_mint: ['#38e0b0', '#c6ffee'], tint_bubblegum: ['#ff5fa8', '#ffc2de'],
  tint_lemon: ['#ffe14a', '#fff6c2'], tint_grape: ['#8a4dff', '#d6c2ff'],
};
export function itemName(kind, id) {
  if (kind === 'outfits') return OUTFIT_BY_ID[id]?.label || id;
  if (kind === 'frames' && id.startsWith('nameplate_')) return FRAMES[id] || id;
  return (CATALOG[kind] && CATALOG[kind][id]) || id;
}
export const itemLabel = (kind, id) => `${KIND_LABEL[kind] || kind}: ${itemName(kind, id)}`;
/** items the Treats store may rotate in (wraps and emotes wait for their in-game hooks; see the Phase 2 report) */
export const STORE_POOL = {
  stickers: ['puddle_pup', 'zoomies', 'biscuit_stack', 'ink_paw', 'boop_nose', 'sunny_bay', 'paper_fish', 'cocoa_cup', 'mitten_paw'],
  titles: ['good_pup', 'splash_star', 'treat_hunter', 'bay_regular', 'fresh_ink', 'top_fetcher'],
  frames: ['lantern', 'sakura', 'biscuit', 'wave', 'star'],
};
