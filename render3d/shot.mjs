// node shot.mjs <page> <out.jpg>  - rendert ein Bild
import puppeteer from 'puppeteer-core'; import fs from 'fs';
const [page, out] = process.argv.slice(2);
const b = await puppeteer.launch({executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
const p = await b.newPage(); await p.setViewport({width: 1080, height: 1920});
p.on('pageerror', e => console.log('err:', e.message)); p.on('console', m => { const t = m.text(); if (!t.includes('GPU stall')) console.log('page:', t); });
await p.goto('http://127.0.0.1:8765/' + page); await p.waitForFunction('window.ready === true', {timeout: 120000});
const d = await p.evaluate(() => window.renderFrame(0));
fs.writeFileSync(out, Buffer.from(d.split(',')[1], 'base64')); await b.close();
