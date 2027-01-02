// ④保護者向けリールの描画。台本(drafts/*.md の ```json ブロック、または .json)を読み、
// 場面ごとのナレーションを VOICEVOX(青山龍星)で読み上げ、声の長さで場面の時間を決めてから
// scene.html を Chromium で開いて1コマずつ撮り、ffmpeg で声と合わせて mp4 にする。
// usage: node render.js <台本.md|.json> <出力.mp4>
//        node render.js <台本.md|.json> <出力フォルダ> --stills 1.5,4.5,...  確認用。その秒の静止画だけ(cuts と書くと全カット1枚ずつ)+ 全編の重なりチェック
//        node render.js <台本.md|.json> <作業場所> --plan     絵は描かず、声・効果音・BGM の音(audio.wav)と、秒の入った台本(s.json)だけ作る(Blender 版 blender/build.py が使う)
// 環境変数: RENDER_JOBS(同時に描く数。既定は CPU の数、最大4)
// 環境変数: VOICEVOX_URL(既定 http://127.0.0.1:50021)。つながらない時は --no-voice で、文字数から時間を見積もる(確認用)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path'), http = require('http'), os = require('os');
const { execFileSync } = require('child_process');

function readScript(p) {
  const txt = fs.readFileSync(p, 'utf8');
  if (p.endsWith('.json')) return JSON.parse(txt);
  const m = txt.match(/```json\s*\n([\s\S]*?)\n```/);
  if (!m) throw new Error('台本に ```json ブロックがありません: ' + p);
  const S = JSON.parse(m[1]);
  // 2026-12-29 益田さん指示: シリーズ名と話数(parents-daily.yml が描画の前に frontmatter の episode に番号を入れる)
  const ep = txt.match(/^episode:\s*(\d+)/m); if (ep) S.episode = parseInt(ep[1]);
  const bg = txt.match(/^bgm:\s*(\S+)/m); if (bg) S.bgm = bg[1];   // 2026-12-29: 小さなBGM(parents-daily.yml が決める)
  return S;
}

const VV = process.env.VOICEVOX_URL || 'http://127.0.0.1:50021';
const SPEAKER_NAME = '青山龍星', STYLE_NAME = 'ノーマル';
const SPEED = 1.35;         // 2026-12-28 益田さん指示: SNS向けにかなり速め
const PAD = 0.15;           // 声のあとの間(秒)。間は詰める
const GAP = 0.06;           // フレーズとフレーズの間(秒)
const COVER = 0.3;          // 動画の頭に出す表紙(サムネ)の長さ(秒)。scene.html の window.COVER と同じ値

// 2026-12-28 益田さん指示(CAPS navi の分析): 字幕は1枚10〜20文字・2行まで・1行11文字まで、1〜4秒で切り替える。
// nar は短いフレーズの配列で書く(文字列でも可。その場合は「。!?」で分け、長いものは「、」で分ける)。
// 「/」は字幕の改行位置(読み上げでは無視)。改行が無く12文字を超えるフレーズは、真ん中に近い「、」か、ちょうど真ん中で改行する。
const LINE = 11;
// フレーズは文字列か {t, prop, act, who}(小物・動きの指定。props.js)。戻り値は {text, prop, act, who} の配列
function toPhrases(nar) {
  let arr = Array.isArray(nar) ? nar : String(nar).split(/(?<=[。!?!?])/);
  arr = arr.map(x => (typeof x === 'object' && x) ? (x.en && !x.t ? { ...x, t: x.en } : x) : { t: String(x).trim() }).filter(x => x.t && x.t.trim());
  const out = [];
  for (const o of arr) {
    const p = o.t.trim(), meta = { prop: o.prop, act: o.act, who: o.who, speed: o.speed, en: o.en, stress: o.stress };
    const plain = p.replace(/\//g, '');
    if (plain.length <= 22 || p.includes('/')) { out.push({ text: p, ...meta }); continue; }
    // 長すぎる時は「、」で分ける(小物・動きの指定は最初のかけらに付ける)
    let cur = '', first = true;
    for (const part of p.split(/(?<=、)/)) { if ((cur + part).length > 20 && cur) { out.push({ text: cur, ...(first ? meta : {}) }); first = false; cur = part; } else cur += part; }
    if (cur) out.push({ text: cur, ...(first ? meta : {}) });
  }
  return out.map(o => {
    // 2026-12-30: 「/」で区切った1行が12文字を超えるときは、機械で改行し直す(校正で不合格にしないため)
    if (o.text.includes('/') && o.text.split('/').some(l => [...l.replace(/[。]$/, '')].length > 12)) o = { ...o, text: o.text.replace(/\//g, '') };
    const q = o.text; if (q.includes('/') || q.replace(/[。]$/, '').length <= 12) return o;
    const mid = q.length / 2; let best = -1;
    [...q].forEach((c, i) => { if (c === '、' && (best < 0 || Math.abs(i + 1 - mid) < Math.abs(best - mid))) best = i + 1; });
    if (best > 3 && best < q.length - 2) return { ...o, text: q.slice(0, best) + '/' + q.slice(best) };
    const m = Math.ceil(q.length / 2); return { ...o, text: q.slice(0, m) + '/' + q.slice(m) };
  });
}
const speakText = p => p.replace(/\//g, '');
const subText = p => p.replace(/。$/, '');

// 台本 → 場面の並び(kind ごと)。nar がナレーション
function buildSegs(S) {
  // 2026-12-30 益田さん指示: CAPS navi 式(caps 型)。1カット=1フレーズ。最後に出だしの絵へ戻るループ
  if (S.type === 'caps') {
    // 2026-12-30: 語呂合わせ型(S.goro)は、セリフ(say)だけでナレーションの無いカットがある。締めは語呂の文を2回読む(loop_nar は配列も可)
    const segs = S.shots.map(sh => ({ kind: 'shot', shot: sh, nar: sh.nar ? [{ t: sh.nar }] : [], extra: sh.hold || 0 }));
    // 2026-12-30 益田さん指示(語呂合わせの締めは全部この型): 「語呂の文(ふつうの速さ)」→「音の部分(やや速く)」→「音の部分(やや速く)」→「英単語(ネイティブ)」
    const G = S.goro, loopNar = G ? [{ t: G.line_yomi || G.line, speed: 1.2 }, { t: G.hit_yomi || G.hit, speed: 1.5 }, { t: G.hit_yomi || G.hit, speed: 1.5, stress: G.hit_stress || [] }, { en: G.word }]
      : (Array.isArray(S.loop_nar) ? S.loop_nar : [S.loop_nar]).map(x => (x && typeof x === 'object') ? x : { t: x });
    segs.push({ kind: 'loop', nar: loopNar, extra: G ? 0.8 : 0.5 });
    return segs;
  }
  const segs = [{ kind: 'title', nar: S.intro_nar }];
  if (S.type === 'iikae') for (const p of S.pairs) {
    segs.push({ kind: 'bad', text: p.bad, nar: p.bad_nar, scene: p.scene });
    segs.push({ kind: 'good', text: p.good, nar: p.good_nar, scene: p.scene });
  }
  // 2026-12-29 益田さん指示(主軸の型): タイプ別に NG例→OK例 → こう接すると動きやすい(研究・調査の解説)→ 〇〇学用語で△△ → まとめ
  if (S.type === 'taipu') {
    S.types.forEach((it, idx) => {
      segs.push({ kind: 'bad', text: it.ng, nar: it.ng_nar, scene: `${idx + 1}. ${it.label}` });
      segs.push({ kind: 'good', text: it.ok, nar: it.ok_nar, scene: `${idx + 1}. ${it.label}` });
    });
    segs.push({ kind: 'explain', text: S.explain.point, hl: S.explain.hl, source: S.explain.source, nar: S.explain.nar, extra: 0.3 });
    segs.push({ kind: 'term', field: S.term.field, word: S.term.word, yomi: S.term.yomi, nar: S.term.nar, extra: 0.4 });
  }
  // 2026-12-29 益田さん指示(インスタで伸びている型): LINE のやりとり。子からのLINE → NGの返信と子の反応 → OKの返信と子の反応 → 研究 → 用語 → まとめ
  if (S.type === 'line') {
    segs.push({ kind: 'chat', msgs: S.chat, nar: S.chat_nar });
    segs.push({ kind: 'bad', text: S.ng.reply, reaction: S.ng.reaction, nar: S.ng.nar, msgs: S.chat });
    segs.push({ kind: 'good', text: S.ok.reply, reaction: S.ok.reaction, nar: S.ok.nar, msgs: S.chat });
    segs.push({ kind: 'explain', text: S.explain.point, hl: S.explain.hl, source: S.explain.source, nar: S.explain.nar, extra: 0.3 });
    segs.push({ kind: 'term', field: S.term.field, word: S.term.word, yomi: S.term.yomi, nar: S.term.nar, extra: 0.4 });
  }
  if (S.type === 'aruaru') S.items.forEach((it, idx) => segs.push({ kind: 'item', idx, label: it.label, line: it.line, mood: it.mood, nar: it.nar }));
  // 2026-12-28 追加の型(CAPS navi で伸びている型): △と◯の差 / 〜の作り方 / ランキング
  if (S.type === 'sa') for (const p of S.points) {
    segs.push({ kind: 'sa_a', text: p.a, mood: p.a_mood || 'happy', nar: p.a_nar, scene: p.scene, defWho: 'a' });
    segs.push({ kind: 'sa_b', text: p.b, mood: p.b_mood || 'sad', nar: p.b_nar, scene: p.scene, defWho: 'b' });
  }
  // 2026-12-29: △と◯の差の最後に「数年後」を足せる(later)
  if (S.type === 'sa' && S.later) {
    segs.push({ kind: 'sa_a', text: S.later.a, mood: 'happy', nar: S.later.a_nar, scene: S.later.scene || '数年後…', defWho: 'a' });
    segs.push({ kind: 'sa_b', text: S.later.b, mood: 'sad', nar: S.later.b_nar, scene: S.later.scene || '数年後…', defWho: 'b' });
  }
  // 2026-12-29 益田さん指示: ③スマホ対策の「大学・学部研究」。gakumon=〇〇学の紹介(〜はどう作る?を困る→直すで)、daigaku=大学の紹介
  if (S.type === 'gakumon') { S.steps.forEach((st, idx) => segs.push({ kind: 'step', idx, text: st.label, problem: st.problem, nar: st.nar }));
    if (S.fact) segs.push({ kind: 'fact', big: S.fact.big, text: S.fact.text, hl: S.fact.hl, source: S.fact.source, nar: S.fact.nar, extra: 0.3 }); }
  if (S.type === 'daigaku') { segs.push({ kind: 'uni', name: S.uni.name, campus: S.uni.campus, text: S.uni.text, hl: S.uni.hl, nar: S.uni.nar, extra: 0.3 });
    S.points.forEach((p, idx) => segs.push({ kind: 'point', idx, label: p.label, big: p.big, text: p.text, hl: p.hl, nar: p.nar }));
    segs.push({ kind: 'fit', text: S.fit.text, hl: S.fit.hl, nar: S.fit.nar }); }
  if (S.type === 'tsukurikata') S.steps.forEach((st, idx) => segs.push({ kind: 'step', idx, text: st.label, problem: st.problem, nar: st.nar }));
  if (S.type === 'ranking') [...S.ranks].sort((x, y) => y.rank - x.rank).forEach(r => segs.push({ kind: 'rank', rank: r.rank, text: r.label, hl: r.hl, mood: r.mood, nar: r.nar, extra: r.rank === 1 ? 0.8 : 0.3 }));
  if (S.type === 'number') {
    segs.push({ kind: 'reveal', nar: S.reveal_nar });
    for (const n of (S.notes || [])) segs.push({ kind: 'note', text: n.text, hl: n.hl, nar: n.nar });
  }
  segs.push({ kind: 'end', nar: S.end_nar, extra: 1.2 });
  for (const g of segs) if (!g.nar) throw new Error('ナレーション(nar)が無い場面があります: ' + g.kind);
  return segs;
}

// props.js の部品の名前(台本のチェック用。props.js に足したらここにも足す)
// 部品集は props.js から読む(2026-12-29: 小物・動きを足したときに、ここの一覧の直し忘れで台本が不合格になるのを防ぐ)
const KIT_SRC = fs.readFileSync(path.join(__dirname, 'props.js'), 'utf8');
const PROPS = [...KIT_SRC.matchAll(/^\s*P\.(\w+) = \{/gm)].map(m => m[1]);
const WHOS = ['kid', 'parent', 'a', 'b'];
const ACTS = [...KIT_SRC.slice(KIT_SRC.indexOf('const A = {')).matchAll(/^\s{4}(\w+): \(c/gm)].map(m => m[1]);
// caps 型のセット・物の名前(caps.js と direction.js から読む)
const CAPS_SRC = fs.readFileSync(path.join(__dirname, 'caps.js'), 'utf8'), DIR_SRC = fs.readFileSync(path.join(__dirname, 'direction.js'), 'utf8');
const CAPS_SETS = [...new Set([...CAPS_SRC.matchAll(/SETS\.(\w+) = \{/g), ...DIR_SRC.matchAll(/SETS\.(\w+) = \{/g)].map(m => m[1]))];
const CAPS_OBJS = [...CAPS_SRC.slice(CAPS_SRC.indexOf('const OBJ = {')).matchAll(/^\s{4}(\w+): \{ make/gm)].map(m => m[1]);
// Blender 版("style": "felt"。blender/FELT_FORMAT.md)だけにある、手に持つ物と置く物
const HOLDS = ['phone', 'book', 'paper', 'test', 'cup', 'bento', 'pen', 'ladle', 'letter', 'omamori', 'timer'], FELT_OBJS = ['bars', 'crowd', 'books'];
const CAPS_CAMS = ['wide', 'far', 'two', 'med', 'close', 'low', 'high', 'top', 'side', 'side2', 'orbit', 'dutch', 'obj', 'up', 'sky'];
function validateCaps(S, err) {
  const len = x => [...String(x || '').replace(/\//g, '')].length, lines = x => String(x || '').split('/');
  const n = (S.shots || []).length; if (S.goro ? (n < 3 || n > 8) : (n < 10 || n > 26)) err.push(S.goro ? '語呂合わせは shots 3〜8カット' : 'shots は10〜26カット');
  if (!S.title || lines(S.title).length > 2 || lines(S.title).some(l => [...l].length > 13)) err.push('title は13文字×2行まで');
  const ln = (Array.isArray(S.loop_nar) ? S.loop_nar : [S.loop_nar]).map(x => (x && typeof x === 'object') ? (x.t || x.en) : x); if (!S.goro && (!S.loop_nar || ln.some(x => !x || len(x) > 26))) err.push('loop_nar(最後の問い・語呂の文)は1〜26文字');
  if (S.goro) { const G = S.goro; for (const k of ['level', 'word', 'mean', 'line', 'hit', 'reading']) if (!G[k]) err.push(`goro.${k} が無い`);
    if (G.line && G.hit && !G.line.includes(G.hit)) err.push('goro.hit(音の部分)が goro.line に入っていない');
    if (G.line && !G.line.includes(G.mean_part || G.mean || '')) err.push('goro.mean_part(意味の部分)が goro.line に入っていない');
    if (G.hit_stress == null) console.warn('注意: goro.hit_stress が無いので、3回目の読み上げは2回目と同じ抑揚になります'); else if (!Array.isArray(G.hit_stress) || G.hit_stress.some(n => !Number.isInteger(n) || n < 1)) err.push('goro.hit_stress は音の部分のモーラ番号(1から)の配列'); }
  const cast = Object.keys(S.cast || {}); if (cast.length > 3) err.push('cast は3人まで');
  for (const [k, d] of Object.entries(S.cast || {})) { if (!['a', 'b', 'c'].includes(k)) err.push(`cast の名前「${k}」は a / b / c`); if (d.look && !['boy', 'girl', 'mom', 'kid', 'dog', 'cat', 'boar', 'squirrel', 'bear', 'rabbit'].includes(d.look)) err.push(`cast.${k}.look は boy/girl/mom/kid/dog/cat/boar/squirrel/bear/rabbit`); if (d.label && len(d.label) > 6) err.push(`cast.${k}.label は6文字まで`); }
  (S.sections || []).forEach((x, i) => { if (x.t && len(x.t) > 10) err.push(`sections[${i}].t は10文字まで`); });
  (S.shots || []).forEach((sh, i) => { const at = `shots[${i}]`;
    if (S.goro ? ((!sh.nar && !sh.say) || len(sh.nar) > 26) : (!sh.nar || len(sh.nar) > 26)) err.push(`${at}.nar は1〜26文字(語呂合わせは nar か say のどちらか): ${sh.nar}`);
    if (lines(sh.nar).some(l => [...l.replace(/[。]$/, '')].length > 13)) err.push(`${at}.nar の1行が13文字超(「/」で改行): ${sh.nar}`);
    if (sh.set && !CAPS_SETS.includes(sh.set)) err.push(`${at}.set「${sh.set}」は無い(${CAPS_SETS.join(' ')})`);
    if (sh.cam && !CAPS_CAMS.includes(String(sh.cam).split(':')[0])) err.push(`${at}.cam「${sh.cam}」は無い`);
    for (const [k, h] of Object.entries(sh.item || {})) if (!cast.includes(k) || !HOLDS.includes(h)) err.push(`${at}.item「${k}:${h}」は無い(${HOLDS.join(' ')})`);
    for (const o of sh.obj || []) if (!CAPS_OBJS.includes(o.n) && !(S.style === 'felt' && FELT_OBJS.includes(o.n))) err.push(`${at}.obj「${o.n}」は無い(${CAPS_OBJS.join(' ')})`);
    for (const [k, a] of Object.entries(sh.act || {})) { if (!cast.includes(k)) err.push(`${at}.act の「${k}」は cast にいない`); if (!ACTS.includes(a)) err.push(`${at}.act「${a}」は部品集にない`); }
    for (const k of sh.cast || []) if (!cast.includes(k)) err.push(`${at}.cast の「${k}」は cast にいない`);
    if (sh.say && (!cast.includes(sh.say.who) || !sh.say.text || len(sh.say.text) > (S.goro ? 20 : 14))) err.push(`${at}.say は cast の人・${S.goro ? 20 : 14}文字まで`);
    if (sh.big && (!sh.big.v || len(sh.big.v) > 9)) err.push(`${at}.big.v は1〜9文字`);
    if (sh.src && len(sh.src) > 44) err.push(`${at}.src は44文字まで`);
    for (const m of sh.chat || []) { if (!['kid', 'parent'].includes(m.from) || !m.text || len(m.text) > 16) err.push(`${at}.chat は from: kid|parent、16文字まで`); }
    if (sh.sec !== undefined && sh.sec !== null && !(S.sections || [])[sh.sec]) err.push(`${at}.sec が sections に無い`);
  });
}

// 台本の機械チェック(文字数など)。問題があれば止める
function validate(S) {
  const err = [], len = x => [...String(x || '').replace(/\//g, '')].length;
  if (S.type === 'caps') { validateCaps(S, err); if (err.length) throw new Error('台本チェックで不合格:\n- ' + err.join('\n- ')); return; }
  const lines = x => String(x || '').split('/');
  if (!['iikae', 'aruaru', 'number', 'sa', 'tsukurikata', 'ranking', 'taipu', 'line', 'gakumon', 'daigaku'].includes(S.type)) err.push('type が不正');
  if (S.type === 'gakumon') { const n = (S.steps || []).length; if (n < 2 || n > 4) err.push('steps は2〜4個'); if (!S.field) err.push('field(〇〇学)が無い');
    for (const st of S.steps || []) { if (len(st.label) > 12) err.push(`label「${st.label}」が12文字超`); if (!st.problem || len(st.problem) > 12) err.push(`problem「${st.problem}」は1〜12文字`); }
    const f = S.fact || {}; if (!f.big || len(f.big) > 8) err.push('fact.big(大きく出す数字)は1〜8文字'); if (!f.source || len(f.source) > 40) err.push('fact.source は1〜40文字'); if (lines(f.text).length > 2 || lines(f.text).some(l => [...l].length > 12)) err.push('fact.text は12文字×2行まで'); }
  if (S.type === 'daigaku') { const u = S.uni || {}; if (!u.name || len(u.name) > 12) err.push('uni.name は1〜12文字');
    if (u.campus && !fs.existsSync(path.join(__dirname, '..', 'ranking', 'assets', `campus_${u.campus}.jpg`))) err.push(`uni.campus「${u.campus}」の写真が無い`);
    const n = (S.points || []).length; if (n < 3 || n > 4) err.push('points は3〜4個');
    for (const p of S.points || []) { if (!p.label || len(p.label) > 12) err.push(`point の label「${p.label}」は1〜12文字`); if (p.big && len(p.big) > 8) err.push(`point の big「${p.big}」は8文字まで`); }
    if (!S.fit || lines(S.fit.text).length > 3 || lines(S.fit.text).some(l => [...l].length > 12)) err.push('fit.text は12文字×3行まで'); }
  if (S.type === 'line') { const c = S.chat || []; if (c.length < 1 || c.length > 3) err.push('chat は1〜3個');
    for (const m of c) { if (!['kid', 'parent'].includes(m.from)) err.push('chat の from は kid か parent'); if (!m.text || len(m.text) > 16) err.push(`chat「${m.text}」は1〜16文字`); }
    for (const k of ['ng', 'ok']) { const x = S[k] || {}; if (!x.reply || len(x.reply) > 16) err.push(`${k}.reply は1〜16文字`); if (!x.reaction || len(x.reaction) > 16) err.push(`${k}.reaction は1〜16文字`); if (!x.nar) err.push(`${k}.nar が無い`); }
    if (!S.chat_nar) err.push('chat_nar が無い');
    const e = S.explain || {}; if (!e.point || lines(e.point).length > 3 || lines(e.point).some(l => [...l].length > 12)) err.push('explain.point は12文字×3行まで');
    if (!e.source || len(e.source) > 40) err.push('explain.source は1〜40文字');
    const tm = S.term || {}; if (!tm.field || len(tm.field) > 8) err.push('term.field は1〜8文字'); if (!tm.word || len(tm.word) > 12) err.push('term.word は1〜12文字'); }
  if (S.type === 'taipu') { const n = (S.types || []).length; if (n < 2 || n > 3) err.push('types は2〜3個');
    for (const it of S.types || []) { if (len(it.label) > 9) err.push(`label「${it.label}」が9文字超`); for (const k of ['ng', 'ok']) if (!it[k] || len(it[k]) > 12) err.push(`${k}「${it[k]}」は1〜12文字`); if (!it.ng_nar || !it.ok_nar) err.push('ng_nar / ok_nar が無い'); }
    const e = S.explain || {}; if (!e.point || lines(e.point).length > 3 || lines(e.point).some(l => [...l].length > 12)) err.push('explain.point は12文字×3行まで');
    if (!e.source || len(e.source) > 40) err.push('explain.source(研究者・年・調査名)は1〜40文字');
    const tm = S.term || {}; if (!tm.field || len(tm.field) > 8) err.push('term.field(〇〇学)は1〜8文字'); if (!tm.word || len(tm.word) > 12) err.push('term.word(用語)は1〜12文字');
    if (tm.yomi && len(tm.yomi) > 24) err.push('term.yomi は24文字まで'); }
  if (S.cover && (lines(S.cover).length > 2 || lines(S.cover).some(l => [...l].length > 9))) err.push('cover(表紙の文字)は9文字×2行まで');
  if (S.type === 'sa') { if (!(S.points || []).length) err.push('points が無い'); for (const k of ['a_label', 'b_label']) if (!S[k] || len(S[k]) > 8) err.push(`${k} は1〜8文字`);
    for (const p of S.points || []) for (const k of ['a', 'b']) if (len(p[k]) > 12) err.push(`${k}「${p[k]}」が12文字超`); }
  if (S.type === 'tsukurikata') { const n = (S.steps || []).length; if (n < 3 || n > 5) err.push('steps は3〜5個'); for (const st of S.steps || []) { if (len(st.label) > 12) err.push(`step の label「${st.label}」が12文字超`); if (st.problem && len(st.problem) > 12) err.push(`step の problem「${st.problem}」が12文字超`); } }
  if (S.type === 'ranking') { const n = (S.ranks || []).length; if (n < 3 || n > 5) err.push('ranks は3〜5個'); if (!S.source) err.push('source(出典)が無い');
    for (const r of S.ranks || []) { if (lines(r.label).length > 2 || lines(r.label).some(l => [...l].length > 12)) err.push(`rank の label「${r.label}」は12文字×2行まで`); } }
  if (lines(S.title).length > 2 || lines(S.title).some(l => [...l].length > 13)) err.push('title は13文字×2行まで');
  if (lines(S.end).length > 3 || lines(S.end).some(l => [...l].length > 12)) err.push('end は12文字×3行まで');
  if (S.type === 'iikae') { if (!(S.pairs || []).length) err.push('pairs が無い');
    for (const p of S.pairs || []) for (const k of ['bad', 'good']) if (len(p[k]) > 12) err.push(`${k}「${p[k]}」が12文字超`); }
  if (S.type === 'aruaru') { if (!(S.items || []).length) err.push('items が無い');
    for (const it of S.items || []) { if (len(it.label) > 9) err.push(`label「${it.label}」が9文字超`); if (len(it.line) > 12) err.push(`line「${it.line}」が12文字超`);
      if (!['happy', 'proud', 'sad', 'down', 'sleepy', 'panic'].includes(it.mood)) err.push(`mood「${it.mood}」が不正`); } }
  if (S.type === 'number') { if (!(Number.isInteger(S.n) && S.n >= 0 && S.n <= 100)) err.push('n は0〜100の整数'); if (!S.source) err.push('source が無い'); }
  const all = [(S.fact || {}).nar, (S.uni || {}).nar, (S.fit || {}).nar, ...(S.points || []).map(p => p.nar), S.intro_nar, S.end_nar, S.chat_nar, (S.ng || {}).nar, (S.ok || {}).nar, (S.later || {}).a_nar, (S.later || {}).b_nar, ...(S.types || []).flatMap(t => [t.ng_nar, t.ok_nar]), (S.explain || {}).nar, (S.term || {}).nar, ...(S.pairs || []).flatMap(p => [p.bad_nar, p.good_nar]), ...(S.items || []).map(i => i.nar), S.reveal_nar, ...(S.notes || []).map(n => n.nar),
    ...(S.points || []).flatMap(p => [p.a_nar, p.b_nar]), ...(S.steps || []).map(x => x.nar), ...(S.ranks || []).map(x => x.nar)].filter(x => x !== undefined);
  for (const n of all) for (const ph0 of (Array.isArray(n) ? n : [n])) { const ph = (ph0 && typeof ph0 === 'object') ? ph0.t : ph0; if (len(ph) > 26) err.push(`ナレーションのフレーズが長すぎる(26文字超): ${ph}`);
    if (ph0 && typeof ph0 === 'object') { if (ph0.prop && !PROPS.includes(String(ph0.prop).split(':')[0])) err.push(`prop「${ph0.prop}」は部品集にない`); if (ph0.act && !ACTS.includes(ph0.act)) err.push(`act「${ph0.act}」は部品集にない`); if (ph0.who && !WHOS.includes(ph0.who)) err.push(`who「${ph0.who}」は ${WHOS.join(' / ')} のどれか`); } }
  if (err.length) throw new Error('台本チェックで不合格:\n- ' + err.join('\n- '));
}

let SPK = null, SPK_A = null;
// 2026-12-30 益田さん指示: 機械っぽさが強い声は AivisSpeech(VOICEVOX と同じ使い方のエンジン。自然な声)に。声の名前を「aivis:話者名」と書くと AivisSpeech で読む
const AIVIS = process.env.AIVIS_URL || 'http://127.0.0.1:10101';
// "名前:スタイル" か "aivis:名前:スタイル" を [名前, スタイル] に
function parseVoice(v, defStyle = 'ノーマル') { const p = String(v).split(':'); return p[0] === 'aivis' ? ['aivis:' + (p[1] || ''), p[2] || defStyle] : [p[0], p[1] || defStyle]; }
async function speakerId(name = SPEAKER_NAME, style = STYLE_NAME) {
  if (String(name).startsWith('aivis:')) {
    if (!SPK_A) SPK_A = await (await fetch(AIVIS + '/speakers')).json();
    const nm = name.slice(6); const sp = SPK_A.find(x => x.name === nm) || SPK_A.find(x => nm && x.name.startsWith(nm)) || (nm === '' ? SPK_A[0] : null);   // dopoiro さんの声は「ほのか(~…)」のように長い名前 if (!sp) throw new Error('AivisSpeech に ' + nm + ' がいません(いる話者: ' + SPK_A.map(x => x.name).join(' / ') + ')');
    return 'aivis:' + (sp.styles.find(x => x.name === style) || sp.styles[0]).id;
  }
  if (!SPK) SPK = await (await fetch(VV + '/speakers')).json();
  const s = SPK.find(x => x.name === name); if (!s) throw new Error('VOICEVOX に ' + name + ' がいません');
  return (s.styles.find(x => x.name === style) || s.styles[0]).id;
}
// 2026-12-29 益田さん指示(CAPS navi に合わせる): キャラのセリフ(吹き出し)はキャラごとの声で読む。地の文は青山龍星
const VOICES = {
  parent: { name: '冥鳴ひまり', style: 'ノーマル', label: 'お母さん' },
  kid: { name: '白上虎太郎', style: 'ふつう', label: '子ども', mood: { happy: 'わーい', proud: 'わーい', sad: 'びくびく', down: 'びくびく', panic: 'びくびく' } },
  a: { name: '白上虎太郎', style: 'ふつう', label: '子ども' },
  b: { name: '剣崎雌雄', style: 'ノーマル', label: '子ども' },
};
// 場面の吹き出しのセリフと話す人
// caps 型: キャラの一言の声(cast.<名前>.voice があればそれ。なければ見た目で決める)
// 2026-12-30: 動物などの声は環境変数 CAPS_VOICE_JSON({"dog":["aivis:名前","スタイル"],…})や creative/voices/goro_voices.json で上書きできる
const CAPS_VOICE = { mom: ['冥鳴ひまり', 'ノーマル'], kid: ['白上虎太郎', 'ふつう'], boy: ['白上虎太郎', 'ふつう'], girl: ['春日部つむぎ', 'ノーマル'],
  dog: ['白上虎太郎', 'ふつう'], cat: ['猫使ビィ', 'ノーマル'], boar: ['玄野武宏', 'ノーマル'], squirrel: ['雨晴はう', 'ノーマル'], bear: ['剣崎雌雄', 'ノーマル'], rabbit: ['もち子さん', 'ノーマル'] };
let GORO_V = {};   // 語呂合わせ(goro)だけの人の声・地の文の声(goro_humans / goro_narrator)
try { const f = path.join(__dirname, '..', 'voices', 'goro_voices.json'); if (fs.existsSync(f)) { GORO_V = JSON.parse(fs.readFileSync(f, 'utf8')); Object.assign(CAPS_VOICE, GORO_V.voices || {}); } } catch (e) { console.error('goro_voices.json:', e.message); }
// caps の登場人物の声。語呂合わせ(goro)は 2026-12-30 益田さん指示で「2人(2匹)いたら必ず女性1人・男性1人」:
// 1人目は look どおり、2人目が1人目と同じ性別なら goro_pair の反対の性別の声に替える
function castVoice(S, who) {
  const pick = d => d.voice ? parseVoice(d.voice) : ((S.goro && (GORO_V.goro_humans || {})[d.look || 'boy']) || CAPS_VOICE[d.look || 'boy']);
  const d = (S.cast || {})[who] || {}; let v = pick(d);
  if (S.goro && !d.voice && GORO_V.gender && GORO_V.goro_pair) {
    const keys = Object.keys(S.cast || {}), sex = x => GORO_V.gender[String(x[0]).replace('aivis:', '')];
    const k = keys.indexOf(who);
    if (k >= 1) { const first = pick(S.cast[keys[0]]); if (sex(first) && sex(first) === sex(v)) v = GORO_V.goro_pair[sex(first) === 'f' ? 'm' : 'f']; }
  }
  return v;
}
if (process.env.CAPS_VOICE_JSON) Object.assign(CAPS_VOICE, JSON.parse(process.env.CAPS_VOICE_JSON));   // 2026-12-30 益田さん: 人に近い声にする(ずんだもん・四国めたんは使わない)
function sayOf(S, g) {
  if (S.type === 'caps') return g.shot && g.shot.say ? { who: g.shot.say.who, text: g.shot.say.text } : null;
  if (S.type === 'line') {   // LINE: 子のメッセージは子の声、返信は母の声、そのあと子の反応
    if (g.kind === 'chat') return (g.msgs || []).map(m => ({ who: m.from, text: m.text }));
    if (g.kind === 'bad' || g.kind === 'good') return [{ who: 'parent', text: g.text }, { who: 'kid', text: g.reaction, mood: g.kind === 'bad' ? 'sad' : 'happy' }];
  }
  if ((g.kind === 'bad' || g.kind === 'good') && g.text) return { who: 'parent', text: g.text };
  if (g.kind === 'item' && g.line) return { who: 'kid', text: g.line, mood: g.mood };
  if (g.kind === 'sa_a' && g.text) return { who: 'a', text: g.text };
  if (g.kind === 'sa_b' && g.text) return { who: 'b', text: g.text };
  return null;
}
// 2026-12-30 益田さん指示(①語呂合わせ): 締めは「ゆっくり→速く→ネイティブの発音」。英語は Piper(声: LJSpeech・パブリックドメイン)で読む
function ttsEn(text, file) {
  const bin = process.env.PIPER_BIN || 'piper', model = process.env.PIPER_MODEL;
  if (!model || !fs.existsSync(model)) throw new Error('英語の発音に PIPER_MODEL(en_US-ljspeech-high.onnx)が必要です');
  execFileSync(bin, ['-m', model, '-f', file, '--length_scale', '1.1'], { input: text, stdio: ['pipe', 'ignore', 'ignore'] });
  return parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString());
}
// 2026-12-30 益田さん指示: 3回目の「音の部分」は、英単語のイントネーション(強く読む音節)に合わせて読む。
// stress は強く読む音(モーラ)の番号(1から。例: complain=com-PLAIN → 昆布ゼロ円の「ブ・ゼ・ロ」= [3,4,5])
function applyStress(q, stress) {
  const ms = q.accent_phrases.flatMap(ap => ap.moras); const voiced = ms.filter(m => m.pitch > 0); if (!voiced.length) return;
  const base = voiced.reduce((a, m) => a + m.pitch, 0) / voiced.length;
  ms.forEach((m, i) => { if (m.pitch <= 0) return; const on = stress.includes(i + 1); m.pitch = base + (on ? 0.55 : -0.25); if (on) m.vowel_length *= 1.3; });
}
// AivisSpeech はモーラごとの高さを使わず、アクセントの位置(どこで下がるか)で抑揚を決める。
// そこで「強く読む最後のモーラの直後で下がる」アクセントにする(例 ボロボロ [1] → ボ＼ロボロ、昆布ゼロ円 [3,4] → コンブゼ＼ロエン)
function applyStressAccent(q, stress) {
  const last = Math.max(...stress); let off = 0;
  for (const ap of q.accent_phrases) { const n = ap.moras.length;
    if (last > off && last <= off + n) { ap.accent = last - off; break; }
    off += n; }
}
async function tts(text, id, file, speed, stress) {
  const base = String(id).startsWith('aivis:') ? AIVIS : VV; id = String(id).replace('aivis:', '');
  const q = await (await fetch(`${base}/audio_query?speaker=${id}&text=${encodeURIComponent(text)}`, { method: 'POST' })).json();
  if (stress && stress.length) (base === AIVIS ? applyStressAccent : applyStress)(q, stress);
  q.speedScale = speed || SPEED; q.prePhonemeLength = 0.02; q.postPhonemeLength = 0.05;
  const r = await fetch(`${base}/synthesis?speaker=${id}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(q) });
  if (!r.ok) throw new Error('VOICEVOX synthesis 失敗: ' + r.status);
  fs.writeFileSync(file, Buffer.from(await r.arrayBuffer()));
  return parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString());
}

(async () => {
  const args = process.argv.slice(2);
  const noVoice = args.includes('--no-voice');
  const [src, out, flag, stillArg] = args.filter(a => a !== '--no-voice');
  const S = readScript(src);
  if (S.type !== 'icon') validate(S);
  if (S.uni && S.uni.campus) {   // キャンパス写真の出典の表記(ranking/assets/CREDITS.md の「動画内の表記」)
    const cr = fs.readFileSync(path.join(__dirname, '..', 'ranking', 'assets', 'CREDITS.md'), 'utf8').split('\n').find(l => l.startsWith(`| campus_${S.uni.campus}.jpg`));
    if (cr) S.photo_credit = cr.split('|').map(x => x.trim()).filter(Boolean).pop().replace(/[「」]/g, '');
  }
  const segs = S.type === 'icon' ? [{ kind: 'title', nar: 'あ' }] : buildSegs(S);
  const wdir = fs.mkdtempSync(path.join(os.tmpdir(), 'p4a-'));
  if (S.goro && GORO_V.goro_narrator) S.narrator = GORO_V.goro_narrator;
  const [nName, nStyle] = S.narrator ? parseVoice(S.narrator) : [SPEAKER_NAME, STYLE_NAME];   // 2026-12-30: 地の文の声を台本で変えられる(語呂合わせは明るい声)
  const id = noVoice ? null : await speakerId(nName, nStyle || 'ノーマル');
  let t = 0, n = 0;
  const clips = [];   // {file, at}
  const used = new Set([S.narrator ? parseVoice(S.narrator)[0] : SPEAKER_NAME]);
  for (const [i, g] of segs.entries()) {
    const lead = i === 0 ? 0.2 : 0.05;   // 場面が切り替わってから声が出るまでの間
    g.start = t; g.subs = [];
    let c = lead;
    const s0 = S.no_char_voice ? null : sayOf(S, g);
    g.says = [];
    for (const say of (s0 ? (Array.isArray(s0) ? s0 : [s0]) : [])) {   // 吹き出し・LINEのセリフをキャラの声で(字幕は出さない)
      let v = VOICES[say.who];
      if (S.type === 'caps') { const d = (S.cast || {})[say.who] || {}; const [nm, sty] = castVoice(S, say.who); v = { name: nm, style: sty || 'ノーマル' }; }
      const st = (v.mood && v.mood[say.mood]) || v.style;
      const file = path.join(wdir, `n${n++}.wav`);
      const a = noVoice ? [...speakText(say.text)].length / 8 : await tts(speakText(say.text), await speakerId(v.name, st), file);
      if (!noVoice) clips.push({ file, at: t + c + 0.15 + COVER }); g.says.push({ at: c + 0.15, dur: a, who: say.who }); used.add(v.name);
      if (!g.sayAt) { g.sayAt = c + 0.15; g.sayDur = a; }
      c += 0.15 + a + 0.12;
    }
    for (const ph of toPhrases(g.nar)) {
      const file = path.join(wdir, `n${n++}.wav`);
      const a = noVoice ? [...speakText(ph.text)].length / 9.3 : ph.en ? ttsEn(ph.en, file) : await tts(speakText(ph.text), id, file, ph.speed, ph.stress);
      g.subs.push({ text: subText(ph.text), at: c, dur: a, prop: ph.prop, act: ph.act, who: ph.who || g.defWho });
      if (!noVoice) clips.push({ file, at: t + c + COVER });   // 表紙の分だけ後ろへ
      c += a + GAP;
    }
    g.dur = Math.max(1.6, c - GAP + PAD + (g.extra || 0));
    t += g.dur;
  }
  S.segs = segs;
  const vv = [...used].filter(x => !String(x).startsWith('aivis:')), av = [...used].filter(x => String(x).startsWith('aivis:')).map(x => x.slice(6));
  S.credit = (vv.length ? 'VOICEVOX:' + vv.join('・') : '') + (av.length ? (vv.length ? ' / ' : '') + 'AivisSpeech:' + av.join('・') : '');
  if (segs.some(g => [].concat(g.nar || []).some(x => x && x.en))) S.credit += ' / 英語の発音: Piper(LJSpeech)';
  const extra = [...new Set(av.map(n => (GORO_V.credit_extra || {})[n]).filter(Boolean))]; if (extra.length) S.credit += ' / ' + extra.join(' / ');
  console.log('クレジット: ' + S.credit);
  // 2026-12-29 益田さん指示: 効果音を多用する(sfx.js。NG=ブブー・OK=ピンポン・小物=ポン・驚き=ドン・用語=ジャーン など)
  if (!noVoice && S.type !== 'icon' && !S.no_sfx) {
    const SFX = require('./sfx'); const sf = SFX.make(wdir); const ev = SFX.events(segs, COVER);
    for (const e of ev) clips.push({ file: sf[e.name], at: e.at, vol: SFX.SOUNDS[e.name][2] });
    console.log('効果音:', ev.map(e => `${e.name}@${e.at.toFixed(1)}`).join(' '));
  }
  console.log('場面:', segs.map(g => `${g.kind}${g.start.toFixed(1)}+${g.dur.toFixed(1)}`).join(' '), '合計', t.toFixed(1) + 's');
  console.log('字幕:', segs.flatMap(g => g.subs.map(x => x.text)).join(' | '));
  // 音のまとめ: 声・効果音を決めた時刻に置き、BGM を下に敷いて、音量を SNS の目安にそろえる。
  // vin は0番目の入力(映像)、outArgs は [aout] をどう書き出すか
  const mixAudio = (vin, outArgs) => {
    // フレーズごとの声を、決めた時刻に置いて重ねる
    const ains = [], parts = [];
    clips.forEach((c, i) => { ains.push('-i', c.file); const ms = Math.round(c.at * 1000);
      parts.push(`[${i + 1}:a]aresample=44100,aformat=channel_layouts=stereo,adelay=${ms}|${ms},volume=${c.vol || 1}[a${i}]`); });
    let mix = parts.join(';') + ';' + clips.map((_, i) => `[a${i}]`).join('') + `amix=inputs=${clips.length}:normalize=0,apad`;
    // 2026-12-29 益田さん指示: BGM を小さく入れる。声・効果音が鳴っている間はさらに下げる(サイドチェイン)
    const bgmFile = S.bgm ? path.join(__dirname, '..', 'bgm', 'tracks', path.basename(S.bgm)) : '';
    if (bgmFile && fs.existsSync(bgmFile)) {
      ains.push('-stream_loop', '-1', '-i', bgmFile); const bi = clips.length + 1;
      // 2026-12-30(CAPS navi の分析)で項目の変わり目・ループ直前に BGM を止めていたが、
      // 同日 益田さん「BGMが一瞬途切れるのが気になる」→ 自動では止めない。台本で "pause": true と書いたカットの前だけ止める
      let stops = '';
      if (S.type === 'caps') { const w = [];
        S.segs.forEach((g, i) => {
          if (i > 0 && g.shot && g.shot.pause) { const at = g.start + COVER; w.push(`between(t,${(at - 0.32).toFixed(2)},${at.toFixed(2)})`); } });
        if (w.length) stops = `,volume=0:enable='${w.join('+')}'`; S.bgm_stops = w.length; }
      const bv = S.type === 'caps' ? 0.2 : 0.16, ratio = S.type === 'caps' ? 3 : 5;
      mix += `,asplit=2[vo][sc];[${bi}:a]aresample=44100,aformat=channel_layouts=stereo,volume=${bv},afade=t=in:d=0.6${stops}[bg0];[bg0][sc]sidechaincompress=threshold=0.015:ratio=${ratio}:attack=15:release=350[bg];[vo][bg]amix=inputs=2:normalize=0:duration=first[amx]`;
    } else mix += '[amx]';
    // 2026-12-30(CAPS navi の分析): CAPS は約 -11 LUFS、こちらは -22〜-24 LUFS で小さく聞こえていた。SNS の目安 -14 LUFS にそろえる
    mix += ';[amx]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[aout]';
    execFileSync('ffmpeg', ['-v', 'error', '-y', ...vin, ...ains, '-filter_complex', mix, ...outArgs]);
  };
  if (flag === '--plan') {
    fs.mkdirSync(out, { recursive: true });
    fs.writeFileSync(path.join(out, 's.json'), JSON.stringify({ ...S, cover_s: COVER, total: t + COVER, real: !noVoice }));
    if (!noVoice) mixAudio(['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono'], ['-map', '[aout]', '-t', (t + COVER).toFixed(3), path.join(out, 'audio.wav')]);
    fs.rmSync(wdir, { recursive: true, force: true });
    console.log(`ok ${out} duration=${(t + COVER).toFixed(2)}s`); return;
  }
  for (const sh of S.shots || []) if (sh.obj) sh.obj = sh.obj.filter(o => CAPS_OBJS.includes(o.n));   // Blender 版だけの物は、こちらでは描かない
  const root = __dirname;
  const server = http.createServer((req, res) => {
    const u = decodeURIComponent(req.url.split('?')[0]);
    // 2026-12-29: 大学紹介のキャンパス写真(倍率ランキングと同じ素材。出典は ranking/assets/CREDITS.md)
    const f = u.startsWith('/campus/') ? path.join(__dirname, '..', 'ranking', 'assets', path.basename(u)) : path.join(root, u);
    if (u.startsWith('/campus/') && fs.existsSync(f)) { res.writeHead(200, { 'Content-Type': 'image/jpeg' }); return fs.createReadStream(f).pipe(res); }
    if (!f.startsWith(root) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
    const ext = path.extname(f);
    const type = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.woff': 'font/woff' }[ext] || 'application/octet-stream';
    res.writeHead(200, { 'Content-Type': type }); fs.createReadStream(f).pipe(res);
  }).listen(0);
  const port = server.address().port;
  // 2026-12-31: 3D を CPU で描くため1コマ約0.3秒かかり、しかも1つの Chromium は CPU を1個ほどしか使わない。
  // そこで Chromium を複数開いてコマを分担する。
  const browsers = [];
  const openScene = async () => {
    const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
    browsers.push(browser);
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
    page.on('pageerror', e => { console.error('pageerror:', e.message); process.exitCode = 1; });
    if (process.env.CAPS_DEBUG) page.on('console', m => console.log('page:', m.text()));
    // window.NO_DRAW が true の間は、場面の計算だけして色は塗らない(下の drawFrames を参照)
    await page.addInitScript(() => { const P = WebGL2RenderingContext.prototype;
      for (const k of ['clear', 'drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced', 'drawRangeElements']) {
        const f = P[k]; P[k] = function (...a) { if (!window.NO_DRAW) return f.apply(this, a); }; } });
    await page.goto(`http://127.0.0.1:${port}/scene.html`);
    await page.waitForFunction('window.loaded === true', null, { timeout: 30000 });
    if (process.env.CAPS_DEBUG) await page.evaluate(() => { window.CAPS_DEBUG_ON = true; });
    await page.evaluate(s => { window.SCRIPT = s; return window.init(); }, S);
    await page.waitForFunction('window.ready === true', null, { timeout: 60000 });
    return page;
  };
  const page = await openScene();
  const dur = await page.evaluate('window.DURATION');
  const fps = 30;
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'p4-'));
  const stills = flag === '--stills', icon = S.type === 'icon';
  const total = Math.round(dur * fps);
  // 描くコマ {n: 動画の何コマ目か, t: 秒, f: 保存する番号}
  const stillTimes = !stills ? [] : stillArg === 'cuts' ? segs.map(g => g.start + g.dur * 0.75 + COVER) : String(stillArg).split(',').map(Number);
  if (stillTimes.some(t => !Number.isFinite(t))) throw new Error('--stills には秒(1.5,4.5)か cuts を書く');
  const shots = !stills ? [...Array(total).keys()].map(n => ({ n, t: n / fps, f: n }))
    : stillTimes.map((t, f) => icon ? { n: 0, t, f } : { n: Math.max(0, Math.min(total - 1, Math.round(t * fps))), f }).map(x => icon ? x : { ...x, t: x.n / fps });
  // 2026-12-30 益田さん指示: 文字・キャラ・物が Instagram の UI(review/safe_zone.json)と重なっていないかを、描きながら調べる
  const SZ = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'review', 'safe_zone.json'), 'utf8'));
  const layout = [];
  const readLayout = ex => {
    const texts = []; const ui = document.getElementById('ui');
    if (ui) { const tw = document.createTreeWalker(ui, NodeFilter.SHOW_TEXT); let n;
      while ((n = tw.nextNode())) { const s = n.textContent.trim(); if (!s) continue; const el = n.parentElement;
        if (ex.some(c => el.closest('.' + c))) continue;
        let op = 1; for (let e = el; e && e !== document.body; e = e.parentElement) op *= parseFloat(getComputedStyle(e).opacity || 1);
        if (op < 0.2) continue; const rg = document.createRange(); rg.selectNodeContents(n);
        const soft = !!el.closest('.clab');   // キャラの名札(キャラと一緒に動く)は注意どまり
        for (const r of rg.getClientRects()) if (r.width > 2 && r.height > 2) texts.push({ s: s.slice(0, 20), soft, r: { x0: r.left, y0: r.top, x1: r.right, y1: r.bottom } }); } }
    const cr = window.CAPS_RECTS || { chars: [], objs: [] };
    return { texts, chars: cr.chars.filter(c => c.r), objs: (cr.objs || []).filter(Boolean) };
  };
  // caps.js は「そのカットを最初に描いた時」に、見切れる人を消す・物をずらすなどを決めて使い回す(看板の文字も前のカットから残る)。
  // だから途中のコマだけを描くと絵が変わってしまう。そこで、どの Chromium も1コマ目から順番に場面の計算をして、
  // 担当のコマの時だけ色を塗る(計算だけなら1コマ数ミリ秒)。
  const drawFrames = async (page, mine, withLayout) => {
    const todo = [...mine].sort((a, b) => a.n - b.n);
    let next = 0;   // 次に計算するコマ
    const check = async n => { if (withLayout && n % 15 === 0) layout.push({ t: +(n / fps).toFixed(2), ...(await page.evaluate(readLayout, SZ.exempt_classes || [])) }); };
    const skipTo = async end => {   // 塗らずに end の手前まで進める(重なりチェックをする係は15コマごとに止まって調べる)
      while (next < end) {
        const stop = withLayout ? Math.min(end, Math.ceil(next / 15) * 15 + 1) : end;
        await page.evaluate(([a, b, fps]) => { window.NO_DRAW = true; for (let n = a; n < b; n++) window.setTime(n / fps); window.NO_DRAW = false; }, [next, stop, fps]);
        await check(stop - 1); next = stop;
      }
    };
    for (const x of todo) {
      if (!icon) await skipTo(x.n);
      await page.evaluate(t => window.setTime(t), x.t);
      if (!icon && next === x.n) { await check(x.n); next++; }
      await page.screenshot({ path: path.join(tmp, `f${String(x.f).padStart(5, '0')}.png`), omitBackground: S.bg === 'transparent' });
    }
    if (withLayout && !icon) await skipTo(total);
  };
  const jobs = Math.max(1, Math.min(shots.length, parseInt(process.env.RENDER_JOBS) || Math.min(4, os.cpus().length)));
  const pages = [page, ...await Promise.all([...Array(jobs - 1)].map(openScene))];
  await Promise.all(pages.map((p, k) => drawFrames(p, shots.filter((_, i) => i % jobs === k), k === 0)));
  if (!icon) {
    const hit = (r, z) => Math.min(r.x1, z.x1) - Math.max(r.x0, z.x0) > 4 && Math.min(r.y1, z.y1) - Math.max(r.y0, z.y0) > 4;
    const issues = [];
    for (const L of layout) {
      for (const z of SZ.zones) {
        for (const x of L.texts) if (hit(x.r, z)) issues.push({ t: L.t, level: x.soft ? 'warn' : 'ng', what: (x.soft ? '名札' : '文字') + `「${x.s}」`, zone: z.name });
        // キャラ・物は少し重なるのは許す(全体の3割以上が入ったら注意)
        for (const [what, r] of [...L.chars.map(c => ['キャラ ' + c.k, c.r]), ...L.objs.map(o => ['物', o])]) {
          const ov = Math.max(0, Math.min(r.x1, z.x1) - Math.max(r.x0, z.x0)) * Math.max(0, Math.min(r.y1, z.y1) - Math.max(r.y0, z.y0));
          const area = Math.max(1, (r.x1 - r.x0) * (r.y1 - r.y0)); if (ov / area > 0.3) issues.push({ t: L.t, level: 'warn', what, zone: z.name }); }
      }
    }
    // 同じ物が続けて引っかかったら1行にまとめる
    const merged = []; for (const x of issues) { const p = merged.find(m => m.what === x.what && m.zone === x.zone && x.t - m.t1 <= 0.6); if (p) p.t1 = x.t; else merged.push({ ...x, t0: x.t, t1: x.t }); }
    fs.mkdirSync(stills ? out : path.dirname(out), { recursive: true });
    fs.writeFileSync(stills ? path.join(out, 'layout.json') : out.replace(/\.mp4$/, '.layout.json'), JSON.stringify({ zones: SZ.zones, issues: merged.map(({ t, ...m }) => m) }, null, 1));
    S.safe_zone_ng = merged.filter(m => m.level === 'ng').length;
    if (merged.length) console.log('::warning::Instagram の隠れる場所と重なり: ' + merged.slice(0, 12).map(m => `${m.t0}〜${m.t1}秒 ${m.what} → ${m.zone}`).join(' / '));
    else console.log('Instagram の隠れる場所との重なり: なし');
  }
  await Promise.all(browsers.map(b => b.close())); server.close();
  if (stills) {
    fs.mkdirSync(out, { recursive: true });
    fs.readdirSync(tmp).forEach(f => fs.copyFileSync(path.join(tmp, f), path.join(out, f)));
    console.log(`ok ${out} ` + shots.map(x => `f${String(x.f).padStart(5, '0')}.png=${x.t.toFixed(2)}秒`).join(' '));
  } else {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    // 表紙(サムネ)を PNG でも保存(投稿時に「カバー画像」として選ぶ用)
    fs.copyFileSync(path.join(tmp, 'f00000.png'), out.replace(/\.mp4$/, '-cover.png'));
    // Instagram API のカバー画像(cover_url)は JPEG のみ対応なので JPEG も作る
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', path.join(tmp, 'f00000.png'), '-q:v', '2', out.replace(/\.mp4$/, '-cover.jpg')]);
    const vin = ['-framerate', String(fps), '-i', path.join(tmp, 'f%05d.png')];
    if (noVoice) {
      execFileSync('ffmpeg', ['-v', 'error', '-y', ...vin, '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-shortest',
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', out]);
    } else {
      mixAudio(vin, ['-map', '0:v', '-map', '[aout]', '-shortest', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-c:a', 'aac', '-b:a', '160k', out]);
    }
    console.log(`ok ${out} duration=${dur}s frames=${shots.length}`);
  }
  fs.rmSync(tmp, { recursive: true, force: true }); fs.rmSync(wdir, { recursive: true, force: true });
})().catch(e => { console.error(e); process.exit(1); });
