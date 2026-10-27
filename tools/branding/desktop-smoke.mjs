import puppeteer from 'puppeteer-core';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let b; for (let i = 0; i < 60; i++) { try { b = await puppeteer.connect({ browserURL: 'http://127.0.0.1:9333', defaultViewport: null, protocolTimeout: 1800000 }); break; } catch { await sleep(2000); } }
const errs = [];
let [p] = (await b.pages()).filter((x) => x.url().startsWith('app:'));
p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', (e) => errs.push('pageerror ' + e.message));
await p.waitForFunction('window.__G && __G.menus && __G.menus.current && __G.menus.current !== "loading"', { timeout: 900000, polling: 1000 });
await sleep(6000);
await p.screenshot({ path: '/workspace/scratch/brand/smoke/linux_title.png' });
const info1 = await p.evaluate(() => ({ title: document.title, url: location.href, menu: __G.menus.current, skin: JSON.parse(localStorage.getItem('inkwave.settings') || '{}').stageSkin }));
const base = info1.url.split('?')[0];
await p.goto(base + '?autostart=60&autopilot', { waitUntil: 'load' });
await p.waitForFunction('window.__inkwave && __inkwave.match && __inkwave.match.state==="playing" && __inkwave.match.local', { timeout: 1200000, polling: 1000 });
await sleep(10000);
await p.screenshot({ path: '/workspace/scratch/brand/smoke/linux_match.png' });
const info2 = await p.evaluate(() => ({ state: __inkwave.match.state, t: +__inkwave.match.time.toFixed(1), map: __inkwave.match.mapId || null }));
console.log(JSON.stringify({ info1, info2, errors: [...new Set(errs)].filter((e) => !/__inkwave_error|KHR_parallel/.test(e)) }));
await b.close().catch(() => {}); process.exit(0);
