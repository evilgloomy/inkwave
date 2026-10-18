// INKWAVE — the hero roster (Mary J's locked r3b line-up): 8 heroines, 4 cats + 4 dogs, flat 2D cel look.
// Appearance only: every heroine uses the same rig, hitbox, height (PLAYER.height 1.45 m), speeds and weapons.
// A look ({ hero, heroOutfit, ... }) travels inside the existing `style` object, so saved profiles, the lobby and the
// network roster carry it without any new message or id. Unknown / missing ids fall back to a seeded pick.
//
// APPEND-ONLY: ids are stored in profiles and sent over the wire — never rename or reorder them.

export const HEROINES = [
  { id: 'chloe', name: 'Chloe', kind: 'cat', breed: 'Black cat', outfits: ['Cardigan & Skirt', 'Skater Dress'],
    blurb: 'Gold eyes, a bow for every occasion and a tail that never stops curling.', built: true },
  { id: 'momo', name: 'Momo', kind: 'dog', breed: 'Shiba Inu', outfits: ['Ringer & Skort'],
    blurb: 'Toasted-orange sunshine. First to the ferry, last to stop grinning.', built: true },
  { id: 'bluebell', name: 'Bluebell', kind: 'cat', breed: 'Ragdoll cat', outfits: ['Blouse & Culottes'],
    blurb: 'Blue-eyed, soft-spoken, frighteningly accurate.', built: false },
  { id: 'dumpling', name: 'Dumpling', kind: 'cat', breed: 'Scottish Fold cat', outfits: ['Overalls'],
    blurb: 'Folded ears, tabby stripes and a very serious snack schedule.', built: false },
  { id: 'patch', name: 'Patch', kind: 'cat', breed: 'Calico cat', outfits: ['Denim & Tulle'],
    blurb: 'Three colours, zero patience for losing turf.', built: false },
  { id: 'mochi', name: 'Mochi', kind: 'dog', breed: 'Bichon Frise', outfits: ['Sailor Romper'],
    blurb: 'A cloud with a blaster. Do not let the fluff fool you.', built: false },
  { id: 'honey', name: 'Honey', kind: 'dog', breed: 'Golden Retriever', outfits: ['Varsity & Plaid'],
    blurb: 'Team captain energy. Fetches the win, every time.', built: false },
  { id: 'pip', name: 'Pip', kind: 'dog', breed: 'Chihuahua', outfits: ['Lilac Dress'],
    blurb: 'Big ears, bigger opinions.', built: false },
];
export const HERO_IDS = HEROINES.map((h) => h.id);
export const HERO_BY_ID = Object.fromEntries(HEROINES.map((h) => [h.id, h]));

/** Heroines that have an in-engine model (the others fall back to a built one until their milestone lands). */
export const builtHeroes = () => HEROINES.filter((h) => h.built).map((h) => h.id);

/** Valid hero id for a style (seeded fallback for missing / unknown / not-yet-built ids). */
export function heroOf(st = {}, seed = 0) {
  const built = builtHeroes();
  const id = st && st.hero;
  if (id && HERO_BY_ID[id] && HERO_BY_ID[id].built) return id;
  return built[(seed >>> 0) % built.length];
}
/** Outfit index of a style for its hero (0 when the hero has one outfit). */
export function heroOutfitOf(st = {}, hero) {
  const n = (HERO_BY_ID[hero] || HEROINES[0]).outfits.length;
  const o = st && Number.isFinite(+st.heroOutfit) ? Math.round(+st.heroOutfit) : 0;
  return ((o % n) + n) % n;
}

/**
 * Give a set of roster entries distinct heroines (bots / rolled looks). `keep` = entries whose saved hero must stay
 * (humans); everyone else gets a random hero nobody else in the match has yet (wraps when > 8 players).
 * Mutates each entry's `style` in place (copying it first) and returns the list.
 */
export function assignDistinctHeroes(entries, { keep = () => false, rng = Math.random } = {}) {
  const pool = builtHeroes();
  const used = new Set();
  for (const e of entries) if (keep(e) && e.style && e.style.hero && HERO_BY_ID[e.style.hero]) used.add(e.style.hero);
  for (const e of entries) {
    if (keep(e)) continue;
    let free = pool.filter((id) => !used.has(id));
    if (!free.length) { used.clear(); free = pool.slice(); }
    const id = free[Math.min(free.length - 1, (rng() * free.length) | 0)];
    used.add(id);
    const n = HERO_BY_ID[id].outfits.length;
    e.style = { ...(e.style || {}), hero: id, heroOutfit: Math.min(n - 1, (rng() * n) | 0) };
  }
  return entries;
}
