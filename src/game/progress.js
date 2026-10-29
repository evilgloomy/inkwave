// Shiba expansion progress store (Phase 2): the ONE new save key `inkwave.progress` (schema: tools/expansion/DESIGN.md
// §9). Holds the Treats wallet, cosmetic inventory, achievements, login calendars, challenges, the Paw Pass and the
// counters they need. Everything works offline. `inkwave.profile` / DEFAULT_PROFILE are untouched.
//
// Treats are the only currency: earn-only (matches, challenges, calendars, achievements, the free pass track), never
// sold, traded or cashed out; capped at WALLET_CAP. The icon is a dog biscuit, never a coin.
//
// Clock guard (offline calendars): `lastSeen` is the latest wall-clock time ever seen (monotonic max). If the PC clock
// reads more than an hour before it, the clock is "rewound": calendar claims and day rollovers freeze until real time
// catches up with lastSeen again. One claim per local calendar day.
import { emit } from '../core/ctx.js';

const KEY = 'inkwave.progress';
export const WALLET_CAP = 30000;
const REWIND_SLACK = 3600 * 1000;

export function defaultProgress() {
  return {
    v: 1,
    treats: 0,
    inventory: { outfits: [], stickers: [], titles: [], frames: [], emotes: [], wraps: [] },
    equipped: { title: null, frame: null, sticker: null, wraps: {} },
    login: { lastClaimDay: null, loop7: 0, month: { id: null, days: 0 } },
    challenges: { day: null, daily: [], rerolled: false, week: null, weekly: [], dailyDoneWeek: 0 },
    pass: { season: 1, xp: 0, premium: false, claimedFree: [], claimedPremium: [] },
    achievements: {},
    stats: { winStreak: 0, heroMatches: {}, heroWins: {}, weaponWins: {}, stagesPlayed: {}, stageWins: {}, counters: {} },
    dayLog: { date: null, matches: 0, wins: 0, firstWin: false, bossClears: 0, playSec: 0 },
    lastSeen: 0,
  };
}

function merge(base, saved) {
  if (!saved || typeof saved !== 'object') return base;
  for (const k of Object.keys(base)) {
    const b = base[k], s = saved[k];
    if (s === undefined) continue;
    if (b && typeof b === 'object' && !Array.isArray(b)) base[k] = merge(b, s);
    else base[k] = s;
  }
  for (const k of Object.keys(saved)) if (!(k in base)) base[k] = saved[k];   // forward-compatible: keep unknown keys
  return base;
}

/** local calendar day 'YYYY-MM-DD' (the PC's time zone) */
export function dayId(t = Date.now()) {
  const d = new Date(t);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
/** ISO week id 'YYYY-Www' */
export function weekId(t = Date.now()) {
  const d = new Date(t); d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() + 3 - ((d.getDay() + 6) % 7));
  const w1 = new Date(d.getFullYear(), 0, 4);
  const wk = 1 + Math.round(((d - w1) / 86400000 - 3 + ((w1.getDay() + 6) % 7)) / 7);
  return `${d.getFullYear()}-W${String(wk).padStart(2, '0')}`;
}
export const monthId = (t = Date.now()) => dayId(t).slice(0, 7);
/** small deterministic hash → [0, 1) generator (date-seeded challenge / store rotations; the same for everyone) */
export function seeded(str) {
  let h = 2166136261; for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
  return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; };
}

class ProgressStore {
  constructor() { this.data = defaultProgress(); this.rewound = false; this._now = null; this.load(); }
  /** the clock the store trusts (tests can pin it with setNow) */
  now() { return this._now ?? Date.now(); }
  setNow(t) { this._now = t; this.touch(); }
  load() {
    let saved = null;
    try { saved = JSON.parse(globalThis.localStorage?.getItem(KEY) || 'null'); } catch { saved = null; }
    this.data = merge(defaultProgress(), saved);
    this.touch();
    return this.data;
  }
  save() { try { globalThis.localStorage?.setItem(KEY, JSON.stringify(this.data)); } catch { /* storage full / blocked: keep in memory */ } }
  /** clock guard: advance lastSeen; flag a rewound clock (claims freeze while it is) */
  touch() {
    const t = this.now(), d = this.data;
    if (d.lastSeen && t < d.lastSeen - REWIND_SLACK) { if (!this.rewound) { this.rewound = true; emit('progress:clock', { rewound: true }); } return false; }
    if (this.rewound) { this.rewound = false; emit('progress:clock', { rewound: false }); }
    if (t > d.lastSeen) d.lastSeen = t;
    return true;
  }
  /** today's id, or null while the clock is rewound (nothing day-based may advance) */
  today() { return this.touch() ? dayId(this.now()) : null; }
  thisWeek() { return this.touch() ? weekId(this.now()) : null; }
  thisMonth() { return this.touch() ? monthId(this.now()) : null; }
  /** display-only ids from the latest trusted time (used to draw calendars while the clock is rewound) */
  shownWeek() { return weekId(this.data.lastSeen || this.now()); }
  shownMonth() { return monthId(this.data.lastSeen || this.now()); }

  // ---- wallet
  get treats() { return this.data.treats | 0; }
  /** add Treats (capped); returns how many actually landed */
  addTreats(n, why = '') {
    n = Math.max(0, Math.round(n || 0));
    const room = Math.max(0, WALLET_CAP - this.treats), got = Math.min(n, room);
    if (got > 0) { this.data.treats = this.treats + got; this.save(); emit('treats:change', { treats: this.data.treats, delta: got, why }); }
    if (got < n) emit('treats:full', { lost: n - got });
    return got;
  }
  /** spend Treats; false (nothing changes) when short */
  spend(n, why = '') {
    n = Math.max(0, Math.round(n || 0));
    if (this.treats < n) return false;
    this.data.treats = this.treats - n; this.save();
    emit('treats:change', { treats: this.data.treats, delta: -n, why });
    return true;
  }

  // ---- inventory ('outfits' ids are `hero:index`, like style.heroOutfit)
  owns(kind, id) { return (this.data.inventory[kind] || []).includes(id); }
  grant(kind, id) {
    const L = this.data.inventory[kind] || (this.data.inventory[kind] = []);
    if (L.includes(id)) return false;
    L.push(id); this.save(); emit('inventory:grant', { kind, id });
    return true;
  }
  count(kind) { return (this.data.inventory[kind] || []).length; }

  // ---- counters
  bump(name, n = 1) { const c = this.data.stats.counters; c[name] = (c[name] || 0) + n; return c[name]; }
  counter(name) { return this.data.stats.counters[name] || 0; }
  /** the per-day log, rolled over to today (unchanged while the clock is rewound) */
  day() {
    const id = this.today(), L = this.data.dayLog;
    if (id && L.date !== id) Object.assign(L, { date: id, matches: 0, wins: 0, firstWin: false, bossClears: 0, playSec: 0 });
    return L;
  }
  reset() { this.data = defaultProgress(); this.save(); emit('treats:change', { treats: 0, delta: 0, why: 'reset' }); }
}

export const Progress = new ProgressStore();
