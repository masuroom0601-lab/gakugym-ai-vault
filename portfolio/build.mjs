// Usage: node portfolio/build.mjs  -> portfolio/dist/<name>.embed.html (self-contained)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const SRC = path.join(ROOT, 'src');
const MIME = { '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml' };
const links = JSON.parse(fs.readFileSync(path.join(SRC, 'links.json'), 'utf8'));
const baseCss = fs.readFileSync(path.join(SRC, 'base.css'), 'utf8');

const dataUri = rel => {
  const file = path.join(ROOT, rel);
  if (!fs.existsSync(file)) throw new Error(`missing asset: ${rel}`);
  return `data:${MIME[path.extname(file)]};base64,${fs.readFileSync(file).toString('base64')}`;
};

export function build(html) {
  return html
    .replace(/<a\b[^>]*\bdata-if="(\w+)"[^>]*>[\s\S]*?<\/a>\s*/g, (m, k) => (links[k] ? m : '')) // drop buttons whose link is not set yet
    .replace('<!--@base-->', `<style>${baseCss}</style>`)
    .replace(/\{\{(\w+)\}\}/g, (_, k) => {
      if (!(k in links)) throw new Error(`unknown link key: ${k}`);
      return links[k].replace(/&/g, '&amp;');
    })
    .replace(/(src="|url\()(assets\/[^"')]+)/g, (_, p, rel) => p + dataUri(rel));
}

fs.mkdirSync(path.join(ROOT, 'dist'), { recursive: true });
for (const f of fs.readdirSync(SRC).filter(f => f.endsWith('.html'))) {
  const out = path.join(ROOT, 'dist', f.replace('.html', '.embed.html'));
  fs.writeFileSync(out, build(fs.readFileSync(path.join(SRC, f), 'utf8')));
  console.log(`built ${path.relative(ROOT, out)} (${Math.round(fs.statSync(out).size / 1024)} KB)`);
}
