// 2026-12-30 益田さん指示: CAPS navi(10万回再生のリール5本)の作りを取り入れた新しい型「caps」。
// 分析は 02_departments/creative/caps_navi_analysis.md。要点:
//   ・1フレーズ=1カット。カットごとに 場所(セット)・カメラ・小物・テロップ が変わる(1.5〜3秒ごと)
//   ・字幕は上から62%、出どころは字幕のすぐ下に小さく、左上に項目の札、上に大きな数字
//   ・終わりは出だしの絵に戻って題をもう一度大きく出す(ループ)
// 台本(JSON)の書き方は department.md / sumaho_habit/department.md の「caps 型」を参照。
// このファイルは scene.html の T.caps から呼ばれる。セット(背景)・小物(物)・テロップを持つ。
import * as THREE from 'three';

export function createCaps(ctx) {
  const { scene, cam, renderer, mat, sphere, capsule, makeChar, setMood, talk, blink, clamp, eob, pop, fo, esc, proj, W, ui, floor, rug, hemi, sun, kit, segAt, DIR } = ctx;

  // ---------- 部品 ----------
  const add = (p, m, x = 0, y = 0, z = 0) => { m.position.set(x, y, z); p.add(m); return m; };
  const box = (w, h, d, c, r = 0.6) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(c, r)); m.castShadow = false; m.receiveShadow = true; return m; };
  const cyl = (rt, rb, h, c, s = 20) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, s), mat(c)); return m; };
  const basic = (c) => new THREE.MeshBasicMaterial({ color: c });
  const texCache = {};
  // 文字の板。lines は「/」で改行。opt: {bg, fg, w(px), h(px), size, weight, align, pad, radius, border}
  function textTex(text, opt = {}) {
    const key = JSON.stringify([text, opt]); if (texCache[key]) return texCache[key];
    const w = opt.w || 512, h = opt.h || 256; const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
    if (opt.bg) { g.fillStyle = opt.bg; const r = opt.radius || 0; g.beginPath(); g.roundRect ? g.roundRect(0, 0, w, h, r) : g.rect(0, 0, w, h); g.fill(); }
    if (opt.border) { g.strokeStyle = opt.border; g.lineWidth = opt.bw || 10; g.strokeRect(5, 5, w - 10, h - 10); }
    const lines = String(text).split('/'); let fs = opt.size || Math.floor(h / (lines.length + 0.6));
    const fit = () => { g.font = `${opt.weight || 800} ${fs}px "M PLUS Rounded 1c"`; return Math.max(...lines.map(l => g.measureText(l).width)); };
    while (fit() > w - (opt.pad || 30) && fs > 12) fs -= 2;
    g.fillStyle = opt.fg || '#3b2a22'; g.textAlign = opt.align || 'center'; g.textBaseline = 'middle';
    const lh = fs * 1.18, y0 = h / 2 - (lines.length - 1) * lh / 2;
    const x = opt.align === 'left' ? (opt.pad || 30) / 2 : w / 2;
    lines.forEach((l, i) => g.fillText(l, x, y0 + i * lh));
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; texCache[key] = t; return t;
  }
  const panel = (text, w, h, opt = {}) => new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: textTex(text, { w: Math.round(256 * w / Math.min(w, h) * (opt.res || 1)), h: Math.round(256 * h / Math.min(w, h) * (opt.res || 1)), ...opt }), transparent: !opt.bg }));
  // 窓が並んだ壁(ビル)。lit: 明かりのついた窓の割合
  function winTex(cols, rows, wall, win, lit = 0, litC = '#ffe7a0', frame = null) {
    const key = ['win', cols, rows, wall, win, lit, litC, frame].join(); if (texCache[key]) return texCache[key];
    const c = document.createElement('canvas'); c.width = cols * 32; c.height = rows * 40; const g = c.getContext('2d');
    g.fillStyle = wall; g.fillRect(0, 0, c.width, c.height);
    for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) { const on = ((i * 7 + j * 13) % 10) / 10 < lit; g.fillStyle = on ? litC : win; g.fillRect(i * 32 + 6, j * 40 + 8, 20, 24); if (frame) { g.strokeStyle = frame; g.lineWidth = 2; g.strokeRect(i * 32 + 6, j * 40 + 8, 20, 24); } }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; texCache[key] = t; return t;
  }
  function building(w, h, d, wall, win, lit = 0, litC, cols, rows) {
    const g = new THREE.Group(); const tx = winTex(cols || Math.max(2, Math.round(w * 1.4)), rows || Math.max(2, Math.round(h * 1.1)), wall, win, lit, litC);
    const front = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: tx, roughness: 0.8 })); front.position.set(0, h / 2, d / 2 + 0.01); g.add(front);
    const body = box(w, h, d, wall); body.position.y = h / 2; g.add(body); return g;
  }
  function tree(s = 1, c = '#5fae5a') { const g = new THREE.Group(); add(g, cyl(0.16 * s, 0.22 * s, 1.6 * s, '#8a5a3c'), 0, 0.8 * s, 0);
    for (const [x, y, z, r] of [[0, 2.2, 0, 1.0], [0.6, 1.9, 0.2, 0.7], [-0.6, 2.0, -0.1, 0.75], [0, 2.8, 0, 0.7]]) add(g, sphere(r * s, c, 14), x * s, y * s, z * s); return g; }
  function lamp(h = 4.5) { const g = new THREE.Group(); add(g, cyl(0.07, 0.1, h, '#3b3f48'), 0, h / 2, 0); const b = sphere(0.28, '#fff7d6', 12); b.material = basic('#fff3c4'); add(g, b, 0, h + 0.15, 0); return g; }
  function bench() { const g = new THREE.Group(); add(g, box(2.2, 0.12, 0.6, '#9a6a45'), 0, 0.7, 0); add(g, box(2.2, 0.5, 0.1, '#9a6a45'), 0, 1.05, -0.28); for (const x of [-0.9, 0.9]) add(g, box(0.1, 0.7, 0.5, '#3b3f48'), x, 0.35, 0); return g; }
  function planter(c = '#e57373') { const g = new THREE.Group(); add(g, box(2.4, 0.6, 0.8, '#c7b299'), 0, 0.3, 0); for (let i = 0; i < 6; i++) add(g, sphere(0.22, i % 2 ? c : '#7cb86a', 10), -1 + i * 0.4, 0.75, (i % 2) * 0.15); return g; }
  function mob(c, s = 0.55) { const g = new THREE.Group(); add(g, capsule(0.42 * s, 0.5 * s, c), 0, 0.75 * s, 0); add(g, sphere(0.62 * s, '#ffe2cf', 14), 0, 1.75 * s, 0); const hr = sphere(0.64 * s, '#3a2a24', 14); hr.scale.set(1, 0.75, 1); add(g, hr, 0, 1.95 * s, -0.05 * s); return g; }
  function skyTex(top, bottom) { const key = 'sky' + top + bottom; if (texCache[key]) return texCache[key]; const c = document.createElement('canvas'); c.width = 4; c.height = 256; const g = c.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, top); gr.addColorStop(1, bottom); g.fillStyle = gr; g.fillRect(0, 0, 4, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; texCache[key] = t; return t; }
  function tileTex(a, b, n = 8) { const key = 'tile' + a + b + n; if (texCache[key]) return texCache[key]; const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
    g.fillStyle = a; g.fillRect(0, 0, 256, 256); g.strokeStyle = b; g.lineWidth = 3; for (let i = 0; i <= n; i++) { g.beginPath(); g.moveTo(i * 256 / n, 0); g.lineTo(i * 256 / n, 256); g.stroke(); g.beginPath(); g.moveTo(0, i * 256 / n); g.lineTo(256, i * 256 / n); g.stroke(); }
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(12, 12); t.colorSpace = THREE.SRGBColorSpace; texCache[key] = t; return t; }
  function ground(g, w, d, color, tex) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshStandardMaterial({ color: tex ? '#ffffff' : color, map: tex || null, roughness: 0.95 })); m.rotation.x = -Math.PI / 2; m.position.y = 0.012; m.receiveShadow = true; g.add(m); return m; }
  function wallBack(g, c, z = -6, h = 14, w = 40) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat(c, 1)); m.position.set(0, h / 2, z); m.receiveShadow = true; g.add(m); return m; }
  function signBoard(g, text, x, y, z, w, h, opt) { const m = panel(text, w, h, opt); m.position.set(x, y, z); g.add(m); return m; }

  // ---------- セット(背景) ----------
  // 各セット: { sky:[上,下] or bg, floor, light, night, make(g) }。g.userData.sign(text) があれば、台本の "sign" で看板の文字を変えられる
  const SETS = {};
  SETS.plaza = { sky: ['#f7c59f', '#fde6c8'], floor: '#d8c6ad', light: 1.7, make(g) {   // 広場(夕方の街。労働経済学の舞台)
    ground(g, 60, 60, null, tileTex('#d9c7ae', '#c2ad92', 6));
    const ring = new THREE.Mesh(new THREE.RingGeometry(5.2, 5.6, 64), mat('#c0694f', 0.9)); ring.rotation.x = -Math.PI / 2; ring.position.y = 0.02; g.add(ring);
    [[-9, -12, 6, 5, '#e8c39e'], [-3, -14, 5, 7, '#f0d9b5'], [3, -13, 6, 6, '#e9cba7'], [9, -12, 5, 5, '#f2dcc0'], [15, -13, 6, 7, '#e6c09a'], [-15, -13, 6, 6, '#efd3ad']]
      .forEach(([x, z, w, h, c]) => add(g, building(w, h, 4, c, '#7a9cc6', 0, null, Math.round(w), Math.round(h * 0.9)), x, 0, z));
    for (const [x, z, c] of [[-4.5, -6, '#5fae5a'], [4.8, -6.5, '#e39b4c'], [-8, -7, '#5fae5a'], [8.5, -7, '#5fae5a']]) add(g, tree(1.2, c), x, 0, z);
    add(g, lamp(), -2.8, 0, -4.5); add(g, lamp(), 3.2, 0, -4.8); add(g, bench(), -6, 0, -3.5); add(g, planter('#e57373'), 6, 0, -3.8); add(g, planter('#f2c94c'), -7.5, 0, -2); } };
  SETS.station = { sky: ['#bcd8f0', '#e6f0f8'], floor: '#c9c9c9', light: 1.7, make(g) {   // 駅のホーム
    ground(g, 60, 12, '#cfcfcf').position.z = 2;
    const line = box(60, 0.03, 0.35, '#f2c230'); line.position.set(0, 0.03, -2.2); g.add(line);
    const pit = box(60, 0.1, 4, '#5b5f66'); pit.position.set(0, -0.9, -5.5); g.add(pit);
    const edge = box(60, 1, 0.3, '#9da2a8'); edge.position.set(0, -0.45, -3.4); g.add(edge);
    const train = building(30, 3.6, 3, '#dfe4ea', '#5c7a9e', 0, null, 30, 2); train.position.set(0, -0.6, -6.4); g.add(train);
    const stripe = box(30, 0.3, 0.05, '#2f9e6a'); stripe.position.set(0, 0.5, -4.88); g.add(stripe);
    for (const x of [-5, 5]) { add(g, box(0.4, 7, 0.4, '#8f959c'), x, 3.5, -1.5); }
    const roof = box(60, 0.2, 9, '#7d838a'); roof.position.set(0, 7, -1.5); g.add(roof);
    const board = signBoard(g, '7:42 快速 大学前', 0, 5.6, -1.3, 4.6, 0.9, { bg: '#1d1f24', fg: '#ffb43c', res: 2 });
    g.userData.sign = (t) => { board.material.map = textTex(t, { bg: '#1d1f24', fg: '#ffb43c', w: 1306, h: 256 }); };
    for (const [x, z, c] of [[-7, 0.5, '#d9d9d9'], [7.5, 0, '#6f87b5']]) add(g, mob(c, 0.85), x, 0, z); } };
  SETS.train = { bg: '#e9edf2', floor: '#8a8f99', light: 1.8, make(g) {   // 電車の中
    wallBack(g, '#e4e7ea', -3.2);
    const win = new THREE.Mesh(new THREE.PlaneGeometry(14, 2.6), new THREE.MeshBasicMaterial({ map: winTex(14, 3, '#9cc4e4', '#b7c7d6', 0.5, '#e8f1f8') })); win.position.set(0, 3.6, -3.15); g.add(win);
    for (let x = -7; x <= 7; x += 3.5) add(g, box(0.25, 2.8, 0.1, '#cfd4da'), x, 3.6, -3.1);
    add(g, box(16, 0.5, 1.0, '#c94f45'), 0, 0.85, -2.6); add(g, box(16, 1.0, 0.25, '#c94f45'), 0, 1.5, -3.0);
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 16, 8), mat('#b9c0c7')); bar.rotation.z = Math.PI / 2; bar.position.set(0, 6.1, 0.6); g.add(bar);
    for (let x = -6; x <= 6; x += 1.5) { add(g, cyl(0.02, 0.02, 0.5, '#9aa2aa', 6), x, 5.8, 0.6); const r = new THREE.Mesh(new THREE.TorusGeometry(0.18, 0.04, 8, 16), mat('#f2f2f2')); r.position.set(x, 5.45, 0.6); g.add(r); }
    const ad = signBoard(g, '時間割アプリ', 0, 5.6, -3.1, 4.2, 0.7, { bg: '#2f9e6a', fg: '#ffffff', res: 2 });
    g.userData.sign = (t) => { ad.material.map = textTex(t, { bg: '#2f9e6a', fg: '#ffffff', w: 1536, h: 256 }); };
    add(g, box(40, 0.2, 10, '#d7dbe0'), 0, 7.2, 0); } };
  SETS.lecture = { bg: '#efe7d8', floor: '#c9a67c', light: 1.7, make(g) {   // 大学の大教室(階段教室)
    wallBack(g, '#ebe3d3', -12, 18);
    for (let i = 0; i < 6; i++) { const z = -2.2 - i * 1.7, y = i * 0.6;
      add(g, box(18, y + 0.02, 1.7, '#b98f62'), 0, (y + 0.02) / 2, z);
      add(g, box(16, 0.12, 0.6, '#d9b385'), 0, y + 1.25, z + 0.3); add(g, box(16, 0.9, 0.08, '#c49a6c'), 0, y + 0.75, z + 0.58);
      for (let k = 0; k < 7; k++) if ((i * 3 + k) % 3 === 0) add(g, mob(['#6f87b5', '#d98b5f', '#8fb36a', '#b77fc0'][(i + k) % 4], 0.7), -6.5 + k * 2.1, y + 0.1, z - 0.15); }
    const bd = signBoard(g, '', 0, 6.3, -11.9, 9, 2.6,   // 2026-12-30: Instagram の上のヘッダーをよけて下げた
      { bg: '#2f5d4a', fg: '#ffffff', res: 2 });
    g.userData.sign = (t) => { bd.material.map = textTex(t, { bg: '#2f5d4a', fg: '#ffffff', w: 800, h: 256 }); }; } };
  SETS.library = { bg: '#efe3cf', floor: '#b79b78', light: 1.55, make(g) {   // 図書館
    wallBack(g, '#e8dcc6', -8);
    const spines = (() => { const c = document.createElement('canvas'); c.width = 512; c.height = 512; const x = c.getContext('2d'); x.fillStyle = '#6b4a33'; x.fillRect(0, 0, 512, 512);
      const cols = ['#c0392b', '#2e86c1', '#27ae60', '#f1c40f', '#8e44ad', '#e67e22', '#ecf0f1', '#34495e']; for (let r = 0; r < 5; r++) { let px = 6; while (px < 500) { const w = 10 + ((px * 7 + r * 13) % 14); x.fillStyle = cols[(px + r * 3) % 8]; x.fillRect(px, r * 102 + 10, w - 2, 86); px += w; } }
      const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
    for (const [x, z, ry] of [[-6, -6, 0], [0, -6.5, 0], [6, -6, 0], [-9, -2, Math.PI / 2], [9, -2, -Math.PI / 2]]) {
      const s = new THREE.Group(); add(s, box(5, 5.5, 1, '#6b4a33'), 0, 2.75, 0); const f = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 5.1), new THREE.MeshStandardMaterial({ map: spines })); f.position.set(0, 2.75, 0.51); s.add(f); s.position.set(x, 0, z); s.rotation.y = ry; g.add(s); }
    add(g, box(5, 0.15, 1.8, '#a7774f'), 0, 1.35, -3); for (const x of [-1.6, 1.6]) { add(g, cyl(0.05, 0.05, 0.6, '#3b3f48', 8), x, 1.7, -3); const l = sphere(0.25, '#9be38a', 12); l.material = basic('#c8f0a8'); add(g, l, x, 2.05, -3); }
    add(g, mob('#7a8fb8', 0.75), -2.5, 0, -3.8); add(g, mob('#d9a05b', 0.75), 2.2, 0, -3.9); } };
  SETS.cafeteria = { bg: '#f4ece0', floor: '#c9c2b8', light: 1.75, make(g) {   // 学食
    wallBack(g, '#efe4d2', -7);
    add(g, box(14, 1.3, 1.2, '#d9d4cc'), 0, 0.65, -5.6);
    const menus = ['日替わり定食', 'カレー', 'うどん', 'ラーメン'];
    menus.forEach((m, i) => signBoard(g, m, -4.5 + i * 3, 3.5, -6.9, 2.6, 1.0, { bg: ['#e2574c', '#f2a23a', '#5b8fd6', '#3f9e6e'][i], fg: '#ffffff', res: 2 }));
    const head = signBoard(g, '学食', 0, 4.65, -6.9, 3.6, 1.0,   // 2026-12-30: 上の札(その2 など)と重ならないよう下げた
      { bg: '#ffffff', fg: '#3b2a22', res: 2 });
    g.userData.sign = (t) => { head.material.map = textTex(t, { bg: '#ffffff', fg: '#3b2a22', w: 920, h: 256 }); };
    for (const x of [-5, 5]) { add(g, box(3.6, 0.12, 1.4, '#e8e2d8'), x, 1.2, -2.2); for (const z of [-3.1, -1.3]) add(g, box(3.2, 0.6, 0.4, '#5b8fd6'), x, 0.5, z); }
    add(g, mob('#d98b5f', 0.75), -5.6, 0, -3.3); add(g, mob('#8fb36a', 0.75), 5.4, 0, -3.3); } };
  SETS.famires = { bg: '#2c3350', floor: '#7b6a5c', light: 1.5, night: true, make(g) {   // ファミレス(夜の外観と入口)
    ground(g, 60, 60, '#3b3f55');
    const f = building(10, 5, 3, '#f1e4d2', '#fff4c9', 1, '#ffe9a8', 5, 2); f.position.set(0, 0, -6); g.add(f);
    const sg = signBoard(g, 'ファミレス', -1.5, 5.6, -4.4, 5, 1.2, { bg: '#e2574c', fg: '#ffffff', res: 2 }); sg.rotation.z = 0.03;
    g.userData.sign = (t) => { sg.material.map = textTex(t, { bg: '#e2574c', fg: '#ffffff', w: 1067, h: 256 }); };
    for (let x = -12; x <= 12; x += 6) if (Math.abs(x) > 5) add(g, building(5, 8, 3, '#40476a', '#2c3350', 0.4, '#ffe29a', 4, 7), x, 0, -9);
    add(g, lamp(), 4.5, 0, -3); } };
  SETS.oneroom = { bg: '#efe6dc', floor: '#d6b48c', light: 1.5, make(g) {   // ワンルーム(一人暮らしの部屋・夜景の窓)
    wallBack(g, '#efe6dc', -5);
    const win = new THREE.Mesh(new THREE.PlaneGeometry(6, 3.2), new THREE.MeshBasicMaterial({ map: winTex(12, 5, '#1d2240', '#2a3156', 0.45, '#ffd98a') })); win.position.set(0, 4.1, -4.95); g.add(win);
    add(g, box(6.3, 0.15, 0.2, '#ffffff'), 0, 2.45, -4.9); add(g, box(6.3, 0.15, 0.2, '#ffffff'), 0, 5.75, -4.9);
    add(g, box(3.4, 0.7, 2.0, '#8fa6c9'), 4.5, 0.35, -3.6); add(g, box(3.4, 0.5, 2.0, '#f3f3f3'), 4.5, 0.85, -3.6);
    add(g, box(2.2, 0.12, 1.1, '#a7774f'), -4.6, 1.3, -3.9); add(g, box(1.0, 0.6, 0.05, '#2b2b2b'), -4.6, 1.75, -4.1);
    add(g, box(2.6, 0.05, 1.8, '#e6d5c3'), 0, 0.03, -1.5); } };
  SETS.clubroom = { sky: ['#a9d4f5', '#e4f2fc'], floor: '#9ccc78', light: 1.8, make(g) {   // サークルの掲示板(新歓)
    ground(g, 60, 60, '#9ccc78');
    const bd = new THREE.Group(); add(bd, box(7.6, 4.4, 0.3, '#8a5a3c'), 0, 0, 0); g.add(bd); bd.position.set(0, 4.2, -4.5);
    for (const x of [-3.4, 3.4]) add(g, box(0.3, 4.4, 0.3, '#6b4a33'), x, 2.2, -4.5);
    const posters = []; const pc = ['#f7e08c', '#f6b3b3', '#b7d7f5', '#c6e8b5', '#f9d1a8', '#d8c3ee', '#fff3b0', '#b9ecd8'];
    const setP = (list) => { posters.forEach(p => g.remove(p)); posters.length = 0;
      list.slice(0, 8).forEach((l, i) => { const p = panel(l, 1.6, 1.8, { bg: pc[i % 8], fg: '#3b2a22', w: 256, h: 288, size: 56 }); p.position.set(-2.7 + (i % 4) * 1.8, 5.2 - Math.floor(i / 4) * 2.0, -4.3); g.add(p); posters.push(p); }); };
    setP(['新歓', 'テニス', '軽音', 'ダンス', '写真', '旅行', '野球', '料理']); g.userData.sign = (t) => setP(String(t).split(/[・,、]/));
    for (const [x, z] of [[-7, -6], [7.5, -6.5]]) add(g, tree(1.2), x, 0, z); add(g, building(14, 6, 4, '#e9e2d6', '#9cb7d6', 0, null, 12, 5), 0, 0, -12); } };
  SETS.office = { sky: ['#9cc7ef', '#dbeaf7'], floor: '#d8c6ad', light: 1.8, make(g) {   // 会社のビル
    ground(g, 60, 60, null, tileTex('#d9c7ae', '#c2ad92', 6));
    const t = building(8, 16, 5, '#5f86b8', '#a9c9ec', 0.3, '#e8f3ff', 8, 16); t.position.set(-3.5, 0, -9); g.add(t);
    const s = building(6, 5, 4, '#e8d3b9', '#8aa6c6', 0, null, 6, 4); s.position.set(5, 0, -8); g.add(s);
    const plate = signBoard(g, '大きな会社', -3.5, 2.2, -6.4, 3.6, 0.8, { bg: '#2f4f7a', fg: '#ffffff', res: 2 });
    g.userData.sign = (t) => { plate.material.map = textTex(t, { bg: '#2f4f7a', fg: '#ffffff', w: 1152, h: 256 }); };
    add(g, tree(1.1), 6, 0, -4.5); add(g, planter('#f2c94c'), -7, 0, -3.5); } };
  SETS.lab = { bg: '#e6eef2', floor: '#cfd8dc', light: 1.8, make(g) {   // 研究室(実験台)
    wallBack(g, '#e3ecf0', -6);
    add(g, box(8, 0.15, 1.6, '#f5f7f8'), 0, 1.6, -3.8); add(g, box(8, 1.55, 1.5, '#8fa3ad'), 0, 0.78, -3.8);
    for (const [x, c] of [[-2.8, '#7fd3e8'], [-1.6, '#f6a6b2'], [1.2, '#b5e48c'], [2.6, '#ffd166']]) { const fl = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.35, 0.8, 16), new THREE.MeshStandardMaterial({ color: c, transparent: true, opacity: 0.8 })); fl.position.set(x, 2.1, -3.8); g.add(fl); }
    // 2026-12-30: 真ん中だとキャラの頭と上の数字に隠れたので、左に寄せた
    const mon = signBoard(g, '実験中', -2.7, 3.4, -4.4, 2.4, 1.5, { bg: '#1d2a36', fg: '#6ee7b7', res: 2 }); add(g, box(2.6, 1.7, 0.1, '#2b2b2b'), -2.7, 3.4, -4.5);
    g.userData.sign = (t) => { mon.material.map = textTex(t, { bg: '#1d2a36', fg: '#6ee7b7', w: 410, h: 256 }); };
    for (let i = 0; i < 3; i++) add(g, box(2.2, 0.1, 0.6, '#b0bec5'), 4.8, 2.5 + i * 1.1, -5.6); } };
  SETS.space = { sky: ['#05060f', '#141a3a'], floor: '#05060f', light: 1.2, night: true, noFloor: true, make(g) {   // 宇宙
    const pts = new THREE.BufferGeometry(); const a = []; for (let i = 0; i < 500; i++) a.push(((i * 9301) % 233 - 116) * 0.4, ((i * 4271) % 197 - 98) * 0.4, -30 - (i % 7));
    pts.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); g.add(new THREE.Points(pts, new THREE.PointsMaterial({ color: '#ffffff', size: 0.25 })));
    const sunM = sphere(6, '#fff3b0', 32); sunM.material = basic('#ffe58a'); add(g, sunM, -11, 6, -24);
    const glow = sphere(8, '#ffe58a', 24); glow.material = new THREE.MeshBasicMaterial({ color: '#ffd166', transparent: true, opacity: 0.25 }); add(g, glow, -11, 6, -24);
    const pl = sphere(1.4, '#5b8fd6', 24); add(g, pl, 7, 7, -16); } };
  SETS.map = { bg: '#cfe8b8', floor: '#a9d18e', light: 1.9, make(g) {   // 見下ろしの地図(町)。カメラは top で
    ground(g, 80, 80, '#a9d18e');
    for (const [x, z, w, d] of [[0, 0, 60, 1.2], [0, -8, 60, 1.2], [-6, 0, 1.2, 60], [8, 0, 1.2, 60]]) { const r = box(w, 0.04, d, '#d9d4cc'); r.position.set(x, 0.03, z); g.add(r); }
    const riv = box(60, 0.03, 2.4, '#7cc0ea'); riv.position.set(0, 0.02, 9); riv.rotation.y = 0.15; g.add(riv);
    for (let i = 0; i < 70; i++) { const x = ((i * 37) % 34) - 17, z = ((i * 53) % 30) - 16; if (Math.abs(z) < 1.4 || Math.abs(x + 6) < 1.4 || Math.abs(x - 8) < 1.4) continue;
      const h = new THREE.Group(); add(h, box(1.2, 0.9, 1.2, '#f4efe6'), 0, 0.45, 0); const rf = new THREE.Mesh(new THREE.ConeGeometry(1.0, 0.7, 4), mat(['#c0694f', '#5b8fd6', '#7a7f87'][i % 3])); rf.rotation.y = Math.PI / 4; rf.position.y = 1.25; h.add(rf); h.position.set(x, 0, z); g.add(h); }
    for (let i = 0; i < 14; i++) add(g, tree(0.6), ((i * 71) % 34) - 17, 0, ((i * 29) % 30) - 15); } };
  SETS.campus = { sky: ['#a8d0f2', '#e8f3fb'], floor: '#d9cbb6', light: 1.8, make(g) {   // 大学のキャンパス(時計塔と大講堂・レンガの門。早稲田「風」。実在の建物の複製ではない)
    ground(g, 60, 60, null, tileTex('#ddd0bb', '#c9b89e', 5));
    const hall = new THREE.Group(); g.add(hall); hall.position.set(0, 0, -13);
    add(hall, box(14, 6, 5, '#d8c3a0'), 0, 3, 0);
    const arc = new THREE.Mesh(new THREE.PlaneGeometry(13, 4), new THREE.MeshStandardMaterial({ map: winTex(9, 2, '#d8c3a0', '#7a5a42', 0, null) })); arc.position.set(0, 3, 2.52); hall.add(arc);
    add(hall, box(3.4, 15, 3.4, '#cdb48f'), 4.5, 7.5, 0.4);
    const face = new THREE.Mesh(new THREE.CircleGeometry(1.2, 32), mat('#f7f3ea')); face.position.set(4.5, 12.2, 2.12); hall.add(face);
    for (let i = 0; i < 12; i++) { const d = box(0.08, 0.25, 0.02, '#3b2a22'); const a = i / 12 * Math.PI * 2; d.position.set(4.5 + Math.sin(a) * 0.98, 12.2 + Math.cos(a) * 0.98, 2.14); d.rotation.z = -a; hall.add(d); }
    const hh = box(0.1, 0.65, 0.02, '#3b2a22'); hh.position.set(4.5, 12.45, 2.16); hall.add(hh); const mh = box(0.07, 0.95, 0.02, '#3b2a22'); mh.position.set(4.82, 12.45, 2.16); mh.rotation.z = -0.9; hall.add(mh);
    const roof = new THREE.Mesh(new THREE.ConeGeometry(2.6, 3.2, 4), mat('#5d6b63')); roof.rotation.y = Math.PI / 4; roof.position.set(4.5, 16.6, 0.4); hall.add(roof);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(3, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), mat('#6f7d75')); dome.position.set(-2.5, 6, 0); hall.add(dome);
    for (const x of [-4.2, 4.2]) { add(g, box(1.1, 3.8, 1.1, '#9b3f2e'), x, 1.9, -3.2); add(g, box(1.3, 0.3, 1.3, '#7d3123'), x, 3.95, -3.2); }
    const plate = signBoard(g, '大学', 4.2, 2.6, -2.62, 0.9, 1.9, { bg: '#2f3a4a', fg: '#ffffff', res: 2 });
    g.userData.sign = (t) => { plate.material.map = textTex(String(t).split('').join('/'), { bg: '#2f3a4a', fg: '#ffffff', w: 256, h: 540 }); };
    for (const [x, z] of [[-8, -7], [8.5, -8], [-11, -10], [11, -10]]) add(g, tree(1.3, '#4f9e57'), x, 0, z);
    add(g, mob('#8b4a3a', 0.8), -6, 0, -5); add(g, mob('#4a6b8a', 0.8), 6.5, 0, -5.5); } };
  SETS.citynight = { sky: ['#0f1430', '#2a3157'], floor: '#2c3048', light: 1.2, night: true, make(g) {   // 夜の街(横断歩道)
    ground(g, 60, 60, '#2c3048');
    for (let i = 0; i < 7; i++) { const s = box(0.7, 0.02, 3.6, '#f1f1f1'); s.position.set(-3 + i * 1.0, 0.02, -2.6); g.add(s); }
    [[-9, -10, 5, 12], [-3, -12, 6, 15], [3.5, -11, 5, 11], [9, -10, 6, 14]].forEach(([x, z, w, h]) => add(g, building(w, h, 4, '#232a4a', '#30385e', 0.45, '#ffe29a', Math.round(w * 1.2), Math.round(h)), x, 0, z));
    add(g, lamp(5), 4.5, 0, -3.5); } };
  // ---------- 2027-01-01 裏技シリーズ(③。分析は ../urawaza_analysis.md) ----------
  SETS.exam = { bg: '#f1ede2', floor: '#d3bd9b', light: 1.7, make(g) {   // 試験会場(後ろの席まで受験生)
    wallBack(g, '#f4efe2', -13, 16, 50); add(g, box(13, 4.4, 0.2, '#b98a66'), 0, 6.6, -12.9); const bd = panel('', 12.4, 3.9, { bg: '#2f5e4e', fg: '#f5f5f5' }); bd.position.set(0, 6.6, -12.7); g.add(bd);
    g.userData.sign = (t) => { bd.material.map = textTex(t, { bg: '#2f5e4e', fg: '#f5f5f5', w: 814, h: 256 }); };
    const C = ['#5b8fd6', '#e2574c', '#3f9e6e', '#f2a65a', '#9b8cd9', '#6a7a8c'];
    for (let r = 0; r < 3; r++) for (let i = 0; i < 5; i++) { const x = (i - 2) * 3.1 + (r % 2 ? 0.5 : 0), z = -4.6 - r * 2.5;
      add(g, mob(C[(i * 2 + r) % 6], 0.95), x, 0, z); add(g, box(1.9, 0.12, 1.1, '#d9a47c'), x, 0.95, z + 0.95); add(g, box(1.7, 0.8, 0.08, '#c08a62'), x, 0.5, z + 1.4); } } };
  SETS.desk = { bg: '#b98557', floor: '#c9976a', light: 1.55, make(g) {   // 机の上(手元の寄り用)
    const c = document.createElement('canvas'); c.width = c.height = 1024; const x = c.getContext('2d'); x.fillStyle = '#d3a273'; x.fillRect(0, 0, 1024, 1024);
    for (let i = 0; i < 46; i++) { x.strokeStyle = i % 3 ? 'rgba(140,90,50,.22)' : 'rgba(255,225,180,.25)'; x.lineWidth = 2 + (i * 7) % 6; x.beginPath(); const y = i * 23; x.moveTo(0, y); x.bezierCurveTo(300, y + Math.sin(i) * 22, 700, y - Math.cos(i * 1.7) * 22, 1024, y); x.stroke(); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; ground(g, 26, 26, null, t); } };
  SETS.blue = { sky: ['#1b4fa8', '#7cc4f5'], floor: '#2d6fc4', light: 1.8, make(g) {   // 青い背景(数字・グラフ用)
    ground(g, 80, 80, null, tileTex('#3f86d8', '#7fb6ee', 6)); } };

  for (const k of Object.keys(SETS)) { const s = SETS[k]; s.g = new THREE.Group(); s.make(s.g); s.g.visible = false; scene.add(s.g); }
  const OLD = DIR.SET_NAMES || [];
  let curSet = null;
  function useSet(name) {
    if (curSet === name) return; curSet = name;
    for (const k of Object.keys(SETS)) SETS[k].g.visible = k === name;
    if (OLD.includes(name)) { DIR.useSet(name); return; }
    DIR.useSet(null);
    const s = SETS[name] || SETS.plaza;
    scene.background = s.sky ? skyTex(s.sky[0], s.sky[1]) : new THREE.Color(s.bg);
    floor.material.color.set(s.floor); floor.visible = !s.noFloor; rug.visible = false;
    hemi.intensity = s.light; sun.intensity = s.night ? 1.3 : 2.2; sun.color.set(s.night ? '#cdd6ff' : '#ffffff');
  }

  // ---------- 小物(物) ----------
  // 台本の shot.obj: [{"n":"money_tower","id":"t1","x":-0.8,"z":-0.5,"p":"2.2","c":"#3f7fd6"}]。同じ id は次のカットにも続けて出せる(p の値は前から伸びる)
  const BILL = '#efe6c8';
  const OBJ = {
    // 2027-01-01 裏技シリーズ
    // 立体の大きな文字(p=文字、c=色)。同じ形の板を奥へ重ねて厚みを出す
    word3: { free: 1, make(o) { const g = new THREE.Group(); const ls = String(o.p || '').split('/'); const fs = 200, c0 = document.createElement('canvas').getContext('2d'); c0.font = `900 ${fs}px "M PLUS Rounded 1c"`;
        const w = Math.ceil(Math.max(...ls.map(l => c0.measureText(l).width))) + 90, h = ls.length * 230 + 50;
        const face = (stroke, fill, lw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.font = `900 ${fs}px "M PLUS Rounded 1c"`; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
          ls.forEach((l, i) => { const y = 140 + i * 230; x.strokeStyle = stroke; x.lineWidth = lw; x.strokeText(l, w / 2, y); x.fillStyle = fill; x.fillText(l, w / 2, y); }); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
        const W3 = o.w || 5, geo = new THREE.PlaneGeometry(W3, W3 * h / w), col = o.c || '#e8192c', dk = '#' + new THREE.Color(col).multiplyScalar(0.28).getHexString();
        const side = new THREE.MeshBasicMaterial({ map: face(dk, dk, 46), alphaTest: 0.5 }), front = new THREE.MeshBasicMaterial({ map: face('#ffffff', col, 40), transparent: true });
        const in3 = new THREE.Group(); for (let i = 0; i < 16; i++) { const m = new THREE.Mesh(geo, side); m.position.z = -0.045 * (i + 1); in3.add(m); } in3.add(new THREE.Mesh(geo, front)); g.add(in3); g.userData.in3 = in3; return g; },
      tick(g, lt, t) { g.userData.in3.rotation.set(-0.06, 0.26 * Math.sin(t * 2.2), 0.03 * Math.sin(t * 3.1)); } },
    // 棒グラフ(p=％、l=下の名前、c=色)。同じ id で p を変えると伸びる
    bar: { free: 1, make(o) { const g = new THREE.Group(); const b = box(1.5, 1, 1.1, o.c || '#ffb300', 0.35); b.geometry.translate(0, 0.5, 0); b.castShadow = true; g.add(b); g.userData.b = b;
        const l = panel(o.l || '', 1.9, 1.0, { bg: '#ffffff', fg: '#22324a', res: 2, pad: 50 }); l.position.set(0, 0.55, 0.75); g.add(l);
        const c = document.createElement('canvas'); c.width = 512; c.height = 256; const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; const v = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 1.25), new THREE.MeshBasicMaterial({ map: tx, transparent: true })); g.add(v); Object.assign(g.userData, { v, c, tx }); return g; },
      set(g, v) { const u = g.userData, H = Math.max(0.02, v * 0.084); g.visible = v > 0.3; u.b.scale.y = H; u.v.position.set(0, H + 0.75, 0.3); const n = Math.round(v); if (u.n === n) return; u.n = n; const x = u.c.getContext('2d'); x.clearRect(0, 0, 512, 256);
        x.font = '900 190px "M PLUS Rounded 1c"'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round'; x.strokeStyle = '#16263f'; x.lineWidth = 34; x.strokeText(n + '%', 256, 132); x.fillStyle = '#ffffff'; x.fillText(n + '%', 256, 132); u.tx.needsUpdate = true; } },
    xmark: { free: 1, make() { const g = new THREE.Group(); for (const r of [0.785, -0.785]) { const w = box(5.0, 1.15, 0.5, '#ffffff'); w.rotation.z = r; g.add(w); const b = box(4.7, 0.85, 0.62, '#e8192c', 0.35); b.rotation.z = r; g.add(b); } return g; }, tick(g, lt) { g.rotation.z = 0.5 * Math.exp(-lt * 7) * Math.cos(lt * 28); } },
    // マークシート(机の上に寝かせる)。p: keep=②のまま鉛筆が迷う / change=②を消して③をぬる / smudge=消し跡が残ったまま③ / wipe=残った消し跡を消す / clean=きれいに消して③ / blank=②のまま
    marksheet: { nopop: 1, free: 1, make(o) { const g = new THREE.Group(), K = 200, c = document.createElement('canvas'); c.width = 1100; c.height = 1300; const x = c.getContext('2d'); x.fillStyle = '#fffdf6'; x.fillRect(0, 0, 1100, 1300); x.fillStyle = '#ef7f6d'; x.fillRect(0, 0, 1100, 26); x.fillRect(0, 1274, 1100, 26);
        const row = i => 140 + i * 170, colX = j => 380 + j * 180, ANS = [2, 0, 3, -1, 0, 2, 1], P0 = [-5.5 / 2, -6.5 / 2]; const at = (px, py) => [P0[0] + px / K, P0[1] + py / K];
        for (let i = o.p === 'wipe' || o.p === 'smudge' ? 2 : 0; i < 7; i++) { if (i === 3) { x.fillStyle = '#fff0a8'; x.fillRect(30, row(i) - 82, 1040, 164); } x.strokeStyle = '#f0a79a'; x.lineWidth = 3; x.strokeRect(30, row(i) - 82, 1040, 164); x.fillStyle = '#3b3b3b'; x.font = '800 72px "M PLUS Rounded 1c"'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('問' + (i + 1), 160, row(i));
          for (let j = 0; j < 4; j++) { x.beginPath(); x.ellipse(colX(j), row(i), 46, 62, 0, 0, 7); if (ANS[i] === j) { x.fillStyle = '#33363c'; x.fill(); } else { x.strokeStyle = '#e2705d'; x.lineWidth = 6; x.stroke(); x.fillStyle = '#e2705d'; x.font = '700 62px "M PLUS Rounded 1c"'; x.fillText(String(j + 1), colX(j), row(i) + 3); } } }
        const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; const sh = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.05, 6.5), [0, 1, 2, 3, 4, 5].map(i => i === 2 ? new THREE.MeshStandardMaterial({ map: tx, roughness: 0.9 }) : mat('#f4efe2'))); sh.position.y = 0.06; sh.receiveShadow = true; g.add(sh);
        const blob = (j, col, sx = 1) => { const m = new THREE.Mesh(new THREE.CircleGeometry(1, 40), new THREE.MeshBasicMaterial({ color: col, transparent: true })); m.rotation.x = -Math.PI / 2; const [a, b] = at(colX(j), row(3)); m.position.set(a, 0.1 + 0.004 * j, b); m.userData.s = [0.235 * sx, 0.315]; g.add(m); return m; };
        const m2 = blob(1, '#33363c'), m3 = blob(2, '#33363c'), sm = blob(1, '#8d8f94', 1.35); sm.position.y = 0.095; sm.material.opacity = 0.62;
        const pen = new THREE.Group(); add(pen, cyl(0.15, 0.15, 3.0, '#2f9e6a', 6), 0, 2.1, 0); add(pen, cyl(0.15, 0.03, 0.55, '#f0cf9f', 12), 0, 0.33, 0); add(pen, cyl(0.045, 0.005, 0.14, '#2b2b2b', 8), 0, 0.06, 0); add(pen, cyl(0.155, 0.155, 0.16, '#d8b24a', 12), 0, 3.5, 0); pen.traverse(q => { q.castShadow = true; }); pen.rotation.set(0.25, 0, -0.62); g.add(pen);
        const er = new THREE.Group(); add(er, box(0.62, 0.36, 0.5, '#ffffff'), 0, 0, 0); add(er, box(0.95, 0.4, 0.54, '#3f7fd6'), 0.7, 0, 0); er.traverse(q => { q.castShadow = true; }); g.add(er);
        Object.assign(g.userData, { m2, m3, sm, pen, er, st: String(o.p || 'keep'), a2: at(colX(1), row(3)), a3: at(colX(2), row(3)) }); return g; },
      tick(g, lt, t) { const u = g.userData, S2 = (m, k) => { m.visible = k > 0.01; m.scale.set(m.userData.s[0] * k, m.userData.s[1] * k, 1); }; const st = u.st, [x2, z2] = u.a2, [x3, z3] = u.a3; const hov = 0.25 + 0.06 * Math.sin(t * 9);
        u.er.position.set(-2.1, 0.28, 2.6); u.er.rotation.set(0, 0.5, 0); u.m2.material.opacity = 1; S2(u.sm, 0);
        if (st === 'keep' || st === 'blank') { S2(u.m2, 1); S2(u.m3, 0); const k = st === 'keep' ? 0.5 + 0.5 * Math.sin(t * 3.2) : 0.5; u.pen.position.set(x2 + (x3 - x2) * k, hov, z2 + 0.1); return; }
        const er = clamp((lt - 0.1) / 0.8), fi = st === 'change' ? clamp((lt - 1.1) / 0.6) : 1;
        if (st === 'change') { S2(u.m2, 1); u.m2.material.opacity = 1 - er; if (er >= 1) u.m2.visible = false; if (er < 1) u.er.position.set(x2 + 0.15 + Math.sin(lt * 26) * 0.28, 0.32, z2); } else S2(u.m2, 0);
        if (st === 'smudge') S2(u.sm, 1);
        if (st === 'wipe') { const k = clamp((lt - 0.7) / 1.1); S2(u.sm, 1); u.sm.material.opacity = 0.62 * (1 - k); if (k >= 1) u.sm.visible = false; else u.er.position.set(x2 + 0.15 + (k > 0 ? Math.sin(lt * 26) * 0.28 : 0.6), 0.32, z2); }   // 残った消し跡を消しゴムで消す
        S2(u.m3, fi); u.pen.position.set(x3 + (fi < 1 ? Math.sin(t * 24) * 0.14 : 0.3), fi < 1 && fi > 0 ? 0.1 : hov, z3 + (fi < 1 ? 0 : 0.25)); } },
    // 解答用紙の「解答科目欄」(見本。机の上に寝かせる)。p: blank=まだぬっていない / zero=ぬり忘れて「0点」のはんこ / two=2つぬって「0点」 / one=1つだけぬる
    kamoku: { nopop: 1, free: 1, make(o) { const g = new THREE.Group(), K = 200, c = document.createElement('canvas'); c.width = 1100; c.height = 1300; const x = c.getContext('2d'), F = (s, t, px, py, col, al = 'left') => { x.font = `900 ${s}px "M PLUS Rounded 1c"`; x.textAlign = al; x.textBaseline = 'middle'; x.fillStyle = col; x.fillText(t, px, py); };
        x.fillStyle = '#fffdf6'; x.fillRect(0, 0, 1100, 1300); x.fillStyle = '#3f9e73'; x.fillRect(0, 0, 1100, 26); x.fillRect(0, 1274, 1100, 26);
        x.fillStyle = '#e3f4ea'; x.fillRect(330, 365, 735, 560); x.strokeStyle = '#3f9e73'; x.lineWidth = 8; x.strokeRect(330, 365, 735, 560); x.fillStyle = '#3f9e73'; x.fillRect(330, 365, 735, 105); F(72, '解答科目', 698, 420, '#ffffff', 'center');
        const SB = ['物理', '化学', '生物', '地学'], Y = i => 528 + i * 113, OX = 440;
        SB.forEach((n, i) => { if (i) { x.strokeStyle = '#9fd0b7'; x.lineWidth = 4; x.beginPath(); x.moveTo(334, Y(i) - 57); x.lineTo(1061, Y(i) - 57); x.stroke(); } x.beginPath(); x.ellipse(OX, Y(i), 58, 44, 0, 0, 7); x.fillStyle = '#ffffff'; x.fill(); x.strokeStyle = '#3f9e73'; x.lineWidth = 8; x.stroke(); F(84, n, 545, Y(i) + 4, '#2b3a33'); });
        const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8; const sh = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.05, 6.5), [0, 1, 2, 3, 4, 5].map(i => i === 2 ? new THREE.MeshStandardMaterial({ map: tx, roughness: 0.9 }) : mat('#f4efe2'))); sh.position.y = 0.06; sh.receiveShadow = true; g.add(sh);
        const at = (px, py) => [-2.75 + px / K, -3.25 + py / K], blob = i => { const m = new THREE.Mesh(new THREE.CircleGeometry(1, 40), new THREE.MeshBasicMaterial({ color: '#33363c' })); m.rotation.x = -Math.PI / 2; const [a, b] = at(OX, Y(i)); m.position.set(a, 0.1, b); g.add(m); return m; };
        const sc = document.createElement('canvas'); sc.width = sc.height = 512; const y = sc.getContext('2d'); y.beginPath(); y.arc(256, 256, 226, 0, 7); y.fillStyle = 'rgba(255,255,255,.94)'; y.fill(); y.strokeStyle = '#e8192c'; y.lineWidth = 34; y.stroke(); y.font = '900 196px "M PLUS Rounded 1c"'; y.textAlign = 'center'; y.textBaseline = 'middle'; y.fillStyle = '#e8192c'; y.fillText('0点', 256, 266);
        const st = new THREE.CanvasTexture(sc); st.colorSpace = THREE.SRGBColorSpace; st.anisotropy = 8; const X = new THREE.Mesh(new THREE.PlaneGeometry(1.55, 1.55), new THREE.MeshBasicMaterial({ map: st, transparent: true })); X.rotation.set(-Math.PI / 2, 0, 0.2); X.position.set(...(([a, b]) => [a, 0.2, b])(at(868, 690))); g.add(X);
        const pen = new THREE.Group(); add(pen, cyl(0.15, 0.15, 3.0, '#2f9e6a', 6), 0, 2.1, 0); add(pen, cyl(0.15, 0.03, 0.55, '#f0cf9f', 12), 0, 0.33, 0); add(pen, cyl(0.045, 0.005, 0.14, '#2b2b2b', 8), 0, 0.06, 0); add(pen, cyl(0.155, 0.155, 0.16, '#d8b24a', 12), 0, 3.5, 0); pen.traverse(q => { q.castShadow = true; }); pen.rotation.set(0.9, 0, -0.85); g.add(pen);
        Object.assign(g.userData, { A: blob(0), B: blob(1), X, pen, st: String(o.p || 'blank'), pa: at(OX, Y(0)), pb: at(OX, Y(1)) }); return g; },
      tick(g, lt, t) { const u = g.userData, S2 = (m, k) => { m.visible = k > 0.01; m.scale.set(0.29 * k, 0.22 * k, 1); }, fi = clamp((lt - 0.25) / 0.45), two = u.st === 'two', one = u.st === 'one';
        S2(u.A, two ? 1 : 0); S2(u.B, two || one ? fi : 0); const xt = two || u.st === 'zero' ? clamp((lt - (two ? 0.95 : 0.5)) / 0.16) : 0; u.X.visible = xt > 0; u.X.scale.setScalar(1 + 1.3 * (1 - xt) * (1 - xt));
        u.pen.visible = (two || one) && lt < 0.95; const [a, b] = u.pb, w = fi > 0 && fi < 1; u.pen.position.set(a + (w ? Math.sin(t * 24) * 0.16 : 0.45), w ? 0.1 : 0.3, b + (w ? 0 : 0.1)); } },
    // 受験票と、解答用紙の受験番号欄を並べる(見本)。黄色の枠が1けたずつ動いて見比べる
    bango: { nopop: 1, free: 1, make() { const g = new THREE.Group(), NO = ['1', '4', '2', '5', 'B'], CX = i => 385 + i * 126; const sheet = (w, h, z, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.textBaseline = 'middle'; x.textAlign = 'center'; draw(x); const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; tx.anisotropy = 8;
          const m = new THREE.Mesh(new THREE.BoxGeometry(w / 200, 0.05, h / 200), [0, 1, 2, 3, 4, 5].map(i => i === 2 ? new THREE.MeshStandardMaterial({ map: tx, roughness: 0.9 }) : mat('#f4efe2'))); m.position.set(0.55, 0.06, z); m.castShadow = m.receiveShadow = true; g.add(m); };
        const num = (x, y, s) => NO.forEach((n, i) => { x.font = `900 ${s}px "M PLUS Rounded 1c"`; x.fillStyle = '#23272e'; x.fillText(n, CX(i), y); });
        sheet(1100, 420, -1.95, x => { x.fillStyle = '#fff6d6'; x.fillRect(0, 0, 1100, 420); x.fillStyle = '#e09a1c'; x.fillRect(0, 0, 1100, 110); x.font = '900 76px "M PLUS Rounded 1c"'; x.fillStyle = '#ffffff'; x.fillText('受験票', 630, 58); num(x, 265, 130); });
        sheet(1100, 1000, 1.75, x => { x.fillStyle = '#fffdf6'; x.fillRect(0, 0, 1100, 1000); x.fillStyle = '#3f9e73'; x.fillRect(0, 0, 1100, 110); x.font = '900 76px "M PLUS Rounded 1c"'; x.fillStyle = '#ffffff'; x.fillText('解答用紙', 630, 58); num(x, 205, 116);
          NO.forEach((n, i) => { for (let k = 0; k < 6; k++) { const y = 340 + k * 112, L = i === 4 ? 'ABCDEF'[k] : String(k), on = L === n; x.beginPath(); x.ellipse(CX(i), y, 46, 42, 0, 0, 7); if (on) { x.fillStyle = '#33363c'; x.fill(); } else { x.strokeStyle = '#3f9e73'; x.lineWidth = 6; x.stroke(); x.font = '700 54px "M PLUS Rounded 1c"'; x.fillStyle = '#3f9e73'; x.fillText(L, CX(i), y + 3); } } }); });
        const ring = new THREE.Group(); const R = (z, h) => { for (const [w, d, dx, dz] of [[0.66, 0.07, 0, -h / 2], [0.66, 0.07, 0, h / 2], [0.07, h, -0.3, 0], [0.07, h, 0.3, 0]]) { const b = box(w, 0.05, d, '#ff3b30'); b.position.set(dx, 0.12, z + dz); ring.add(b); } }; R(-1.67, 0.95); R(0.27, 0.8); g.add(ring); g.userData.ring = ring; g.userData.cx = i => 0.55 - 2.75 + CX(i) / 200; return g; },
      tick(g, lt) { const u = g.userData, p = Math.min(4, Math.max(0, (lt - 0.3) / 0.45)), i = Math.floor(p), k = clamp((p - i - 0.6) / 0.4); u.ring.position.x = u.cx(Math.min(4, i + k)); } },
    // 答案の束(p=枚数の見た目 1〜40)
    sheets: { free: 1, make() { const g = new THREE.Group(); g.userData.s = []; for (let i = 0; i < 40; i++) { const b = box(2.6, 0.07, 1.9, i % 2 ? '#fffdf6' : '#f1e6d2'); b.position.set(Math.sin(i * 2.3) * 0.09, 0.05 + i * 0.1, Math.cos(i * 1.7) * 0.07); b.rotation.y = Math.sin(i * 3.1) * 0.06; g.add(b); g.userData.s.push(b); } return g; }, set(g, v) { const n = Math.round(v); g.userData.s.forEach((b, i) => { b.visible = i < n; }); } },
    // 研究の紹介カード(紙)。p=「/」区切り(1行目=論文の題)
    paper: { make(o) { const g = new THREE.Group(), c = document.createElement('canvas'); c.width = 900; c.height = 1160; const x = c.getContext('2d'); x.fillStyle = '#fffef9'; x.fillRect(0, 0, 900, 1160); x.fillStyle = '#1b4fa8'; x.fillRect(0, 0, 900, 96); x.fillStyle = '#fff'; x.font = '800 52px "M PLUS Rounded 1c"'; x.textBaseline = 'middle'; x.fillText('論文(心理学)', 50, 50);
        x.fillStyle = '#22262e'; String(o.p || '').split('/').forEach((l, i) => { x.font = `${i < 3 ? 900 : 700} ${i < 3 ? 66 : 46}px "M PLUS Rounded 1c"`; x.fillText(l, 50, i < 3 ? 190 + i * 92 : 480 + (i - 3) * 62); });
        x.fillStyle = '#cfd3da'; for (let i = 0; i < 9; i++) for (const q of [0, 1]) x.fillRect(50 + q * 415, 660 + i * 50, i === 8 ? 210 : 375, 18);
        const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const m = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 5.41), new THREE.MeshBasicMaterial({ map: t })); add(g, m, 0, 3.0, 0); const bk = box(4.3, 5.5, 0.08, '#d5d9e0'); add(g, bk, 0, 3.0, -0.06); return g; }, tick(g, lt, t) { g.rotation.y = 0.12 * Math.sin(t * 1.4); } },
    // 押せるボタン(p=文字、c=色)。少したつと押しこまれる
    btn: { free: 1, make(o) { const g = new THREE.Group(); const b = box(3.5, 1.15, 0.6, o.c || '#2f7df0', 0.35); g.add(b); const p = panel(o.p || '', 3.3, 1.0, { fg: '#ffffff', res: 2, weight: 900 }); p.position.z = 0.31; g.add(p); g.userData.at = o.at || 0.7; return g; }, tick(g, lt) { const k = lt - g.userData.at; const q = k > 0 && k < 0.3 ? Math.sin(k / 0.3 * Math.PI) : 0; g.scale.multiplyScalar(1 - 0.14 * q); } },
    money_tower: { make(o) { const g = new THREE.Group(); g.userData.slabs = []; for (let i = 0; i < 40; i++) { const s = new THREE.Group(); add(s, box(1.3, 0.34, 0.75, BILL), 0, 0, 0); add(s, box(0.4, 0.36, 0.79, o.c || '#3f7fd6'), 0, 0, 0); /* 札束の真ん中の帯(縦につながって色の柱に見える) */ s.position.y = 0.17 + i * 0.36; g.add(s); g.userData.slabs.push(s); } return g; },
      set(g, v) { const n = Math.round(v * 4); g.userData.slabs.forEach((s, i) => { s.visible = i < n; }); } },   // 1億 = 4段(1.44)
    pole: { make() { const g = new THREE.Group(); add(g, cyl(0.07, 0.07, 12, '#e8e8e8', 8), 0, 6, 0); for (let i = 1; i <= 3; i++) { add(g, box(2.2, 0.06, 0.06, '#5b4b42'), 0, i * 1.44, 0); const l = panel(`${i}億`, 0.7, 0.35, { bg: '#ffffff', fg: '#3b2a22' }); l.position.set(0, i * 1.44 + 0.25, 0.05); g.add(l); } add(g, box(0.9, 0.12, 0.9, '#6b4a33'), 0, 0.06, 0); return g; } },
    chalkboard: { make(o) { const g = new THREE.Group(); add(g, box(3.4, 2.2, 0.12, '#7a5a3a'), 0, 3.3, 0); const p = panel(o.p || '', 3.15, 1.95, { bg: '#2f5d4a', fg: '#ffffff', res: 2 }); p.position.set(0, 3.3, 0.07); g.add(p); for (const x of [-1.4, 1.4]) add(g, box(0.12, 2.2, 0.12, '#7a5a3a'), x, 1.1, 0); return g; } },
    pin: { make(o) { const g = new THREE.Group(); const c = new THREE.Mesh(new THREE.ConeGeometry(0.5, 1.4, 16), mat(o.c || '#e2574c')); c.rotation.x = Math.PI; c.position.y = 1.2; g.add(c); add(g, sphere(0.6, o.c || '#e2574c', 16), 0, 2.1, 0); const l = panel(o.p || '', 3.2, 0.9, { bg: '#ffffff', fg: '#3b2a22', res: 2 }); l.position.set(0, 3.4, 0); g.add(l); g.userData.face = l; return g; }, tick(g) { g.userData.face.quaternion.copy(cam.quaternion); } },
    resume: { make(o) { const g = new THREE.Group(); const p = panel(`履歴書/学歴/${o.p || '大卒'}`, 1.4, 1.9, { bg: '#ffffff', fg: '#3b2a22', border: '#c9c2b8' }); p.position.y = 1.9; g.add(p); return g; } },
    envelope: { make(o) { const g = new THREE.Group(); add(g, box(1.8, 1.1, 0.05, '#f7f3ea'), 0, 0, 0); const tg = panel(o.p || '', 0.8, 0.4, { bg: o.c || '#5b8fd6', fg: '#ffffff' }); tg.position.set(0.5, 0.25, 0.04); tg.rotation.z = 0.15; g.add(tg); g.rotation.x = -1.2; g.position.y = 1.3; return g; } },
    departure: { make(o) { const g = new THREE.Group(); const p = panel(o.p || '7:42 快速', 3.2, 0.8, { bg: '#1d1f24', fg: '#ffb43c', res: 2 }); p.position.y = 4.6; g.add(p); return g; } },
    digital: { make(o) { const g = new THREE.Group(); add(g, box(1.6, 0.8, 0.5, '#2f3a33'), 0, 0.4, 0); const p = panel(o.p || '8:48', 1.4, 0.6, { bg: '#1c241f', fg: '#7dffb0', res: 2 }); p.position.set(0, 0.42, 0.26); g.add(p); return g; } },
    phone_call: { make(o) { const g = new THREE.Group(); add(g, box(2.0, 3.8, 0.18, '#222222'), 0, 2.9, 0); const p = panel(`●/${o.p || 'お母さん'}/ビデオ通話中`, 1.8, 3.4, { bg: '#2c2f36', fg: '#ffffff', res: 2, size: 72 }); p.position.set(0, 2.9, 0.1); g.add(p); return g; } },
    shoes: { make() { const g = new THREE.Group(); const cs = ['#222', '#f4f4f4', '#d33', '#e8862c', '#5b8fd6', '#9bd3e8']; for (let i = 0; i < 10; i++) { const s = sphere(0.22, cs[i % 6], 10); s.scale.set(1, 0.45, 1.8); s.position.set(-1.6 + (i % 5) * 0.75, 0.1, (i > 4 ? 0.45 : 0) + ((i * 7) % 3) * 0.05); s.rotation.y = (i % 3 - 1) * 0.4; g.add(s); } return g; } },
    sign: { make(o) { const g = new THREE.Group(); add(g, cyl(0.07, 0.07, 3, '#555b63', 8), 0, 1.5, 0); const p = panel(o.p || '', 2.4, 0.9, { bg: o.c || '#2f4f7a', fg: '#ffffff', res: 2 }); p.position.y = 3.2; g.add(p); return g; } },
    ring: { make() { const g = new THREE.Group(); const r = new THREE.Mesh(new THREE.TorusGeometry(6, 0.35, 10, 80), mat('#5b8fd6')); r.rotation.x = Math.PI / 2; r.position.y = 0.35; g.add(r);
      for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2; const b = sphere(0.2, '#fff3b0', 8); b.material = basic('#fff3b0'); b.position.set(Math.cos(a) * 6, 0.75, Math.sin(a) * 6); g.add(b); } return g; },
      tick(g, p, t) { g.rotation.y = t * 0.6; } },
    clock: { make() { const g = new THREE.Group(); const f = new THREE.Mesh(new THREE.CylinderGeometry(1.1, 1.1, 0.3, 32), mat('#f7f3ea')); f.rotation.x = Math.PI / 2; f.position.y = 3; g.add(f); const rim = new THREE.Mesh(new THREE.TorusGeometry(1.1, 0.12, 10, 40), mat(o_c('#3f7fd6'))); rim.position.y = 3; g.add(rim);
      const h = box(0.08, 0.6, 0.02, '#3b2a22'); h.position.set(0, 3.25, 0.17); g.add(h); const m = box(0.06, 0.9, 0.02, '#e2574c'); m.position.set(0, 3, 0.18); m.geometry.translate(0, 0.4, 0); g.add(m); g.userData.m = m; return g; },
      tick(g, p, t) { g.userData.m.rotation.z = -t * 3; } },
    board_posters: { make(o) { const g = new THREE.Group(); add(g, box(4, 2.6, 0.15, '#8a5a3c'), 0, 3.2, 0); String(o.p || '新歓・テニス・軽音・ダンス').split(/[・,、]/).slice(0, 4).forEach((l, i) => { const q = panel(l, 0.9, 1.1, { bg: ['#f7e08c', '#f6b3b3', '#b7d7f5', '#c6e8b5'][i], fg: '#3b2a22', w: 256, h: 312, size: 64 }); q.position.set(-1.45 + i * 0.97, 3.2, 0.09); g.add(q); }); return g; } },
    // 2026-12-30(①英単語語呂合わせ)
    shrimp: { make() { const g = new THREE.Group(); const inner = new THREE.Group(); g.add(inner); g.userData.inner = inner;   // エビ(p=大きさ。1→0.4 で縮む)
      for (let i = 0; i < 7; i++) { const a = -0.3 + i * 0.42; const seg = sphere(0.42 - i * 0.04, i % 2 ? '#ff7f50' : '#ff6a3d', 16); seg.scale.set(1, 0.9, 1.1); seg.position.set(Math.cos(a) * 1.1 - 0.4, 0.9 + Math.sin(a) * 1.1, 0); inner.add(seg); }
      const tail = new THREE.Mesh(new THREE.ConeGeometry(0.35, 0.6, 3), mat('#ff4d2e')); tail.position.set(-0.9, 2.0, 0); tail.rotation.z = 2.2; inner.add(tail);
      for (const s of [-1, 1]) { const e = sphere(0.09, '#222222', 8); e.position.set(0.75, 0.55, 0.32 * s); inner.add(e); }
      for (const s of [-1, 1]) { const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.4, 4), mat('#ff4d2e')); ant.position.set(1.2, 0.9, 0.15 * s); ant.rotation.z = -0.9; inner.add(ant); } return g; },
      set(g, v) { g.userData.inner.scale.setScalar(Math.max(0.05, v)); } },
    umbrella: { make(o) { const g = new THREE.Group(); const col = o.c || '#8f8f8f';   // 傘(o.p が "old" ならボロボロ)
      const can = new THREE.Mesh(new THREE.ConeGeometry(1.6, 0.8, 8, 1, true), new THREE.MeshStandardMaterial({ color: col, side: THREE.DoubleSide, roughness: 0.8 })); can.position.y = 3.3; g.add(can);
      if (o.p === 'old') for (let i = 0; i < 3; i++) { const hole = sphere(0.22, '#3b3f48', 8); const a = i * 2.1; hole.scale.set(1, 0.4, 1); hole.position.set(Math.cos(a) * 0.9, 3.05, Math.sin(a) * 0.9); g.add(hole); }
      add(g, cyl(0.04, 0.04, 2.6, '#5a4136', 8), 0, 2.0, 0); const hd = new THREE.Mesh(new THREE.TorusGeometry(0.18, 0.05, 8, 16, Math.PI), mat('#5a4136')); hd.position.set(0.18, 0.72, 0); hd.rotation.z = Math.PI; g.add(hd); return g; } },
    rain: { make() { const g = new THREE.Group(); g.userData.d = []; for (let i = 0; i < 90; i++) { const d = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.45, 4), new THREE.MeshBasicMaterial({ color: '#9cc3e8' })); d.userData.s = [((i * 37) % 100) / 100, ((i * 61) % 100) / 100, ((i * 17) % 100) / 100]; g.add(d); g.userData.d.push(d); } return g; },
      tick(g, p, t) { g.userData.d.forEach(d => { const [a, b, c] = d.userData.s; d.position.set((a - 0.5) * 14, 8 - ((t * 1.6 + b) % 1) * 9, (c - 0.5) * 6); }); } },
    mailbox: { make(o) { const g = new THREE.Group(); add(g, cyl(0.12, 0.12, 1.6, '#3b3f48', 8), 0, 0.8, 0); const b = box(1.1, 1.4, 0.9, o.c || '#e2574c'); b.position.y = 2.2; g.add(b);
      const top = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.9, 16, 1, false, 0, Math.PI), mat(o.c || '#e2574c')); top.rotation.z = Math.PI / 2; top.rotation.y = Math.PI / 2; top.position.y = 2.9; g.add(top);
      add(g, box(0.7, 0.08, 0.05, '#222222'), 0, 2.55, 0.46); return g; } },
    pan: { make() { const g = new THREE.Group(); add(g, cyl(1.3, 1.1, 0.3, '#2f3136', 24), 0, 0.9, 0); const h = box(1.6, 0.12, 0.2, '#2f3136'); h.position.set(2.0, 1.0, 0); g.add(h); add(g, box(2.2, 0.9, 1.4, '#c9c2b8'), 0, 0.3, 0); return g; } },
    money_stack: { make() { const g = new THREE.Group(); for (let i = 0; i < 3; i++) add(g, box(0.95, 0.34, 0.55, BILL), 0, 0.17 + i * 0.36, 0); add(g, box(0.97, 1.1, 0.12, '#f2c230'), 0, 0.55, 0); return g; } },
  };
  function o_c(c) { return c; }
  const OBJ_NAMES = Object.keys(OBJ);

  // ---------- キャラ ----------
  // S.cast: {"a": {"look":"boy","body":"#3f7fd6","label":"高卒","glasses":true}, "b": {...}}。look: boy / girl / mom / kid
  const chars = {};
  // ---------- 2027-01-01 益田さん指摘「試験中なのに椅子に座って机に向かっていない」: 着席(カットに "seat": {"a": "write"}) ----------
  // write=答案に書く think=鉛筆を止めて考える worry=頭をかかえる shock=のけぞる aha=気づく stop=手をひざに置く
  const SEAT = {
    write(c, lt, t) { c.headG.rotation.set(0.32, 0, 0.04); arm(c, 1, 0.5, 1.12, 0.62, -1.25, -0.25 + Math.sin(t * 15) * 0.06); arm(c, 0, -0.55, 1.1, 0.6, -1.25, 0.3); c._pen.position.x += Math.sin(t * 15) * 0.05; },
    think(c, lt, t) { c.headG.rotation.set(0.05, 0.15, 0.16 + Math.sin(t * 2) * 0.05); arm(c, 1, 0.62, 1.25, 0.6, -2.3, -0.35); arm(c, 0, -0.55, 1.1, 0.6, -1.25, 0.3); c._pen.visible = false; },
    worry(c, lt, t) { c.headG.rotation.set(0.3, Math.sin(t * 9) * 0.1, 0); c.mouth.rotation.z = 0; for (const i of [0, 1]) arm(c, i, i ? 0.86 : -0.86, 1.6, 0.35, -0.5, i ? 2.75 : -2.75); c._pen.visible = false; },
    shock(c, lt, t) { const k = eob(clamp(lt / 0.2)); c.g.rotation.x = -0.12 * k; c.g.position.y += Math.sin(clamp(lt / 0.35) * Math.PI) * 0.25; c.mouth.rotation.z = 0; c.arms[0].rotation.z = -2.2 * k; c.arms[1].rotation.z = 2.2 * k; c._pen.visible = false; },
    aha(c, lt, t) { const k = eob(clamp(lt / 0.25)); c.g.position.y += Math.sin(clamp(lt / 0.35) * Math.PI) * 0.2; c.headG.rotation.x = 0.1; arm(c, 1, 0.8, 1.5, 0.2, 0, 0.35 + 2.3 * k); arm(c, 0, -0.55, 1.1, 0.6, -1.25, 0.3); c._pen.visible = false; },
    stop(c, lt, t) { c._pen.position.set(0.75, 1.44, 1.6); c._pen.rotation.set(-Math.PI / 2, 0, 0.3); c.headG.rotation.set(0.14, Math.sin(t * 2.2) * 0.12, 0); for (const i of [0, 1]) arm(c, i, i ? 0.5 : -0.5, 1.1, 0.6, -1.25, i ? -0.3 : 0.3); } };
  function arm(c, i, x, y, z, rx, rz) { c.arms[i].position.set(x, y, z); c.arms[i].rotation.set(rx, 0, rz); }
  function mkSeat(c) {
    const g = new THREE.Group(), W = '#d9a47c', D = '#a9764f', M = '#7d8894', P = '#3b4a63';
    add(g, box(1.5, 0.12, 1.3, W), 0, 0.72, -0.1); add(g, box(1.5, 0.75, 0.12, W), 0, 1.75, -0.78); for (const x of [-0.62, 0.62]) { add(g, box(0.1, 1.5, 0.1, M), x, 1.35, -0.8); add(g, box(0.1, 0.7, 0.1, M), x, 0.35, -0.68); add(g, box(0.1, 0.7, 0.1, M), x, 0.35, 0.45); }   // 椅子
    add(g, box(2.7, 0.13, 1.45, W), 0, 1.32, 1.45); add(g, box(2.4, 0.3, 1.1, D), 0, 1.12, 1.5); for (const x of [-1.2, 1.2]) for (const z of [0.9, 2.0]) add(g, box(0.1, 1.28, 0.1, M), x, 0.64, z);   // 机
    for (const x of [-0.28, 0.28]) { const th = capsule(0.2, 0.6, P); th.rotation.x = Math.PI / 2; add(g, th, x, 0.92, 0.45); add(g, capsule(0.17, 0.45, P), x, 0.55, 0.88); const f = sphere(0.24, '#5a4136', 20); f.scale.set(1, 0.6, 1.3); add(g, f, x, 0.14, 0.96); }   // 脚
    const cv = document.createElement('canvas'); cv.width = 300; cv.height = 360; const q = cv.getContext('2d'); q.fillStyle = '#fffdf6'; q.fillRect(0, 0, 300, 360); q.fillStyle = '#ef7f6d'; q.fillRect(0, 0, 300, 16);
    for (let r = 0; r < 7; r++) for (let k = 0; k < 4; k++) { q.beginPath(); q.ellipse(90 + k * 52, 52 + r * 45, 14, 17, 0, 0, 7); if (r < 5 && k === (r * 3 + 1) % 4) { q.fillStyle = '#33363c'; q.fill(); } else { q.strokeStyle = '#e2705d'; q.lineWidth = 3; q.stroke(); } }
    const tx = new THREE.CanvasTexture(cv); tx.colorSpace = THREE.SRGBColorSpace; const sh = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 1.14), new THREE.MeshStandardMaterial({ map: tx, roughness: 0.9 })); sh.rotation.x = -Math.PI / 2; sh.rotation.z = Math.PI; add(g, sh, 0.05, 1.4, 1.42);   // 答案(本人から読める向き)
    add(g, box(0.28, 0.12, 0.18, '#3f7fd6'), -0.95, 1.45, 1.35);
    const pen = new THREE.Group(); add(pen, cyl(0.045, 0.045, 0.75, '#2f9e6a', 8), 0, 0.5, 0); add(pen, cyl(0.045, 0.008, 0.16, '#f0cf9f', 8), 0, 0.06, 0); pen.rotation.set(-0.45, 0, -0.35); g.add(pen); c._pen = pen;
    g.scale.setScalar(c.base); scene.add(g); c._seat = g; c._feet = c.g.children.filter(m => Math.abs(m.position.y - 0.15) < 1e-6); c._arm0 = c.arms.map(a => a.position.clone());
  }
  function seatOff(c) { if (!c._seat || !c._seat.visible) return; c._seat.visible = false; c._feet.forEach(f => { f.visible = true; }); c.arms.forEach((a, i) => a.position.copy(c._arm0[i])); }
  function seatOn(c, mode, lt, t) {
    if (!c._seat) mkSeat(c); const s = c._seat; s.visible = true; c._feet.forEach(f => { f.visible = false; }); c.arms.forEach((a, i) => a.position.copy(c._arm0[i]));
    s.position.set(c.g.position.x, 0, c.g.position.z); s.rotation.y = c.g.rotation.y; c._pen.visible = true; c._pen.position.set(0.32, 1.42, 1.3); c._pen.rotation.set(-0.45, 0, -0.35);
    c.g.position.y = 0.5 * c.base + Math.sin(t * 2.4) * 0.015; (SEAT[mode] || SEAT.write)(c, lt, t); }
  // 2026-12-30 益田さん指示(①英単語語呂合わせ): 動物のキャラ。人のキャラと同じ体に、耳・鼻・しっぽ・牙を足す
  const ANIMALS = { dog: { fur: '#d9a15b', belly: '#f3d3a3' }, cat: { fur: '#f2b36b', belly: '#fff1dc' }, boar: { fur: '#d8a6a0', belly: '#f0cfc9' },
    squirrel: { fur: '#b8743d', belly: '#f3d6ae' }, bear: { fur: '#8d6244', belly: '#d9b38c' }, rabbit: { fur: '#f4f1ec', belly: '#ffffff' } };
  function mkAnimal(look, d) {
    const A = ANIMALS[look]; const fur = d.body || A.fur;
    const c = makeChar({ body: fur, head: fur, hair: fur, scale: d.scale || 0.9 });
    if (c.headG.children[1]) c.headG.children[1].visible = false;   // 人の髪(帽子のように見える)は消す
    const H = c.headG; const ear = (x, y, z, sx, sy, sz, col, rz = 0) => { const e = sphere(0.32, col || fur, 16); e.scale.set(sx, sy, sz); e.position.set(x, y, z); e.rotation.z = rz; H.add(e); return e; };
    const snout = sphere(0.36, A.belly, 20); snout.scale.set(1.1, 0.75, 0.8); snout.position.set(0, -0.28, 0.78); H.add(snout);
    const nose = sphere(0.11, look === 'boar' ? '#c9827a' : '#3a2a24', 12); nose.position.set(0, -0.2, 1.05); if (look === 'boar') nose.scale.set(1.6, 1.1, 0.8); H.add(nose);
    if (look === 'dog') { ear(-1.05, 0.1, 0.05, 0.55, 1.25, 0.6, '#a9733c', 0.35); ear(1.05, 0.1, 0.05, 0.55, 1.25, 0.6, '#a9733c', -0.35); }
    if (look === 'cat') { for (const s of [-1, 1]) { const e = new THREE.Mesh(new THREE.ConeGeometry(0.3, 0.55, 12), mat(fur)); e.position.set(0.55 * s, 0.95, -0.05); e.rotation.z = -0.3 * s; H.add(e); }
      for (const s of [-1, 1]) for (const k of [-1, 1]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.55, 4), mat('#5a4136')); w.rotation.z = Math.PI / 2 + 0.15 * k; w.position.set(0.5 * s, -0.3 + 0.06 * k, 0.86); H.add(w); } }
    if (look === 'boar') { ear(-0.62, 0.78, 0, 0.5, 0.7, 0.4, null, 0.4); ear(0.62, 0.78, 0, 0.5, 0.7, 0.4, null, -0.4);
      for (const s of [-1, 1]) { const tk = new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.35, 8), mat('#fffaf0')); tk.position.set(0.25 * s, -0.42, 0.98); tk.rotation.x = -0.6; H.add(tk); } }
    if (look === 'squirrel') { ear(-0.55, 0.9, 0, 0.35, 0.6, 0.3, null, 0.3); ear(0.55, 0.9, 0, 0.35, 0.6, 0.3, null, -0.3);
      const tail = sphere(0.7, fur, 20); tail.scale.set(0.7, 1.4, 0.7); tail.position.set(0, 1.6, -0.75); c.g.add(tail); }
    if (look === 'bear') { ear(-0.7, 0.75, 0, 0.45, 0.45, 0.35); ear(0.7, 0.75, 0, 0.45, 0.45, 0.35); }
    if (look === 'rabbit') { ear(-0.3, 1.25, 0, 0.32, 1.3, 0.3, null, 0.1); ear(0.3, 1.25, 0, 0.32, 1.3, 0.3, null, -0.1); }
    if (d.hat === 'chef') { const ht = cyl(0.55, 0.5, 0.6, '#ffffff'); ht.position.set(0, 1.15, -0.05); H.add(ht); const pf = sphere(0.62, '#ffffff', 16); pf.scale.set(1, 0.6, 1); pf.position.set(0, 1.5, -0.05); H.add(pf); }
    if (d.hat === 'police') { const ht = cyl(0.75, 0.8, 0.35, '#2f3f7a'); ht.position.set(0, 0.95, -0.05); H.add(ht); const br = cyl(0.9, 0.9, 0.06, '#1f2a55'); br.position.set(0, 0.8, 0.15); H.add(br); }
    return c;
  }
  function mkCast(k, d) {
    const look = d.look || 'boy';
    const c = look === 'mom' ? makeChar({ body: d.body || '#7fb7a4', hair: '#4a352c', apron: '#fff4e6', ladle: true, scale: d.scale || 1.0, bun: true })
      : look === 'kid' ? makeChar({ body: d.body || '#f2a65a', hair: '#3a2a24', scale: d.scale || 0.85 })
      : look === 'girl' ? makeChar({ body: d.body || '#e88fb0', hair: d.hair || '#4a2f25', scale: d.scale || 0.88, bun: true })
      : ANIMALS[look] ? mkAnimal(look, d)
      : makeChar({ body: d.body || '#5b8fd6', hair: d.hair || '#2b1d17', scale: d.scale || 0.9 });
    if (d.glasses) for (const s of [-1, 1]) { const r = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.035, 8, 20), mat('#222222')); r.position.set(0.33 * s, 0.02, 0.93); c.headG.add(r); }
    c.key = k; c.def = d; scene.add(c.g); chars[k] = c; return c;
  }

  // ---------- テロップ ----------
  const COL = { red: '#ff4d3d', yellow: '#ffd23f', blue: '#4da3ff', green: '#3ccf7a', pink: '#ff7fb0', purple: '#b38cff', orange: '#ff9a3c', white: '#ffffff' };
  const SEC = { blue: '#3f7fd6', orange: '#e8862c', green: '#2f9e6a', pink: '#d9568f', purple: '#8a5ad6', red: '#e2574c', gray: '#7a7f87', navy: '#2f4f7a' };
  const colorOf = (c, tbl) => tbl[c] || c || '#3f7fd6';
  // 字幕: 大事な語(hl。複数は配列 or 「|」区切り)だけ色を変える
  function hlText(text, hl, hlc) {
    const list = Array.isArray(hl) ? hl : String(hl || '').split('|').filter(Boolean);
    return String(text).split('/').map(line => { let h = esc(line);   // 行ごとに色付け(「/」で改行してから)
      list.forEach((w, i) => { const e = esc(w); const c = colorOf(Array.isArray(hlc) ? hlc[i] : (hlc || 'red'), COL); h = h.split(e).join(`<span style="color:${c}">${e}</span>`); });
      return h; }).join('<br>');
  }
  const SUB_TOP = 1190;   // 上から62%

  // ---------- カメラ ----------
  function head(c) { return { x: c.g.position.x, y: c.g.position.y + 2.25 * c.base, z: c.g.position.z }; }
  function camShot(name, focus, list, pt, t, sh) {
    const push = 1 - eob(clamp(pt / 0.5)); const P = (x, y, z, lx, ly, lz) => { cam.position.set(x, y, z); cam.lookAt(lx, ly, lz); };
    const mx = list.length ? list.reduce((s, c) => s + c.g.position.x, 0) / list.length : 0;
    const f = focus ? head(focus) : { x: mx, y: 2.3, z: 0 }; const sw = Math.sin(t * 0.4) * 0.2;
    const [n, arg] = String(name || 'wide').split(':');
    // 2026-12-30: 上の文字(題・札・数字)は Instagram の上のヘッダーをよけて 220px より下に置く(review/safe_zone.json)。
    // 2026-12-30 試作の確認: キャラは画面の33〜63%に収め、字幕(62%)は足もとにかかる程度にする
    if (n === 'wide') P(mx * 0.3 + sw, 5.2, 21 + push * 1.5, mx * 0.3, 1.6, 0);
    else if (n === 'far') P(sw, 8, 30 + push * 2, 0, 3.2, -3);                   // 場所を見せる引き
    else if (n === 'two') P(mx * 0.5 + sw, 4.6, 17 + push * 1.2, mx * 0.6, 1.7, 0);
    else if (n === 'med') P(f.x + 1.4, 3.9, f.z + 12 + push, f.x + 0.2, 1.9, f.z);
    else if (n === 'close') P(f.x + 0.9, f.y + 0.4 + push * 0.3, f.z + 9.5 + push * 0.8, f.x, f.y - 0.35, f.z);
    else if (n === 'low') P(f.x - 1.2, 0.9, f.z + 10 + push, f.x, 2.2, f.z);
    else if (n === 'high') P(mx * 0.3, 14 + push, 14, mx * 0.4, 0.4, 0);
    else if (n === 'top') P(0, 24 + push * 2, 12, 0, 0, -1);                        // 見下ろし(地図)
    else if (n === 'side') P(mx + 8 + push, 4.6, 14, mx, 1.7, 0);
    else if (n === 'side2') P(mx - 8 - push, 4.6, 14, mx, 1.7, 0);
    else if (n === 'orbit') { const a = -0.6 + pt * 0.3; P(f.x + Math.sin(a) * 12, 4.4, f.z + Math.cos(a) * 12, f.x, 1.8, f.z); }
    else if (n === 'dutch') { P(f.x + 2, 3.6, f.z + 11.5 + push * 0.6, f.x, f.y - 0.6, f.z); cam.rotateZ(0.16); }
    else if (n === 'obj') { const o = sh._objC || { x: 0, z: 0, h: 4 }; P(o.x + 0.6 + sw, o.h * 0.55 + 1.5, o.z + 10 + o.h * 1.5 + push, o.x, o.h * 0.42, o.z); }   // 物(柱など)の全体
    else if (n === 'up') { const o = sh._objC || { x: 0, z: 0, h: 4 }; P(o.x + 2.5, 0.8, o.z + 8 + o.h * 0.8 + push, o.x, o.h * 0.55, o.z); }        // 物を見上げる
    else if (n === 'seat') P(mx + 6.2 + sw, 5.0, 14.5 + push, mx + 0.1, 1.75, 0.9);               // 着席を斜めから(椅子・脚・机・答案が見える)
    else if (n === 'seat2') P(mx - 5.0 + sw, 4.6, 12.0 + push, mx + 0.1, 1.9, 0.9);            // 反対側から少し寄り
    else if (n === 'seatc') P(f.x + 2.2, 5.0, f.z + 9.2 + push, f.x + 0.05, 2.05, f.z + 0.5);     // 着席の寄り(顔と答案)
    else if (n === 'desk') P(sw, 15.5 + push, 8.6, -0.1, 0, 1.9);                      // 机の上(マークシート全体)
    else if (n === 'mark') P(1.0 + sw, 10.2 + push, 6.2, 0.75, 0, 1.0);                    // マークの寄り
    else if (n === 'bars') P(0.5 + sw, 4.4, 24 + push, 0, 1.3, 0);                         // 棒グラフ(下の名前が字幕にかからない高さ)
    else if (n === 'sky') P(1.5, 2.5 + push, 16, 3.6, 9.5, -12);                            // 背景(時計塔など)を見上げる
    else P(mx + sw, 4.6, 19 + push, mx, 2.8, 0);
    if (S_ref.drift) cam.translateZ(-Math.min(pt, 4) * S_ref.drift);   // 2027-01-01 裏技シリーズ: カットの間ずっと少しずつ寄る
  }

  // 2026-12-30 益田さん指示: 動物の気持ちが分かるマーク(怒り💢・汗・びっくり・しょんぼり・うれしい・はてな・ハート)。顔の右上に出す
  const EMO_OF_ACT = { angry: 'anger', facepalm: 'anger', shocked: 'shock', fall: 'shock', panic: 'sweat', tremble: 'sweat', tired: 'sweat', slump: 'sad', cry: 'sad',
    cheer: 'joy', happy: 'joy', dance: 'joy', clap: 'joy', proud: 'joy', think: 'question', look: 'question', giggle: 'heart' };
  function emoSVG(kind, size, t) {
    const pulse = 1 + 0.12 * Math.sin(t * 10), sz = size * pulse;
    const svg = (inner, vb = 100) => `<svg width="${sz}" height="${sz}" viewBox="0 0 ${vb} ${vb}" style="overflow:visible">${inner}</svg>`;
    if (kind === 'anger') { const arc = (r) => `<path d="M 20 42 Q 42 42 42 20" transform="rotate(${r} 50 50)" fill="none" stroke="#e8122b" stroke-width="13" stroke-linecap="round"/>`;
      return svg(`<g stroke="#ffffff" stroke-width="22" fill="none" opacity=".9">${[0, 90, 180, 270].map(r => `<path d="M 20 42 Q 42 42 42 20" transform="rotate(${r} 50 50)" stroke-linecap="round"/>`).join('')}</g>${[0, 90, 180, 270].map(arc).join('')}`); }
    if (kind === 'sweat') return svg(`<path d="M50 8 C 30 45, 22 60, 30 76 A 24 24 0 0 0 70 76 C 78 60, 70 45, 50 8 Z" fill="#7cc6f2" stroke="#1d5f8a" stroke-width="6"/><ellipse cx="40" cy="64" rx="6" ry="10" fill="#ffffff" opacity=".8"/>`);
    if (kind === 'shock') return svg(`${[-35, 0, 35].map(r => `<line x1="50" y1="70" x2="50" y2="10" transform="rotate(${r} 50 90)" stroke="#1d1d1d" stroke-width="10" stroke-linecap="round"/>`).join('')}`);
    if (kind === 'sad') return svg(`${[25, 50, 75].map(x => `<line x1="${x}" y1="10" x2="${x}" y2="80" stroke="#3a5aa8" stroke-width="9" stroke-linecap="round"/>`).join('')}`);
    if (kind === 'joy') return svg(`${[[50, 50, 1], [20, 22, .55], [82, 78, .5]].map(([x, y, k]) => `<path d="M ${x} ${y - 38 * k} Q ${x} ${y} ${x + 38 * k} ${y} Q ${x} ${y} ${x} ${y + 38 * k} Q ${x} ${y} ${x - 38 * k} ${y} Q ${x} ${y} ${x} ${y - 38 * k} Z" fill="#ffd800" stroke="#c48a00" stroke-width="4"/>`).join('')}`);
    if (kind === 'question') return `<div style="font-size:${sz}px;line-height:1;color:#ffd800;-webkit-text-stroke:${sz * 0.12}px #1d1d1d;paint-order:stroke fill">?</div>`;
    if (kind === 'heart') return svg(`<path d="M50 85 C 10 55, 10 20, 32 15 C 42 13, 48 20, 50 28 C 52 20, 58 13, 68 15 C 90 20, 90 55, 50 85 Z" fill="#ff5c8a" stroke="#b3123f" stroke-width="5"/>`);
    return '';
  }
  // 顔の位置(画面上の円)。テロップが顔に重ならないようにするために使う
  const _hv = new THREE.Vector3();
  function faceBox(c) { c.headG.getWorldPosition(_hv); const p = proj(_hv.clone()); const q = proj(_hv.clone().add(new THREE.Vector3(1.0 * c.base, 0, 0))); return { x: p.x, y: p.y, r: Math.max(40, Math.hypot(q.x - p.x, q.y - p.y)) }; }
  const hitsFace = (faces, x0, y0, x1, y1) => faces.some(f => f.x + f.r > x0 && f.x - f.r < x1 && f.y + f.r > y0 && f.y - f.r < y1);
  // 2026-12-30 益田さん指摘(傘が見切れる・テロップが看板に重なる): 物の画面上の四角(8つの角を画面に写した範囲)
  const _bx = new THREE.Box3(), _cv = new THREE.Vector3();
  function objRect(m) { _bx.setFromObject(m); if (_bx.isEmpty()) return null; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let i = 0; i < 8; i++) { _cv.set(i & 1 ? _bx.max.x : _bx.min.x, i & 2 ? _bx.max.y : _bx.min.y, i & 4 ? _bx.max.z : _bx.min.z); const p = proj(_cv.clone()); x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y); }
    return { x0, y0, x1, y1 }; }
  // 縦書きの数字(1〜2けた)と「!?」「!!」は横に並べて1文字分に(縦中横)。3けた以上・英字は立てて並べる(2026-12-30 益田さん指摘: 0 が横向き)
  const tcy = t => esc(t).replace(/(?<![0-9])[0-9]{1,2}(?![0-9])|[!?！？]{2}/g, m => `<span class="tcy">${m}</span>`);
  // 縦書きの列を rows 文字までで折り返す。なるべく助詞・記号の後ろで切り、「!」「ー」などが列の頭に来ないようにする
  function wrapCol(a, rows) { const out = []; let i = 0; const SOFT = 'のはがをにもでとへやね、。!?！？…', HEAD = '!?！？ー、。…っゃゅょァィゥェォャュョッ';
    while (i < a.length) { let n = Math.min(rows, a.length - i);
      if (i + n < a.length) { for (let j = n; j >= Math.max(2, n - 2); j--) if (SOFT.includes(a[i + j - 1])) { n = j; break; } }
      while (i + n < a.length && HEAD.includes(a[i + n]) && n < rows + 1) n++;   // 次の列の頭が記号なら、この列に入れる(1文字だけはみ出してよい)
      if (a.length - (i + n) === 1 && n <= rows + 1) n++;   // 最後に1文字だけ残るなら、この列に入れる
      out.push(a.slice(i, i + n).join('')); i += n; }
    return out; }
  const hitsRect = (rs, x0, y0, x1, y1) => rs.some(r => r.x1 > x0 && r.x0 < x1 && r.y1 > y0 && r.y0 < y1);
  // 羊毛フェルト風(S.felt): 全部の物の表面を細かいけば立ちにして、つやを消す
  function feltify() { S_ref._felted = true; const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); const im = x.createImageData(256, 256);
    for (let i = 0; i < im.data.length; i += 4) { const v = 128 + ((Math.sin(i * 12.9898) * 43758.5453) % 1) * 127; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; } x.putImageData(im, 0, 0);
    const tx = new THREE.CanvasTexture(c); tx.wrapS = tx.wrapT = THREE.RepeatWrapping; tx.repeat.set(6, 6);
    scene.traverse(o => { if (o.isMesh && o.material && o.material.isMeshStandardMaterial && !o.material.map) { o.material.bumpMap = tx; o.material.bumpScale = 0.6; o.material.roughness = 1; o.material.needsUpdate = true; } }); }
  let S_ref = {};
  // ---------- 組み立て ----------
  function build(S) {
    rug.visible = false; S_ref = S;
    for (const [k, d] of Object.entries(S.cast || {})) mkCast(k, d);
    const keys = Object.keys(chars);
    // カットの一覧(render.js の buildSegs が S.shots から segs を作る。seg.shot に shot が入る)
    const shots = S.segs.map(g => g.shot || {});
    // 物の実体を id ごとに作る
    const objs = {};
    S.segs.forEach((g, si) => (g.shot && g.shot.obj || []).forEach(o => { const id = o.id || o.n; if (!objs[id] && OBJ[o.n]) { const m = OBJ[o.n].make(o); m.visible = false; scene.add(m); objs[id] = { def: OBJ[o.n], m, n: o.n, val: 0 }; } }));
    // 物の値(柱の高さ)の流れ: 各カットの始まりの値と終わりの値
    const valAt = {}; S.segs.forEach((g, si) => (g.shot && g.shot.obj || []).forEach(o => { const id = o.id || o.n; const v = parseFloat(o.p); if (!isNaN(v)) (valAt[id] = valAt[id] || []).push([si, v]); }));
    const prevVal = (id, si) => { const a = valAt[id] || []; let v = 0; for (const [s, x] of a) if (s < si) v = x; return v; };
    // 項目の札は前のカットから引き継ぐ
    let sec = null; const secOf = shots.map(sh => { if (sh.sec !== undefined) sec = sh.sec === null ? null : sh.sec; return sec; });
    const loopSeg = S.segs.findIndex(g => g.kind === 'loop');
    const first = shots[0] || {};

    return (t) => {
      const { g, lt, i: si } = segAt(S, t); const isLoop = g.kind === 'loop';
      const last = shots[shots.length - 2] || first;   // 語呂合わせ型は、最後のカットの絵のまま締めの帯を出す
      const sh = isLoop ? { ...(S.goro ? last : first), act: S.goro ? (last.act || {}) : {}, say: null, boom: null, big: null, card: null, src: null } : (g.shot || {});
      if (S.felt && !S_ref._felted) feltify();
      useSet(sh.set || first.set || 'plaza');
      if (sh.sign !== undefined && SETS[curSet] && SETS[curSet].g.userData.sign) SETS[curSet].g.userData.sign(sh.sign);
      else if (SETS[curSet] && SETS[curSet].g.userData.sign && SETS[curSet].g.userData._def === undefined) SETS[curSet].g.userData._def = true;
      // キャラ: 出る人・位置
      const on = (sh.cast || keys).filter(k => chars[k]);
      const n = on.length; const auto = n === 1 ? [[0, 0.6]] : n === 2 ? [[-1.7, 0.4], [1.7, 0.4]] : [[-2.5, 0.2], [0, 0.6], [2.5, 0.2]];
      for (const k of keys) { chars[k].g.visible = on.includes(k); seatOff(chars[k]); }
      on.forEach((k, i) => { const c = chars[k]; const p = (sh.pos || {})[k] || auto[i] || [0, 0];
        setMood(c, '', 0, t); c.g.position.set(p[0], 0, p[1]); c.g.rotation.set(0, p[2] !== undefined ? p[2] : (n > 1 ? (i === 0 ? 0.3 : i === n - 1 ? -0.3 : 0) : 0.1), 0);
        c.g.position.y = Math.abs(Math.sin(t * 3.2 + i)) * 0.06;
        const a = (sh.act || {})[k]; if (a && kit.A[a]) kit.A[a](c, lt, t, chars[on.find(x => x !== k)]);
        const st = (sh.seat || {})[k]; if (st) seatOn(c, st, lt, t);
        const md = (sh.mood || {})[k]; if (md) setMood(c, md, clamp(lt / 0.25), t);
        talk(c, sh.say && sh.say.who === k && lt > 0.15 && lt < 0.15 + (g.sayDur || 0.8), t); });
      // 物
      for (const id of Object.keys(objs)) objs[id].m.visible = false;
      let oc = null;
      (sh.obj || []).forEach(o => { const id = o.id || o.n; const ob = objs[id]; if (!ob || (ob.n === 'word3' && (window.CAPS_IN_COVER || (isLoop && S.loop_cam)))) return; ob.m.visible = true;
        const fresh = !shots.slice(0, si).some(s2 => (s2.obj || []).some(x => (x.id || x.n) === id)) || isLoop;
        const k = fresh && !ob.def.nopop ? eob(clamp(lt / 0.3)) : 1; ob.m.scale.setScalar(Math.max(0.001, k * (o.s || 1)));
        ob.m.position.set(o.x || 0, (o.y || 0) + (fresh ? (1 - k) * 1.5 : 0), o.z || 0); ob.m.rotation.y = o.ry || 0;
        const v1 = parseFloat(o.p); if (ob.def.set && !isNaN(v1)) { const v0 = isLoop ? v1 : prevVal(id, si); ob.def.set(ob.m, v0 + (v1 - v0) * (ob.def.free ? 1 - Math.pow(1 - clamp((lt - 0.15) / 0.8), 3) : eob(clamp((lt - 0.15) / 0.9)))); }
        if (ob.def.tick) ob.def.tick(ob.m, lt, t);
        const h = ob.n === 'money_tower' ? Math.max(1, (parseFloat(o.p) || 1) * 1.44) : ob.n === 'ring' ? 2 : 4.5;
        (oc = oc || []).push({ x: o.x || 0, z: o.z || 0, h }); });
      sh._objC = oc ? { x: oc.reduce((a, b) => a + b.x, 0) / oc.length, z: oc.reduce((a, b) => a + b.z, 0) / oc.length, h: Math.max(...oc.map(b => b.h)) + Math.max(0, Math.max(...oc.map(b => b.x)) - Math.min(...oc.map(b => b.x))) * 0.6 } : null;
      // 昔の部品集(props.js の小物)も使える: "prop": "clock"
      const focus = chars[sh.who] || chars[on[0]];
      camShot(isLoop ? (S.loop_cam || first.cam || 'wide') : sh.cam, focus, on.map(k => chars[k]), lt, t, sh);
      // 2026-12-30 益田さん指摘「縦動画の左右の端でキャラが見切れている」: 寄りのカメラで、話していない人が
      // 画面の左右の端にかかる(一部だけ映る)なら、そのカットではその人を映さない。カットの最初で1回だけ決める
      // 見切れの判定は、カメラが寄りきった後(カットの最後)の位置で行う(寄る途中で判定すると、寄りきった時に見切れる)
      const camEnd = () => { camShot(isLoop ? (S.loop_cam || first.cam || 'wide') : sh.cam, focus, on.map(k => chars[k]), Math.max(lt, 0.6), t, sh); cam.updateMatrixWorld(true); };
      const camNow = () => { camShot(isLoop ? (S.loop_cam || first.cam || 'wide') : sh.cam, focus, on.map(k => chars[k]), lt, t, sh); cam.updateMatrixWorld(true); };
      cam.updateMatrixWorld(true);
      if (!sh._cut) { camEnd(); sh._cut = {}; const M = 24;
        on.forEach(k => { const c = chars[k]; if (c === focus) return; /* 話している人(中心の人)は消さない */ c.g.updateMatrixWorld(true); const r = objRect(c.g);
          if (r && ((r.x0 < M && r.x1 > M) || (r.x1 > W - M && r.x0 < W - M))) sh._cut[k] = true; }); camNow(); }
      on.forEach(k => { if (sh._cut[k]) chars[k].g.visible = false; });
      // 物が画面の端で見切れないよう、横にずらす(カットごとに最初の1回だけ決める。雨など画面いっぱいの物は除く)
      const objRects = [];
      (sh.obj || []).forEach(o => { const id = o.id || o.n; const ob = objs[id]; if (!ob || !ob.m.visible) return;
        sh._dx = sh._dx || {};
        if (sh._dx[id] === undefined) { camEnd(); const sc = ob.m.scale.x, py = ob.m.position.y; ob.m.scale.setScalar(o.s || 1); ob.m.position.y = o.y || 0; ob.m.updateMatrixWorld(true);
          let dx = 0; const r = ob.def.free ? null : objRect(ob.m);
          if (r && r.x1 - r.x0 < W * 0.8) { const M = 40;
            for (let i = 0; i < 30; i++) { ob.m.position.x = (o.x || 0) + dx; ob.m.updateMatrixWorld(true); const q = objRect(ob.m);
              if (q.x0 < M) dx += 0.1; else if (q.x1 > W - M) dx -= 0.1; else break; } }
          sh._dx[id] = dx; ob.m.scale.setScalar(sc); ob.m.position.y = py; camNow(); }
        ob.m.position.x = (o.x || 0) + sh._dx[id];
        const sc2 = ob.m.scale.x, py2 = ob.m.position.y; ob.m.scale.setScalar(o.s || 1); ob.m.position.y = o.y || 0; ob.m.updateMatrixWorld(true);   // テロップよけは出きった大きさで測る
        const r = objRect(ob.m); if (r && r.x1 - r.x0 < W * 0.8) objRects.push(r);
        ob.m.scale.setScalar(sc2); ob.m.position.y = py2; ob.m.updateMatrixWorld(true); });
      if (S.drift) { const w = sh.whip && !isLoop ? 1 - clamp(lt / 0.16) : 0; renderer.domElement.style.filter = w ? `blur(${(w * 16).toFixed(1)}px)` : ''; cam.rotateY(-0.35 * w * w); }   // whip: 横にふってから場面に入る
      if (S.cover_down) { if (window.CAPS_IN_COVER) cam.setViewOffset(1080, 1920, 0, -S.cover_down, 1080, 1920); else if (cam.view && cam.view.enabled) cam.clearViewOffset(); }   // 表紙だけ絵を下げる(題の枠が顔にかからないように)
      blink(on.map(k => chars[k]), t); renderer.render(scene, cam);

      // ---- テロップ ----
      let h = '';
      // 題(出だしの数カットは上に小さく。title_shots で何カット出すか)
      const ts = S.title_shots === undefined ? 2 : S.title_shots;
      // 語呂合わせ型(①): 上に「英検〇級」の黄色い帯と、単語+意味の白い札(ずっと出す)
      if (S.goro) { const G = S.goro; h += `<div class="ghead"><div class="lv">${esc(G.level)}</div><div class="wd"><b>${esc(G.word)}</b><small>「${esc(G.mean)}」</small></div></div>`; }
      if (!isLoop && si < ts && !S.goro) { const o = si === 0 ? pop(lt, 0.02, 0.25) : 1;
        const ser = S.episode ? `${S.series || 'わが家の受験ノート'} 第${S.episode}話` : S.series;   // ④は話数つき(parents-daily.yml が episode を入れる)
        h += `<div class="ctitle" style="opacity:${o}">${ser ? `<div class="ser">${esc(ser)}</div>` : ''}${hlText(S.title, S.title_hl, 'red')}</div>`; }
      // 項目の札(左上・出しっぱなし)
      const sc = secOf[si]; if (!isLoop && sc !== null && sc !== undefined && S.sections && S.sections[sc]) { const s = S.sections[sc];
        const fresh = si === 0 || secOf[si - 1] !== sc; const o = fresh ? pop(lt, 0.02, 0.2) : 1;
        h += `<div class="csec" style="top:${si < ts ? 505 : 230}px;transform:scale(${o})"><span class="no" style="background:${colorOf(s.c, SEC)}">${esc(s.no || `その${sc + 1}`)}</span>${s.t ? `<span class="tx">${esc(s.t)}</span>` : ''}</div>`; }
      // 大きな数字
      if (sh.big) { const b = sh.big; const fresh = !(shots[si - 1] && shots[si - 1].big && shots[si - 1].big.v === b.v); const o = fresh ? pop(lt, 0.05, 0.25) : 1;
        h += `<div class="cbig" style="top:${si < ts ? 565 : sc !== null && sc !== undefined ? 310 : 260}px">${b.l ? `<div class="l">${esc(b.l)}</div>` : ''}<div class="v" style="color:${colorOf(b.c || 'white', COL)};transform:scale(${o})">${esc(b.v)}</div></div>`; }
      // 説明カード(1〜2枚): [{"h":"説1","t":"力がつく","i":"💪"}]
      if (sh.card) { const cs = Array.isArray(sh.card) ? sh.card : [sh.card];
        h += `<div class="ccards" style="${sh.card_top ? `top:${sh.card_top}px;` : ''}${cs.length > 2 ? 'zoom:.82;padding:0 70px;' : ''}">${cs.map((c, i) => `<div class="cc" style="transform:scale(${pop(lt, 0.1 + i * 0.35, 0.25)})"><div class="h" style="background:${colorOf(c.c || 'orange', SEC)}">${esc(c.h || '')}</div>${c.i ? `<div class="i">${esc(c.i)}</div>` : ''}<div class="t">${hlText(c.t || '', c.hl)}</div></div>`).join('')}</div>`; }
      // LINE の画面(④の LINE 回): "chat": [{"from":"kid","text":"E判定だった"},{"from":"parent","text":"..."}]。最後のメッセージがポンと出る
      if (sh.chat) { const ms = sh.chat; const o = (si > 0 && shots[si - 1].chat) ? 1 : pop(lt, 0.02, 0.25);
        h += `<div class="phone" style="top:${sh.big ? 480 : 360}px;height:${sh.big ? 640 : 720}px;transform:scale(${o});transform-origin:50% 0"><div class="ph-head">‹ ${esc(S.kid_name || 'はると')}</div><div class="ph-body">${ms.map((m, i) => { const k = i === ms.length - 1 ? pop(lt, 0.15, 0.2) : 1;
          return `<div class="m ${m.from === 'parent' ? 'p' : 'k'}" style="transform:scale(${k})">${esc(m.text)}</div>`; }).join('')}${sh.read ? `<div class="rd">既読</div>` : ''}</div></div>`; }
      // 用語カード: {"field":"行動経済学","word":"ナッジ","yomi":"..."}
      if (sh.term) { const tm = sh.term; const e = pop(lt, 0.05, 0.3), w = pop(lt, 0.25, 0.3);
        h += `<div class="cterm" style="transform:scale(${e})"><div class="f">これを${esc(tm.field)}で</div>${tm.yomi ? `<div class="y" style="opacity:${w}">${esc(tm.yomi)}</div>` : ''}<div class="w" style="transform:scale(${w});font-size:${Math.min(112, Math.floor(860 / Math.max(1, [...tm.word].length)))}px">${esc(tm.word)}</div><div class="f">と言います</div></div>`; }
      // まとめカード
      if (sh.sum) { const e = pop(lt, 0.05, 0.3); h += `<div class="csum" style="transform:scale(${e})"><div class="h">${esc(sh.sum.h || 'この動画のまとめ')}</div><div class="t">${hlText(sh.sum.t, sh.sum.hl, 'red')}</div></div>`; }
      // 人の札(高卒/大卒 など)
      const farCam = !/^(close|med|low|dutch)/.test(String(sh.cam || 'wide')) || isLoop;
      if (farCam) for (const k of on) { const c = chars[k]; if (!c.g.visible) continue; const lb = (sh.labels || {})[k] !== undefined ? sh.labels[k] : c.def.label; if (!lb || sh.nolabel) continue;
        const p = proj(new THREE.Vector3(c.g.position.x, c.g.position.y + 1.05 * c.base, c.g.position.z + 0.7 * c.base));
        if (p.x > 60 && p.x < W - 60 && p.y > 300 && p.y < 1700) h += `<div class="clab" style="left:${p.x}px;top:${p.y}px;background:${colorOf(c.def.lc || c.def.body, SEC)}">${esc(lb)}</div>`; }
      // キャラの小さな一言
      // 語呂合わせ型: セリフは縦書きの大きな文字(黄色+黒フチ)。キャラの左右の空いている側に出す
      const faces = on.map(k => faceBox(chars[k]));
      if (S.goro && sh.say && chars[sh.say.who]) { const c = chars[sh.say.who]; const fc = faceBox(c); const cols = String(sh.say.text).split('/');
        const n = clamp((lt - 0.12) / Math.max(0.3, (g.sayDur || 1) * 0.8));
        const top = 410, maxLen = Math.max(...cols.map(x => [...x].length));
        // 順番: 顔にも物(看板など)にも重ならない所を、大きさ 100%→80%→65% で探す → 無ければ 100% で顔だけ避ける
        // 置き場所と大きさはカットごとに1回だけ決める(途中で跳ねないように)。表紙(1.6秒目の絵を借りる)の時は決めない
        if (!sh._gvt || window.CAPS_IN_COVER) {
          const tryAt = (k, withObj) => { const colH = maxLen * 90 * k + 20, wid = cols.length * 96 * k;
            const fz = faces.map(f => ({ x: f.x, y: f.y, r: f.r * 1.15 }));   // 動いても重ならないよう少し広めに
            const free = x => !hitsFace(fz, x - wid / 2, top, x + wid / 2, top + colH) && (!withObj || !hitsRect(objRects, x - wid / 2, top, x + wid / 2, top + colH));
            const cand = [fc.x + fc.r + wid / 2 + 20, fc.x - fc.r - wid / 2 - 20, W - wid / 2 - 24, wid / 2 + 24].map(x => clamp(x, wid / 2 + 16, W - wid / 2 - 16));
            const fine = Array.from({ length: 17 }, (_, i) => wid / 2 + 16 + i * (W - wid - 32) / 16);
            const x = cand.find(free) ?? fine.find(free); return x === undefined ? null : { x, k }; };
          // 横に置き場所が無い時: 列を短く折り返して(列を増やして)、頭より上の空いている所に置く
          const tryWrap = k => { const headTop = Math.min(...faces.map(f => f.y - f.r * 1.15)); const rows = Math.floor((headTop - 30 - top - 20) / (90 * k));
            if (!(rows >= 3)) return null; const cs = cols.flatMap(c => wrapCol([...c], rows));
            const colH = Math.min(rows, Math.max(...cs.map(x => [...x].length))) * 90 * k + 20, wid = cs.length * 96 * k; if (wid > W - 40) return null;
            const free = x => !hitsRect(objRects, x - wid / 2, top, x + wid / 2, top + colH) && !hitsFace(faces, x - wid / 2, top, x + wid / 2, top + colH);
            const xs = [fc.x, ...Array.from({ length: 17 }, (_, i) => wid / 2 + 16 + i * (W - wid - 32) / 16)].map(x => clamp(x, wid / 2 + 16, W - wid / 2 - 16)).sort((p, q) => Math.abs(p - fc.x) - Math.abs(q - fc.x));   // 話している人に近い所から
            const x = xs.find(free); return x === undefined ? null : { x, k, cols: cs }; };
          const wid1 = cols.length * 96;
          const pick = tryAt(1, true) || tryAt(0.8, true) || tryAt(0.65, true) || tryWrap(0.8) || tryWrap(0.65) || tryAt(1, false) || { x: fc.x < W / 2 ? W - wid1 / 2 - 24 : wid1 / 2 + 24, k: 1 };
          if (window.CAPS_IN_COVER) sh._gvtCover = pick; else sh._gvt = pick;
        }
        const { x, k: gk, cols: wcols } = window.CAPS_IN_COVER ? sh._gvtCover : sh._gvt;
        if (window.CAPS_DEBUG_ON && lt < 0.05) console.log(JSON.stringify({ si, x, gk, faces: faces.map(f => [f.x | 0, f.y | 0, f.r | 0]), objs: objRects.map(r => [r.x0 | 0, r.y0 | 0, r.x1 | 0, r.y1 | 0]) }));
        let shown = Math.ceil([...cols.join('')].length * n);   // 折り返しても字数は同じ
        const html = (wcols || cols).map(col => { const a = [...col]; const k = Math.max(0, Math.min(a.length, shown)); shown -= a.length; return `<div class="col" style="font-size:${Math.round(84 * gk)}px;-webkit-text-stroke:${Math.round(16 * gk)}px #1d1d1d">${tcy(a.slice(0, k).join(''))}</div>`; }).join('');
        h += `<div class="gvt" style="left:${x}px;top:${top}px">${html}</div>`; }
      if (S.goro && sh.boom) { const b = pop(lt, 0.05, 0.2); const bw = [...sh.boom].length * 150, bh = 190;
        const ys = [0.30, 0.62, 0.74, 0.46].map(k => k * 1920); const okY = (y, o) => !hitsFace(faces, W / 2 - bw / 2, y - bh / 2, W / 2 + bw / 2, y + bh / 2) && (!o || !hitsRect(objRects, W / 2 - bw / 2, y - bh / 2, W / 2 + bw / 2, y + bh / 2)); const y = ys.find(y => okY(y, true)) ?? ys.find(y => okY(y, false)) ?? ys[0];
        h += `<div class="gboom" style="top:${y}px;transform:translate(-50%,-50%) rotate(-8deg) scale(${b})">${esc(sh.boom)}</div>`; }
      // 気持ちのマーク(goro 型は act から自動。emo で指定・"none" で消す)
      for (const [i, k] of on.entries()) { const em = (sh.emo || {})[k] !== undefined ? sh.emo[k] : (S.goro ? EMO_OF_ACT[(sh.act || {})[k]] : null); if (!em || em === 'none') continue;
        const f = faces[i]; const size = f.r * 0.85; const e = pop(lt, 0.1, 0.2);
        h += `<div style="position:absolute;left:${f.x + f.r * 0.72}px;top:${f.y - f.r * 0.78}px;transform:translate(-50%,-50%) scale(${e})">${emoSVG(em, size, t)}</div>`; }
      if (sh.say && chars[sh.say.who] && !sh.chat && !S.goro) {   /* LINE の画面を出すカットでは、一言は画面の中に書く */ const c = chars[sh.say.who]; const p = proj(new THREE.Vector3(c.g.position.x, c.g.position.y + 3.6 * c.base, c.g.position.z));
        const b = pop(lt, 0.12, 0.2); h += `<div class="cbub" style="left:${clamp(p.x, 220, W - 220)}px;top:${clamp(p.y, 420, 1080)}px;transform:translate(-50%,-100%) scale(${b})">${esc(sh.say.text)}</div>`; }
      // 字幕+出どころ
      if (!isLoop && !S.goro) { const c = [...(g.subs || [])].reverse().find(x => lt >= x.at - 0.02);
        if (c) { const nl = c.text.split('/').length; h += `<div class="csub" style="top:${SUB_TOP}px">${hlText(c.text, sh.hl, sh.hlc)}</div>`;
          if (sh.src) h += `<div class="csrc" style="top:${SUB_TOP + nl * 80 + 14}px${S.src_faint ? ';font-size:22px;opacity:.62;-webkit-text-stroke-width:4px' : ''}">${esc(sh.src)}</div>`; } }
      // ループ: 出だしの絵に戻り、題を大きく
      if (isLoop && S.goro) { const G = S.goro; const e = pop(lt, 0.02, 0.2); const u = clamp((lt - 0.5) / 0.6);   // 締めの帯: 語呂の文。音の部分に赤い下線が引かれ、意味の部分は赤
        const line = esc(G.line).replace(esc(G.hit), `<span class="hit">${esc(G.hit)}<i style="width:${u * 100}%"></i></span>`).replace(esc(G.mean_part || G.mean), `<span class="mn">${esc(G.mean_part || G.mean)}</span>`);
        h += `<div class="gband" style="opacity:${e}">${lt > 0.9 ? `<div class="w">${esc(G.word)}</div>` : ''}<div class="t">${line}</div></div>`; }
      else if (isLoop) { const e = pop(lt, 0.05, 0.3);
        h += `<div class="cloop" style="transform:scale(${e})">${hlText(S.loop_title || S.title, S.title_hl, 'red')}</div>`;
        if (S.loop_q) h += `<div class="cloopq" style="opacity:${clamp((lt - 0.4) / 0.2)}">${esc(S.loop_q)}</div>`; }
      h += `<div class="cap"${S.drift ? ' style="color:#fff;-webkit-text-stroke:5px #2b211c;paint-order:stroke fill"' : ''}>${esc(S.cap || '')}${S.cap ? ' / ' : ''}${S.credit || ''}</div>`;
      ui.innerHTML = h;
      // 2026-12-30: Instagram の隠れる場所(UI)と重なっていないかを render.js が調べるため、キャラと物の画面上の四角を残す
      window.CAPS_RECTS = { chars: on.filter(k => chars[k].g.visible).map(k => ({ k, r: objRect(chars[k].g) })), objs: objRects };
    };
  }
  return { build, SET_NAMES: [...Object.keys(SETS), ...OLD], OBJ_NAMES };
}
