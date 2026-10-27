// Branding review shots: boots a real offline match on a stage (skin + time from the args), freezes it, hides the
// actors and grabs: the layout's overview camera, a view of each team's spawn, and one close-up per mural slot
// (strip 0 banner faces + stage murals 4…11, found from the layout's `mural` faces). Also logs every console
// error / warning and every failed or 4xx/5xx request (the audit's "missing asset" list).
// usage: node tools/branding/shots.mjs <stage> [--skin base|shiba] [--time day|dusk] [--out dir] [--tag name]
//        [--base http://localhost:8490] [--w 1280 --h 720] [--max 6]
// On a box without a GPU: CHROME_EXTRA_ARGS="--use-angle=swiftshader --enable-unsafe-swiftshader" (tools/chrome.mjs).
import puppeteer from 'puppeteer-core';
import { chromePath, gpuArgs } from '../chrome.mjs';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const stage = args[0] || 'tidewater';
const skin = opt('skin', 'base'), time = opt('time', 'day');
const OUT = opt('out', 'shots/branding'), BASE = opt('base', 'http://localhost:8490');
const W = +opt('w', 1280), H = +opt('h', 720), MAX = +opt('max', 6);
const tag = opt('tag', `${stage}-${skin}`);
mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({ executablePath: chromePath(), headless: 'new', args: gpuArgs([`--window-size=${W},${H}`]), defaultViewport: { width: W, height: H, deviceScaleFactor: 1 }, protocolTimeout: 1200000 });
const kill = () => { try { browser.process()?.kill('SIGKILL'); } catch { /* gone */ } };
process.on('exit', kill);
setTimeout(() => { console.log('shots WATCHDOG'); kill(); process.exit(2); }, 1500000).unref();
const page = await browser.newPage();
const logs = [], bad = [];
page.on('console', (m) => { const t = m.type(); if (t === 'error' || t === 'warn' || t === 'warning') logs.push(`[${t}] ${m.text()}`); });
page.on('pageerror', (e) => logs.push(`[pageerror] ${e.message}`));
page.on('requestfailed', (r) => bad.push(`FAILED ${r.url().replace(BASE, '')} ${r.failure()?.errorText || ''}`));
page.on('response', (r) => { if (r.status() >= 400) bad.push(`${r.status()} ${r.url().replace(BASE, '')}`); });
await page.evaluateOnNewDocument(() => {
  try { localStorage.setItem('inkwave.settings', JSON.stringify({ quality: 'low', qualityChosen: true, shadows: true, shadowsChosen: true, bloom: true, matchLength: 180 })); } catch { /* */ }
});
await page.goto(`${BASE}/?map=${stage}&skin=${skin}&time=${time}&autostart=180&autopilot&devstage`, { waitUntil: 'load', timeout: 300000 });
await page.waitForFunction('window.__inkwave && __inkwave.match && __inkwave.match.state==="playing" && __inkwave.match.local', { timeout: 900000, polling: 250 });

const res = await page.evaluate(async (P) => {
  const g = window.__inkwave, G = window.__G;
  const V = g.rig.camera.position.constructor;
  g.debug.freeze();
  if (g.screenfx) { g.screenfx.update = () => { if (g.screenfx.pass) g.screenfx.pass.enabled = false; }; if (g.screenfx.pass) g.screenfx.pass.enabled = false; }
  for (const a of G.actors) { const c = a.character; c.setVisible(false); c.setVisible = function () { this.visible = false; this.root.visible = false; }; }
  const ui = document.getElementById('ui-root'); if (ui) ui.style.visibility = 'hidden';
  const grab = () => G.renderer.domElement.toDataURL('image/png');
  const L = G.level, B = L.bounds;
  const layout = (await import('/src/world/maps.js')).MAP_LAYOUTS[g.layoutId];
  const sk = await import('/src/world/skins.js');
  const theme = sk.stageTheme(g.layoutId);
  const shot = (from, look, fov) => {
    if (fov) G.settings.fov = fov;
    const p = new V(...from), l = new V(...look); g.rig.trauma = 0; g.rig.cinematic(p, p, l, l, 1e6);
    g.debug.step(400); G.paint.clear(); G.projectiles.clear(); G.fx.clear?.(); g.debug.step(34); return grab();
  };
  const fov0 = G.settings.fov, out = [];
  const a = layout.art || { from: [B.maxX + 8, 30, B.minZ - 14], look: [0, 0, 0], fov: 58 };
  out.push(['overview', shot(a.from, a.look, a.fov || fov0)]);
  for (let t = 0; t < 2; t++) {
    const p = L.spawnPads[t]; const dx = -p.x, dz = -p.z, d = Math.hypot(dx, dz) || 1;
    out.push([`spawn${t ? 'B' : 'A'}`, shot([p.x + dx / d * 15, p.y + 7, p.z + dz / d * 15], [p.x - dx / d * 4, p.y + 2, p.z - dz / d * 4], 55)]);
  }
  // mural faces: first block per mural id (+ the skin's banner faces as id 0)
  const blocks = [...(layout.single || []), ...(layout.half || [])].filter((b) => b && b.kind === 'box');
  const faces = new Map();
  for (const b of blocks) for (const m of b.mural || []) if (!faces.has(m.id)) faces.set(m.id, { b, n: m.n });
  for (const f of theme?.bannerFaces || []) { const b = blocks.find((x) => x.tag === f.tag); if (b && !faces.has(0)) faces.set(0, { b, n: f.n }); }
  const ids = [...faces.keys()].sort((x, y) => x - y).slice(0, P.max);
  for (const id of ids) {
    const { b, n } = faces.get(id);
    const c = [0, 1, 2].map((k) => (b.min[k] + b.max[k]) / 2), s = [0, 1, 2].map((k) => b.max[k] - b.min[k]);
    const f = c.map((v, k) => v + n[k] * s[k] / 2);
    const span = Math.max(...s.map((v, k) => (n[k] ? 0 : v)));
    if (n[1] === 1) out.push([`mural${id}`, shot([f[0] + 0.01, f[1] + Math.min(28, Math.max(6, span * 0.9)), f[2] + Math.max(3, span * 0.35)], f, 55)]);
    else { const dd = Math.min(24, Math.max(4.5, span * 1.0)); out.push([`mural${id}`, shot([f[0] + n[0] * dd, f[1] + 1.2, f[2] + n[2] * dd], f, 55)]); }
  }
  G.settings.fov = fov0;
  return { shots: out, info: { stage: g.layoutId, theme: g.theme, skin: sk.activeSkin(), skinTheme: !!theme, muralIds: ids, title: document.title } };
}, { max: MAX });

for (const [n, d] of res.shots) writeFileSync(join(OUT, `${tag}-${n}.png`), Buffer.from(d.split(',')[1], 'base64'));
console.log(JSON.stringify(res.info));
const uniq = (a) => [...new Set(a)];
console.log('bad requests:', JSON.stringify(uniq(bad)));
console.log('console:', JSON.stringify(uniq(logs).filter((l) => !/KHR_parallel|GPU stall|ReadPixels/.test(l))));
await browser.close();
process.exit(0);
