// Usage: node site-src/preview.mjs /path/ [/path2/ ...]  -> /tmp scratch previews (not committed)
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
const SITE = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'site');
const OUT = process.env.PREVIEW_DIR ?? '/tmp/claude-0/s/382152496484/scratchpad';
const srv = http.createServer((q, r) => { let f = path.join(SITE, q.url.split('?')[0]); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': { '.html': 'text/html; charset=utf-8', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml' }[path.extname(f)] ?? 'text/plain' }); r.end(fs.readFileSync(f)); }).listen(0);
const base = `http://127.0.0.1:${srv.address().port}`; const b = await chromium.launch();
for (const p of process.argv.slice(2)) for (const [l, w] of [['pc', 1280], ['sp', 390]]) { const pg = await b.newPage({ viewport: { width: w, height: 900 } }); await pg.goto(base + p); await pg.waitForTimeout(900); await pg.screenshot({ path: `${OUT}/${p.replace(/\//g, '_') || 'top'}-${l}.png`, fullPage: true }); await pg.close(); }
await b.close(); srv.close();
