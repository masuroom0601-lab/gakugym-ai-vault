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

// ---- Task 2: top page ----
test('top page: copy, numbers, links, structured data and star decoration', async () => {
  const { page } = await render('/');
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  for (const s of ['“AI感”を省き“人間らしさ”を表現するオールラウンドクリエイター', '伝えたいを、物語に。', '総フォロワー2,000人以上', '最高12.9万ビュー', '屋号「maspica」は、おとめ座の一等星「スピカ」にちなんでいます。']) assert.ok(text.includes(s), s);
  const hrefs = await page.locator('a[href^="/"]').evaluateAll(as => as.map(a => a.getAttribute('href')));
  for (const h of ['/pr-manga/', '/web/', '/works/', '/contact/']) assert.ok(hrefs.includes(h), h);
  assert.ok((await page.locator('svg[aria-hidden="true"]').count()) >= 1, 'constellation svg');
  const ld = JSON.parse(await page.locator('script[type="application/ld+json"]').first().innerHTML());
  const types = ld['@graph'].map(n => n['@type']);
  assert.ok(types.includes('Person') && types.includes('Service'));
  for (const n of ld['@graph']) assert.ok((n.url ?? n['@id']).startsWith(config.siteUrl));
  assert.equal(await page.locator('script[type="application/ld+json"]').count(), 1);
  await page.close();
});

// ---- Task 3: /pr-manga/ ----
test('pr-manga page: keyword coverage, works, links', async () => {
  const p = pages().find(x => x.path === '/pr-manga/');
  assert.equal(p.title, 'PR漫画の制作を依頼｜企画・脚本・作画まで｜maspica');
  const { page } = await render('/pr-manga/');
  assert.equal((await page.locator('h1').innerText()).trim(), 'PR漫画の制作を依頼したい方へ');
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  assert.ok((text.match(/PR漫画/g) || []).length >= 5, 'PR漫画 count');
  for (const w of ['依頼', '企画', '脚本', 'ネーム', '写植', '編集', 'お見積り']) assert.ok(text.includes(w), w);
  assert.ok((await page.locator('h2').count()) >= 4, 'h2 count');
  for (const f of ['cover', 'sample-02', 'sample-03']) assert.equal(await page.locator(`img[src*="${f}"][alt*="勇者サークル"]`).count(), 1, f);
  assert.equal(await page.locator('a[href^="https://www.amazon.co.jp/dp/B0HVHG7JF5"]').count(), 1);
  assert.equal(await page.locator('#yusha a').count(), 0, '勇者サークルに購入ボタンは置かない');
  for (const h of ['/contact/', '/flow-faq/']) assert.ok((await page.locator(`a[href="${h}"]`).count()) >= 1, h);
  await page.close();
});

// ---- Task 4: /web/ ----
test('web page: numbered works linking to the live sites', async () => {
  const p = pages().find(x => x.path === '/web/');
  assert.equal(p.title, 'HP・LP制作を依頼｜maspica');
  const { page } = await render('/web/');
  assert.equal((await page.locator('h1').innerText()).trim(), 'Webページ（HP・LP）の制作を依頼したい方へ');
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  for (const s of ['01', '02', '03', 'HP', 'LP', '依頼', 'CAPSENTERTAINMENTFES', 'オンライン個別指導塾「学ジム」', '学ジム（英語）LP']) assert.ok(text.includes(s), s);
  const hrefs = await page.locator('a.work').evaluateAll(as => as.map(a => a.getAttribute('href')));
  assert.deepEqual(hrefs, ['https://campanion.jp/event/fes/2027-winter/', 'https://readdy.cc/preview/c9f71243-45d6-4dcc-bba3-084d11f4fe39/11751732', 'https://england-mdtjig.manus.space/']);
  assert.equal(await page.locator('a.work img[alt]:not([alt=""])').count(), 3);
  assert.ok((await page.locator('a[href="/contact/"]').count()) >= 1);
  await page.close();
});

// ---- Task 5: /works/ ----
test('works page: categories, links, no empty hrefs', async () => {
  const { page } = await render('/works/');
  assert.equal((await page.locator('h1').innerText()).trim(), '制作実績一覧');
  const heads = (await page.locator('h2').allInnerTexts()).join('|').replace(/\s+/g, '');
  for (const s of ['漫画・書籍', 'Webページ', 'ポスター・リーフレット', '動画', 'SNS運用']) assert.ok(heads.includes(s), s);
  const hrefs = await page.locator('main a').evaluateAll(as => as.map(a => a.getAttribute('href')));
  for (const h of ['https://drive.google.com/file/d/17iXK9w2PzjmmPxKNamDlizUoi-yVii_r/view', 'https://www.instagram.com/reel/Dgr3cqjTOd0/', 'https://www.instagram.com/reel/DcGklzFTyZC/', 'https://www.instagram.com/Massuenglish5/']) assert.ok(hrefs.includes(h), h);
  assert.ok(hrefs.some(h => h.startsWith('https://onedrive.live.com/')), 'leaflet');
  assert.equal(hrefs.filter(h => !h || h === '#').length, 0);
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  assert.ok(text.includes('きゃっぷす塾ポスター'));
  assert.ok(!text.includes('記事執筆'));
  await page.close();
});

// ---- Task 6: /flow-faq/ ----
test('flow-faq page: numbered flow, plain-text FAQ, no concrete price or lead time', async () => {
  const { page } = await render('/flow-faq/');
  assert.equal((await page.locator('h1').innerText()).trim(), '制作の流れとよくある質問');
  assert.ok((await page.locator('ol.flow > li').count()) >= 5, 'flow steps');
  assert.ok((await page.locator('.faq h3').count()) >= 3, 'faq h3');
  assert.equal(await page.locator('details').count(), 0);
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  for (const s of ['円', '日以内', '営業日']) assert.ok(!text.includes(s), 'must not include ' + s);
  assert.ok(text.includes('お見積り'));
  await page.close();
});

// ---- Task 7: /contact/ ----
test('contact page: mailto with subject, visible address, nav state', async () => {
  const { page } = await render('/contact/');
  assert.equal((await page.locator('h1').innerText()).trim(), '制作のご相談・お問い合わせ');
  const mail = page.locator('a[href^="mailto:maspica74maspica@gmail.com?subject="]');
  assert.equal(await mail.count(), 1);
  const href = await mail.getAttribute('href');
  assert.equal(decodeURIComponent(href.split('subject=')[1]), 'PR制作のご相談');
  assert.ok((await page.innerText('body')).includes('maspica74maspica@gmail.com'));
  const navHrefs = await page.locator('header nav a').evaluateAll(as => as.map(a => a.getAttribute('href')));
  for (const p of pages()) assert.ok(navHrefs.includes(p.path), p.path);
  assert.equal(await page.locator('header nav a[aria-current="page"]').count(), 1);
  assert.equal(await page.locator('header nav a[aria-current="page"]').getAttribute('href'), '/contact/');
  await page.close();
});

// ---- Task 8: release-check ----
test('release-check fails on the placeholder domain and passes with a real one', async () => {
  const { execFileSync, spawnSync } = await import('node:child_process');
  const os = await import('node:os');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'rc-'));
  const base = JSON.parse(fs.readFileSync(new URL('../site.config.json', import.meta.url), 'utf8'));
  const run = siteUrl => {
    const cfg = path.join(dir, 'c.json'); const out = path.join(dir, 'out');
    fs.writeFileSync(cfg, JSON.stringify({ ...base, siteUrl }));
    execFileSync('node', ['site-src/build.mjs', '--out', out, '--config', cfg]);
    return spawnSync('node', ['site-src/release-check.mjs', '--out', out, '--config', cfg], { encoding: 'utf8' });
  };
  const bad = run('https://example.com');
  assert.equal(bad.status, 1); assert.match(bad.stderr, /example\.com/);
  const good = run('https://masupica.com');
  assert.equal(good.status, 0, good.stderr);
});
