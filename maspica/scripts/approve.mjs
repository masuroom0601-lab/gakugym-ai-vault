import { loadPosts, savePost } from './lib.mjs';
const id = process.argv[2];
const hit = loadPosts().find((x) => x.post.id === id);
if (!hit) { console.error(`post "${id}" not found`); process.exit(1); }
if (hit.post.published) { console.error('already published'); process.exit(1); }
hit.post.approved = true; hit.post.attempts = 0; delete hit.post.last_error;
savePost(hit.path, hit.post);
console.log(`approved ${id}`);
