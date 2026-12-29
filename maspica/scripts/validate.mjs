import { loadPosts, validatePost, loadBlocklist } from './lib.mjs';
const bl = loadBlocklist(); let bad = 0;
for (const { path, post } of loadPosts()) {
  const errs = validatePost(post, bl);
  if (errs.length) { bad++; console.error(`✗ ${path}\n  - ${errs.join('\n  - ')}`); } else console.log(`✓ ${path}`);
}
process.exit(bad ? 1 : 0);
