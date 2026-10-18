// Controller wording for the in-game text prompts. The prompt strings (main.js tutorial hints, SpecialSystem.prompt in
// src/game/specials.js) are written for keyboard + mouse; while a controller is the device in use this rewrites the
// key names into action glyph tokens ({@fire} …, rendered by ui-icons.js richText through the live bindings), so the
// game code that writes them stays untouched. Keyboard text is returned unchanged.
const RULES = [
  [/RMB \/ E\b/g, '{@sub}'],
  [/\bLMB\b/g, '{@fire}'],
  [/\bRMB\b/g, '{@sub}'],
  [/\bSHIFT\b/g, '{@swim}'],
  [/\bSPACE\b/g, '{@jump}'],
  [/\bTAB\b/g, '{@map}'],
  [/\b([Pp]ress) C\b/g, '$1 {@cheer}'],
  [/\b([Pp]ress) F\b/g, '$1 {@special}'],
  [/\bL to change loadout\b/g, '{@map} to change loadout'],
  [/\bESC\b/g, '{Start}'],
  [/Move the mouse/g, 'Move a stick'],
  [/\bclick to\b/g, '{@fire} to'],
];
const cache = new Map();
export function padifyPrompt(str) {
  if (!str) return str;
  let v = cache.get(str);
  if (v === undefined) {
    v = str;
    for (const [re, rep] of RULES) v = v.replace(re, rep);
    if (cache.size > 200) cache.clear();
    cache.set(str, v);
  }
  return v;
}
