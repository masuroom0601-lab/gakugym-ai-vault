/** Sends a text message to Slack and/or LINE, whichever secrets are set. Never throws. */
export async function notify(text) {
  const jobs = [];
  if (process.env.SLACK_WEBHOOK_URL) {
    jobs.push(fetch(process.env.SLACK_WEBHOOK_URL, {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ text }),
    }));
  }
  if (process.env.LINE_CHANNEL_TOKEN && process.env.LINE_TO) {
    jobs.push(fetch('https://api.line.me/v2/bot/message/push', {
      method: 'POST',
      headers: { 'content-type': 'application/json', authorization: `Bearer ${process.env.LINE_CHANNEL_TOKEN}` },
      body: JSON.stringify({ to: process.env.LINE_TO, messages: [{ type: 'text', text: text.slice(0, 4900) }] }),
    }));
  }
  if (!jobs.length) console.log('[notify: no channel configured]', text);
  for (const r of await Promise.allSettled(jobs)) {
    if (r.status === 'rejected') console.error('notify failed:', r.reason?.message);
    else if (!r.value.ok) console.error('notify HTTP', r.value.status);
  }
}
