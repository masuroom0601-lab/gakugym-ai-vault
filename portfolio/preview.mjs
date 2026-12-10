// Usage: node portfolio/preview.mjs [name...]  -> portfolio/dist/preview/<name>-{pc,sp}.png
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const DIST = path.join(path.dirname(fileURLToPath(import.meta.url)), 'dist');
const names = process.argv.slice(2).length ? process.argv.slice(2) : fs.readdirSync(DIST).filter(f => f.endsWith('.embed.html')).map(f => f.replace('.embed.html', ''));
fs.mkdirSync(path.join(DIST, 'preview'), { recursive: true });
const b = await chromium.launch();
for (const n of names) for (const [l, w] of [['pc', 1280], ['sp', 390]]) {
  const p = await b.newPage({ viewport: { width: w, height: 900 } });
  await p.goto('file://' + path.join(DIST, `${n}.embed.html`));
  await p.waitForLoadState('load'); await p.waitForTimeout(900);
  await p.screenshot({ path: path.join(DIST, 'preview', `${n}-${l}.png`), fullPage: true });
  await p.close();
}
await b.close();
