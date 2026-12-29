import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

export const TYPES = ['IMAGE', 'REELS', 'CAROUSEL'];
const VIDEO_EXT = /\.(mp4|mov)(\?|$)/i;

export function loadBlocklist(path = 'config/blocklist.txt') {
  try {
    return readFileSync(path, 'utf8').split('\n').map((l) => l.trim().toLowerCase()).filter((l) => l && !l.startsWith('#'));
  } catch { return []; }
}

export function validatePost(p, blocklist = []) {
  const errors = [];
  if (!p || typeof p !== 'object') return ['post is not an object'];
  if (!/^[a-z0-9][a-z0-9-]{2,60}$/.test(p.id ?? '')) errors.push('id must be lowercase letters, digits, hyphens (3-61 chars)');
  if (!TYPES.includes(p.type)) errors.push(`type must be one of ${TYPES.join(', ')}`);
  if (typeof p.caption !== 'string' || !p.caption.trim()) errors.push('caption is required');
  else {
    if (p.caption.length > 2200) errors.push('caption exceeds 2200 characters');
    if ((p.caption.match(/#[^\s#]+/g) ?? []).length > 30) errors.push('caption has more than 30 hashtags');
    const lower = p.caption.toLowerCase();
    for (const term of blocklist) if (lower.includes(term)) errors.push(`caption contains blocked term "${term}"`);
  }
  const media = Array.isArray(p.media) ? p.media : [];
  if (!media.length || !media.every((u) => typeof u === 'string' && /^https:\/\//.test(u))) errors.push('media must be a list of https URLs');
  if (p.type === 'IMAGE' && media.length !== 1) errors.push('IMAGE needs exactly 1 media URL');
  if (p.type === 'REELS' && (media.length !== 1 || !VIDEO_EXT.test(media[0] ?? ''))) errors.push('REELS needs exactly 1 .mp4/.mov URL');
  if (p.type === 'CAROUSEL' && (media.length < 2 || media.length > 10)) errors.push('CAROUSEL needs 2-10 media URLs');
  if (typeof p.scheduled_at !== 'string' || !/(Z|[+-]\d\d:\d\d)$/.test(p.scheduled_at) || Number.isNaN(Date.parse(p.scheduled_at))) errors.push('scheduled_at must be ISO 8601 with offset, e.g. 2027-01-05T19:00:00+09:00');
  if (typeof p.approved !== 'boolean') errors.push('approved must be true or false');
  return errors;
}

export function isDue(p, now = new Date()) {
  return p.approved === true && !p.published && (p.attempts ?? 0) < 3 && new Date(p.scheduled_at) <= now;
}

/** Params for the container(s) of a post. Carousel parent is built after the children exist. */
export function containerParams(p) {
  if (p.type === 'IMAGE') return { single: { image_url: p.media[0], caption: p.caption } };
  if (p.type === 'REELS') {
    const single = { media_type: 'REELS', video_url: p.media[0], caption: p.caption, share_to_feed: 'true' };
    if (p.ai_generated === true) single.is_ai_generated = 'true';
    return { single, waitForVideo: true };
  }
  const children = p.media.map((u) => (VIDEO_EXT.test(u)
    ? { media_type: 'VIDEO', video_url: u, is_carousel_item: 'true' }
    : { image_url: u, is_carousel_item: 'true' }));
  return { children };
}

export function carouselParent(p, ids) {
  return { media_type: 'CAROUSEL', caption: p.caption, children: ids.join(',') };
}

export function loadPosts(dir = 'posts') {
  return readdirSync(dir).filter((f) => f.endsWith('.json')).sort().map((f) => {
    const path = join(dir, f);
    return { path, post: JSON.parse(readFileSync(path, 'utf8')) };
  });
}

export function savePost(path, post) {
  writeFileSync(path, JSON.stringify(post, null, 2) + '\n');
}
