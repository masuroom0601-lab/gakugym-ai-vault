// ④保護者向けリールの効果音(2026-12-29 益田さん指示「CAPS navi は効果音を多用している」)。
// 音源は ffmpeg の式(aevalsrc)でその場で作る(外部の素材を使わないので、著作権・ライセンスの心配がない)。
// events() が台本の場面・フレーズ(小物・動き)から「いつ・どの音」を決め、render.js が声と一緒に重ねる。
const { execFileSync } = require('child_process');
const path = require('path');

// 名前: [式, 長さ(秒), 音量]
const SOUNDS = {
  pop: ['0.9*sin(2*PI*(500+5000*t)*t)*exp(-28*t)', 0.14, 0.5],                                 // ポンッ(小物が出る)
  whoosh: ['(random(0)*2-1)*pow(sin(PI*t/0.32),2)', 0.32, 0.22],                                 // シュッ(場面が変わる)
  buzzer: ['0.5*(sgn(sin(2*PI*140*t))+0.6*sgn(sin(2*PI*147*t)))*exp(-2.5*t)', 0.42, 0.22],          // ブブー(NG)
  chime: ['0.6*sin(2*PI*1318*t)*exp(-5*t)+0.6*gte(t,0.14)*sin(2*PI*1046*(t-0.14))*exp(-5*(t-0.14))', 0.9, 0.4],   // ピンポン(OK)
  don: ['sin(2*PI*(110-70*t)*t)*exp(-5*t)+0.3*(random(0)*2-1)*exp(-25*t)', 0.7, 0.75],           // ドン(驚き・ガーン)
  jaan: ['(sin(2*PI*523*t)+sin(2*PI*659*t)+sin(2*PI*784*t)+0.5*sin(2*PI*1046*t))*0.3*exp(-1.6*t)*min(1,t*40)', 1.3, 0.5],   // ジャーン(用語・1位)
  kira: ['0.5*(sin(2*PI*2093*t)*exp(-9*t)+gte(t,0.07)*sin(2*PI*2637*(t-0.07))*exp(-9*(t-0.07))+gte(t,0.14)*sin(2*PI*3136*(t-0.14))*exp(-9*(t-0.14)))', 0.6, 0.35],   // キラーン
  boing: ['0.8*sin(2*PI*(260+180*sin(2*PI*9*t))*t)*exp(-4*t)', 0.5, 0.35],                        // ボヨン(跳ねる・喜ぶ)
  clap: ['(random(0)*2-1)*(exp(-60*t)+gte(t,0.16)*exp(-60*(t-0.16))+gte(t,0.32)*exp(-60*(t-0.32)))', 0.5, 0.35],   // パチパチ
  dash: ['(random(0)*2-1)*pow(sin(PI*t/0.5),2)*(0.5+0.5*sin(2*PI*30*t))', 0.5, 0.25],             // ダダッ(走る)
  down: ['0.7*sin(2*PI*(420-300*t)*t)*exp(-2*t)', 0.8, 0.3],
  rise: ['0.5*sin(2*PI*(300*t+900*t*t))*min(1,t*8)*min(1,(0.75-t)*10)', 0.75, 0.28],             // ヒューン↑(ループに戻る。2026-12-30 caps 型)                                     // しょぼん(落ち込む)
};

function make(dir) {
  const files = {};
  for (const [name, [expr, d]] of Object.entries(SOUNDS)) {
    const f = path.join(dir, `sfx-${name}.wav`);
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', `aevalsrc='${expr}':s=44100:d=${d}`, '-af', name === 'whoosh' || name === 'dash' ? 'bandpass=f=1800:w=1500' : 'anull', f]);
    files[name] = f;
  }
  return files;
}

const PROP_SFX = { sparkle: 'kira', heart: 'kira', bulb: 'kira', stars_fall: 'kira', crown: 'kira', trophy: 'jaan', confetti: 'jaan', letter: 'kira',
  shock: 'don', anger: 'don', exclaim: 'don', gloom: 'down', rain: 'down', cloud: 'down', speed: 'dash', graph_up: 'boing', graph_down: 'down', alarm: 'pop' };
const ACT_SFX = { shocked: 'don', fall: 'don', panic: 'don', clap: 'clap', cheer: 'boing', jump: 'boing', happy: 'boing', dance: 'boing', spin: 'boing',
  run: 'dash', dash_in: 'dash', walk_in: 'dash', walk_out: 'dash', slump: 'down', cry: 'down', tired: 'down', angry: 'don' };

// segs(start・subs が入った後)から効果音の一覧を作る。offset は動画の頭の表紙の長さ
function events(segs, offset) {
  const ev = [];
  const add = (name, at) => { at += offset; if (!ev.some(e => e.name === name && Math.abs(e.at - at) < 0.3)) ev.push({ name, at }); };   // 同じ音が近すぎるときだけ重ねない
  // 2026-12-30 caps 型(CAPS navi 式): カットは素早く切り替わるので「シュッ」は入れない。カード・数字・一言が出る時だけ「ポン」、用語は「ジャーン」、ループに戻る時は「ヒューン↑」
  if (segs.some(g => g.kind === 'shot')) {
    segs.forEach((g, i) => { const sh = g.shot || {}; const pv = (segs[i - 1] || {}).shot || {};
      if (g.kind === 'loop') add('rise', g.start - 0.2);
      if (sh.big && !(pv.big && pv.big.v === sh.big.v)) add('pop', g.start + 0.05);
      (Array.isArray(sh.card) ? sh.card : sh.card ? [sh.card] : []).forEach((c, k) => add('pop', g.start + 0.1 + k * 0.35));
      if (sh.term) add('jaan', g.start + 0.4);
      if (sh.sum) add('kira', g.start + 0.1);
      if (sh.sfx) add(sh.sfx, g.start + 0.1);
      if (sh.boom) add('don', g.start + 0.05);
      // 2027-01-01 裏技シリーズ: 横ぶれ(whip)の切り替え・棒が伸びる・消してぬる・ボタンが押される時だけ音を足す
      if (sh.whip) add('whoosh', g.start - 0.05);
      for (const o of sh.obj || []) { const same = (pv.obj || []).find(x => (x.id || x.n) === (o.id || o.n));
        if (o.n === 'bar' && parseFloat(o.p) > 0 && !(same && same.p === o.p)) add('pop', g.start + 0.75);
        if (o.n === 'marksheet' && o.p === 'change') { add('whoosh', g.start + 0.35); add('pop', g.start + 1.65); }
        if (o.n === 'marksheet' && o.p === 'clean') add('kira', g.start + 0.2);
        if (o.n === 'kamoku' && (o.p === 'two' || o.p === 'zero')) add('don', g.start + (o.p === 'two' ? 0.95 : 0.5));
        if (o.n === 'kamoku' && o.p === 'one') add('pop', g.start + 0.6);
        if (o.n === 'marksheet' && o.p === 'wipe') add('whoosh', g.start + 0.8);
        if (o.n === 'btn') add('pop', g.start + (o.at || 0.7)); }
      if (g.kind === 'loop' && segs.some(x => x.shot && x.shot._goro)) add('kira', g.start + 0.5);
      for (const sy of g.says || []) add('pop', g.start + sy.at); });
    return ev.sort((a, b) => a.at - b.at);
  }
  segs.forEach((g, i) => {
    if (i > 0) add('whoosh', g.start);
    // 2026-12-29 益田さん指示: ブブー(buzzer)は耳心地が良くないので使わない
    if (g.kind === 'good') add('chime', g.start + 0.25);
    if (g.kind === 'explain') add('kira', g.start + 0.25);
    if (g.kind === 'fact') add('jaan', g.start + 0.35);
    if (g.kind === 'uni') add('kira', g.start + 0.25);
    if (g.kind === 'point') add('pop', g.start + 0.3);
    if (g.kind === 'fit') add('chime', g.start + 0.25);
    for (const sy of g.says || []) add('pop', g.start + sy.at);   // LINE・吹き出しのセリフが出る(ポンッ)
    if (g.kind === 'step' && g.problem) add('chime', g.start + 0.9);   // 困った→直した
    else if (g.kind === 'step') add('pop', g.start + 0.25);
    if (g.kind === 'term') add('jaan', g.start + 0.45);
    if (g.kind === 'rank') add(g.rank === 1 ? 'jaan' : 'pop', g.start + 0.1);
    if (g.kind === 'end') add('kira', g.start + 0.25);
    for (const sb of g.subs || []) {
      const at = g.start + sb.at;
      const p = String(sb.prop || '').split(':')[0];
      if (p) add(PROP_SFX[p] || 'pop', at);
      if (sb.act && ACT_SFX[sb.act]) add(ACT_SFX[sb.act], at + (p ? 0.3 : 0.05));
    }
  });
  return ev.sort((a, b) => a.at - b.at);
}

module.exports = { make, events, SOUNDS };
