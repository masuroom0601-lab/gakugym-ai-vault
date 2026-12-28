// ④保護者向けリールの描画。台本(drafts/*.md の ```json ブロック、または .json)を読み、
// 場面ごとのナレーションを VOICEVOX(青山龍星)で読み上げ、声の長さで場面の時間を決めてから
// scene.html を Chromium で開いて1コマずつ撮り、ffmpeg で声と合わせて mp4 にする。
// usage: node render.js <台本.md|.json> <出力.mp4> [--stills 1.5,4.5,...(確認用の静止画だけ)]
// 環境変数: VOICEVOX_URL(既定 http://127.0.0.1:50021)。つながらない時は --no-voice で、文字数から時間を見積もる(確認用)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), http = require('http'), os = require('os');
const { execFileSync } = require('child_process');

function readScript(p) {
  const txt = fs.readFileSync(p, 'utf8');
  if (p.endsWith('.json')) return JSON.parse(txt);
  const m = txt.match(/```json\s*\n([\s\S]*?)\n```/);
  if (!m) throw new Error('台本に ```json ブロックがありません: ' + p);
  return JSON.parse(m[1]);
}

const VV = process.env.VOICEVOX_URL || 'http://127.0.0.1:50021';
const SPEAKER_NAME = '青山龍星', STYLE_NAME = 'ノーマル';
const SPEED = 1.35;         // 2026-12-28 益田さん指示: SNS向けにかなり速め
const PAD = 0.15;           // 声のあとの間(秒)。間は詰める

// 台本 → 場面の並び(kind ごと)。nar がナレーション
function buildSegs(S) {
  const segs = [{ kind: 'title', nar: S.intro_nar }];
  if (S.type === 'iikae') for (const p of S.pairs) {
    segs.push({ kind: 'bad', text: p.bad, nar: p.bad_nar, scene: p.scene });
    segs.push({ kind: 'good', text: p.good, nar: p.good_nar, scene: p.scene });
  }
  if (S.type === 'aruaru') S.items.forEach((it, idx) => segs.push({ kind: 'item', idx, label: it.label, line: it.line, mood: it.mood, nar: it.nar }));
  if (S.type === 'number') {
    segs.push({ kind: 'reveal', nar: S.reveal_nar });
    for (const n of (S.notes || [])) segs.push({ kind: 'note', text: n.text, hl: n.hl, nar: n.nar });
  }
  segs.push({ kind: 'end', nar: S.end_nar, extra: 1.2 });
  for (const g of segs) if (!g.nar) throw new Error('ナレーション(nar)が無い場面があります: ' + g.kind);
  return segs;
}

async function speakerId() {
  const sp = await (await fetch(VV + '/speakers')).json();
  const s = sp.find(x => x.name === SPEAKER_NAME); if (!s) throw new Error('VOICEVOX に ' + SPEAKER_NAME + ' がいません');
  return s.styles.find(x => x.name === STYLE_NAME).id;
}
async function tts(text, id, file) {
  const q = await (await fetch(`${VV}/audio_query?speaker=${id}&text=${encodeURIComponent(text)}`, { method: 'POST' })).json();
  q.speedScale = SPEED; q.prePhonemeLength = 0.02; q.postPhonemeLength = 0.05;
  const r = await fetch(`${VV}/synthesis?speaker=${id}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(q) });
  if (!r.ok) throw new Error('VOICEVOX synthesis 失敗: ' + r.status);
  fs.writeFileSync(file, Buffer.from(await r.arrayBuffer()));
  return parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString());
}

(async () => {
  const args = process.argv.slice(2);
  const noVoice = args.includes('--no-voice');
  const [src, out, flag, stillArg] = args.filter(a => a !== '--no-voice');
  const S = readScript(src);
  const segs = buildSegs(S);
  const wdir = fs.mkdtempSync(path.join(os.tmpdir(), 'p4a-'));
  const id = noVoice ? null : await speakerId();
  let t = 0;
  for (const [i, g] of segs.entries()) {
    const a = noVoice ? [...g.nar].length / 7.5 : await tts(g.nar, id, path.join(wdir, `n${i}.wav`));
    const lead = i === 0 ? 0.2 : 0.05;   // 場面が切り替わってから声が出るまでの間
    g.start = t; g.voiceAt = t + lead; g.audio = a;
    g.dur = Math.max(1.6, lead + a + PAD + (g.extra || 0));
    t += g.dur;
  }
  S.segs = segs;
  console.log('場面:', segs.map(g => `${g.kind}${g.start.toFixed(1)}+${g.dur.toFixed(1)}`).join(' '), '合計', t.toFixed(1) + 's');
  const root = __dirname;
  const server = http.createServer((req, res) => {
    const f = path.join(root, decodeURIComponent(req.url.split('?')[0]));
    if (!f.startsWith(root) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
    const ext = path.extname(f);
    const type = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.woff': 'font/woff' }[ext] || 'application/octet-stream';
    res.writeHead(200, { 'Content-Type': type }); fs.createReadStream(f).pipe(res);
  }).listen(0);
  const port = server.address().port;
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => { console.error('pageerror:', e.message); process.exitCode = 1; });
  await page.goto(`http://127.0.0.1:${port}/scene.html`);
  await page.waitForFunction('window.loaded === true', null, { timeout: 30000 });
  await page.evaluate(s => { window.SCRIPT = s; return window.init(); }, S);
  await page.waitForFunction('window.ready === true', null, { timeout: 60000 });
  const dur = await page.evaluate('window.DURATION');
  const fps = 30;
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'p4-'));
  const times = flag === '--stills' ? stillArg.split(',').map(Number) : [...Array(Math.round(dur * fps)).keys()].map(i => i / fps);
  let i = 0;
  for (const t of times) {
    await page.evaluate(t => window.setTime(t), t);
    await page.screenshot({ path: path.join(tmp, `f${String(i++).padStart(5, '0')}.png`) });
  }
  await browser.close(); server.close();
  if (flag === '--stills') {
    fs.mkdirSync(out, { recursive: true });
    fs.readdirSync(tmp).forEach(f => fs.copyFileSync(path.join(tmp, f), path.join(out, f)));
  } else {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    const vin = ['-framerate', String(fps), '-i', path.join(tmp, 'f%05d.png')];
    if (noVoice) {
      execFileSync('ffmpeg', ['-v', 'error', '-y', ...vin, '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-shortest',
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', out]);
    } else {
      // 各場面の声を、その場面の開始位置に置いて重ねる
      const ains = [], parts = [];
      segs.forEach((g, i) => { ains.push('-i', path.join(wdir, `n${i}.wav`)); const ms = Math.round((g.voiceAt ?? g.start) * 1000);
        parts.push(`[${i + 1}:a]aresample=44100,aformat=channel_layouts=stereo,adelay=${ms}|${ms}[a${i}]`); });
      const mix = parts.join(';') + ';' + segs.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${segs.length}:normalize=0,apad[aout]`;
      execFileSync('ffmpeg', ['-v', 'error', '-y', ...vin, ...ains, '-filter_complex', mix, '-map', '0:v', '-map', '[aout]', '-shortest',
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', '-b:a', '160k', out]);
    }
    console.log(`ok ${out} duration=${dur}s frames=${times.length}`);
  }
  fs.rmSync(tmp, { recursive: true, force: true }); fs.rmSync(wdir, { recursive: true, force: true });
})().catch(e => { console.error(e); process.exit(1); });
