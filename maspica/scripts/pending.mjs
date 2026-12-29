import { loadPosts } from './lib.mjs';
import { notify } from './notify.mjs';
const horizonH = Number(process.env.HORIZON_HOURS || 36);
const now = Date.now();
const waiting = loadPosts().map((x) => x.post).filter((p) => !p.approved && !p.published && Date.parse(p.scheduled_at) - now < horizonH * 3600e3 && Date.parse(p.scheduled_at) > now - 3600e3);
if (!waiting.length) { console.log('No posts awaiting approval.'); process.exit(0); }
const lines = waiting.map((p) => `・${p.id}（${p.type}）${p.scheduled_at}\n  ${p.caption.split('\n')[0].slice(0, 60)}`);
await notify(`📝 承認待ちの投稿が${waiting.length}件あります。承認しないと投稿されません。\n${lines.join('\n')}\n\nGitHub → Actions →「Approve post」で id を入力して承認`);
