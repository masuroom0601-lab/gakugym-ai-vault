// ④リールの「小物」と「キャラの動き」の部品集(2026-12-28 益田さん指示: セリフの中身を絵で見せて、動きの幅を増やす)。
// 台本のフレーズに {"t":"夕飯のおかず、/一品増える。","prop":"dinner_plus","act":"cheer","who":"kid"} のように書くと、
// そのフレーズが読まれた瞬間に小物が出て(場面の終わりまで残る)、キャラがその動きをする(次の動きの指定まで続く)。
// 使える名前の一覧は PROP_NAMES / ACT_NAMES(department.md にも同じ表がある)。
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export function createKit(ctx) {
  const { scene, mat, sphere, capsule, makeCloud, makeStars, makeDesk, makeDrops, makeZ, eob, clamp } = ctx;
  const rbox = (w, h, d, c, r = 0.08) => { const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2, h / 2, d / 2)), mat(c)); m.castShadow = true; m.receiveShadow = true; return m; };
  const cyl = (rt, rb, h, c, s = 32) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, s), mat(c)); m.castShadow = true; return m; };
  const texCache = {};
  function textTex(text, color = '#e2574c', bg = '#ffffff', size = 200) {
    const key = text + color + bg + size; if (texCache[key]) return texCache[key];
    const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
    if (bg) { g.fillStyle = bg; g.fillRect(0, 0, 256, 256); }
    g.fillStyle = color; g.textAlign = 'center'; g.textBaseline = 'middle';
    let fs = size; g.font = `800 ${fs}px "M PLUS Rounded 1c"`; while (g.measureText(text).width > 236 && fs > 30) { fs -= 8; g.font = `800 ${fs}px "M PLUS Rounded 1c"`; }
    g.fillText(text, 128, 138);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; texCache[key] = t; return t;
  }
  const label = (text, w, h, color, bg) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: textTex(text, color, bg), transparent: !bg })); return m; };
  const sprite = (text, color, s = 0.9) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: textTex(text, color, null, 220), transparent: true })); sp.scale.set(s, s, s); return sp; };
  const dish = (food) => { const g = new THREE.Group(); const p = cyl(0.32, 0.26, 0.06, '#ffffff'); g.add(p); const f = sphere(0.2, food, 20); f.scale.set(1, 0.6, 1); f.position.y = 0.1; g.add(f); return g; };
  const sparkleAt = (g, p, t) => g.children.forEach((s, i) => { s.rotation.y = t * 3 + i; s.position.y = s.userData.y0 + Math.sin(t * 4 + i) * 0.08; });

  // ---- 小物 ----
  // anchor: stage(2人の間の床)/hand(話している子の胸の前)/head(頭の上)/wall(奥の壁ぎわ)/sky(画面全体に降る)
  const P = {};
  P.dinner = { anchor: 'stage', make(param) { const g = new THREE.Group(); const top = rbox(2.4, 0.16, 1.3, '#d9a47c'); top.position.y = 1.0; g.add(top);
      for (const x of [-1.05, 1.05]) for (const z of [-0.5, 0.5]) { const l = capsule(0.07, 0.75, '#c08a62'); l.position.set(x, 0.5, z); g.add(l); }
      const foods = ['#f4a259', '#8bc34a', '#e57373', '#ffd54f', '#a1887f']; g.userData.dishes = [];
      const n = 2 + (param === 'plus' ? 1 : 0) + (parseInt(param) || 0);
      for (let i = 0; i < Math.min(5, n); i++) { const d = dish(foods[i % 5]); d.position.set(-0.8 + i * 0.42, 1.12, (i % 2) * 0.25 - 0.1); g.add(d); g.userData.dishes.push(d); }
      g.userData.plus = param === 'plus'; return g; },
    anim(g, k, p, t) { const ds = g.userData.dishes; if (g.userData.plus) { const last = ds[ds.length - 1]; const q = eob(clamp((p - 0.45) / 0.3)); last.scale.setScalar(q); last.position.y = 1.12 + (1 - q) * 1.2 + (q > 0.99 ? Math.abs(Math.sin(t * 7)) * 0.08 : 0); } } };
  P.dinner_plus = { anchor: 'stage', make: () => P.dinner.make('plus'), anim: P.dinner.anim };
  P.test = { anchor: 'hand', make(param = 'A') { const g = new THREE.Group(); const paper = rbox(1.0, 1.3, 0.03, '#ffffff', 0.02); g.add(paper);
      const L = label(param || 'A', 0.8, 0.8, param && /^[AB]/.test(param) ? '#e2574c' : '#5b6bd6', '#ffffff'); L.position.set(0, 0.05, 0.02); g.add(L);
      const line = rbox(0.7, 0.05, 0.01, '#cfcfcf', 0.01); line.position.set(0, -0.48, 0.02); g.add(line); return g; },
    anim(g, k, p) { g.rotation.y = Math.PI * (1 - eob(clamp(p / 0.45))); g.position.y += Math.sin(p * 3) * 0.04; } };
  P.bag = { anchor: 'stage', make() { const g = new THREE.Group(); const b = rbox(1.3, 1.0, 0.55, '#3d4f7c', 0.15); b.position.y = 0.55; g.add(b);
      const flap = rbox(1.32, 0.45, 0.58, '#34446b', 0.12); flap.position.y = 0.88; g.add(flap); const st = new THREE.Mesh(new THREE.TorusGeometry(0.4, 0.05, 8, 24, Math.PI), mat('#2a3555')); st.position.y = 1.08; g.add(st);
      const paper = rbox(0.7, 0.9, 0.02, '#ffffff', 0.02); paper.position.set(0, 1.7, 0.05); g.add(paper); g.userData.paper = paper; return g; },
    anim(g, k, p) { const q = clamp((p - 0.3) / 0.6); g.userData.paper.position.y = 1.7 - q * 1.2; g.userData.paper.visible = q < 0.98; g.rotation.z = q > 0.98 ? Math.sin(p * 20) * 0.03 * Math.max(0, 1 - (p - 0.9) * 3) : 0; } };
  P.door = { anchor: 'stage', make() { const g = new THREE.Group(); const fr = rbox(1.5, 2.9, 0.25, '#b07d56', 0.05); fr.position.y = 1.45; g.add(fr);
      const hinge = new THREE.Group(); hinge.position.set(-0.6, 1.4, 0.2); const d = rbox(1.2, 2.6, 0.1, '#e8c39e', 0.05); d.position.x = 0.6; hinge.add(d); const knob = sphere(0.07, '#c9a227'); knob.position.set(1.05, 0, 0.08); hinge.add(knob); g.add(hinge); g.userData.h = hinge;
      const sign = label('しめきり中', 0.9, 0.9, '#3b2a22', null); sign.position.set(0.6, 0.6, 0.07); hinge.add(sign); return g; },
    anim(g, k, p) { g.userData.h.rotation.y = -1.4 * (1 - eob(clamp((p - 0.4) / 0.4))); } };
  P.phone = { anchor: 'hand', make() { const g = new THREE.Group(); g.add(rbox(0.5, 0.95, 0.07, '#2b2b2b', 0.08)); const sc = new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.82), new THREE.MeshBasicMaterial({ color: '#7fd3ff' })); sc.position.z = 0.04; g.add(sc);
      for (let i = 0; i < 3; i++) { const n = rbox(0.34, 0.12, 0.01, '#ffffff', 0.03); n.position.set(0, 0.25 - i * 0.2, 0.05); g.add(n); } return g; },
    anim(g, k, p, t) { g.rotation.z = Math.sin(t * 40) * 0.06; } };
  P.game = { anchor: 'hand', make() { const g = new THREE.Group(); const b = rbox(0.9, 0.42, 0.22, '#6c63ff', 0.15); g.add(b); for (const s of [-1, 1]) { const gr = capsule(0.16, 0.2, '#5a52e0'); gr.position.set(0.38 * s, -0.18, 0); gr.rotation.z = 0.5 * s; g.add(gr); }
      const bt = sphere(0.06, '#ff5d73'); bt.position.set(0.22, 0.05, 0.12); g.add(bt); return g; },
    anim(g, k, p, t) { g.rotation.x = Math.sin(t * 9) * 0.15; } };
  P.bed = { anchor: 'stage', make() { const g = new THREE.Group(); const fr = rbox(2.6, 0.45, 1.4, '#c99a73'); fr.position.y = 0.3; g.add(fr); const mt = rbox(2.4, 0.25, 1.25, '#ffffff'); mt.position.y = 0.62; g.add(mt);
      const bl = rbox(1.6, 0.18, 1.3, '#9ecbf0'); bl.position.set(0.35, 0.78, 0); g.add(bl); const pw = rbox(0.6, 0.2, 0.9, '#fff4c2', 0.1); pw.position.set(-0.85, 0.82, 0); g.add(pw); return g; }, anim() {} };
  P.clock = { anchor: 'wall', make() { const g = new THREE.Group(); const f = cyl(0.7, 0.7, 0.12, '#ffffff', 40); f.rotation.x = Math.PI / 2; g.add(f); const rim = new THREE.Mesh(new THREE.TorusGeometry(0.7, 0.07, 12, 40), mat('#e2574c')); g.add(rim);
      const hh = rbox(0.06, 0.38, 0.02, '#3b2a22', 0.02); hh.geometry.translate(0, 0.17, 0); hh.position.z = 0.08; g.add(hh); const mh = rbox(0.04, 0.55, 0.02, '#3b2a22', 0.02); mh.geometry.translate(0, 0.25, 0); mh.position.z = 0.09; g.add(mh); g.userData.hh = hh; g.userData.mh = mh; return g; },
    anim(g, k, p) { g.userData.mh.rotation.z = -p * 9; g.userData.hh.rotation.z = -p * 0.75; } };
  P.alarm = { anchor: 'hand', make() { const g = P.clock.make(); g.scale.setScalar(0.7); for (const s of [-1, 1]) { const b = sphere(0.22, '#e2574c'); b.position.set(0.45 * s, 0.6, 0); g.add(b); } return g; },
    anim(g, k, p, t) { P.clock.anim(g, k, p); g.rotation.z = Math.sin(t * 45) * 0.12; } };
  P.books = { anchor: 'stage', make() { const g = new THREE.Group(); const cs = ['#5b8fd6', '#e2574c', '#3f9e6e', '#f2a65a', '#9b8cd9']; g.userData.bs = cs.map((c, i) => { const b = rbox(1.0, 0.2, 0.7, c, 0.03); b.position.y = 0.12 + i * 0.21; b.rotation.y = (i % 2 ? 0.12 : -0.1); g.add(b); return b; }); return g; },
    anim(g, k, p) { g.userData.bs.forEach((b, i) => { const q = eob(clamp((p - i * 0.15) / 0.25)); b.scale.setScalar(Math.max(0.001, q)); b.position.y = 0.12 + i * 0.21 + (1 - q) * 1.5; }); } };
  P.desk = { anchor: 'stage', make: () => makeDesk(), anim() {} };
  P.calendar = { anchor: 'wall', make(param = '1/17') { const g = new THREE.Group(); const b = rbox(1.2, 1.4, 0.06, '#ffffff', 0.05); g.add(b); const top = rbox(1.2, 0.3, 0.07, '#e2574c', 0.05); top.position.y = 0.6; g.add(top);
      const L = label(param, 1.0, 0.9, '#3b2a22', '#ffffff'); L.position.set(0, -0.12, 0.04); g.add(L); const pg = rbox(1.1, 1.0, 0.02, '#f5f5f5', 0.02); pg.geometry.translate(0, -0.5, 0); pg.position.set(0, 0.42, 0.06); g.add(pg); g.userData.pg = pg; return g; },
    anim(g, k, p) { g.userData.pg.rotation.x = -Math.PI * 0.9 * eob(clamp((p - 0.3) / 0.4)); g.userData.pg.visible = p < 0.75; } };
  P.coins = { anchor: 'stage', make() { const g = new THREE.Group(); g.userData.cs = []; for (let i = 0; i < 8; i++) { const c = cyl(0.25, 0.25, 0.07, '#ffcf3f', 28); c.position.set(-0.3 + (i % 3) * 0.3, 0.05 + i * 0.08, (i % 2) * 0.1); g.add(c); g.userData.cs.push(c); } return g; },
    anim(g, k, p) { g.userData.cs.forEach((c, i) => { const q = clamp((p - i * 0.07) / 0.25); c.position.y = 0.05 + i * 0.08 + (1 - eob(q)) * 3; c.visible = q > 0; }); } };
  P.letter = { anchor: 'hand', make(param = '合格') { const g = new THREE.Group(); const env = rbox(1.2, 0.8, 0.05, '#ffffff', 0.04); g.add(env); const card = rbox(1.0, 0.9, 0.02, '#fff7e0', 0.03); card.position.set(0, 0, -0.03); g.add(card);
      const L = label(param, 0.9, 0.7, '#e2574c', '#fff7e0'); L.position.set(0, 0, 0.0); card.add(L); L.position.z = 0.02; g.userData.card = card; const seal = sphere(0.1, '#e2574c'); seal.scale.z = 0.3; seal.position.set(0, -0.1, 0.04); g.add(seal); return g; },
    anim(g, k, p) { g.userData.card.position.y = 0.75 * eob(clamp((p - 0.35) / 0.4)); g.userData.card.position.z = 0.05; } };
  P.trophy = { anchor: 'hand', make() { const g = new THREE.Group(); const cup = cyl(0.45, 0.2, 0.6, '#ffc93c'); cup.position.y = 0.55; g.add(cup); const st = cyl(0.08, 0.08, 0.3, '#e0a800'); st.position.y = 0.12; g.add(st); const base = rbox(0.6, 0.12, 0.4, '#8d6e63'); base.position.y = -0.05; g.add(base);
      for (const s of [-1, 1]) { const h = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.04, 8, 20), mat('#ffc93c')); h.position.set(0.48 * s, 0.6, 0); g.add(h); } return g; }, anim(g, k, p, t) { g.rotation.y = t * 2; } };
  P.tv = { anchor: 'stage', make() { const g = new THREE.Group(); const b = rbox(1.8, 1.1, 0.2, '#333333', 0.06); b.position.y = 1.15; g.add(b); const sc = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 0.9), new THREE.MeshBasicMaterial({ color: '#8fd1ff' })); sc.position.set(0, 1.15, 0.11); g.add(sc); g.userData.sc = sc;
      const st = rbox(0.8, 0.5, 0.5, '#8d6e63'); st.position.y = 0.3; g.add(st); return g; }, anim(g, k, p, t) { g.userData.sc.material.color.setHSL((t * 0.6) % 1, 0.6, 0.72); } };
  P.onigiri = { anchor: 'hand', make() { const g = new THREE.Group(); const r = sphere(0.45, '#ffffff', 32); r.scale.set(1, 0.95, 0.6); g.add(r); const n = rbox(0.5, 0.3, 0.3, '#24352a', 0.03); n.position.set(0, -0.25, 0.1); g.add(n); return g; }, anim(g, k, p, t) { g.rotation.z = Math.sin(t * 3) * 0.1; } };
  P.heart = { anchor: 'head', make() { const g = new THREE.Group(); for (let i = 0; i < 4; i++) { const h = sprite('♥', '#ff6b8b', 0.55); h.userData.i = i; g.add(h); } return g; },
    anim(g, k, p) { g.children.forEach((h, i) => { const q = (p * 0.7 + i * 0.25) % 1; h.position.set(Math.sin(i * 2.1) * 0.7, q * 1.4, 0); h.material.opacity = 1 - q; }); } };
  P.bulb = { anchor: 'head', make() { const g = new THREE.Group(); const b = new THREE.Mesh(new THREE.SphereGeometry(0.35, 24, 24), new THREE.MeshStandardMaterial({ color: '#fff3a0', emissive: '#ffd84d', emissiveIntensity: 0 })); g.add(b); const s = cyl(0.16, 0.16, 0.22, '#9e9e9e'); s.position.y = -0.36; g.add(s); g.userData.b = b; return g; },
    anim(g, k, p) { g.userData.b.material.emissiveIntensity = p > 0.3 ? 1.4 : 0; } };
  P.question = { anchor: 'head', make: () => sprite('?', '#5b8fd6', 1.0), anim(g, k, p, t) { g.rotation.z = Math.sin(t * 4) * 0.15; } };
  P.exclaim = { anchor: 'head', make: () => sprite('!', '#e2574c', 1.0), anim(g, k, p, t) { g.scale.setScalar(k * (1 + 0.15 * Math.abs(Math.sin(t * 10)))); } };
  P.sweat = { anchor: 'head', make() { const d = sphere(0.14, '#8fc3ee', 16); d.scale.set(1, 1.5, 1); const g = new THREE.Group(); d.position.set(0.8, -0.5, 0.5); g.add(d); return g; }, anim(g, k, p) { g.children[0].position.y = -0.5 - (p % 0.8) * 0.4; } };
  P.zzz = { anchor: 'head', make: () => makeZ(), anim(g, k, p, t) { g.position.y += Math.sin(t * 2) * 0.1; } };
  P.cloud = { anchor: 'head', make: () => makeCloud(), anim(g, k, p, t) { g.position.y += Math.sin(t * 2) * 0.08; } };
  P.rain = { anchor: 'head', make() { const g = makeCloud(); const d = makeDrops(); d.position.y = -0.7; g.add(d); g.userData.d = d; return g; }, anim(g, k, p, t) { g.userData.d.position.y = -0.7 - ((t * 2) % 1) * 0.6; } };
  P.sparkle = { anchor: 'head', make() { const g = makeStars([[-0.9, 0.2], [0.9, 0.4], [0, 0.9]]); g.children.forEach(s => { s.position.z = 0; s.userData.y0 = s.position.y; }); return g; }, anim(g, k, p, t) { sparkleAt(g, p, t); } };
  const fallers = (n, make) => { const g = new THREE.Group(); for (let i = 0; i < n; i++) { const m = make(i); m.userData.s = [(i * 37 % 100) / 100, (i * 61 % 100) / 100, (i * 17 % 100) / 100]; g.add(m); } return g; };
  const fall = (g, p, t, sp) => g.children.forEach(m => { const [a, b, c] = m.userData.s; m.position.set((a - 0.5) * 10, 7 - ((p * sp + b) % 1) * 8, (c - 0.5) * 4); m.rotation.set(t * 2 + a * 6, t * 3 + b * 6, 0); });
  P.sakura = { anchor: 'sky', make: () => fallers(40, () => { const m = new THREE.Mesh(new THREE.CircleGeometry(0.12, 5), new THREE.MeshStandardMaterial({ color: '#ffb7c5', side: THREE.DoubleSide })); m.scale.y = 0.7; return m; }), anim(g, k, p, t) { fall(g, p, t, 0.25); } };
  P.snow = { anchor: 'sky', make: () => fallers(50, () => sphere(0.07, '#ffffff', 10)), anim(g, k, p, t) { fall(g, p, t, 0.18); } };
  P.confetti = { anchor: 'sky', make: () => fallers(60, i => { const m = new THREE.Mesh(new THREE.PlaneGeometry(0.16, 0.08), new THREE.MeshStandardMaterial({ color: ['#e2574c', '#ffd23f', '#5b8fd6', '#7bdcb5', '#ff8fab'][i % 5], side: THREE.DoubleSide })); return m; }), anim(g, k, p, t) { fall(g, p, t, 0.4); } };

  // ---- 2026-12-29 追加(益田さん指示「CAPS navi に比べて動きの幅・素材の種類が少ない」) ----
  const flat = (w, h, c) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: c, side: THREE.DoubleSide })); return m; };
  P.notebook = { anchor: 'hand', make() { const g = new THREE.Group(); const nb = rbox(1.1, 0.8, 0.06, '#ffffff', 0.03); g.add(nb); for (let i = 0; i < 4; i++) { const l = rbox(0.85, 0.03, 0.01, '#a8c4e6', 0.01); l.position.set(0, 0.25 - i * 0.16, 0.04); g.add(l); }
      const pen = new THREE.Group(); const b = cyl(0.04, 0.04, 0.7, '#3d6fd6', 12); b.rotation.z = 0.9; pen.add(b); const tip = cyl(0.0, 0.04, 0.1, '#333333', 12); tip.rotation.z = 0.9; tip.position.set(0.3, -0.22, 0); pen.add(tip); pen.position.set(0.1, 0, 0.12); g.add(pen); g.userData.pen = pen; return g; },
    anim(g, k, p, t) { g.userData.pen.position.x = 0.1 + Math.sin(t * 14) * 0.18; g.userData.pen.position.y = Math.cos(t * 7) * 0.08; } };
  P.textbook = { anchor: 'hand', make(param = '英単語') { const g = new THREE.Group(); const c = rbox(1.0, 1.3, 0.2, '#3f9e6e', 0.04); g.add(c); const L = label(param, 0.8, 0.8, '#ffffff', '#3f9e6e'); L.position.z = 0.11; g.add(L); return g; },
    anim(g, k, p, t) { g.rotation.y = Math.sin(t * 2) * 0.2; } };
  P.report = { anchor: 'hand', make(param = '通知表') { const g = new THREE.Group(); const c = rbox(1.2, 1.5, 0.05, '#2f5e9e', 0.03); g.add(c); const L = label(param, 1.0, 0.9, '#ffffff', '#2f5e9e'); L.position.z = 0.03; g.add(L); return g; },
    anim(g, k, p) { g.rotation.x = -0.5 * (1 - eob(clamp(p / 0.5))); } };
  P.sign = { anchor: 'hand', make(param = 'がんばれ') { const g = new THREE.Group(); const st = cyl(0.05, 0.05, 1.6, '#b07d56', 10); st.position.y = -0.5; g.add(st); const bd = rbox(1.6, 0.9, 0.06, '#fff7e0', 0.05); bd.position.y = 0.55; g.add(bd); const L = label(param, 1.5, 0.8, '#e2574c', '#fff7e0'); L.position.set(0, 0.55, 0.04); g.add(L); return g; },
    anim(g, k, p, t) { g.rotation.z = Math.sin(t * 5) * 0.12; } };
  P.megaphone = { anchor: 'hand', make() { const g = new THREE.Group(); const c = cyl(0.15, 0.45, 0.9, '#ffb300', 24); c.rotation.z = Math.PI / 2; g.add(c); const r = new THREE.Mesh(new THREE.TorusGeometry(0.45, 0.04, 8, 24), mat('#e2574c')); r.rotation.y = Math.PI / 2; r.position.x = 0.45; g.add(r); return g; },
    anim(g, k, p, t) { g.scale.setScalar(1 + 0.06 * Math.abs(Math.sin(t * 12))); } };
  P.magnifier = { anchor: 'hand', make() { const g = new THREE.Group(); const r = new THREE.Mesh(new THREE.TorusGeometry(0.35, 0.06, 10, 32), mat('#8d6e63')); g.add(r); const gl = new THREE.Mesh(new THREE.CircleGeometry(0.33, 32), new THREE.MeshStandardMaterial({ color: '#cfeeff', transparent: true, opacity: 0.5 })); g.add(gl); const h = cyl(0.06, 0.06, 0.6, '#8d6e63', 12); h.position.set(0.3, -0.5, 0); h.rotation.z = 0.6; g.add(h); return g; },
    anim(g, k, p, t) { g.position.x += Math.sin(t * 3) * 0.25; g.position.y += Math.cos(t * 2) * 0.1; } };
  P.laptop = { anchor: 'stage', make() { const g = makeDesk(); const base = rbox(1.1, 0.06, 0.75, '#b0b6bf', 0.03); base.position.set(0, 1.12, 0.1); g.add(base); const sc = rbox(1.1, 0.72, 0.05, '#9aa1ab', 0.03); sc.position.set(0, 1.5, -0.27); sc.rotation.x = -0.15; g.add(sc); const s = new THREE.Mesh(new THREE.PlaneGeometry(1.0, 0.62), new THREE.MeshBasicMaterial({ color: '#8fd1ff' })); s.position.set(0, 1.5, -0.24); s.rotation.x = -0.15; g.add(s); g.userData.s = s; return g; },
    anim(g, k, p, t) { g.userData.s.material.color.setHSL(0.55 + Math.sin(t * 3) * 0.04, 0.7, 0.75); } };
  P.kotatsu = { anchor: 'stage', make() { const g = new THREE.Group(); const f = rbox(2.4, 0.5, 1.6, '#e57373', 0.2); f.position.y = 0.45; g.add(f); const top = rbox(2.2, 0.1, 1.4, '#c08a62', 0.03); top.position.y = 0.75; g.add(top);
      const bowl = cyl(0.35, 0.25, 0.15, '#ffffff', 24); bowl.position.set(0.3, 0.88, 0); g.add(bowl); for (let i = 0; i < 4; i++) { const m = sphere(0.13, '#ff9800', 16); m.position.set(0.15 + (i % 2) * 0.25, 1.0 + (i > 1 ? 0.12 : 0), (i % 2 ? 0.08 : -0.08)); g.add(m); } return g; }, anim() {} };
  P.bento = { anchor: 'hand', make() { const g = new THREE.Group(); const b = rbox(1.0, 0.3, 0.7, '#e2574c', 0.06); g.add(b); const rice = rbox(0.45, 0.06, 0.6, '#ffffff', 0.03); rice.position.set(-0.22, 0.17, 0); g.add(rice);
      const ume = sphere(0.07, '#c2185b'); ume.position.set(-0.22, 0.22, 0); g.add(ume); for (const [x, z, c] of [[0.2, -0.15, '#ffd54f'], [0.32, 0.12, '#8bc34a'], [0.12, 0.15, '#a1887f']]) { const f = sphere(0.12, c, 14); f.scale.y = 0.6; f.position.set(x, 0.2, z); g.add(f); } g.rotation.x = 0.6; return g; }, anim() {} };
  P.ramen = { anchor: 'hand', make() { const g = new THREE.Group(); const b = cyl(0.5, 0.32, 0.4, '#ffffff', 28); g.add(b); const soup = new THREE.Mesh(new THREE.CircleGeometry(0.46, 28), mat('#e8a85c')); soup.rotation.x = -Math.PI / 2; soup.position.y = 0.19; g.add(soup);
      const egg = sphere(0.12, '#ffe082', 14); egg.position.set(0.15, 0.22, 0.1); g.add(egg); g.userData.st = []; for (let i = 0; i < 3; i++) { const s = sphere(0.1, '#ffffff', 10); s.material.transparent = true; s.position.set(-0.2 + i * 0.2, 0.5, 0); g.add(s); g.userData.st.push(s); } g.rotation.x = 0.4; return g; },
    anim(g, k, p, t) { g.userData.st.forEach((s, i) => { const q = (t * 0.8 + i * 0.33) % 1; s.position.y = 0.4 + q * 0.8; s.material.opacity = 1 - q; }); } };
  P.cake = { anchor: 'stage', make() { const g = new THREE.Group(); const tb = cyl(0.9, 0.9, 0.08, '#ffffff', 32); tb.position.y = 1.0; const legs = makeDesk(); legs.scale.set(0.8, 0.9, 0.8); g.add(legs);
      const c1 = cyl(0.6, 0.6, 0.5, '#fff3e0', 32); c1.position.y = 1.35; g.add(c1); const cr = cyl(0.62, 0.62, 0.1, '#ff8fab', 32); cr.position.y = 1.62; g.add(cr); for (let i = 0; i < 5; i++) { const sb = sphere(0.09, '#e53935', 10); sb.position.set(Math.cos(i * 1.26) * 0.4, 1.72, Math.sin(i * 1.26) * 0.4); g.add(sb); }
      const cd = cyl(0.03, 0.03, 0.35, '#5b8fd6', 8); cd.position.y = 1.85; g.add(cd); const fl = sphere(0.06, '#ffb300', 8); fl.scale.y = 1.6; fl.position.y = 2.08; g.add(fl); g.userData.fl = fl; return g; },
    anim(g, k, p, t) { g.userData.fl.scale.y = 1.4 + Math.sin(t * 20) * 0.3; } };
  P.otoshidama = { anchor: 'hand', make(param = 'お年玉') { const g = new THREE.Group(); const e = rbox(0.7, 1.1, 0.04, '#ffffff', 0.03); g.add(e); const band = rbox(0.7, 0.18, 0.05, '#e2574c', 0.01); band.position.y = 0.3; g.add(band); const L = label(param, 0.6, 0.55, '#e2574c', '#ffffff'); L.position.set(0, -0.15, 0.03); g.add(L); return g; },
    anim(g, k, p, t) { g.rotation.z = Math.sin(t * 4) * 0.1; } };
  P.daruma = { anchor: 'stage', make() { const g = new THREE.Group(); const ped = rbox(1.4, 1.0, 1.0, '#c08a62', 0.06); ped.position.y = 0.5; g.add(ped); const inner = new THREE.Group(); inner.position.y = 1.0; g.add(inner); const b = sphere(0.7, '#e53935', 32); b.scale.y = 1.1; b.position.y = 0.75; inner.add(b); const f = new THREE.Mesh(new THREE.CircleGeometry(0.42, 28), mat('#ffe0b2')); f.position.set(0, 0.95, 0.66); inner.add(f);
      for (const s of [-1, 1]) { const e = sphere(0.09, '#ffffff', 12); e.position.set(0.16 * s, 1.0, 0.7); inner.add(e); } const pp = sphere(0.05, '#222222', 8); pp.position.set(-0.16, 1.0, 0.78); inner.add(pp); g.userData.p2 = sphere(0.05, '#222222', 8); g.userData.p2.position.set(0.16, 1.0, 0.78); inner.add(g.userData.p2); return g; },
    anim(g, k, p, t) { g.children[1].rotation.z = Math.sin(t * 4) * 0.12 * Math.max(0, 1 - p * 0.5); g.userData.p2.visible = p > 0.8; } };
  P.omamori = { anchor: 'hand', make(param = '合格') { const g = new THREE.Group(); const b = rbox(0.5, 0.8, 0.06, '#c62828', 0.08); g.add(b); const L = label(param, 0.45, 0.45, '#ffd54f', '#c62828'); L.position.set(0, -0.05, 0.04); g.add(L); const st = new THREE.Mesh(new THREE.TorusGeometry(0.1, 0.025, 6, 16), mat('#ffd54f')); st.position.y = 0.48; g.add(st); return g; },
    anim(g, k, p, t) { g.rotation.z = Math.sin(t * 3) * 0.15; } };
  P.hachimaki = { anchor: 'head', make(param = '必勝') { const g = new THREE.Group(); const band = new THREE.Mesh(new THREE.TorusGeometry(1.0, 0.13, 10, 40), mat('#ffffff')); band.rotation.x = Math.PI / 2; band.scale.set(1, 1, 1.6); g.add(band); const sun = new THREE.Mesh(new THREE.CircleGeometry(0.18, 24), mat('#e53935')); sun.position.set(0, 0, 1.02); g.add(sun);
      const L = label(param, 0.7, 0.35, '#222222', null); L.position.set(0, 0, 1.03); L.visible = false; g.add(L); g.userData.onHead = true; return g; }, anim() {} };
  P.mask = { anchor: 'head', make() { const g = new THREE.Group(); const m = rbox(0.9, 0.55, 0.12, '#ffffff', 0.15); m.position.set(0, 0, 0.92); g.add(m); g.userData.onFace = true; return g; }, anim() {} };
  P.thermometer = { anchor: 'hand', make(param = '38.0') { const g = new THREE.Group(); const b = rbox(0.3, 1.1, 0.12, '#ffffff', 0.08); g.add(b); const r = cyl(0.05, 0.05, 0.7, '#e53935', 10); r.position.set(0, -0.05, 0.07); g.add(r); const L = label(param, 0.5, 0.3, '#e53935', '#ffffff'); L.position.set(0.45, 0.3, 0.05); g.add(L); return g; }, anim(g, k, p, t) { g.rotation.z = Math.sin(t * 3) * 0.08; } };
  P.graph_up = { anchor: 'stage', make() { const g = new THREE.Group(); g.userData.bars = [0.5, 0.9, 1.4, 2.1].map((h, i) => { const b = rbox(0.45, h, 0.45, ['#9fd3f5', '#7bc0ef', '#4a9fe0', '#e2574c'][i], 0.05); b.geometry.translate(0, h / 2, 0); b.position.x = -0.9 + i * 0.6; g.add(b); return b; });
      const ar = new THREE.Group(); const sh = cyl(0.06, 0.06, 2.2, '#e2574c', 10); sh.rotation.z = -0.9; ar.add(sh); const hd = cyl(0, 0.18, 0.35, '#e2574c', 14); hd.rotation.z = -0.9; hd.position.set(0.85, 0.65, 0); ar.add(hd); ar.position.set(0.1, 2.6, 0.3); g.add(ar); g.userData.ar = ar; return g; },
    anim(g, k, p) { g.userData.bars.forEach((b, i) => b.scale.y = Math.max(0.001, eob(clamp((p - i * 0.15) / 0.3)))); g.userData.ar.visible = p > 0.7; } };
  P.graph_down = { anchor: 'stage', make() { const g = P.graph_up.make(); g.userData.bars.reverse().forEach((b, i) => b.position.x = -0.9 + i * 0.6); g.userData.ar.rotation.z = -1.4; g.userData.ar.position.set(0, 2.4, 0.3); g.userData.ar.children.forEach(c => c.material = mat('#5b6bd6')); return g; }, anim(g, k, p) { P.graph_up.anim(g, k, p); } };
  P.stairs = { anchor: 'stage', make() { const g = new THREE.Group(); for (let i = 0; i < 4; i++) { const s = rbox(1.0, 0.35 * (i + 1), 0.8, ['#ffd23f', '#7bdcb5', '#5b8fd6', '#ff8fab'][i], 0.05); s.geometry.translate(0, 0.175 * (i + 1), 0); s.position.x = -1.2 + i * 0.8; g.add(s); } const fl = new THREE.Group(); const pole = cyl(0.03, 0.03, 1.0, '#8d6e63', 8); pole.position.y = 0.5; fl.add(pole); const f = flat(0.5, 0.32, '#e2574c'); f.position.set(0.25, 0.85, 0); fl.add(f); fl.position.set(1.2, 1.4, 0); g.add(fl); return g; },
    anim(g, k, p) { g.children.forEach((c, i) => { if (i < 4) c.scale.y = Math.max(0.001, eob(clamp((p - i * 0.12) / 0.25))); }); } };
  P.flame = { anchor: 'head', make() { const g = new THREE.Group(); for (const [x, s, c] of [[0, 0.6, '#ff7043'], [-0.35, 0.4, '#ffb300'], [0.35, 0.42, '#ffb300'], [0, 0.32, '#fff176']]) { const f = new THREE.Mesh(new THREE.ConeGeometry(s * 0.6, s * 1.8, 16), new THREE.MeshBasicMaterial({ color: c })); f.position.set(x, s * 0.6, c === '#fff176' ? 0.2 : 0); g.add(f); } return g; },
    anim(g, k, p, t) { g.children.forEach((f, i) => { f.scale.y = 1 + Math.sin(t * 18 + i * 2) * 0.18; f.position.x += Math.sin(t * 9 + i) * 0.004; }); } };
  P.anger = { anchor: 'head', make() { const g = new THREE.Group(); for (let i = 0; i < 4; i++) { const a = new THREE.Mesh(new THREE.TorusGeometry(0.17, 0.06, 8, 16, Math.PI * 0.9), mat('#e53935')); const ang = i * Math.PI / 2; a.position.set(Math.cos(ang + Math.PI / 4) * 0.2, Math.sin(ang + Math.PI / 4) * 0.2, 0); a.rotation.z = ang + Math.PI * 1.3; g.add(a); } g.position.set(0.8, -0.6, 0.6); return g; },
    anim(g, k, p, t) { g.scale.setScalar(0.9 + 0.25 * Math.abs(Math.sin(t * 9))); } };
  P.gloom = { anchor: 'head', make() { const g = new THREE.Group(); for (let i = 0; i < 5; i++) { const l = rbox(0.06, 0.7, 0.02, '#6a6fa8', 0.02); l.position.set(-0.6 + i * 0.3, -1.05, 1.0); g.add(l); } return g; },   // おでこのあたりに短い縦線
    anim(g, k, p, t) { g.children.forEach((l, i) => { l.scale.y = 0.8 + 0.2 * Math.sin(t * 2 + i); }); } };
  P.shock = { anchor: 'head', make() { const g = new THREE.Group(); for (const s of [-1, 1]) { const z = new THREE.Group(); for (let i = 0; i < 3; i++) { const b = rbox(0.1, 0.38, 0.05, '#ffd23f', 0.02); b.position.set((i % 2) * 0.15 * s, -i * 0.3, 0); b.rotation.z = (i % 2 ? -0.6 : 0.6) * s; z.add(b); } z.position.set(1.0 * s, 0.3, 0); g.add(z); } return g; },
    anim(g, k, p, t) { g.scale.setScalar(k * (1 + 0.15 * Math.abs(Math.sin(t * 16)))); } };
  P.crown = { anchor: 'head', make() { const g = new THREE.Group(); const b = cyl(0.55, 0.6, 0.35, '#ffc93c', 5); g.add(b); for (let i = 0; i < 5; i++) { const sp = new THREE.Mesh(new THREE.ConeGeometry(0.12, 0.35, 8), mat('#ffc93c')); sp.position.set(Math.cos(i * 1.26) * 0.5, 0.33, Math.sin(i * 1.26) * 0.5); g.add(sp); const j = sphere(0.07, ['#e53935', '#5b8fd6', '#3f9e6e'][i % 3], 8); j.position.set(Math.cos(i * 1.26) * 0.57, 0.05, Math.sin(i * 1.26) * 0.57); g.add(j); } g.position.y = -0.6; return g; },
    anim(g, k, p, t) { g.rotation.y = t * 1.2; } };
  P.speed = { anchor: 'sky', make() { const g = new THREE.Group(); for (let i = 0; i < 26; i++) { const l = flat(3 + (i % 4), 0.05, '#ffffff'); l.material.transparent = true; l.material.opacity = 0.75; l.userData.s = [(i * 37 % 100) / 100, (i * 61 % 100) / 100]; g.add(l); } return g; },
    anim(g, k, p, t) { g.children.forEach(l => { const [a, b] = l.userData.s; l.position.set(9 - ((t * 2.2 + a) % 1) * 18, 0.6 + b * 5.5, 1.5 + a * 2); }); } };
  P.stars_fall = { anchor: 'sky', make: () => fallers(30, i => sprite('★', ['#ffd23f', '#ff8fab', '#7bdcb5'][i % 3], 0.5)), anim(g, k, p, t) { fall(g, p, t, 0.3); } };
  P.leaves = { anchor: 'sky', make: () => fallers(30, i => { const m = new THREE.Mesh(new THREE.CircleGeometry(0.14, 6), new THREE.MeshStandardMaterial({ color: ['#e57373', '#ffb74d', '#ffd54f'][i % 3], side: THREE.DoubleSide })); m.scale.y = 0.6; return m; }), anim(g, k, p, t) { fall(g, p, t, 0.22); } };
  P.chair = { anchor: 'stage', make() { const g = new THREE.Group(); const seat = rbox(1.0, 0.14, 1.0, '#d9a47c', 0.05); seat.position.y = 0.75; g.add(seat); const back = rbox(1.0, 1.1, 0.12, '#c08a62', 0.05); back.position.set(0, 1.35, -0.45); g.add(back); for (const x of [-0.4, 0.4]) for (const z of [-0.4, 0.4]) { const l = cyl(0.05, 0.05, 0.75, '#c08a62', 8); l.position.set(x, 0.37, z); g.add(l); } return g; }, anim() {} };
  P.timer = { anchor: 'hand', make(param = '25:00') { const g = new THREE.Group(); const b = rbox(1.0, 0.7, 0.2, '#ff7043', 0.12); g.add(b); const sc = rbox(0.8, 0.45, 0.02, '#fffde7', 0.04); sc.position.z = 0.11; g.add(sc); const L = label(param, 0.75, 0.4, '#3b2a22', '#fffde7'); L.position.z = 0.13; g.add(L); return g; }, anim(g, k, p, t) { g.rotation.z = p > 1.2 ? Math.sin(t * 40) * 0.1 : 0; } };
  P.cup = { anchor: 'hand', make() { const g = new THREE.Group(); const c = cyl(0.3, 0.26, 0.55, '#ffffff', 24); g.add(c); const h = new THREE.Mesh(new THREE.TorusGeometry(0.15, 0.045, 8, 20), mat('#ffffff')); h.position.x = 0.32; g.add(h); const tea = new THREE.Mesh(new THREE.CircleGeometry(0.27, 24), mat('#8d6e3c')); tea.rotation.x = -Math.PI / 2; tea.position.y = 0.26; g.add(tea);
      g.userData.st = []; for (let i = 0; i < 2; i++) { const s = sphere(0.08, '#ffffff', 10); s.material.transparent = true; g.add(s); g.userData.st.push(s); } return g; },
    anim(g, k, p, t) { g.userData.st.forEach((s, i) => { const q = (t * 0.7 + i * 0.5) % 1; s.position.set(Math.sin(t * 3 + i) * 0.08, 0.35 + q * 0.7, 0); s.material.opacity = 1 - q; }); } };

  // ---- 動き ----(c: キャラ、p: その動きが始まってからの秒数、o: 相手のキャラ)
  const A = {
    jump: (c, p, t) => { c.g.position.y += Math.abs(Math.sin(p * 9)) * 0.7; },
    cheer: (c, p, t) => { c.arms[0].rotation.z = -2.6; c.arms[1].rotation.z = 2.6; c.g.position.y += Math.abs(Math.sin(p * 8)) * 0.4; },
    slump: (c, p) => { const k = clamp(p / 0.3), b = c.base; c.g.scale.set(b * (1 + 0.1 * k), b * (1 - 0.2 * k), b * (1 + 0.1 * k)); c.headG.rotation.x = 0.45 * k; c.mouth.rotation.z = 0; },
    turn: (c, p) => { c.g.rotation.y += Math.PI * eob(clamp(p / 0.35)); },
    walk_out: (c, p, t) => { const q = clamp(p / 0.8); c.g.position.x += q * q * 6 * (c.g.position.x >= 0 ? 1 : -1); c.g.rotation.y = (c.g.position.x >= 0 ? 1 : -1) * Math.PI / 2; c.g.position.y += Math.abs(Math.sin(p * 12)) * 0.15; },
    walk_in: (c, p, t) => { const q = 1 - eob(clamp(p / 0.7)); c.g.position.x += q * 6 * (c.g.position.x >= 0 ? 1 : -1); c.g.position.y += q > 0.01 ? Math.abs(Math.sin(p * 12)) * 0.15 : 0; },
    nod: (c, p) => { c.headG.rotation.x = Math.max(0, Math.sin(p * 10)) * 0.35; },
    shake: (c, p) => { c.headG.rotation.y = Math.sin(p * 14) * 0.45; },
    sleep: (c, p, t) => { c.headG.rotation.z = 0.4; c.eyes.forEach(e => e.scale.y = 0.15); c.g.position.y -= 0.05 * Math.sin(t * 2); },
    hide: (c, p) => { const k = clamp(p / 0.3), b = c.base; c.g.scale.set(b, b * (1 - 0.35 * k), b); c.arms[0].rotation.z = -1.8 * k; c.arms[1].rotation.z = 1.8 * k; c.headG.rotation.x = 0.5 * k; },
    think: (c, p, t) => { c.arms[1].rotation.z = 2.3; c.arms[1].position.x = c.arms[1].position.x; c.headG.rotation.z = 0.2 + Math.sin(t * 2) * 0.05; },
    point: (c, p) => { c.arms[1].rotation.z = 1.5; c.arms[1].rotation.x = -0.6; },
    cry: (c, p, t) => { A.slump(c, p); c.headG.rotation.z = Math.sin(t * 12) * 0.05; },
    panic: (c, p, t) => { c.headG.rotation.z = 0.15 * Math.sin(t * 25); c.arms[0].rotation.z = -2.4; c.arms[1].rotation.z = 2.4; c.g.position.x += Math.sin(t * 30) * 0.05; },
    approach: (c, p, t, o) => { if (!o) return; const q = eob(clamp(p / 0.6)); const d = o.g.position.x - c.g.position.x;
      const room = Math.max(0, Math.abs(d) - 2.25 * (c.base + o.base) / 2 - 0.3);   // 頭どうしがぶつからない距離まで
      c.g.position.x += Math.sign(d) * Math.min(Math.abs(d) * 0.45, room) * q; },
    proud: (c, p, t) => { c.headG.rotation.x = -0.25; c.arms[0].rotation.z = -1.2; c.arms[1].rotation.z = 1.2; c.g.position.y += Math.abs(Math.sin(t * 6)) * 0.2; },
    happy: (c, p, t) => { c.arms[0].rotation.z = -1.9; c.arms[1].rotation.z = 1.9; c.g.position.y += Math.abs(Math.sin(t * 6)) * 0.35; },
    // ---- 2026-12-29 追加 ----
    run: (c, p, t, o) => { const dir = c.g.position.x >= 0 ? -1 : 1; const q = Math.sin(clamp(p / 1.2) * Math.PI); c.g.position.x += dir * 1.6 * q; c.g.rotation.y = dir * Math.PI / 2 * q; c.g.rotation.x = 0.25 * q;
      c.g.position.y += Math.abs(Math.sin(p * 22)) * 0.3 * q; c.arms[0].rotation.x = Math.sin(p * 22) * 1.2 * q; c.arms[1].rotation.x = -Math.sin(p * 22) * 1.2 * q; },
    sit: (c, p) => { const k = eob(clamp(p / 0.35)), b = c.base; c.g.position.y -= 0.55 * k * b; c.g.scale.set(b * (1 + 0.06 * k), b * (1 - 0.1 * k), b); c.arms[0].rotation.z = -0.35 - 0.3 * k; c.arms[1].rotation.z = 0.35 + 0.3 * k; c.arms[0].rotation.x = c.arms[1].rotation.x = -0.7 * k; },
    fall: (c, p) => { const k = p < 0.9 ? eob(clamp(p / 0.25)) : 1 - eob(clamp((p - 0.9) / 0.4)); c.g.rotation.z = (c.g.position.x >= 0 ? 1 : -1) * 1.45 * k; c.g.position.y += 0.4 * k; c.arms[0].rotation.z = -2.6 * k; c.arms[1].rotation.z = 2.6 * k; c.eyes.forEach(e => e.scale.y = 1.25 * (1 - 0.8 * k)); },
    bow: (c, p) => { const k = Math.sin(clamp(p / 1.0) * Math.PI); c.g.rotation.x = 0.7 * k; c.arms[0].rotation.z = -0.15; c.arms[1].rotation.z = 0.15; },
    clap: (c, p, t) => { const s = Math.abs(Math.sin(t * 14)); c.arms[0].rotation.z = -0.9 + 0.5 * s; c.arms[1].rotation.z = 0.9 - 0.5 * s; c.arms[0].rotation.x = c.arms[1].rotation.x = -1.2; c.g.position.y += Math.abs(Math.sin(t * 7)) * 0.12; },
    angry: (c, p, t) => { c.arms[0].rotation.z = -0.9; c.arms[1].rotation.z = 0.9; c.arms[0].rotation.x = c.arms[1].rotation.x = 0.6; c.g.position.y += Math.max(0, Math.sin(t * 16)) * 0.15; c.g.rotation.z = Math.sin(t * 16) * 0.05; c.headG.rotation.x = 0.15; c.mouth.rotation.z = 0; },
    tremble: (c, p, t) => { c.g.position.x += Math.sin(t * 60) * 0.05; c.arms[0].rotation.z = -0.15; c.arms[1].rotation.z = 0.15; c.headG.rotation.x = 0.15; },
    wave: (c, p, t) => { c.arms[1].rotation.z = 2.5 + Math.sin(t * 10) * 0.4; c.headG.rotation.z = -0.1; },
    look: (c, p, t) => { c.headG.rotation.y = Math.sin(p * 4) * 0.7; c.g.rotation.y += Math.sin(p * 2) * 0.3; },
    lie: (c, p) => { const k = eob(clamp(p / 0.5)); c.g.rotation.z = (c.g.position.x >= 0 ? 1 : -1) * 1.5 * k; c.g.position.y += 0.9 * k * c.base; c.eyes.forEach(e => e.scale.y = 1.25 * (1 - 0.85 * k)); },
    write: (c, p, t) => { c.g.rotation.x = 0.25; c.headG.rotation.x = 0.3; c.arms[1].rotation.z = 0.6; c.arms[1].rotation.x = -1.3 + Math.sin(t * 16) * 0.15; c.arms[0].rotation.x = -1.1; },
    facepalm: (c, p) => { const k = eob(clamp(p / 0.3)); c.arms[1].rotation.z = 0.35 + 2.0 * k; c.arms[1].rotation.x = -1.2 * k; c.headG.rotation.x = 0.3 * k; c.headG.rotation.z = 0.15 * k; },
    shocked: (c, p) => { const k = eob(clamp(p / 0.2)); c.g.position.y += Math.sin(clamp(p / 0.35) * Math.PI) * 0.8; c.g.position.z -= 0.5 * k; c.arms[0].rotation.z = -2.2 * k; c.arms[1].rotation.z = 2.2 * k; c.eyes.forEach(e => e.scale.setScalar(1 + 0.5 * k)); c.mouth.rotation.z = 0; },
    stretch: (c, p, t) => { const k = Math.sin(clamp(p / 1.4) * Math.PI); c.arms[0].rotation.z = -0.35 - 2.6 * k; c.arms[1].rotation.z = 0.35 + 2.6 * k; c.g.scale.y = c.base * (1 + 0.12 * k); c.eyes.forEach(e => e.scale.y = 1.25 * (1 - 0.8 * k)); },
    dance: (c, p, t) => { c.g.rotation.z = Math.sin(t * 8) * 0.18; c.g.position.y += Math.abs(Math.sin(t * 8)) * 0.3; c.arms[0].rotation.z = -1.4 + Math.sin(t * 8) * 0.6; c.arms[1].rotation.z = 1.4 + Math.sin(t * 8) * 0.6; c.g.rotation.y += Math.sin(t * 4) * 0.4; },
    tired: (c, p, t) => { const b = c.base; c.g.scale.set(b * 1.05, b * 0.9, b); c.headG.rotation.x = 0.35; c.headG.rotation.z = Math.sin(t * 1.5) * 0.12; c.arms[0].rotation.z = -0.1; c.arms[1].rotation.z = 0.1; c.eyes.forEach(e => e.scale.y = 0.45); c.g.position.x += Math.sin(t * 1.5) * 0.08; },
    peek: (c, p) => { const k = eob(clamp(p / 0.4)); c.g.rotation.z = -(c.g.position.x >= 0 ? 1 : -1) * 0.5 * k; c.headG.rotation.y = -(c.g.position.x >= 0 ? 1 : -1) * 0.4 * k; },
    dash_in: (c, p, t) => { const q = 1 - eob(clamp(p / 0.45)); c.g.position.x += q * 7 * (c.g.position.x >= 0 ? 1 : -1); c.g.rotation.x = 0.35 * q; c.g.position.y += q > 0.02 ? Math.abs(Math.sin(p * 24)) * 0.3 : 0; },
    spin: (c, p) => { c.g.rotation.y += Math.PI * 2 * eob(clamp(p / 0.6)); c.g.position.y += Math.sin(clamp(p / 0.6) * Math.PI) * 0.5; },
    pray: (c, p, t) => { c.arms[0].rotation.z = -0.25; c.arms[1].rotation.z = 0.25; c.arms[0].rotation.x = c.arms[1].rotation.x = -1.5; c.headG.rotation.x = 0.25; c.eyes.forEach(e => e.scale.y = 0.2); },
    giggle: (c, p, t) => { c.g.position.y += Math.abs(Math.sin(t * 14)) * 0.12; c.arms[0].rotation.x = -0.9; c.headG.rotation.z = Math.sin(t * 7) * 0.12; c.eyes.forEach(e => e.scale.y = 0.35); c.mouth.rotation.z = 0; },
  };

  // ---- 組み立て ----
  const insts = [];  // {seg, sub, prop, g, def}
  function prepare(S) {
    S.segs.forEach((g, si) => (g.subs || []).forEach((sb, pi) => {
      if (!sb.prop) return; const [name, param] = String(sb.prop).split(':'); const def = P[name]; if (!def) return;
      const obj = def.make(param); const wrap = new THREE.Group(); wrap.add(obj); wrap.visible = false; scene.add(wrap);
      // 「〜の作り方」: 各ステップの最初の小物(床・壁に置く物)は「組み立てた物」として、あとの場面にも残る
      const build = S.type === 'tsukurikata' && g.kind === 'step' && (def.anchor === 'stage' || def.anchor === 'wall') && !insts.some(x => x.si === si && x.build);
      insts.push({ si, pi, at: sb.at, who: sb.who || 'kid', def, wrap, obj, anchor: def.anchor, build, slot: build ? g.idx : -1 });
    }));
  }
  const SLOTS = [[0, -1.2], [1.25, -2.3], [-1.25, -2.3], [0.6, -3.5], [-0.6, -3.5]];   // 組み立てた物を置く場所(奥)
  // chars: {parent, kid}(片方だけでも可)。stage: 2人の間の床の位置
  function update(S, segIndex, g, lt, t, chars, stage) {
    // 動き(同じ場面で、指定された時刻から次の指定まで続く)
    for (const who of Object.keys(chars)) {
      const c = chars[who]; if (!c) continue;
      // 2026-12-29 修正: 立ち位置は演出係(direction.js)が毎コマ決めた位置(c.bx は stage() が毎コマ書く)を基準にする。
      // 以前は最初のコマの位置に毎回戻していたため、場面ごとの立ち位置の変化が打ち消されていた
      if (c.bx === undefined) { c.bx = c.g.position.x; c.bz = c.g.position.z; c.bry = c.g.rotation.y; }
      c.g.position.x = c.bx; c.g.position.z = c.bz; c.g.rotation.y = c.bry;
      c.lastAct = '';
      const acts = (g.subs || []).filter(s => s.act && (s.who || 'kid') === who && lt >= s.at);
      const a = acts[acts.length - 1]; if (a && A[a.act]) { A[a.act](c, lt - a.at, t, chars[who === 'kid' ? 'parent' : 'kid']); c.lastAct = a.act; }
      else if (c.autoAct && A[c.autoAct.name] && lt >= c.autoAct.at) A[c.autoAct.name](c, lt - c.autoAct.at, t, chars[who === 'kid' ? 'parent' : 'kid']);   // 台本に動きの指定が無いときは演出係が選んだ動き
    }
    // 小物(同じ置き場所では、あとから出たものに入れ替わる)
    const latest = {};
    for (const it of insts) { it.wrap.visible = false; if (it.build) continue; if (it.si === segIndex && lt >= it.at) { const key = it.anchor + (it.anchor === 'head' || it.anchor === 'hand' ? it.who : ''); if (!latest[key] || latest[key].at <= it.at) latest[key] = it; } }
    // 組み立てた物(〜の作り方): その場面までにできた物を、奥の決まった場所に並べて残す
    for (const it of insts) { if (!it.build || it.si > segIndex || (it.si === segIndex && lt < it.at)) continue;
      const p = it.si === segIndex ? lt - it.at : 9, k = eob(clamp(p / 0.3)); const [sx, sz] = SLOTS[it.slot % SLOTS.length];
      it.wrap.visible = true; it.wrap.scale.setScalar(Math.max(0.001, k * 0.72)); it.wrap.rotation.set(0, sx > 0.5 ? -0.4 : sx < -0.5 ? 0.4 : 0, 0);
      it.obj.position.set(0, 0, 0); it.obj.rotation.set(0, 0, 0); it.def.anim(it.obj, k, Math.min(p, 3), t);
      if (it.anchor === 'wall') it.wrap.position.set(sx, 5.2, -3.6); else it.wrap.position.set(sx, (1 - k) * 2, sz); }
    const cs = Object.values(chars).filter(Boolean);
    if (S.type === 'tsukurikata') delete latest.stage;   // 作り方では床の物は「組み立てた物」として奥に置く
    // 床に小物(食卓・ベッドなど)がある間は、2人を左右に開いて間をあける(2026-12-28 重なり対策)
    const st = latest.stage; const spread = st ? eob(clamp((lt - st.at) / 0.35)) : 0;
    if (cs.length === 2 && spread > 0) for (const c of cs) { const nx = c.g.position.x + Math.sign(c.g.position.x - stage.x || 1) * 0.9 * spread; c.g.position.x = Math.max(-2.1, Math.min(2.1, nx)); }  // 画面の外に出ない範囲で
    for (const c of cs) c.g.updateMatrixWorld(true);
    for (const it of Object.values(latest)) {
      const p = lt - it.at, k = eob(clamp(p / 0.25)) * (1 - clamp((lt - (g.dur - 0.12)) / 0.12));
      const c = chars[it.who] || chars.kid || chars.parent;
      if ((it.anchor === 'head' || it.anchor === 'hand') && !c) { it.wrap.visible = false; continue; }
      it.wrap.visible = k > 0.001; it.wrap.scale.setScalar(Math.max(0.001, k)); it.wrap.rotation.set(0, 0, 0);
      it.obj.position.set(0, 0, 0); it.obj.rotation.set(0, 0, 0); if (it.anchor === 'head' || it.anchor === 'hand') it.obj.scale.setScalar(it.obj.userData.s0 || (it.obj.userData.s0 = it.obj.scale.x));
      it.def.anim(it.obj, k, p, t);
      if (it.anchor === 'stage') { it.wrap.scale.multiplyScalar(0.85); it.wrap.position.set(cs.length === 2 ? (cs[0].g.position.x + cs[1].g.position.x) / 2 : stage.x, 0, stage.z + 0.4); }
      if (it.anchor === 'wall') it.wrap.position.set(stage.x + 2.3, 4.5, -3.0);   // 壁の物は右奥に(タイトル・見出しと重ならないよう、真上には置かない)
      if (it.anchor === 'sky') { it.wrap.position.set(0, 0, 0); it.wrap.scale.setScalar(1); continue; }
      if (it.anchor === 'head' && (it.obj.userData.onHead || it.obj.userData.onFace)) { c.headG.updateMatrixWorld(true); c.headG.getWorldPosition(hv); it.wrap.position.set(hv.x, hv.y + (it.obj.userData.onHead ? 0.35 : -0.42) * c.base, hv.z); it.wrap.rotation.y = c.g.rotation.y; it.wrap.scale.multiplyScalar(c.base); continue; }
      if (it.anchor === 'head') it.wrap.position.set(c.g.position.x, c.g.position.y + 4.0 * c.base + (c.headExtra || 0), c.g.position.z + 0.2);   // headExtra: 頭の上に名札がある時はさらに上へ
      if (it.anchor === 'hand') { it.wrap.scale.multiplyScalar(0.75 * c.base); const toward = Math.sign(stage.x - c.g.position.x) || 1;
        it.wrap.position.set(c.g.position.x + toward * 0.75 * c.base, c.g.position.y + 0.95 * c.base, c.g.position.z + 1.35 * c.base); }
      fixOverlap(it, c, cs);
    }
  }
  // 小物の範囲(箱)がキャラの頭(球)・体とぶつかっていたら、ずらす
  const box = new THREE.Box3(), hv = new THREE.Vector3();
  function headOf(c) { c.headG.getWorldPosition(hv); return { x: hv.x, y: hv.y, z: hv.z, r: 1.02 * c.base }; }
  function hits(b, h, pad = 0.08) { const dx = Math.max(b.min.x - h.x, 0, h.x - b.max.x), dy = Math.max(b.min.y - h.y, 0, h.y - b.max.y), dz = Math.max(b.min.z - h.z, 0, h.z - b.max.z); return dx * dx + dy * dy + dz * dz < (h.r + pad) * (h.r + pad); }
  function fixOverlap(it, owner, cs) {
    for (let iter = 0; iter < 6; iter++) {
      it.wrap.updateMatrixWorld(true); box.setFromObject(it.wrap); if (box.isEmpty()) return;
      let moved = false;
      for (const c of cs) {
        const h = headOf(c); if (!hits(box, h)) continue; moved = true;
        if (it.anchor === 'head') it.wrap.position.y += (h.y + h.r + 0.12) - box.min.y;               // 頭の上の物はもっと上へ
        else if (it.anchor === 'hand' && c === owner) { const dy = box.max.y - (h.y - h.r - 0.05);    // 手元の物は顔より下へ(下げすぎる時は小さく)
          if (box.min.y - dy > 0.1) it.wrap.position.y -= dy; else it.wrap.scale.multiplyScalar(0.85); }
        else if (it.anchor === 'wall') it.wrap.position.y += (h.y + h.r + 0.15) - box.min.y;
        else { const cx = (box.min.x + box.max.x) / 2; it.wrap.position.x += Math.sign(cx - h.x || 1) * 0.25; it.wrap.position.z += 0.15; }  // 横・手前へ
      }
      if (!moved) return;
    }
  }
  return { prepare, update, A, P, PROP_NAMES: Object.keys(P), ACT_NAMES: Object.keys(A), anchorOf: n => (P[String(n || '').split(':')[0]] || {}).anchor };
}
