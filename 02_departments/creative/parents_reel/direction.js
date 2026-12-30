// 2026-12-29 益田さん指示:「アニメーションが単調。CAPS navi のように場面が変わり、キャラの位置や姿勢が多彩に変わるように」
// 演出係(director)。テンプレート(scene.html の T.*)はこれまでどおりキャラの気分・小物を決め、
// ここでは次の4つを足す。
//   1. 背景(部屋)… 場面の言葉から 台所 / 勉強部屋 / 寝室(夜) / リビング / 外 を選んで切り替える
//   2. 立ち位置 … 場面ごとに並び方を変え、セリフごとに話す人が前に出る。移動は歩いて見せる
//   3. 姿勢 …… 指さし・考える・前のめり・うなずき・くるっと回る・両手を広げる・ジャンプ
//   4. カメラ … セリフごとにカットを変える(引き・2人・寄り・顔のアップ・横から・あおり・見下ろし)
// 場面の切り替わりには丸く開くワイプを入れる。
export function createDirector(ctx) {
  const { THREE, scene, cam, mat, sphere, capsule, clamp, eob, floor, rug, hemi, sun, camTo, proj, W } = ctx;
  const box = (w, h, d, c) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(c)); m.castShadow = true; m.receiveShadow = true; return m; };
  const cyl = (rt, rb, h, c, s = 24) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, s), mat(c)); m.castShadow = true; return m; };

  // ---------- 1. 背景(奥の壁 z=-6 と、その手前 z=-4.5〜-5.5 の家具。小物・組み立て物は z>-3.6 なので重ならない) ----------
  const SETS = {};
  function wall(c) { const w = new THREE.Mesh(new THREE.PlaneGeometry(40, 16), mat(c, 1)); w.position.set(0, 7, -6); w.receiveShadow = true; return w; }
  function windowFrame(x, y, sky, night) {
    const g = new THREE.Group(); const fr = box(2.6, 2.0, 0.12, '#ffffff'); g.add(fr);
    const gl = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 1.7), new THREE.MeshBasicMaterial({ color: sky })); gl.position.z = 0.07; g.add(gl);
    const bar = box(0.08, 1.7, 0.14, '#ffffff'); g.add(bar);
    if (night) { const moon = new THREE.Mesh(new THREE.CircleGeometry(0.28, 32), new THREE.MeshBasicMaterial({ color: '#fff3b0' })); moon.position.set(0.6, 0.4, 0.09); g.add(moon); }
    g.position.set(x, y, -5.9); return g;
  }
  SETS.living = { bg: '#fbe9dc', floor: '#f6dccb', rug: '#ffd3c2', light: 1.6, make() {
    const g = new THREE.Group(); g.add(wall('#fde3d3'));
    const sofa = new THREE.Group(); const base = box(3.2, 0.7, 1.2, '#e58f7a'); base.position.y = 0.45; sofa.add(base);
    const back = box(3.2, 1.0, 0.35, '#d97a66'); back.position.set(0, 1.1, -0.45); sofa.add(back);
    for (const s of [-1, 1]) { const arm = box(0.35, 0.9, 1.2, '#d97a66'); arm.position.set(1.6 * s, 0.7, 0); sofa.add(arm); }
    sofa.position.set(-3.4, 0, -4.8); g.add(sofa);
    const pot = cyl(0.4, 0.3, 0.7, '#c98b5e'); pot.position.set(3.8, 0.35, -4.8); g.add(pot);
    for (const [x, y, r] of [[0, 1.3, 0.6], [-0.35, 1.0, 0.45], [0.35, 1.05, 0.45]]) { const l = sphere(r, '#6fbf86', 20); l.position.set(3.8 + x, y, -4.8); g.add(l); }
    g.add(windowFrame(0.6, 4.2, '#bfe6ff'));
    const tvs = box(1.8, 1.0, 0.12, '#3b3b3b'); tvs.position.set(1.6, 1.4, -5.6); g.add(tvs); const tvb = box(2.2, 0.6, 0.6, '#b98a66'); tvb.position.set(1.6, 0.3, -5.5); g.add(tvb);
    return g; } };
  SETS.kitchen = { bg: '#fff4df', floor: '#f3e2c4', rug: '#f9d9a6', light: 1.7, make() {
    const g = new THREE.Group(); g.add(wall('#fff1d6'));
    const counter = box(6.5, 1.2, 1.0, '#ffffff'); counter.position.set(-0.8, 0.6, -5.2); g.add(counter);
    const top = box(6.6, 0.12, 1.1, '#c9a27e'); top.position.set(-0.8, 1.26, -5.2); g.add(top);
    for (let i = 0; i < 4; i++) { const d = box(1.4, 0.9, 0.05, '#f2e6d6'); d.position.set(-3.3 + i * 1.65, 0.6, -4.68); g.add(d); }
    const fridge = box(1.4, 3.0, 1.1, '#dfe9ef'); fridge.position.set(3.8, 1.5, -5.2); g.add(fridge);
    const pot = cyl(0.45, 0.4, 0.5, '#e2574c'); pot.position.set(-2.2, 1.57, -5.2); g.add(pot);
    const kettle = sphere(0.32, '#7fb7a4', 20); kettle.position.set(0.3, 1.6, -5.2); g.add(kettle);
    for (let i = 0; i < 3; i++) { const p = cyl(0.25, 0.25, 0.05, '#8d8d8d'); p.rotation.x = Math.PI / 2; p.position.set(-1.8 + i * 0.8, 3.4, -5.85); g.add(p); }
    g.add(windowFrame(-0.4, 4.6, '#d6f0ff'));
    return g; } };
  SETS.study = { bg: '#e8f1f8', floor: '#dfe6ee', rug: '#c9dbef', light: 1.6, make() {
    const g = new THREE.Group(); g.add(wall('#e3eef7'));
    const shelf = box(2.2, 3.4, 0.8, '#b98a66'); shelf.position.set(-3.6, 1.7, -5.3); g.add(shelf);
    const cs = ['#5b8fd6', '#e2574c', '#3f9e6e', '#f2a65a', '#9b8cd9'];
    for (let r = 0; r < 3; r++) for (let i = 0; i < 6; i++) { const b = box(0.26, 0.75 - (i % 3) * 0.08, 0.55, cs[(i + r) % 5]); b.position.set(-4.4 + i * 0.32, 0.75 + r * 1.05, -4.95); g.add(b); }
    const desk = box(2.8, 0.14, 1.2, '#d9a47c'); desk.position.set(2.6, 1.15, -5.1); g.add(desk);
    for (const s of [-1, 1]) { const leg = box(0.12, 1.1, 1.0, '#c08a62'); leg.position.set(2.6 + 1.25 * s, 0.55, -5.1); g.add(leg); }
    const lamp = cyl(0.05, 0.05, 0.9, '#555555'); lamp.position.set(3.5, 1.65, -5.2); g.add(lamp); const shade = cyl(0.12, 0.35, 0.35, '#ffd23f'); shade.position.set(3.5, 2.15, -5.2); g.add(shade);
    const board = box(3.0, 1.6, 0.08, '#2f5e4e'); board.position.set(0.4, 4.0, -5.9); g.add(board);
    g.add(windowFrame(3.2, 4.3, '#bfe6ff'));
    return g; } };
  SETS.bedroom = { bg: '#e7e1f3', floor: '#ddd5ea', rug: '#c9bde3', light: 1.15, night: true, make() {
    const g = new THREE.Group(); g.add(wall('#d9d1ec'));
    const bed = box(3.0, 0.5, 1.8, '#c99a73'); bed.position.set(-3.1, 0.35, -4.9); g.add(bed);
    const mt = box(2.8, 0.3, 1.7, '#ffffff'); mt.position.set(-3.1, 0.75, -4.9); g.add(mt);
    const quilt = box(2.0, 0.18, 1.72, '#8fa8e0'); quilt.position.set(-2.6, 0.95, -4.9); g.add(quilt);
    const pil = sphere(0.4, '#ffffff', 20); pil.scale.set(1.2, 0.5, 0.8); pil.position.set(-4.2, 1.05, -4.9); g.add(pil);
    const head = box(0.2, 1.4, 1.8, '#b07d56'); head.position.set(-4.65, 0.9, -4.9); g.add(head);
    g.add(windowFrame(1.0, 4.2, '#2d3a6b', true));
    const lampT = box(0.8, 0.8, 0.8, '#b98a66'); lampT.position.set(3.6, 0.4, -5.2); g.add(lampT);
    const glow = sphere(0.35, '#fff1a8', 20); glow.position.set(3.6, 1.15, -5.2); g.add(glow);
    for (let i = 0; i < 6; i++) { const s = sphere(0.06, '#fff6c2', 8); s.position.set(-1.5 + i * 0.9, 6 + (i % 2) * 0.6, -5.95); g.add(s); }
    return g; } };
  SETS.outside = { bg: '#cfeaff', floor: '#bfe0a8', rug: '#e8dcc4', light: 1.8, make() {
    const g = new THREE.Group();
    const school = new THREE.Group(); const bd = box(6.0, 3.0, 1.2, '#f7efe2'); bd.position.y = 1.5; school.add(bd);
    const roof = box(6.3, 0.3, 1.4, '#e2574c'); roof.position.y = 3.15; school.add(roof);
    const tw = box(1.4, 1.6, 1.0, '#f7efe2'); tw.position.y = 4.0; school.add(tw);
    const clock = new THREE.Mesh(new THREE.CircleGeometry(0.45, 32), mat('#ffffff')); clock.position.set(0, 4.1, 0.52); school.add(clock);
    for (let i = 0; i < 5; i++) for (let r = 0; r < 2; r++) { const w = box(0.7, 0.6, 0.05, '#9fd3f5'); w.position.set(-2.4 + i * 1.2, 1.0 + r * 1.2, 0.62); school.add(w); }
    school.position.set(0.5, 0, -6.5); g.add(school);
    for (const [x, z] of [[-4.2, -4.6], [4.4, -4.4]]) { const tr = cyl(0.18, 0.25, 1.4, '#8d5a3b'); tr.position.set(x, 0.7, z); g.add(tr);
      for (const [dx, dy, r] of [[0, 1.9, 0.9], [-0.5, 1.5, 0.6], [0.5, 1.6, 0.6]]) { const l = sphere(r, '#5fae73', 20); l.position.set(x + dx, dy, z); g.add(l); } }
    for (const [x, y] of [[-3, 6.5], [2.5, 7.2]]) { const c = new THREE.Group(); for (const [dx, r] of [[-0.5, 0.45], [0, 0.6], [0.5, 0.45]]) { const s = sphere(r, '#ffffff', 16); s.position.x = dx; c.add(s); } c.position.set(x, y, -7); g.add(c); }
    return g; } };

  // ---- 2026-12-29 追加の場面(教室・塾・神社・試験会場・夜道)と、背景の生徒たち(モブ) ----
  function mob(c, hair = '#3b2a22', s = 0.62) { const g = new THREE.Group(); const b = capsule ? new THREE.Mesh(new THREE.CapsuleGeometry(0.5, 0.45, 8, 16), mat(c)) : box(1, 1, 1, c); b.position.y = 0.8; g.add(b);
    const h = sphere(0.72, '#ffe2cf', 24); h.position.y = 1.9; g.add(h); const hr = sphere(0.76, hair, 24); hr.scale.set(1.02, 0.75, 1); hr.position.set(0, 2.15, -0.06); g.add(hr);
    for (const x of [-0.25, 0.25]) { const e = sphere(0.08, '#2b1d17', 10); e.scale.set(1, 1.3, 0.6); e.position.set(x, 1.9, 0.68); g.add(e); } g.scale.setScalar(s); g.userData.mob = true; return g; }
  function mobs(g, list) { g.userData.mobs = list.map(([x, z, c, hair, s, ry], i) => { const m = mob(c, hair, s); m.position.set(x, 0, z); m.rotation.y = ry || 0; m.userData.ph = i * 1.7; g.add(m); return m; }); }
  SETS.classroom = { bg: '#f3efe4', floor: '#d9c4a3', rug: '#e6d5b8', light: 1.7, make() {
    const g = new THREE.Group(); g.add(wall('#f4efe2'));
    const board = box(6.2, 2.2, 0.1, '#2f5e4e'); board.position.set(-0.3, 3.8, -5.9); g.add(board); const rail = box(6.2, 0.12, 0.3, '#b98a66'); rail.position.set(-0.3, 2.65, -5.8); g.add(rail);
    for (const [x, y, w] of [[-2.2, 4.3, 1.6], [-0.5, 3.7, 2.2], [1.3, 4.2, 1.2]]) { const ch = box(w, 0.08, 0.02, '#f5f5f5'); ch.position.set(x, y, -5.84); g.add(ch); }
    for (let r = 0; r < 2; r++) for (let i = 0; i < 4; i++) { const d = box(1.2, 0.1, 0.8, '#d9a47c'); d.position.set(-3.6 + i * 2.4, 1.0, -4.2 + r * 1.4); g.add(d); const l = box(0.1, 1.0, 0.6, '#9e9e9e'); l.position.set(-3.6 + i * 2.4, 0.5, -4.2 + r * 1.4); g.add(l); }
    const clk = new THREE.Mesh(new THREE.CircleGeometry(0.45, 32), mat('#ffffff')); clk.position.set(3.4, 5.2, -5.88); g.add(clk);
    g.add(windowFrame(4.3, 3.8, '#bfe6ff'));
    mobs(g, [[-3.6, -4.7, '#5b8fd6', '#3b2a22', 0.55], [-1.2, -4.7, '#e2574c', '#5a3b2a', 0.55], [1.2, -4.7, '#3f9e6e', '#2b1d17', 0.55], [3.6, -4.7, '#f2a65a', '#3b2a22', 0.55]]);
    return g; } };
  SETS.juku = { bg: '#eef2f7', floor: '#cfd8e3', rug: '#dbe4ee', light: 1.65, make() {
    const g = new THREE.Group(); g.add(wall('#e9eef5'));
    const wb = box(4.2, 2.0, 0.08, '#ffffff'); wb.position.set(-1.6, 3.9, -5.9); g.add(wb); const fr = box(4.4, 2.2, 0.05, '#9e9e9e'); fr.position.set(-1.6, 3.9, -5.95); g.add(fr);
    for (const [x, y, c] of [[-2.6, 4.4, '#e2574c'], [-1.4, 3.9, '#5b8fd6'], [-0.6, 3.4, '#3f9e6e']]) { const ln = box(1.4, 0.07, 0.02, c); ln.position.set(x, y, -5.84); g.add(ln); }
    for (let i = 0; i < 3; i++) { const bth = box(1.6, 1.3, 0.9, '#f5f0e6'); bth.position.set(-3.2 + i * 2.2, 0.65, -4.6); g.add(bth); const pt = box(0.08, 0.9, 0.9, '#b0bec5'); pt.position.set(-4.0 + i * 2.2, 1.75, -4.6); g.add(pt); }
    const poster = box(1.3, 1.7, 0.04, '#ffd23f'); poster.position.set(3.4, 4.0, -5.9); g.add(poster); const pc = box(0.9, 0.12, 0.02, '#e2574c'); pc.position.set(3.4, 4.3, -5.86); g.add(pc);
    mobs(g, [[-3.2, -4.0, '#9b8cd9', '#2b1d17', 0.5, Math.PI], [-1.0, -4.0, '#5b8fd6', '#5a3b2a', 0.5, Math.PI], [1.2, -4.0, '#e57373', '#3b2a22', 0.5, Math.PI]]);
    return g; } };
  SETS.shrine = { bg: '#dff0ff', floor: '#e8dcc4', rug: '#d9c7a5', light: 1.8, make() {
    const g = new THREE.Group();
    const torii = new THREE.Group(); for (const x of [-2.4, 2.4]) { const pl = cyl(0.22, 0.26, 5.2, '#d84315'); pl.position.set(x, 2.6, 0); torii.add(pl); }
    const kasagi = box(6.4, 0.35, 0.5, '#2b2b2b'); kasagi.position.y = 5.3; torii.add(kasagi); const nuki = box(5.6, 0.25, 0.35, '#d84315'); nuki.position.y = 4.4; torii.add(nuki); const top2 = box(6.0, 0.25, 0.45, '#d84315'); top2.position.y = 5.05; torii.add(top2);
    torii.position.set(0, 0, -5.2); g.add(torii);
    const hall = box(5.0, 2.4, 1.2, '#c62828'); hall.position.set(0, 1.4, -8.5); g.add(hall); const rf = box(6.2, 0.5, 2.0, '#3e2723'); rf.position.set(0, 2.85, -8.5); g.add(rf);
    for (const x of [-3.6, 3.6]) { const lt = box(0.6, 1.2, 0.6, '#bdbdbd'); lt.position.set(x, 0.6, -4.4); g.add(lt); const lh = box(0.8, 0.5, 0.8, '#9e9e9e'); lh.position.set(x, 1.45, -4.4); g.add(lh); }
    const ema = new THREE.Group(); for (let i = 0; i < 6; i++) { const e = box(0.45, 0.32, 0.04, '#f3d9a4'); e.position.set(-1.2 + (i % 3) * 0.5, 1.6 - Math.floor(i / 3) * 0.4, 0); ema.add(e); } const eb = box(1.8, 0.1, 0.1, '#6d4c41'); eb.position.y = 1.85; ema.add(eb); ema.position.set(3.3, 0.3, -3.6); g.add(ema);
    for (const [x, y] of [[-3, 6.6], [2.8, 7.2]]) { const c = new THREE.Group(); for (const [dx, r] of [[-0.5, 0.45], [0, 0.6], [0.5, 0.45]]) { const sp = sphere(r, '#ffffff', 16); sp.position.x = dx; c.add(sp); } c.position.set(x, y, -9); g.add(c); }
    mobs(g, [[-3.0, -6.6, '#5d4037', '#2b1d17', 0.5, Math.PI], [2.6, -6.8, '#455a64', '#3b2a22', 0.5, Math.PI]]);
    return g; } };
  SETS.gate = { bg: '#d6ecff', floor: '#cfd5db', rug: '#bfc7cf', light: 1.8, make() {
    const g = new THREE.Group();
    const bd = box(9.0, 3.6, 1.2, '#eceff1'); bd.position.set(0, 1.8, -8); g.add(bd); for (let i = 0; i < 7; i++) for (let r = 0; r < 2; r++) { const w = box(0.8, 0.7, 0.05, '#90caf9'); w.position.set(-3.6 + i * 1.2, 1.2 + r * 1.3, -7.38); g.add(w); }
    for (const x of [-3.2, 3.2]) { const pl = box(0.6, 2.4, 0.6, '#9e9e9e'); pl.position.set(x, 1.2, -4.6); g.add(pl); }
    const plate = box(1.6, 0.5, 0.06, '#ffffff'); plate.position.set(-3.2, 1.6, -4.27); g.add(plate);
    const res = new THREE.Group(); const rb = box(3.0, 2.0, 0.12, '#ffffff'); rb.position.y = 1.9; res.add(rb); for (let r = 0; r < 5; r++) for (let i = 0; i < 4; i++) { const n = box(0.5, 0.18, 0.02, '#3b2a22'); n.position.set(-1.0 + i * 0.67, 2.6 - r * 0.32, 0.07); res.add(n); }
    for (const x of [-1.3, 1.3]) { const lg = box(0.1, 1.0, 0.1, '#795548'); lg.position.set(x, 0.5, 0); res.add(lg); } res.position.set(1.8, 0, -4.9); g.add(res);
    mobs(g, [[0.8, -4.0, '#37474f', '#2b1d17', 0.55, Math.PI], [2.8, -3.9, '#5c6bc0', '#3b2a22', 0.55, Math.PI], [-1.6, -6.0, '#8d6e63', '#2b1d17', 0.5]]);
    return g; } };
  SETS.night = { bg: '#2a3157', floor: '#4a4f6a', rug: '#5a5f7a', light: 1.05, night: true, make() {
    const g = new THREE.Group();
    const st = box(4.5, 2.8, 1.2, '#eceff1'); st.position.set(-2.4, 1.4, -6.5); g.add(st); const sg = box(4.5, 0.5, 1.25, '#43a047'); sg.position.set(-2.4, 2.65, -6.5); g.add(sg);
    const glass = new THREE.Mesh(new THREE.PlaneGeometry(3.8, 1.6), new THREE.MeshBasicMaterial({ color: '#fff8d6' })); glass.position.set(-2.4, 1.1, -5.88); g.add(glass);
    for (const x of [1.5, 4.2]) { const pole = cyl(0.08, 0.08, 4.5, '#607d8b'); pole.position.set(x, 2.25, -4.8); g.add(pole); const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.3, 16, 16), new THREE.MeshBasicMaterial({ color: '#fff3b0' })); lamp.position.set(x, 4.6, -4.8); g.add(lamp); }
    const moon = new THREE.Mesh(new THREE.CircleGeometry(0.6, 32), new THREE.MeshBasicMaterial({ color: '#fff3b0' })); moon.position.set(3.0, 7.0, -9); g.add(moon);
    for (let i = 0; i < 10; i++) { const sp = sphere(0.05, '#fff6c2', 6); sp.position.set(-5 + i * 1.1, 6 + (i % 3) * 0.6, -9); g.add(sp); }
    return g; } };
  for (const k of Object.keys(SETS)) { SETS[k].g = SETS[k].make(); SETS[k].g.visible = false; scene.add(SETS[k].g); }
  const KEYS = [   // 上から順に見る(「早起きして机へ」は勉強部屋、「まだ布団」は寝室)
    ['shrine', /初詣|神社|お守り|合格祈願|絵馬|お参り|おみくじ|神頼み/],
    ['gate', /試験会場|受験当日|入試当日|合格発表|本番の朝|会場|受験票|二次試験|共通テスト当日/],
    ['juku', /塾|自習室|講習|個別指導|講師/],
    ['classroom', /学校|授業|クラス|先生|教室|三者面談|担任|定期テスト|通知表|部活/],
    ['night', /帰り道|コンビニ|夜道|駅|帰宅|夜遅く/],
    ['study', /勉強|問題|宿題|参考書|塾|模試|机|テスト|解き直し|過去問|ノート|単語|計画|偏差値|判定/],
    ['bedroom', /夜|寝て|寝る|寝坊|布団|ベッド|就寝|眠|深夜|起こ/],
    ['living', /スマホ|テレビ|ソファ|ゲーム|リビング|休憩/],
    ['kitchen', /ごはん|ご飯|夕飯|朝食|料理|台所|お弁当|弁当|おかず|冷蔵庫|おやつ|夜食/],
    ['outside', /学校|試験会場|会場|受験当日|駅|通学|入試|合格発表/],
  ];
  const ROTATE = ['living', 'study', 'kitchen', 'classroom', 'bedroom', 'juku'];
  function segText(g) { return [g.text, g.scene, g.label, g.line, g.nar, ...(g.subs || []).map(s => s.text)].filter(Boolean).join(' '); }
  let setPlan = null;
  function planSets(S) {
    setPlan = []; let prev = 'living', rot = 0;
    S.segs.forEach((g, i) => {
      let pick = null;
      if (g.kind === 'title') pick = 'living';
      else if (g.kind === 'end') pick = prev;
      else { const tx = segText(g); for (const [k, re] of KEYS) if (re.test(tx)) { pick = k; break; }
        if (!pick || (pick === prev && i > 1 && !KEYS.some(([k, re]) => k === pick && re.test(g.scene || g.label || '')))) { pick = pick && pick !== prev ? pick : ROTATE[(rot++ + 1) % ROTATE.length]; if (pick === prev) pick = ROTATE[(rot++ + 1) % ROTATE.length]; } }
      setPlan.push(pick); prev = pick; });
  }
  let curSet = null;
  function useSet(name) {
    if (curSet === name) return; curSet = name;
    if (!name || !SETS[name]) { for (const k of Object.keys(SETS)) SETS[k].g.visible = false; return; }   // 2026-12-30: caps 型が自分のセットを使うとき
    const s = SETS[name];
    for (const k of Object.keys(SETS)) SETS[k].g.visible = k === name;
    scene.background = new THREE.Color(s.bg); floor.material.color.set(s.floor); rug.material.color.set(s.rug);
    rug.visible = !['outside', 'shrine', 'gate', 'night'].includes(name); hemi.intensity = s.light; sun.intensity = s.night ? 1.4 : 2.2; sun.color.set(s.night ? '#cdd6ff' : '#ffffff');
  }

  // ---------- 2. 立ち位置(L=ホームで左にいる人、R=右にいる人) ----------
  // 各レイアウトは [Lのx, Lのz, Rのx, Rのz, 向き]。向き: face=向かい合う / front=正面
  const LAYOUTS = {
    home: null,
    close: [-1.0, 0.7, 1.0, 0.7, 'face'],
    wide: [-2.3, 0.0, 2.3, 0.0, 'front'],
    swap: [1.5, 0.5, -1.5, 0.3, 'face'],   // 左右が入れ替わる(すれ違うときは前後にずれる)
    diagL: [-1.7, -1.1, 1.5, 1.3, 'face'],
    diagR: [-1.5, 1.3, 1.7, -1.1, 'face'],
    focusL: [-0.5, 1.5, 3.3, -1.7, 'face'],   // 話す人が前へ。聞く人は寄りのカットで中途半端に切れないよう、画面の外まで下がる
    focusR: [-3.3, -1.7, 0.5, 1.5, 'face'],
  };
  const SEG_LAYOUTS = { default: ['home', 'close', 'diagL', 'wide', 'swap', 'diagR', 'close', 'wide'], tsukurikata: ['home', 'wide', 'swap', 'home', 'wide'] };
  function layoutPos(name, H, side) {   // side: 'L'|'R' → {x,z,face}
    const L = LAYOUTS[name];
    if (!L) return { x: H[side].x, z: H[side].z, face: 'home' };
    if (L === 'swap') { const o = side === 'L' ? 'R' : 'L'; return { x: H[o].x, z: H[o].z + (side === 'L' ? 0.4 : -0.4), face: 'face' }; }
    return side === 'L' ? { x: L[0], z: L[1], face: L[4] } : { x: L[2], z: L[3], face: L[4] };
  }

  // ---------- 3. 姿勢 ----------
  const POSES = ['point', 'think', 'lean', 'nod', 'spin', 'open', 'hop', 'lean', 'point', 'think'];
  function armsMoved(c) { return Math.abs(c.arms[0].rotation.z + 0.35) > 0.05 || Math.abs(c.arms[1].rotation.z - 0.35) > 0.05; }
  function pose(c, name, k, lt, t, partner) {
    const free = !armsMoved(c);
    if (name === 'point' && free) { c.arms[1].rotation.z = 0.35 + 1.25 * k; c.arms[1].rotation.x = -0.6 * k; c.headG.rotation.z = -0.06 * k; }
    if (name === 'think' && free) { c.arms[0].rotation.z = -0.35 - 2.2 * k; c.arms[0].rotation.x = -0.9 * k; c.headG.rotation.z = 0.2 * k; c.headG.rotation.x = -0.08 * k; }
    if (name === 'open' && free) { c.arms[0].rotation.z = -0.35 - 1.0 * k - 0.15 * Math.sin(t * 7) * k; c.arms[1].rotation.z = 0.35 + 1.0 * k + 0.15 * Math.sin(t * 7) * k; }
    if (name === 'lean') { c.g.rotation.x = 0.2 * k; c.headG.rotation.x = -0.12 * k; }
    if (name === 'nod') c.headG.rotation.x = 0.22 * k * Math.max(0, Math.sin(lt * 9));
    if (name === 'spin') c.g.rotation.y += Math.PI * 2 * eob(clamp(lt / 0.55));
    if (name === 'hop') c.g.position.y += Math.sin(clamp(lt / 0.45) * Math.PI) * 0.9;
  }

  // セリフの言葉から全身の動きを選ぶ(台本に act が無いときだけ。2026-12-29 追加)
  const AUTO = [
    [/怒|イライラ|ムカ|キレ|いい加減|何回言/, ['angry', 'facepalm']],
    [/えっ|まさか|驚|びっくり|うそ|なんと|衝撃|実は/, ['shocked', 'fall']],
    [/やった|合格|うれし|嬉し|最高|できた|ほめ|褒め|ありがとう|成功/, ['clap', 'dance', 'spin', 'wave']],
    [/疲|眠|だる|しんど|夜更かし|ぐったり|寝不足/, ['tired', 'stretch']],
    [/焦|ヤバ|やば|間に合わ|急|あわて|遅刻|ギリギリ/, ['run', 'tremble']],
    [/ごめん|お願い|すみません|頼む|祈|神頼み/, ['bow', 'pray']],
    [/勉強|書|ノート|問題|解|宿題|単語|過去問/, ['write', 'look']],
    [/笑|ふふ|ニヤ|かわいい|ほっこり/, ['giggle', 'wave']],
    [/座|休憩|ソファ|ゴロゴロ|だらだら|ダラダラ/, ['sit', 'lie']],
    [/探|どこ|見つけ|さがし/, ['look', 'peek']],
  ];
  function autoAct(text, k) { for (const [re, list] of AUTO) if (re.test(text)) return list[k % list.length]; return null; }

  // ---------- 4. カメラ ----------
  const SHOTS = ['med', 'close', 'side', 'low', 'med', 'high', 'close', 'side2'];
  function head(c) { return { x: c.g.position.x, y: 2.25 * c.base + 0.2, z: c.g.position.z }; }

  // ---------- 台本からセリフの一覧(フレーズ)を作る ----------
  let PH = null, kitRef = null;
  function setKit(k) { kitRef = k; }
  function plan(S) {
    PH = []; S.segs.forEach((g, si) => (g.subs && g.subs.length ? g.subs : [{ at: 0 }]).forEach((sb, sj) => PH.push({ si, sj, t0: g.start + (sb.at || 0), who: sb.who, prop: sb.prop ? ((kitRef && kitRef.anchorOf(sb.prop)) || 'stage') : '', act: !!sb.act, kind: g.kind })));
    planSets(S);
  }
  function phraseAt(t) { let k = 0; for (let i = 0; i < PH.length; i++) if (t >= PH[i].t0) k = i; return k; }

  let shotState = null;
  // テンプレートが y(はね)・気分を決めた後、小物(kit.update)の前に呼ぶ
  function stage(S, t, g, lt, si, chars) {
    if (!PH) plan(S);
    useSet(setPlan[si] || 'living');
    for (const m of (SETS[curSet].g.userData.mobs || [])) { m.position.y = Math.abs(Math.sin(t * 2.2 + m.userData.ph)) * 0.12; m.rotation.z = Math.sin(t * 1.3 + m.userData.ph) * 0.06; }
    const cs = Object.entries(chars).filter(([, c]) => c);
    cs.forEach(([, c]) => { if (!c.home) c.home = { x: c.g.position.x, z: c.g.position.z, ry: c.g.rotation.y }; c.g.rotation.x = 0; });
    const k = phraseAt(t), ph = PH[k];
    // 話す人
    // 話題の中心の人: 指定(who)があればその人。なければ型で決める(言い換え・作り方は親、△と◯は話している側、ほかは子ども)
    const whoOf = (p) => p.who && chars[p.who] ? p.who : (p.kind === 'sa_a' ? 'a' : p.kind === 'sa_b' ? 'b' : ((S.type === 'iikae' || S.type === 'tsukurikata') && chars.parent) ? 'parent' : (chars.kid ? 'kid' : cs[0] && cs[0][0]));
    const focusKey = whoOf(ph);
    const focus = chars[focusKey];
    shotState = { k, ph, focus, cs: cs.map(([, c]) => c), g, lt, lay: 'single' };
    if (cs.length !== 2) return;
    const sorted = cs.map(([, c]) => c).sort((a, b) => a.home.x - b.home.x); const H = { L: sorted[0].home, R: sorted[1].home };
    const list = SEG_LAYOUTS[S.type] || SEG_LAYOUTS.default;
    const layoutOf = (kk) => { const p = PH[kk]; if (!p || p.kind === 'title' || p.kind === 'end') return 'home';
      const base = list[p.si % list.length];
      if (S.type === 'tsukurikata' || p.sj === 0 || p.sj % 2 === 0) return base;   // 偶数番目のセリフは場面の並び
      const fc = chars[whoOf(p)]; if (!fc) return base;                  // 奇数番目は話す人が前へ
      return fc === sorted[0] ? 'focusL' : 'focusR'; };
    const cur = layoutOf(k), prev = layoutOf(k - 1); shotState.lay = cur;
    const mv = eob(clamp((t - ph.t0) / 0.45));
    sorted.forEach((c, i) => {
      const side = i === 0 ? 'L' : 'R';
      const a = layoutPos(prev, H, side), b = layoutPos(cur, H, side);
      const cross = Math.sign(a.x - b.x) !== Math.sign(a.x) && Math.abs(b.x - a.x) > 1.5 ? Math.sin(mv * Math.PI) * (side === 'L' ? 1.1 : -1.1) : 0;
      const x = a.x + (b.x - a.x) * mv, z = a.z + (b.z - a.z) * mv + cross;
      c.g.position.x = x; c.g.position.z = z;
      const walking = (Math.abs(b.x - a.x) + Math.abs(b.z - a.z)) > 0.05 && mv < 1;
      if (walking) { c.g.position.y += Math.abs(Math.sin((t - ph.t0) * 18)) * 0.18; c.g.rotation.z = Math.sin((t - ph.t0) * 18) * 0.08; } else c.g.rotation.z = 0;
      const other = sorted[1 - i];
      const faceAng = clamp(Math.atan2(other.g.position.x - x, Math.max(1.6, 2.6 + (other.g.position.z - z))) * 0.8, -0.75, 0.75);   // 相手が後ろにいても、カメラに背中を向けない
      const want = b.face === 'home' ? c.home.ry : b.face === 'front' ? (side === 'L' ? 0.15 : -0.15) : faceAng;
      const from = a.face === 'home' ? c.home.ry : a.face === 'front' ? (side === 'L' ? 0.15 : -0.15) : faceAng;
      c.g.rotation.y = walking ? Math.atan2(b.x - a.x, (b.z - a.z) + 0.6) * 0.7 : from + (want - from) * mv;
      c.bx = c.g.position.x; c.bz = c.g.position.z; c.bry = c.g.rotation.y;   // 小物・動きの係(props.js)はこの位置を基準にする
    });
    // 台本に動きの指定が無いセリフは、言葉から全身の動きを選ぶ(話す人だけ)
    const txt = ((S.segs[ph.si].subs || [])[ph.sj] || {}).text || '';
    const aa = (!ph.act && ph.kind !== 'title' && ph.kind !== 'end' && ph.sj > 0) ? autoAct(txt, k) : null;
    for (const c of sorted) c.autoAct = (c === focus && aa) ? { name: aa, at: ph.t0 - g.start } : null;
    shotState.auto = aa;
    // 姿勢(動きの指定 act がないセリフだけ。話す人に付ける)
    if (focus && !ph.act && !shotState.auto && ph.kind !== 'title' && ph.kind !== 'end' && ph.sj > 0) {
      const pk = clamp((t - ph.t0 - 0.1) / 0.25); pose(focus, POSES[(k * 3 + ph.si) % POSES.length], pk, t - ph.t0, t);
    }
    // 聞いている人は話す人のほうへ顔を向け、ときどきうなずく
    for (const c of sorted) if (c !== focus && focus) { c.headG.rotation.y = clamp((focus.g.position.x - c.g.position.x) * 0.25, -0.5, 0.5); c.headG.rotation.x += 0.08 * Math.max(0, Math.sin((t - ph.t0) * 5)); }
  }

  // カメラ(テンプレートの camTo の代わりに呼ぶ)
  let lastShot = 'wide';
  const far = () => ['wide', 'two', 'high', 'side', 'side2', 'top', 'orbit'].includes(lastShot);
  function camera(t, g, lt, base) { lastShot = camera0(t, g, lt, base); return lastShot; }
  function camera0(t, g, lt, base) {
    const st = shotState;
    if (!st || g.kind === 'title' || g.kind === 'end' || g.kind === 'explain' || g.kind === 'term' || !st.focus) { camTo(t, g, lt, base); return 'wide'; }   // 解説・用語のカードの場面は引きで
    const { ph, k, focus, cs } = st;
    // 寄り(顔・上半身・あおり)は、話す人が前に出ている並び(focusL/R)か1人のときだけ。
    // 2人が横に並んでいるときに寄ると、手前の人が大きく映り込んで奥の人を隠すため。
    const solo = st.lay === 'single' || st.lay.startsWith('focus');
    const NEAR = ['close', 'med', 'low', 'close', 'orbit', 'med'], FAR = ['two', 'side', 'high', 'orbit', 'side2', 'top', 'two', 'wide'];
    let shot;
    if (ph.prop === 'stage' || ph.prop === 'wall' || ph.prop === 'sky') shot = ['two', 'high', 'side', 'side2'][(k + ph.si) % 4];   // 床・壁・画面全体の小物は全体が見えるカット(手・頭の小物は寄りでも見える)
    else if (ph.sj === 0) shot = (ph.si % 2) ? 'two' : 'wide';   // 場面の最初は広めに見せて、どこにいるかを分からせる
    else shot = solo ? NEAR[(k + ph.si) % NEAR.length] : FAR[(k + ph.si) % FAR.length];
    if (['shocked', 'fall', 'angry', 'tremble'].includes(st.auto || ph.act)) shot = 'dutch';   // 驚き・怒りは傾いたカット
    if (['run', 'dash_in', 'dance', 'lie'].includes(st.auto || ph.act)) shot = solo ? 'med' : 'two';   // 大きく動くときは全身が見えるカット
    const pt = t - ph.t0, push = (1 - eob(clamp(pt / 0.35)));   // カットの頭で少し動いて止まる
    const f = head(focus); const mx = cs.reduce((s, c) => s + c.g.position.x, 0) / cs.length;
    const side = f.x >= mx ? 1 : -1; const sway = Math.sin(t * 0.5) * 0.25;
    const P = (x, y, z, lx, ly, lz) => { cam.position.set(x, y, z); cam.lookAt(lx, ly, lz); };
    if (shot === 'side' || shot === 'side2') shot = side > 0 ? 'side' : 'side2';   // 斜めのカットは話す人の側から(手前に大きく映るのが話す人になる)
    if (shot === 'wide') camTo(t, g, lt, base);
    else if (shot === 'two') P(mx * 0.6 + sway, 4.4, 15 + push * 1.5, mx * 0.8, 2.3, 0);
    else if (shot === 'med') P(f.x + side * 2.2 + sway, 3.8, f.z + 10.5 + push * 1.2, f.x + side * 0.2, 2.6, f.z);
    else if (shot === 'close') P(f.x + side * 1.4, 3.3 + push * 0.3, f.z + 8.0 + push * 0.8, f.x, f.y + 0.55, f.z);
    else if (shot === 'side') P(mx + 7.0 + push, 4.2, 13.5, mx + 0.3, 2.2, 0);    // 斜め30度くらいから(真横だと手前の人が大きく映り、背中ばかりになる)
    else if (shot === 'side2') P(mx - 7.0 - push, 4.2, 13.5, mx - 0.3, 2.2, 0);
    else if (shot === 'low') P(f.x - side * 1.6, 0.8, f.z + 9.0 + push, f.x, 2.9, f.z);
    else if (shot === 'high') P(mx * 0.4, 13 + push, 12.5, mx * 0.6, 0.9, 0);
    else if (shot === 'orbit') { const a = -0.55 + pt * 0.35; P(f.x + Math.sin(a) * 10, 3.6, f.z + Math.cos(a) * 10, f.x, 2.4, f.z); }   // 話す人のまわりを回り込む
    else if (shot === 'top') P(mx * 0.5, 17, 6.5 + push, mx * 0.5, 0.5, -0.5);   // 真上に近い見下ろし
    else if (shot === 'dutch') { P(f.x + side * 2.2, 3.4, f.z + 11.0 + push * 0.6, f.x, f.y - 0.4, f.z); cam.rotateZ(side * 0.17); }
    return shot;
  }

  // 吹き出しの位置: キャラの頭の上(画面の外に出ないよう、見出しと字幕の間に収める)
  function headScreen(c, up = 1.25) {
    const p = proj(new THREE.Vector3(c.g.position.x, c.g.position.y + (2.25 + up) * c.base, c.g.position.z));
    return { x: Math.max(240, Math.min(W - 240, p.x)), y: Math.max(560, Math.min(1300, p.y)) };
  }

  // ワイプ(場面が変わった直後の 0.3 秒、丸く開く)
  function wipe(g, lt, si) {
    if (si <= 0 || lt > 0.32) return '';
    const r = Math.round(eob(clamp(lt / 0.32)) * 1500);
    return `<div style="position:absolute;inset:0;background:#3b2a22;-webkit-mask:radial-gradient(circle at 50% 46%, transparent ${r}px, #000 ${r + 2}px);mask:radial-gradient(circle at 50% 46%, transparent ${r}px, #000 ${r + 2}px)"></div>`;
  }

  return { stage, camera, headScreen, wipe, plan, setKit, far, useSet, SET_NAMES: Object.keys(SETS) };
}
