// Usage: node site-src/build.mjs [--out DIR] [--config FILE]  -> ../site/ (generated; commit it)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC = path.dirname(fileURLToPath(import.meta.url));
const arg = (n, d) => { const i = process.argv.indexOf(n); return i > 0 ? path.resolve(process.argv[i + 1]) : d; };
const OUT = arg('--out', path.join(SRC, '..', 'site'));
const config = JSON.parse(fs.readFileSync(arg('--config', path.join(SRC, 'site.config.json')), 'utf8'));
const pages = JSON.parse(fs.readFileSync(path.join(SRC, 'pages.json'), 'utf8'));
const layout = fs.readFileSync(path.join(SRC, 'layout.html'), 'utf8');
const css = fs.readFileSync(path.join(SRC, 'style.css'), 'utf8');
const esc = s => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

const nav = cur => pages.map(p => `<a href="${p.path}"${p.path === cur ? ' aria-current="page"' : ''}>${p.nav}</a>`).join('')
  + (pages.some(p => p.path === '/contact/') ? '<a class="btn small" href="/contact/">相談する</a>' : ''); // CTA only once /contact/ exists

function jsonLd() {
  const person = { '@type': 'Person', '@id': `${config.siteUrl}/#person`, name: config.siteName, url: `${config.siteUrl}/`, jobTitle: 'クリエイター（PR漫画・Webページ制作）' };
  const service = (name, type, p) => ({ '@type': 'Service', name, serviceType: type, url: `${config.siteUrl}${p}`, provider: { '@id': person['@id'] }, areaServed: 'JP' });
  const graph = { '@context': 'https://schema.org', '@graph': [person, service('PR漫画の制作', 'PR漫画制作', '/pr-manga/'), service('Webページ（HP・LP）の制作', 'Webページ制作', '/web/')] };
  return `<script type="application/ld+json">${JSON.stringify(graph)}</script>\n`;
}

function render(page, content, { robots = '' } = {}) {
  const vars = {
    title: esc(page.title), description: esc(page.description), canonical: config.siteUrl + page.path,
    ogImage: config.siteUrl + (page.ogImage ?? '/assets/ogp.jpg'), siteName: config.siteName,
    robots, jsonld: page.jsonld ? jsonLd() : '', css, nav: nav(page.path), content,
  };
  return layout.replace(/\{\{(\w+)\}\}/g, (_, k) => (k in vars ? vars[k] : (() => { throw new Error(`unknown placeholder ${k}`); })()));
}

fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });
fs.cpSync(path.join(SRC, 'assets'), path.join(OUT, 'assets'), { recursive: true });

for (const p of pages) {
  const dir = p.path === '/' ? OUT : path.join(OUT, p.path);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'index.html'), render(p, fs.readFileSync(path.join(SRC, 'pages', p.file), 'utf8')));
}
fs.writeFileSync(path.join(OUT, '404.html'), render(
  { path: '/404.html', title: `ページが見つかりません｜${config.siteName}`, description: 'お探しのページは見つかりませんでした。トップページからご覧ください。' },
  '<section class="wrap"><h1 class="big">404</h1><p class="lead">お探しのページは見つかりませんでした。</p><p><a class="btn" href="/">トップへ戻る</a></p></section>',
  { robots: '<meta name="robots" content="noindex">\n' }));
fs.writeFileSync(path.join(OUT, 'sitemap.xml'),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${pages.map(p => `<url><loc>${config.siteUrl}${p.path}</loc></url>`).join('\n')}\n</urlset>\n`);
fs.writeFileSync(path.join(OUT, 'robots.txt'), `User-agent: *\nAllow: /\nSitemap: ${config.siteUrl}/sitemap.xml\n`);
console.log(`built ${pages.length} pages -> site/`);
