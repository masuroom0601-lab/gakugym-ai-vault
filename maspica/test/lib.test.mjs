import test from 'node:test';
import assert from 'node:assert/strict';
import { validatePost, isDue, containerParams, carouselParent } from '../scripts/lib.mjs';

const base = () => ({ id: 'post-001', type: 'IMAGE', caption: 'hello', media: ['https://x.test/a.jpg'], scheduled_at: '2027-01-05T19:00:00+09:00', approved: true });

test('valid IMAGE passes', () => assert.deepEqual(validatePost(base()), []));
test('blocked term is rejected (case-insensitive)', () => {
  const p = { ...base(), caption: 'Follow @Massu_Smartphone' };
  assert.match(validatePost(p, ['massu_smartphone']).join(), /blocked term/);
});
test('REELS needs a video url', () => assert.match(validatePost({ ...base(), type: 'REELS' }).join(), /REELS needs/));
test('CAROUSEL needs 2-10 items', () => assert.match(validatePost({ ...base(), type: 'CAROUSEL' }).join(), /CAROUSEL needs/));
test('http (non-https) media rejected', () => assert.match(validatePost({ ...base(), media: ['http://x.test/a.jpg'] }).join(), /https/));
test('scheduled_at without offset rejected', () => assert.match(validatePost({ ...base(), scheduled_at: '2027-01-05T19:00:00' }).join(), /offset/));
test('more than 30 hashtags rejected', () => {
  const tags = Array.from({ length: 31 }, (_, i) => `#t${i}`).join(' ');
  assert.match(validatePost({ ...base(), caption: tags }).join(), /hashtags/);
});

test('isDue: needs approval, time, not published, attempts < 3', () => {
  const now = new Date('2027-01-05T11:00:00Z'); // = 20:00 JST
  assert.equal(isDue(base(), now), true);
  assert.equal(isDue({ ...base(), approved: false }, now), false);
  assert.equal(isDue({ ...base(), published: { media_id: '1' } }, now), false);
  assert.equal(isDue({ ...base(), attempts: 3 }, now), false);
  assert.equal(isDue(base(), new Date('2027-01-05T09:00:00Z')), false); // 18:00 JST, before 19:00
});

test('containerParams IMAGE/REELS/CAROUSEL', () => {
  assert.deepEqual(containerParams(base()).single, { image_url: 'https://x.test/a.jpg', caption: 'hello' });
  const r = containerParams({ ...base(), type: 'REELS', media: ['https://x.test/a.mp4'], ai_generated: true });
  assert.equal(r.single.media_type, 'REELS'); assert.equal(r.single.is_ai_generated, 'true'); assert.equal(r.waitForVideo, true);
  const c = containerParams({ ...base(), type: 'CAROUSEL', media: ['https://x.test/1.jpg', 'https://x.test/2.mp4'] });
  assert.equal(c.children[0].is_carousel_item, 'true'); assert.equal(c.children[1].media_type, 'VIDEO');
  assert.deepEqual(carouselParent(base(), ['1', '2']), { media_type: 'CAROUSEL', caption: 'hello', children: '1,2' });
});
