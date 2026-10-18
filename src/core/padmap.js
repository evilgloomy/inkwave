// Controller layer shared by input.js (which button drives which action), ui-icons.js (which glyph to draw) and the
// menus (the remapping screen). No DOM, no three.js: the UI lab and node tests can import it as is.
//
// Buttons are W3C "standard" Gamepad indices. Xbox names are the canonical KEYS the UI passes around
// (padGlyph('A'), richText('{RT}')): a glyph key is a *position* on the pad, and the family decides how it is drawn —
// 'A' is the bottom face button, drawn A on Xbox, ✕ on PlayStation, a filled bottom dot on a generic pad.
//
// Remapping changes only WHICH button drives an existing action. The action set, thresholds and everything they do in
// the game are unchanged (see docs/CONTROLLER_AUDIT.md).

export const BTN = { A: 0, B: 1, X: 2, Y: 3, LB: 4, RB: 5, LT: 6, RT: 7, View: 8, Start: 9, LS: 10, RS: 11, Up: 12, Down: 13, Left: 14, Right: 15, Guide: 16, Pad: 17 };
// index → glyph key (Up/Down/Left/Right draw as the d-pad with that arm lit)
export const BTN_KEY = ['A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'View', 'Start', 'LS', 'RS', 'Up', 'Down', 'Left', 'Right', 'Guide', 'Pad'];

/** Remappable in-game actions, in the order the remapping screen lists them. Defaults = the bindings the game always
 *  shipped with (player.js before this layer existed), so an untouched install plays exactly as before. */
export const PAD_ACTIONS = [
  { id: 'fire', label: 'Shoot', def: [BTN.RT] },
  { id: 'swim', label: 'Swim · dive', def: [BTN.LT] },
  { id: 'jump', label: 'Jump', def: [BTN.A] },
  { id: 'sub', label: 'Sub weapon', def: [BTN.RB] },
  { id: 'special', label: 'Special', def: [BTN.Y, BTN.RS] },
  { id: 'map', label: 'Map (hold)', def: [BTN.View] },
  { id: 'cheer', label: '"Yeah!" cheer', def: [BTN.Up] },
];
// Fixed, never remappable: Start/Options always pauses (a remap must never lock you out of the pause menu), Guide
// belongs to the OS, and the menus always use A/B/LB/RB/D-pad (the standard console convention).
export const FIXED = { pause: BTN.Start };
const NO_BIND = new Set([BTN.Start, BTN.Guide]);
export const canBind = (i) => Number.isInteger(i) && i >= 0 && i < 18 && !NO_BIND.has(i);

const KEY = 'inkwave.padBindings';
let _bind = null;
const _listeners = new Set();

function defaults() { const o = {}; for (const a of PAD_ACTIONS) o[a.id] = a.def.slice(); return o; }
function store() { try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch { return null; } }

/** The live bindings ({ action: [button, …] }), loaded from localStorage once. Bad / stale entries fall back to defaults. */
export function bindings() {
  if (_bind) return _bind;
  _bind = defaults();
  try {
    const raw = JSON.parse(store()?.getItem(KEY) || 'null');
    if (raw && typeof raw === 'object') {
      for (const a of PAD_ACTIONS) {
        const v = raw[a.id];
        if (Array.isArray(v) && v.length && v.every(canBind)) _bind[a.id] = v.slice(0, 2);
      }
    }
  } catch { /* corrupt entry: defaults */ }
  return _bind;
}
function save() {
  try { store()?.setItem(KEY, JSON.stringify(_bind)); } catch { /* private mode */ }
  for (const f of _listeners) { try { f(_bind); } catch { /* listener bugs never break input */ } }
}
export function onBindingsChange(f) { _listeners.add(f); return () => _listeners.delete(f); }
export function isDefault() { const d = defaults(), b = bindings(); return PAD_ACTIONS.every((a) => String(d[a.id]) === String(b[a.id])); }

/** Bind `action` to `button` (single binding). Any other action that used that button takes this action's old primary
 *  button instead (a swap), so no action is ever left unbound and no button drives two actions. Returns the swapped
 *  action id, or null. */
export function setBinding(action, button) {
  const b = bindings();
  if (!(action in b) || !canBind(button)) return null;
  const old = b[action][0];
  let swapped = null;
  for (const a of PAD_ACTIONS) {
    if (a.id === action) continue;
    const list = b[a.id];
    const k = list.indexOf(button);
    if (k < 0) continue;
    if (list.length > 1) list.splice(k, 1);               // a secondary binding is just dropped
    else { list[0] = old; swapped = a.id; }
  }
  b[action] = [button];
  save();
  return swapped;
}
export function resetBindings() { _bind = defaults(); save(); }
export function buttonsFor(action) { return bindings()[action] || []; }
/** Glyph key of the action's primary button ('RT', 'A', 'Up' …) */
export function keyFor(action) { const i = buttonsFor(action)[0]; return BTN_KEY[i] ?? '?'; }

// ---- controller family -----------------------------------------------------------------------------------------
// From Gamepad.id: Chromium formats it "<name> (STANDARD GAMEPAD Vendor: 054c Product: 0ce6)" on Windows/Linux and
// "054c-0ce6-DualSense Wireless Controller" on macOS / Firefox. Vendor ids: 045e Microsoft, 054c Sony.
export function padFamily(id) {
  const s = String(id || '').toLowerCase();
  if (!s) return 'generic';
  // vendor ids first (they are exact), then names. "Xbox Wireless Controller" must not match the bare
  // "Wireless Controller" that a DualShock 4 reports, so Xbox names are tested before it.
  if (/vendor: ?054c|^054c-/.test(s)) return 'ps';
  if (/vendor: ?045e|^045e-/.test(s)) return 'xbox';
  if (/xbox|xinput|x-box|microsoft/.test(s)) return 'xbox';
  if (/playstation|dualsense|dualshock|ps[345]\b|wireless controller/.test(s)) return 'ps';
  return 'generic';
}

// The family the glyphs draw right now: the setting (settings.padPrompts 'auto' | 'xbox' | 'ps' | 'generic') wins,
// 'auto' follows the last pad that sent input. Xbox is the fallback before any pad was seen (the most common pad).
let _detected = 'xbox', _pref = 'auto';
const _famListeners = new Set();
export function glyphFamily() { return _pref !== 'auto' ? _pref : _detected; }
function famChanged(prev) { const now = glyphFamily(); if (now !== prev) for (const f of _famListeners) { try { f(now); } catch { /* */ } } }
export function setDetectedFamily(f) { const prev = glyphFamily(); _detected = f === 'ps' || f === 'generic' ? f : 'xbox'; famChanged(prev); }
export function setFamilyPref(p) { const prev = glyphFamily(); _pref = ['xbox', 'ps', 'generic'].includes(p) ? p : 'auto'; famChanged(prev); }
export function onFamilyChange(f) { _famListeners.add(f); return () => _famListeners.delete(f); }
export function detectedFamily() { return _detected; }

export const FAMILY_NAME = { xbox: 'Xbox', ps: 'PlayStation', generic: 'Generic' };
/** Short human name of a pad id ("DualSense Wireless Controller"), for the connect toast and the controller screen. */
export function padName(id) {
  let s = String(id || '').replace(/\s*\([^)]*(?:STANDARD GAMEPAD|Vendor:)[^)]*\)\s*$/i, '').replace(/^[0-9a-f]{4}-[0-9a-f]{4}-/i, '').trim();
  if (!s) s = 'Controller';
  return s.length > 40 ? s.slice(0, 38) + '…' : s;
}

// ---- readable names (remapping screen, docs) --------------------------------------------------------------------
const NAMES = {
  xbox: { A: 'A', B: 'B', X: 'X', Y: 'Y', LB: 'LB', RB: 'RB', LT: 'LT', RT: 'RT', View: 'View', Start: 'Menu', LS: 'L-stick click', RS: 'R-stick click', Up: 'D-pad up', Down: 'D-pad down', Left: 'D-pad left', Right: 'D-pad right', Guide: 'Guide', Pad: 'Share' },
  ps: { A: 'Cross', B: 'Circle', X: 'Square', Y: 'Triangle', LB: 'L1', RB: 'R1', LT: 'L2', RT: 'R2', View: 'Create', Start: 'Options', LS: 'L3', RS: 'R3', Up: 'D-pad up', Down: 'D-pad down', Left: 'D-pad left', Right: 'D-pad right', Guide: 'PS', Pad: 'Touchpad' },
  generic: { A: 'Bottom', B: 'Right', X: 'Left', Y: 'Top', LB: 'L1', RB: 'R1', LT: 'L2', RT: 'R2', View: 'Select', Start: 'Start', LS: 'L3', RS: 'R3', Up: 'D-pad up', Down: 'D-pad down', Left: 'D-pad left', Right: 'D-pad right', Guide: 'Home', Pad: 'Button 17' },
};
export function buttonName(key, fam = glyphFamily()) { return (NAMES[fam] || NAMES.xbox)[key] || String(key); }
