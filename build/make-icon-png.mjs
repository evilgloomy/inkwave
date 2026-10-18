// Renders build/icon.svg to build/icon.png (512², transparent) for the Windows and Linux builds, on any OS, with the
// system Chrome (tools/chrome.mjs). electron-builder turns the PNG into the .ico / hicolor icon set itself.
//   node build/make-icon-png.mjs [size]
import puppeteer from 'puppeteer-core';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { chromePath } from '../tools/chrome.mjs';

const here = (f) => fileURLToPath(new URL(f, import.meta.url));
const size = +(process.argv[2] || 512);
const svg = readFileSync(here('./icon.svg'), 'utf8');
const browser = await puppeteer.launch({ executablePath: chromePath(), headless: 'new', args: ['--disable-gpu'] });
try {
  const page = await browser.newPage();
  await page.setViewport({ width: size, height: size, deviceScaleFactor: 1 });
  await page.setContent(`<html><body style="margin:0;background:transparent">${svg.replace('<svg ', `<svg width="${size}" height="${size}" `)}</body></html>`);
  await page.screenshot({ path: here('./icon.png'), omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } });
  console.log(`build/icon.png ${size}×${size}`);
} finally { await browser.close(); }
