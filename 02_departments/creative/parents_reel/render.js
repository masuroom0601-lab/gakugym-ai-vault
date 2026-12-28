// ④保護者向けリールの描画。台本(drafts/*.md の ```json ブロック、または .json)を読み、
// scene.html を Chromium で開いて1コマずつ撮り、ffmpeg で mp4 にする。
// usage: node render.js <台本.md|.json> <出力.mp4> [--stills 1.5,4.5,...(確認用の静止画だけ)]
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

(async () => {
  const [src, out, flag, stillArg] = process.argv.slice(2);
  const S = readScript(src);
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
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(fps), '-i', path.join(tmp, 'f%05d.png'),
      '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-shortest',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', out]);
    console.log(`ok ${out} duration=${dur}s frames=${times.length}`);
  }
  fs.rmSync(tmp, { recursive: true, force: true });
})().catch(e => { console.error(e); process.exit(1); });
