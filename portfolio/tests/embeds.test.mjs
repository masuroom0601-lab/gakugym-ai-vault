import test, { after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const { chromium } = createRequire(import.meta.url)('playwright');
const DIST = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'dist');
const WIDTHS = { pc: 1280, sp: 390 };
const FORBIDDEN = ['日本で最も売れた', 'Gritters', '僕を壊した', '勇者サークル②', '1,700', '1700', 'アニメ', 'ASMR'];
const MAX_BYTES = 1.5 * 1024 * 1024;

const embeds = () => fs.existsSync(DIST) ? fs.readdirSync(DIST).filter(f => f.endsWith('.embed.html')).map(f => f.replace('.embed.html', '')) : [];
const sizes = {};
let browser;

async function renderEmbed(name, width) {
  browser ??= await chromium.launch();
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  await page.goto('file://' + path.join(DIST, `${name}.embed.html`));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForLoadState('load');
  const height = await page.evaluate(() => Math.ceil(document.body.scrollHeight) + 8);
  return { page, height };
}

after(async () => {
  await browser?.close();
  if (fs.existsSync(DIST)) fs.writeFileSync(path.join(DIST, 'sizes.json'), JSON.stringify(sizes, null, 2));
});

test('build produces the hero embed', () => {
  assert.ok(embeds().includes('hero'), 'dist/hero.embed.html missing; run node portfolio/build.mjs');
});

for (const name of embeds()) {
  for (const [label, width] of Object.entries(WIDTHS)) {
    test(`${name} @${width}: no horizontal overflow, images load, no forbidden text`, async () => {
      const { page, height } = await renderEmbed(name, width);
      sizes[name] = { ...sizes[name], [label]: height };
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      assert.ok(overflow <= 0, `horizontal overflow ${overflow}px`);
      const broken = await page.evaluate(() => [...document.images].filter(i => !i.naturalWidth).map(i => i.alt || i.src.slice(0, 40)));
      assert.deepEqual(broken, []);
      const text = (await page.innerText('body')) + (await page.content()).replace(/data:[^"')]+/g, '');
      for (const w of FORBIDDEN) assert.ok(!text.includes(w), `forbidden text: ${w}`);
      const bad = await page.evaluate(() => [...document.querySelectorAll('a[target=_blank]')].filter(a => !/noopener/.test(a.rel)).map(a => a.href));
      assert.deepEqual(bad, [], 'target=_blank without rel=noopener');
      await page.close();
    });
  }
  test(`${name}: file size within budget`, () => {
    assert.ok(fs.statSync(path.join(DIST, `${name}.embed.html`)).size <= MAX_BYTES);
  });
}

// ---- Task 2: hero ----
test('hero: title, tagline and two top-targeted CTAs', async () => {
  const { page } = await renderEmbed('hero', WIDTHS.pc);
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  assert.ok(text.includes('“AI感”を省き“人間らしさ”を表現するオールラウンドクリエイター'));
  assert.ok(text.includes('伝えたいを、物語に。'));
  for (const [label, href] of [['PR漫画を依頼したい', '#manga'], ['Webページを依頼したい', '#web']]) {
    const a = page.locator(`.cta a[href="${href}"]`);
    assert.equal(await a.count(), 1, href);
    assert.ok((await a.innerText()).includes(label));
    assert.equal(await a.getAttribute('target'), '_top');
  }
  await page.close();
});

// ---- Task 3: manga ----
test('manga: works listed, Amazon link, no buy button for 勇者サークル, no empty links', async () => {
  const { page } = await renderEmbed('manga', WIDTHS.pc);
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  for (const s of ['MANGA', '01', '02', '勇者サークル', '受験生へ、「頑張る」のをやめましょう']) assert.ok(text.includes(s), s);
  assert.equal(await page.locator('a[href^="https://www.amazon.co.jp/dp/B0HVHG7JF5"]').count(), 1);
  assert.equal(await page.locator('#yusha a').count(), 0, '勇者サークルに購入ボタンは置かない（試し読みPDF未設定の間はリンクなし）');
  assert.equal(await page.locator('a[href=""], a[href="#"]').count(), 0, 'empty links');
  assert.equal(await page.locator('img[alt*="第1話"]').count(), 2, 'sample pages');
  await page.close();
});

// ---- Task 4: web ----
test('web: three numbered works linking to the live sites', async () => {
  const { page } = await renderEmbed('web', WIDTHS.pc);
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  for (const s of ['WEB', '01', '02', '03', 'CAPSENTERTAINMENTFES', 'オンライン個別指導塾「学ジム」', '学ジム（英語）LP']) assert.ok(text.includes(s), s);
  const hrefs = await page.locator('a.work').evaluateAll(as => as.map(a => a.getAttribute('href')));
  assert.deepEqual(hrefs, [
    'https://campanion.jp/event/fes/2027-winter/',
    'https://readdy.cc/preview/c9f71243-45d6-4dcc-bba3-084d11f4fe39/11751732',
    'https://england-mdtjig.manus.space/',
  ]);
  assert.equal(await page.locator('a.work img[alt]:not([alt=""])').count(), 3);
  await page.close();
});

// ---- Task 5: others + sns ----
test('others: posters, leaflet and videos link to their sources', async () => {
  const { page } = await renderEmbed('others', WIDTHS.pc);
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  for (const s of ['OTHERS', 'ポスター', 'リーフレット', '動画', 'MISSCONKING', '夏休み理科実験教室']) assert.ok(text.includes(s), s);
  const hrefs = await page.locator('a[href^="http"]').evaluateAll(as => as.map(a => a.getAttribute('href')));
  assert.ok(hrefs.includes('https://drive.google.com/file/d/17iXK9w2PzjmmPxKNamDlizUoi-yVii_r/view'));
  assert.ok(hrefs.some(h => h.startsWith('https://onedrive.live.com/')));
  assert.ok(hrefs.includes('https://www.instagram.com/reel/Dgr3cqjTOd0/'));
  assert.ok(hrefs.includes('https://www.instagram.com/reel/DcGklzFTyZC/'));
  assert.equal(await page.locator('a[href=""], a[href="#"]').count(), 0);
  await page.close();
});

test('sns: numbers shown, only the Instagram English account is linked', async () => {
  const { page } = await renderEmbed('sns', WIDTHS.pc);
  const text = (await page.innerText('body')).replace(/\s+/g, '');
  for (const s of ['SNS', '総フォロワー2,000人以上', '最高閲覧数12.9万ビュー', '自主運用']) assert.ok(text.includes(s), s);
  const hrefs = await page.locator('a[href]').evaluateAll(as => as.map(a => a.getAttribute('href')));
  assert.deepEqual(hrefs, ['https://www.instagram.com/Massuenglish5/']);
  await page.close();
});

// ---- Task 6: contact ----
test('contact: mailto link with the subject, address visible', async () => {
  const { page } = await renderEmbed('contact', WIDTHS.pc);
  const a = page.locator('a[href^="mailto:maspica74maspica@gmail.com?subject="]');
  assert.equal(await a.count(), 1);
  assert.ok((await a.getAttribute('href')).endsWith('subject=PR%E5%88%B6%E4%BD%9C%E3%81%AE%E3%81%94%E7%9B%B8%E8%AB%87'));
  assert.ok((await page.innerText('body')).includes('maspica74maspica@gmail.com'));
  assert.ok((await page.innerText('body')).replace(/\s+/g, '').includes('相談する'));
  await page.close();
});
