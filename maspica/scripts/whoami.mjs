// Prints the Instagram account(s) the token can publish to. Never prints the token.
const ver = process.env.IG_API_VERSION || 'v27.0';
const host = process.env.IG_GRAPH_HOST || 'graph.facebook.com';
if (!process.env.IG_ACCESS_TOKEN) { console.error('IG_ACCESS_TOKEN secret is not set'); process.exit(1); }
const url = new URL(`https://${host}/${ver}/me/assigned_instagram_accounts`);
url.searchParams.set('fields', 'id,username');
const res = await fetch(url, { headers: { authorization: `Bearer ${process.env.IG_ACCESS_TOKEN}` } });
const body = await res.json().catch(() => ({}));
if (!res.ok || body.error) { console.error('HTTP', res.status, body.error?.message ?? JSON.stringify(body)); process.exit(1); }
if (!body.data?.length) { console.log('No Instagram accounts assigned to this token. Check the tester role / account assignment in Meta.'); process.exit(1); }
for (const a of body.data) console.log(`username=${a.username}  IG_USER_ID=${a.id}`);
