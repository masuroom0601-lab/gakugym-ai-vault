import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const { chromium } = createRequire(import.meta.url)('playwright');
const SRC = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const SITE = path.join(SRC, '..', 'site');
const config = JSON.parse(fs.readFileSync(path.join(SRC, 'site.config.json'), 'utf8'));
const pageList = JSON.parse(fs.readFileSync(path.join(SRC, 'pages.json'), 'utf8'));
const FORBIDDEN = ['日本で最も売れた', 'Gritters', '僕を壊した', '勇者サークル②', '1,700', '1700', 'アニメ', 'ASMR'];
const WIDTHS = [1280, 390];

const fileFor = p => path.join(SITE, p.endsWith('/') ? p + 'index.html' : p);
const pages = () => pageList.map(p => ({ ...p, file: fileFor(p.path), html: fs.existsSync(fileFor(p.path)) ? fs.readFileSync(fileFor(p.path), 'utf8') : '' }));
const lum = hex => { const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

let server, base, browser;
before(async () => {
  server = http.createServer((req, res) => {
    let f = path.join(SITE, decodeURIComponent(req.url.split('?')[0]));
    if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
    if (!fs.existsSync(f)) { res.writeHead(404); return res.end('nf'); }
    const t = { '.html': 'text/html', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.xml': 'application/xml', '.txt': 'text/plain' }[path.extname(f)] || 'application/octet-stream';
    res.writeHead(200, { 'content-type': t + '; charset=utf-8' }); res.end(fs.readFileSync(f));
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  base = `http://127.0.0.1:${server.address().port}`;
  browser = await chromium.launch();
});
after(async () => { await browser?.close(); server?.close(); });

async function render(p, width = 1280) {
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  const res = await page.goto(base + p, { waitUntil: 'load' });
  assert.ok(res.ok(), `GET ${p} -> ${res.status()}`);
  await page.evaluate(() => document.fonts.ready);
  return { page };
}

test('every page in pages.json is built', () => {
  for (const p of pages()) assert.ok(p.html, `missing ${p.file}`);
});

test('titles and descriptions are unique and within length', () => {
  const titles = new Set(), descs = new Set();
  for (const p of pages()) {
    const t = /<title>([^<]*)<\/title>/.exec(p.html)?.[1] ?? '';
    const d = /<meta name="description" content="([^"]*)"/.exec(p.html)?.[1] ?? '';
    assert.ok(t.length > 0 && t.length <= 45, `${p.path} title length ${t.length}`);
    assert.ok(d.length >= 50 && d.length <= 160, `${p.path} description length ${d.length}`);
    assert.ok(!titles.has(t) && !descs.has(d), `${p.path} duplicate title/description`);
    titles.add(t); descs.add(d);
  }
});

test('lang, single h1, canonical and OGP', () => {
  for (const p of pages()) {
    assert.match(p.html, /<html lang="ja"/);
    assert.equal((p.html.match(/<h1[\s>]/g) || []).length, 1, `${p.path} h1 count`);
    assert.ok(p.html.includes(`<link rel="canonical" href="${config.siteUrl}${p.path}">`), `${p.path} canonical`);
    for (const k of ['og:title', 'og:description', 'og:image', 'og:url']) assert.ok(p.html.includes(`property="${k}"`), `${p.path} ${k}`);
  }
});

test('images have alt, width and height; links resolve; external links are safe', () => {
  for (const p of pages()) {
    for (const m of p.html.matchAll(/<img\b[^>]*>/g)) {
      assert.match(m[0], /alt="[^"]+"/, `${p.path} img alt: ${m[0].slice(0, 60)}`);
      assert.match(m[0], /width="\d+"/); assert.match(m[0], /height="\d+"/);
    }
    for (const m of p.html.matchAll(/<a\b[^>]*href="(\/[^"]*)"/g)) {
      const href = m[1].split('#')[0];
      if (href.endsWith('/')) assert.ok(fs.existsSync(fileFor(href)), `${p.path} -> broken ${href}`);
      else if (!/\.[a-z0-9]+$/.test(href)) assert.fail(`${p.path} link without trailing slash: ${href}`);
      else assert.ok(fs.existsSync(path.join(SITE, href)), `${p.path} -> missing ${href}`);
    }
    for (const m of p.html.matchAll(/<a\b[^>]*target="_blank"[^>]*>/g)) assert.match(m[0], /rel="[^"]*noopener/, `${p.path} noopener`);
  }
});

test('forbidden text never appears; no scripts except JSON-LD', () => {
  for (const p of pages()) {
    for (const w of FORBIDDEN) assert.ok(!p.html.includes(w), `${p.path} contains ${w}`);
    for (const m of p.html.matchAll(/<script\b[^>]*>/g)) assert.match(m[0], /application\/ld\+json/, `${p.path} script`);
  }
});

test('sitemap.xml, robots.txt and 404.html', () => {
  const sm = fs.readFileSync(path.join(SITE, 'sitemap.xml'), 'utf8');
  for (const p of pageList) assert.ok(sm.includes(`<loc>${config.siteUrl}${p.path}</loc>`), `sitemap ${p.path}`);
  assert.ok(fs.readFileSync(path.join(SITE, 'robots.txt'), 'utf8').includes(`Sitemap: ${config.siteUrl}/sitemap.xml`));
  assert.match(fs.readFileSync(path.join(SITE, '404.html'), 'utf8'), /<meta name="robots" content="noindex/);
});

test('style tokens: star palette, reduced motion, contrast, no old palette', () => {
  const css = fs.readFileSync(path.join(SRC, 'style.css'), 'utf8');
  for (const t of ['--night:#0a0e24', '--star:#f5f7ff', '--spica:#9fc2ff']) assert.ok(css.includes(t), t);
  for (const old of ['#e2fb85', '#18171e']) assert.ok(!css.includes(old), `old color ${old}`);
  assert.match(css, /@media\s*\(prefers-reduced-motion:\s*reduce\)/);
  const tok = n => new RegExp(`--${n}:(#[0-9a-fA-F]{6})`).exec(css)?.[1];
  for (const n of ['star', 'muted', 'spica']) assert.ok(contrast(tok(n), tok('night')) >= 4.5, `contrast ${n}`);
});

test('budgets: page HTML <= 100KB, images <= 250KB', () => {
  for (const p of pages()) assert.ok(Buffer.byteLength(p.html) <= 100 * 1024, `${p.path} html size`);
  for (const f of fs.readdirSync(path.join(SITE, 'assets'))) assert.ok(fs.statSync(path.join(SITE, 'assets', f)).size <= 250 * 1024, `asset ${f}`);
});

for (const width of WIDTHS) {
  test(`no horizontal overflow and all images load @${width}`, async () => {
    for (const p of pageList) {
      const { page } = await render(p.path, width);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      assert.ok(over <= 0, `${p.path} overflow ${over}px`);
      const broken = await page.evaluate(() => [...document.images].filter(i => !i.naturalWidth).map(i => i.src));
      assert.deepEqual(broken, [], `${p.path} broken images`);
      await page.close();
    }
  });
}
