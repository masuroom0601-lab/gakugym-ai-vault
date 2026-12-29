import { loadPosts, savePost, validatePost, isDue, containerParams, carouselParent, loadBlocklist } from './lib.mjs';
import { notify } from './notify.mjs';

const VER = process.env.IG_API_VERSION || 'v27.0';
// New Meta apps use Unified Login (graph.facebook.com). Set IG_GRAPH_HOST=graph.instagram.com for Instagram Login apps.
const BASE = `https://${process.env.IG_GRAPH_HOST || 'graph.facebook.com'}/${VER}`;
const DRY = process.env.DRY_RUN === '1';
const MAX_PER_RUN = 3;

async function api(method, path, params = {}) {
  if (DRY) { console.log('[dry-run]', method, path, JSON.stringify(params)); return { id: 'dry-run-id', status_code: 'FINISHED' }; }
  const url = new URL(BASE + path);
  const init = { method, headers: { authorization: `Bearer ${process.env.IG_ACCESS_TOKEN}` } };
  if (method === 'GET') for (const [k, v] of Object.entries(params)) url.searchParams.set(k, v);
  else { init.body = new URLSearchParams(params); }
  const res = await fetch(url, init);
  const body = await res.json().catch(() => ({}));
  if (!res.ok || body.error) throw new Error(`${method} ${path} -> ${res.status} ${body.error?.message ?? JSON.stringify(body)}`);
  return body;
}

async function waitFinished(id) {
  for (let i = 0; i < 60; i++) {
    const { status_code } = await api('GET', `/${id}`, { fields: 'status_code' });
    if (status_code === 'FINISHED') return;
    if (status_code === 'ERROR' || status_code === 'EXPIRED') throw new Error(`container ${id} status ${status_code}`);
    await new Promise((r) => setTimeout(r, DRY ? 0 : 5000));
  }
  throw new Error(`container ${id} not ready in time`);
}

async function publish(post) {
  const uid = process.env.IG_USER_ID;
  const plan = containerParams(post);
  let creationId;
  if (plan.children) {
    const ids = [];
    for (const params of plan.children) {
      const { id } = await api('POST', `/${uid}/media`, params);
      if (params.media_type === 'VIDEO') await waitFinished(id);
      ids.push(id);
    }
    ({ id: creationId } = await api('POST', `/${uid}/media`, carouselParent(post, ids)));
    await waitFinished(creationId);
  } else {
    ({ id: creationId } = await api('POST', `/${uid}/media`, plan.single));
    if (plan.waitForVideo) await waitFinished(creationId);
  }
  const { id } = await api('POST', `/${uid}/media_publish`, { creation_id: creationId });
  return id;
}

const blocklist = loadBlocklist();
const all = loadPosts();
const due = all.filter(({ post }) => isDue(post)).sort((a, b) => a.post.scheduled_at.localeCompare(b.post.scheduled_at)).slice(0, MAX_PER_RUN);
if (!due.length) console.log('Nothing due.');
if (!DRY && due.length && (!process.env.IG_ACCESS_TOKEN || !process.env.IG_USER_ID)) {
  await notify('⚠️ maspica: IG_ACCESS_TOKEN / IG_USER_ID が未設定のため投稿できません');
  process.exit(1);
}
let failed = false;
for (const { path, post } of due) {
  const errors = validatePost(post, blocklist);
  if (errors.length) { failed = true; post.attempts = 3; post.last_error = errors.join('; '); if (!DRY) savePost(path, post); await notify(`⚠️ 投稿 ${post.id} は検証エラーで停止: ${post.last_error}`); continue; }
  try {
    const mediaId = await publish(post);
    if (!DRY) { post.published = { media_id: mediaId, at: new Date().toISOString() }; delete post.last_error; savePost(path, post); }
    await notify(`✅ 投稿しました: ${post.id}（${post.type}）`);
  } catch (e) {
    failed = true;
    post.attempts = (post.attempts ?? 0) + 1; post.last_error = e.message.slice(0, 500);
    if (!DRY) savePost(path, post);
    await notify(`❌ 投稿に失敗: ${post.id}（${post.attempts}/3回目）\n${post.last_error}`);
  }
}
process.exit(failed ? 1 : 0);
