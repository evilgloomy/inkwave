// Stage skins — visual-only re-themes of existing stages (murals / posters / bands, strip-0 banner, palette, lighting,
// display name). A skin never touches gameplay: layouts, colliders, lightmaps, spawns and zones are the base stage's.
//
// A skin lives in assets/skins/<id>/:
//   skin.json                     { id, name, banner?: { file, w, h }, strips?: { "1"|"2"|"3": { file } }, stages: [stageId, …] }
//                                 strips: the shared 2048×256 rows 1–3 of the mural atlas (chevrons / kiosk / shipping)
//   <stage>/stage-theme.json      asset-kit/schemas/stage-theme.schema.json, plus the keys this loader reads:
//     displayName, blurb          stage-select name / blurb while the skin is on
//     murals { "<id>": { file, w, h, mode? } }   PNG drawn into that mural slot's atlas rect (ids 4…11; murals.js);
//                                 mode 'over' paints it on top of the code-drawn slot art instead of replacing it
//     banner { file, w, h }       strip 0 (the shared 2048×256 banner) for this stage; else the skin's banner
//     lighting { <preset>|day|sunset: { THEMES key: hex } }   environment.js theme overrides (day = the stage's day
//                                 preset, sunset = its dusk preset, or name the preset itself, e.g. golden)
//     surfaces { <SURF name>: { tint } }   block colour for every layout block on that stage surface
//     paletteK { key: hex }       the stage prop pack's local palette (props register it with H.stagePalette)
//     bannerFaces [{ tag, n }]    layout faces (block tag + outward normal) that show strip 0 under this skin
//     signs { <signArt key>: file }   replacement sign-board PNGs (signage.js layout.signArt) for this stage
//   File paths are relative to the stage folder (the skin banner: to the skin folder).
// The code-drawn murals stay the fallback: a slot without a PNG (or a PNG that fails to load) keeps its procedural art.
//
// Pick: settings.stageSkin (default DEFAULT_SKIN = 'shiba'; 'base' = Classic), or ?skin=<id> in the URL (wins, for tools / screenshots).
export const SKINS = {
  base: { id: 'base', name: 'Classic', stages: [] },
  shiba: { id: 'shiba', name: 'Shiba Splash', root: 'assets/skins/shiba',
    stages: ['tidewater', 'kelpline', 'halyard', 'saltpan', 'crossmarket', 'lockgate', 'terraces', 'harbour', 'rainline', 'cargo'] },
  // Shiba expansion seasonal skins (Phase 2, tools/expansion/stage_skins.py) — free for everyone. A child skin re-themes
  // its own stages and falls back to its parent (shiba) on every other stage.
  shiba_lantern: { id: 'shiba_lantern', name: 'Lantern Night', root: 'assets/skins/shiba_lantern', parent: 'shiba', season: 1,
    stages: ['tidewater', 'crossmarket', 'lockgate', 'terraces'] },
  shiba_snow: { id: 'shiba_snow', name: 'Snow Day', root: 'assets/skins/shiba_snow', parent: 'shiba', season: 2,
    stages: ['crossmarket', 'harbour', 'halyard', 'kelpline'] },
};
export const DEFAULT_SKIN = 'shiba';   // SHIBA SPLASH branding is the default look; 'base' = the Classic (upstream) art
export const SKIN_OPTIONS = [SKINS.shiba, SKINS.shiba_lantern, SKINS.shiba_snow, SKINS.base].map((s) => [s.id, s.name]);   // the brand default first

let active = 'base';
const themes = new Map();     // `${skin}/${stage}` → loaded theme (or null when it failed)
const manifests = new Map();  // skin → skin.json (or null)
const palettes = new Map();   // stageId → { K, base } (prop-pack palettes registered at pack load)

export const activeSkin = () => active;
export function setActiveSkin(id) { active = SKINS[id] ? id : 'base'; return active; }
/** the skin that actually dresses a stage under `skin`: itself, else its parent chain (seasonal skins → shiba), else null */
export function skinOwner(stageId, skin = active) {
  for (let s = skin, n = 0; s && SKINS[s] && n < 4; s = SKINS[s].parent, n++) if (SKINS[s].stages.includes(stageId)) return s;
  return null;
}
export const skinCovers = (stageId, skin = active) => !!skinOwner(stageId, skin);

const loadImage = (url) => new Promise((res) => {
  if (typeof Image === 'undefined') { res(null); return; }
  const im = new Image();
  im.decoding = 'async';
  im.onload = () => res(im);
  im.onerror = () => { console.warn('[inkwave] skin image failed', url); res(null); };
  im.src = url;
});
async function fetchJSON(url) {
  try { const r = await fetch(url, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch { return null; }
}

async function manifest(skin) {
  if (manifests.has(skin)) return manifests.get(skin);
  const S = SKINS[skin];
  const m = S && S.root ? await fetchJSON(`${S.root}/skin.json`) : null;
  if (m && m.banner && m.banner.file) m.bannerImg = await loadImage(`${S.root}/${m.banner.file}`);
  if (m && m.strips) {
    m.stripImgs = {};
    await Promise.all(Object.entries(m.strips).map(async ([k, d]) => { if (d && d.file) m.stripImgs[k] = await loadImage(`${S.root}/${d.file}`); }));
  }
  manifests.set(skin, m);
  return m;
}

// Load (once) the active skin's theme for a stage; resolves to the theme or null (base skin / stage not covered).
export async function ensureStageTheme(stageId, skin0 = active) {
  const skin = skinOwner(stageId, skin0);
  if (!skin) return null;
  const key = `${skin}/${stageId}`;
  if (themes.has(key)) return themes.get(key);
  const S = SKINS[skin], dir = `${S.root}/${stageId}`;
  const [m, t] = await Promise.all([manifest(skin), fetchJSON(`${dir}/stage-theme.json`)]);
  if (t) {
    const imgs = {};
    await Promise.all(Object.entries(t.murals || {}).map(async ([id, d]) => { if (d && d.file) imgs[id] = await loadImage(`${dir}/${d.file}`); }));
    t.muralImgs = imgs;
    t.bannerImg = t.banner && t.banner.file ? await loadImage(`${dir}/${t.banner.file}`) : (m && m.bannerImg) || null;
    t.stripImgs = (m && m.stripImgs) || null;
    if (t.signs) t.signUrls = Object.fromEntries(Object.entries(t.signs).map(([k, f]) => [k, `${dir}/${f}`]));
  } else console.warn('[inkwave] skin theme missing', key);
  themes.set(key, t || null);
  return t || null;
}
export async function preloadSkin(skin = active) {
  const ids = new Set(); for (let s = skin, n = 0; s && SKINS[s] && n < 4; s = SKINS[s].parent, n++) for (const id of SKINS[s].stages) ids.add(id);
  await Promise.all([...ids].map((id) => ensureStageTheme(id, skin)));
}
// Synchronous lookup (after ensureStageTheme / preloadSkin): the active skin's theme for a stage, or null.
export const stageTheme = (stageId) => { const o = skinOwner(stageId); return (o && themes.get(`${o}/${stageId}`)) || null; };

// --- lighting: overrides for environment.js THEMES, keyed by preset name, for this stage under the active skin
export function lightingOverrides(stageId, times = {}) {
  const L = stageTheme(stageId)?.lighting;
  if (!L) return null;
  const out = {};
  for (const [k, v] of Object.entries(L)) {
    const preset = k === 'day' ? times.day || 'day' : k === 'sunset' ? times.dusk || 'sunset' : k;
    out[preset] = { ...(out[preset] || {}), ...v };
  }
  return out;
}

// --- level blocks (visual only — the geometry, and so the lightmap hash, never changes); returns a new layout:
//   surfaces { <SURF name>: { tint } }      recolour every block on that stage surface
//   bannerFaces [{ tag, n: [x, y, z] }]     hang strip 0 (the banner) on that face of every block with the tag
export function skinLayout(stageId, layout, SURF) {
  const t = stageTheme(stageId);
  if (!t || !layout) return layout;
  const tint = new Map();
  for (const [name, d] of Object.entries(t.surfaces || {})) if (SURF && SURF[name] != null && d && d.tint) tint.set(SURF[name], d.tint);
  const faces = (t.bannerFaces || []).filter((f) => f && f.tag && Array.isArray(f.n));
  const signArt = t.signUrls && layout.signArt ? { ...layout.signArt, ...t.signUrls } : null;
  if (!tint.size && !faces.length) return signArt ? { ...layout, signArt } : layout;
  const re = (list) => (list || []).map((b) => {
    let o = b;
    if (tint.has(b.pattern)) o = { ...o, color: tint.get(b.pattern) };
    const fs = faces.filter((f) => f.tag === b.tag);
    if (fs.length) o = { ...o, mural: [...(b.mural || []).filter((m) => !fs.some((f) => f.n.every((v, i) => v === m.n[i]))), ...fs.map((f) => ({ n: f.n, id: 0 }))] };
    return o;
  });
  return { ...layout, single: re(layout.single), half: re(layout.half), ...(signArt ? { signArt } : {}) };
}

// --- prop palettes: a stage pack hands its local palette object K over once (H.stagePalette(id, K)); applying a skin
// rewrites its entries in place before that stage's props are built, and the base skin restores the originals.
export function registerStagePalette(stageId, K) { if (K && !palettes.has(stageId)) palettes.set(stageId, { K, base: { ...K } }); return K; }
export function applyStagePalette(stageId) {
  const p = palettes.get(stageId);
  if (!p) return;
  for (const k of Object.keys(p.K)) if (!(k in p.base)) delete p.K[k];
  Object.assign(p.K, p.base);
  const over = stageTheme(stageId)?.paletteK;
  if (over) for (const [k, v] of Object.entries(over)) if (k in p.base && /^#[0-9a-f]{6}$/i.test(v)) p.K[k] = v;
}

// --- stage-select names: the MAPS entries take the skin's displayName / blurb (baseName / baseBlurb keep the originals)
export function applyStageNames(maps) {
  for (const m of maps || []) {
    if (m.baseName == null) { m.baseName = m.name; m.baseBlurb = m.blurb; }
    const t = stageTheme(m.id);
    m.name = (t && t.displayName) || m.baseName;
    m.blurb = (t && t.blurb) || m.baseBlurb;
  }
}
