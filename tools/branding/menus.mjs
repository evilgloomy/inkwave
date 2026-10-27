// Branding review: screenshots of the loading screen, every main menu screen and a results screen (a 10 s autostart
// match), plus console errors / failed requests. usage: node tools/branding/menus.mjs [--out dir] [--tag name]
//   [--base http://localhost:8490] [--skin shiba] [--w 1280 --h 720]
import puppeteer from 'puppeteer-core';
import { chromePath, gpuArgs } from '../chrome.mjs';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const OUT = opt('out', 'shots/branding'), BASE = opt('base', 'http://localhost:8490'), tag = opt('tag', 'menus');
const W = +opt('w', 1280), H = +opt('h', 720), skin = opt('skin', null);
mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: chromePath(), headless: 'new', args: gpuArgs([`--window-size=${W},${H}`]), defaultViewport: { width: W, height: H }, protocolTimeout: 1200000 });
setTimeout(() => { console.log('WATCHDOG'); browser.process()?.kill('SIGKILL'); process.exit(2); }, 1700000).unref();
const logs = [], bad = [];
const watch = (page) => {
  page.on('console', (m) => { const t = m.type(); if (t === 'error' || t === 'warn' || t === 'warning') logs.push(`[${t}] ${m.text()}`); });
  page.on('pageerror', (e) => logs.push(`[pageerror] ${e.message}`));
  page.on('requestfailed', (r) => bad.push(`FAILED ${r.url().replace(BASE, '')}`));
  page.on('response', (r) => { if (r.status() >= 400 && !r.url().includes('__inkwave_error')) bad.push(`${r.status()} ${r.url().replace(BASE, '')}`); });
};
const settings = () => { try { localStorage.setItem('inkwave.settings', JSON.stringify({ quality: 'low', qualityChosen: true, shadows: true, shadowsChosen: true, bloom: true })); } catch { /* */ } };
const q = [skin ? `skin=${skin}` : '', process.argv.includes('--no-news') ? 'news=0' : ''].filter(Boolean).join('&');   // --no-news: skip the What's-New card
// 1) menus
let page = await browser.newPage(); watch(page); await page.evaluateOnNewDocument(settings);
await page.goto(`${BASE}/?${q}`, { waitUntil: 'domcontentloaded', timeout: 300000 });
await sleep(1500); await page.screenshot({ path: join(OUT, `${tag}-00-loading.png`) });
await page.waitForFunction('window.__G && __G.menus && __G.menus.current && __G.menus.current !== "loading"', { timeout: 900000, polling: 500 });
await sleep(6000); await page.screenshot({ path: join(OUT, `${tag}-01-title.png`) });
const screens = ['main', 'mode', 'loadout', 'locker', 'settings', 'howto', 'credits', 'online', 'results'];   // results: the demo result set
for (const [i, s] of screens.entries()) {
  try { await page.evaluate((s) => __G.menus.show(s, { push: true }), s); } catch (e) { logs.push(`show ${s}: ${e.message}`); }
  await sleep(s === 'credits' ? 9000 : 5000);
  await page.screenshot({ path: join(OUT, `${tag}-${String(i + 2).padStart(2, '0')}-${s}.png`) });
}
const title = await page.title();
await page.close();
// 2) a 10 s match → results (skip with --no-results)
if (process.argv.includes('--no-results')) { console.log(JSON.stringify({ title }), '\nbad requests:', JSON.stringify(bad), '\nconsole:', JSON.stringify(logs)); await browser.close(); process.exit(0); }
page = await browser.newPage(); watch(page); await page.evaluateOnNewDocument(settings);
await page.goto(`${BASE}/?${q}&autostart=10&autopilot`, { waitUntil: 'load', timeout: 300000 });
try {
  await page.waitForFunction('window.__G && __G.menus && __G.menus.current === "results"', { timeout: 1200000, polling: 1000 });
  await sleep(8000); await page.screenshot({ path: join(OUT, `${tag}-20-results.png`) });
} catch (e) { logs.push('results: ' + e.message); await page.screenshot({ path: join(OUT, `${tag}-20-results-timeout.png`) }); }
console.log(JSON.stringify({ title }));
console.log('bad requests:', JSON.stringify([...new Set(bad)]));
console.log('console:', JSON.stringify([...new Set(logs)].filter((l) => !/KHR_parallel|GPU stall|ReadPixels/.test(l))));
await browser.close(); process.exit(0);
