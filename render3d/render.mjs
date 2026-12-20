// node render.mjs <page> <outdir> <t0> <t1> [fps] [step]  - rendert Einzelbilder als JPEG
import puppeteer from 'puppeteer-core'; import fs from 'fs';
const [page, out, a, b, fpsS, stepS] = process.argv.slice(2);
const fps = +(fpsS || 30), step = +(stepS || 1);
fs.mkdirSync(out, {recursive: true});
const br = await puppeteer.launch({executablePath: '/usr/bin/google-chrome', protocolTimeout: 600000,
  args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
const p = await br.newPage(); await p.setViewport({width: 1080, height: 1920});
p.on('pageerror', e => console.log('err:', e.message));
p.on('console', m => { const t = m.text(); if (!t.includes('GPU stall') && !t.includes('404')) console.log('page:', t); });
await p.goto('http://127.0.0.1:8765/' + page); await p.waitForFunction('window.ready === true', {timeout: 180000});
const n0 = Math.round(+a * fps), n1 = Math.round(+b * fps);
const t0 = Date.now();
for (let n = n0; n < n1; n += step) {
  const d = await p.evaluate(t => window.renderFrame(t), n / fps);
  fs.writeFileSync(`${out}/f${String(n).padStart(5, '0')}.jpg`, Buffer.from(d.split(',')[1], 'base64'));
  if (n === n0) console.log('erstes Bild', Date.now() - t0, 'ms');
}
console.log('fertig', ((Date.now() - t0) / 1000).toFixed(1), 's');
await br.close();
