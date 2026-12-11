// Usage: node site-src/release-check.mjs [--out DIR] [--config FILE]
// Fails (exit 1) while the placeholder domain is still in the config or in the built site.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SRC = path.dirname(fileURLToPath(import.meta.url));
const arg = (n, d) => { const i = process.argv.indexOf(n); return i > 0 ? path.resolve(process.argv[i + 1]) : d; };
const OUT = arg('--out', path.join(SRC, '..', 'site'));
const config = JSON.parse(fs.readFileSync(arg('--config', path.join(SRC, 'site.config.json')), 'utf8'));
const problems = [];
if (/example\.com/.test(config.siteUrl)) problems.push(`siteUrl is still a placeholder: ${config.siteUrl}`);
(function walk(d) {
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const f = path.join(d, e.name);
    if (e.isDirectory()) walk(f);
    else if (/\.(html|xml|txt)$/.test(e.name) && fs.readFileSync(f, 'utf8').includes('example.com')) problems.push(`example.com remains in ${path.relative(OUT, f)}`);
  }
})(OUT);
if (problems.length) { console.error('release-check FAILED:\n- ' + problems.join('\n- ')); process.exit(1); }
console.log('release-check OK: ' + config.siteUrl);
