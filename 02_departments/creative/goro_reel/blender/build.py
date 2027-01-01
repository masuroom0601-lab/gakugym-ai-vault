#!/usr/bin/env python3
"""英単語語呂合わせ(羊毛フェルト風の3D・Blender 版)を、台本から1本の MP4 にする。
2027-01-01 益田さん決定: 語呂合わせシリーズはこの形式。台本の書き方は BLENDER_FORMAT.md

使い方:
  python3 build.py 台本(.md か .json) --check                          台本の書き間違いだけ調べる(すぐ終わる)
  python3 build.py 台本(.md か .json) --stills 作業場所 [--no-voice]   主な場面の静止画を一覧にする(数分。直しはこれで確かめる)
  python3 build.py 台本 出力.mp4 [作業場所]                             動画を書き出す(約1時間。同じ作業場所なら続きから)
要るもの: run.sh setup で入れた道具、ffmpeg、Node.js + Playwright、
         声を作る時は VOICEVOX(VV_URL)、AivisSpeech(AIVIS_URL)、Piper(PIPER_BIN / PIPER_MODEL)
"""
import ast, importlib.util, json, os, re, shutil, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); C = os.path.abspath(H + '/../..')
_s = importlib.util.spec_from_file_location('flat', H + '/../flat/build.py'); flat = importlib.util.module_from_spec(_s); _s.loader.exec_module(flat)   # 声の部品だけ使う
PY = os.environ.get('BPY_PYTHON', os.path.expanduser('~/.cache/goro-blender/bin/python'))
FPS = 12
VOICE = {'dog': 'fumifumi', 'bear': 'ほのか'}   # 犬=男性の声、クマ=女性の声(1本に男女1人ずつ)
FACES = 'normal happy sad cry sweat surprise angry sleep hurt'.split(); POSES = 'down up wave point reach cover mouth belly think hug bow sit lie'.split()
ACTS = 'still jump hop1 shake sway run push nod no dizzy tumble'.split(); TACTS = 'still shake sway bounce spin roll float'.split(); WHERE = 'front over hand head back face'.split()
SHAPES = 'ball box cyl cone ring tube'.split()
cols = lambda t: t.split('/'); clen = lambda c: len(re.sub(r'!\?|！？|!!|！！', '!', c))


def check(S):
    """台本の間違いを、描く前に全部まとめて知らせる"""
    e = []; G = S.get('goro') or {}
    if S.get('type') != 'goro_blender': raise SystemExit('type は "goro_blender"(平面アイコンの goro_flat は 2027-01-01 にやめた)')
    for k in ('level', 'word', 'mean', 'goro', 'bgm', 'scenes', 'end'):
        if not S.get(k): e.append(f'{k} が無い')
    for k in ('line', 'hit', 'mean_part', 'hit_stress'):
        if not G.get(k): e.append(f'goro.{k} が無い')
    if e: raise SystemExit('台本チェックで不合格:\n- ' + '\n- '.join(e))
    for k in ('hit', 'mean_part'):
        if G[k] not in G['line']: e.append(f'goro.{k} が goro.line に入っていない')
    if len(G['line']) > 11: e.append('goro.line は11文字まで')
    if not os.path.exists(f"{C}/bgm/tracks/{S['bgm']}"): e.append(f"bgm {S['bgm']} が無い")
    if S.get('place', 'park') not in ('park', 'beach', 'snow', 'town', 'room'): e.append('place は park / beach / snow / town / room')
    if S.get('weather', 'sunny') not in ('sunny', 'rain', 'night'): e.append('weather は sunny / rain / night')
    num = lambda v, n: isinstance(v, list) and len(v) in n and all(isinstance(x, (int, float)) for x in v)
    for n, p in (S.get('props') or {}).items():
        if not p.get('parts'): e.append(f'小物 {n}: parts が無い')
        for q in p.get('parts', []):
            if q.get('s') not in SHAPES: e.append(f"小物 {n}: 形 {q.get('s')} は無い({' / '.join(SHAPES)})"); continue
            if not re.fullmatch(r'#([0-9a-fA-F]{3}){1,2}', q.get('c', '')): e.append(f'小物 {n}: 色 c は #rrggbb')
            if q['s'] == 'tube' and not (len(q.get('pts', [])) >= 2 and all(num(v, (3,)) for v in q['pts'])): e.append(f'小物 {n}: tube は pts に [x,y,z] を2つ以上')
            if q['s'] != 'tube' and not (num(q.get('size'), (3,)) and min(q['size']) > 0): e.append(f'小物 {n}: size は [横,奥行き,高さ]')
    if not 2 <= len(S['scenes']) <= 3: e.append('scenes は2〜3場面')
    opt = lambda w, d, k, ok: d.get(k) is None or d[k] in ok or e.append(f"{w}: {k} に {d[k]} は無い({' / '.join(map(str, ok))})")
    speakers = set()
    for i, s in enumerate(S['scenes'] + [S['end']]):
        w = f'scenes[{i}]' if i < len(S['scenes']) else 'end'; cast = s.get('cast') or {}
        if not cast or set(cast) - set(VOICE): e.append(f'{w}: cast は dog / bear のどちらか、または両方')
        for n, a in cast.items():
            opt(f'{w}.{n}', a, 'face', FACES); opt(f'{w}.{n}', a, 'pose', POSES); opt(f'{w}.{n}', a, 'act', ACTS); opt(f'{w}.{n}', a, 'enter', ['left', 'right', 'pop', 'drop'])
            if isinstance(a.get('at'), str): opt(f'{w}.{n}', a, 'at', ['left', 'center', 'right'])
        L = s.get('lines', [])
        for j, g in enumerate(s.get('things', [])):
            g_ = f'{w}.things[{j}]'
            if g.get('prop') != 'umbrella' and g.get('prop') not in (S.get('props') or {}): e.append(f"{g_}: 小物 {g.get('prop')} が props に無い")
            opt(g_, g, 'act', TACTS); opt(g_, g, 'where', WHERE); opt(g_, g, 'enter', ['none', 'pop', 'drop', 'left', 'right', 'up'])
            if g.get('with') and g['with'] not in cast: e.append(f"{g_}: with の {g['with']} がその場面にいない")
            for k in ('line', 'until', 'to_line'):
                if g.get(k) is not None and not 0 <= g[k] < len(L): e.append(f'{g_}: {k} は 0〜{len(L) - 1}(セリフの番号)')
        if i == len(S['scenes']): break
        if not 1 <= len(L) <= 3: e.append(f'{w}: lines は1〜3つ')
        for l in L:
            if l.get('who') not in cast: e.append(f"{w}: 「{l.get('t')}」の who がその場面にいない"); continue
            speakers.add(l['who'])
            for d in [l] + list(l.get('react', {}).values()): opt(w, d, 'face', FACES); opt(w, d, 'pose', POSES); opt(w, d, 'act', ACTS)
            if len(cols(l['t'])) > 3: e.append(f"「{l['t']}」: 縦の列は3つまで")
            for c in cols(l['t']):
                if not 1 <= clen(c) <= 7: e.append(f'「{c}」: 1列は1〜7文字')
    if 'dog' not in speakers or 'bear' not in speakers: e.append('犬とクマの両方に、1つ以上セリフを入れる(男性と女性の声を1人ずつ)')
    if e: raise SystemExit('台本チェックで不合格:\n- ' + '\n- '.join(e))


def voices(S, W, real):
    """声を作ってつなぐ。できた時刻が、そのまま字幕と動きの時刻になる"""
    G = S['goro']; Q = [('word', .10, 'en', S['word'], {}), ('mean', .20, 'n', S.get('mean_yomi') or S['mean'], {})]
    for i, s in enumerate(S['scenes']):
        for k, l in enumerate(s['lines']): Q.append(((i, k), (.28 if i == 0 else .50) if k == 0 else .14, l['who'], l.get('yomi') or re.sub('/', '', l['t']), l))
    hy = G.get('hit_yomi') or G['hit']
    Q += [('band', .45, 'n', G.get('line_yomi') or G['line'], {}), ('hit1', .22, 'n', hy, {'v': 1.4}), ('hit2', .22, 'n', hy, {'v': 1.4, 'st': G['hit_stress']}), ('en', .22, 'en', S['word'], {})]
    t, T, inp = 0, {'lines': [[] for _ in S['scenes']]}, []; os.makedirs(W + '/v', exist_ok=True)
    for j, (k, g, who, x, o) in enumerate(Q):
        f = f'{W}/v/{j:02d}.wav'; raw = f + '.a.wav'
        if not real:
            d = .55 if who == 'en' else .12 + len(re.sub(r'[ャュョっッ…、。！？!?ー]', '', x)) * .145; flat.sh('ffmpeg', '-y', '-f', 'lavfi', '-t', str(d), '-i', 'sine=f=220:r=48000', '-af', 'volume=0.3', f)
        else:
            if who == 'en': subprocess.run([os.environ['PIPER_BIN'], '--model', os.environ['PIPER_MODEL'], '--length_scale', '1.5', '--output_file', raw], input=(x[0].upper() + x[1:] + '!').encode(), check=True, capture_output=True)
            elif who == 'n': flat.tts_vv(x, raw, speed=o.get('v', 1.08), stress=o.get('st'))
            else: flat.tts_aivis(x, raw, VOICE[who], 'ノーマル')
            d = flat.tighten(raw, f, gain_to=-23.0)
        t += g; r = [round(t, 3), round(t + d, 3)]; t += d; inp += ['-f', 'lavfi', '-t', f'{g:.3f}', '-i', 'anullsrc=r=48000:cl=mono', '-i', f]
        if isinstance(k, tuple): T['lines'][k[0]].append(r)
        else: T[k] = r
    n = len(Q) * 2; flat.sh('ffmpeg', '-y', *inp, '-filter_complex', ''.join(f'[{j}:a]' for j in range(n)) + f'concat=n={n}:v=0:a=1[a]', '-map', '[a]', W + '/voice.wav')
    T['total'] = round(round((t + .45) * FPS) / FPS, 4); T['scene'] = [0] + [round(x[0][0] - .30, 3) for x in T['lines'][1:]] + [round(T['band'][0] - .2, 3)]; T['real'] = real
    json.dump(T, open(W + '/t.json', 'w'), ensure_ascii=False); return T


def bpy(W, pct, spp, sel):
    r = subprocess.run([PY, '-I', H + '/scene.py', W, str(pct), str(spp), sel], capture_output=True, text=True)
    open(W + '/blender.log', 'a').write(r.stdout + r.stderr)
    if r.returncode or 'Traceback' in r.stderr: raise SystemExit('3D の場面づくりで失敗:\n' + (r.stderr.strip() or r.stdout)[-1500:])
    return r.stdout


def ov(a, b): return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def place(S, T, W):
    """縦書きのセリフを、顔に重ならず、Instagram のボタンにも隠れない場所へ自動で置く"""
    bpy(W, 10, 1, 'layout'); LY = json.load(open(W + '/layout.json')); out, warn = [], []
    for i, s in enumerate(S['scenes']):
        end = T['scene'][i + 1]; busy = []
        for k, l in enumerate(s['lines']):
            a = T['lines'][i][k][0]; b = end if k + 2 > len(s['lines']) - 0 or len(s['lines']) < 3 else T['lines'][i][k + 2][0]   # 同時に出すのは2つまで
            cs = cols(l['t']); m = max(map(clen, cs)); seen = [f for q, f in enumerate(LY[i]) if q >= 2 * k]; best = None
            face = [r for f in seen for r in f['face']]; thing = [r for f in seen for r in f['thing']]; body = [r for f in seen for r in f['body']]; now = [r for z, r in busy if z > a + .01]
            sp = LY[i][2 * k]['face'][list(s['cast']).index(l['who'])]; cx = (sp[0] + sp[2]) / 2
            for now in ([now, []] if now else [now]):   # 大きく置けない時は、前のセリフを消して場所をあける
                for f in range(112, 59, -4):
                    w = len(cs) * f * 1.14; h = m * (f + 2)
                    for x in range(60, int(930 - w) + 1, 18):
                        for y in range(630, int(1525 - h) + 1, 18):
                            r = [x - 8, y - 8, x + w + 8, y + h + 8]
                            if any(ov(r, q) for q in now) or any(ov(r, q) for q in face): continue
                            area = w * h; c = (112 - f) * 7 + 420 * min(1, sum(ov(r, q) for q in thing) / max(1, area) / max(1, len(seen))) + 130 * min(1, sum(ov(r, q) for q in body) / max(1, area) / max(1, len(seen))) + abs(x + w / 2 - cx) * .25 + abs(y - sp[1]) * .12
                            c += sum(400 for q in now if x > q[0]) + (.45 * (930 - x - w) if k + 1 < len(s['lines']) else 0)   # 縦書きなので、後のセリフは左へ続ける
                            if best is None or c < best[0]: best = (c, x, y, f, r)
                if best and best[3] >= 76: break
                if now:
                    best = None; busy = [(a, r) for _, r in busy]
                    for o in out:
                        if o['i'] == i: o['b'] = min(o['b'], a)
            if best is None:
                f = 62; best = (0, 930 - len(cs) * f * 1.14, 630, f, [0, 0, 0, 0]); warn.append(f"scenes[{i}] 「{l['t']}」: 顔をよけて置ける場所が無い。セリフを短くするか、cam を wide にする")
            _, x, y, f, r = best; busy.append((b, r)); n = len(cs); dt = (T['lines'][i][k][1] - a) / max(1, sum(map(clen, cs))); acc = 0
            for q, c_ in enumerate(cs): out.append({'i': i, 't': c_, 'x': round(x + (n - 1 - q) * f * 1.14), 'y': y, 'f': f, 'a': round(a + acc * dt, 3), 'b': b}); acc += clen(c_)
    return out, warn


def credit(S):
    bj = json.load(open(C + '/bgm/tracks.json', encoding='utf-8')); ti = next((x['title'] for x in bj['tracks'] if x['file'] == S['bgm']), S['bgm'])
    return f'音声：VOICEVOX：青山龍星／AivisSpeech：fumifumi・ほのか<br>（ほのかの声は x.com/dopoiro のAI）／英語の発音：Piper（LJSpeech）<br>Music: "{ti}" Kevin MacLeod (incompetech.com) / CC BY 4.0'


def mix(S, T, W, out):
    fx = W + '/sfx'; os.makedirs(fx, exist_ok=True); D = round(T['total'] * 24) / 24
    subprocess.run(['node', '-e', 'require(process.argv[1]).make(process.argv[2])', C + '/parents_reel/sfx.js', fx], check=True)
    ev = [('pop', .05, .28), ('jaan', T['band'][0] - .2, .2), ('pop', T['hit1'][0] - .05, .2), ('pop', T['hit2'][0] - .05, .2)]
    for i, s in enumerate(S['scenes']):
        if i: ev.append(('whoosh', T['scene'][i] - .05, .22))
        at = lambda k: T['scene'][i] if k is None else T['lines'][i][k][0] - .08
        for g in s.get('things', []):
            if g.get('enter', 'none') != 'none': ev.append(({'drop': 'don', 'pop': 'pop'}.get(g['enter'], 'whoosh'), at(g.get('line')) + (.28 if g['enter'] == 'drop' else 0), .34 if g['enter'] == 'drop' else .2))
        for a in s['cast'].values():
            if a.get('enter'): ev.append(('boing', T['scene'][i] + (.28 if a['enter'] == 'drop' else .1), .16))
        if s.get('shock') is not None: ev.append(('don', at(s['shock']), .45))
    have = {f[4:-4] for f in os.listdir(fx) if f.startswith('sfx-')}; ev = [x for x in ev if x[0] in have]
    inp = ['-framerate', '24', '-i', W + '/ov/%04d.jpg', '-i', W + '/voice.wav', '-stream_loop', '-1', '-i', f"{C}/bgm/tracks/{S['bgm']}", '-f', 'lavfi', '-i', 'anoisesrc=c=pink:r=48000:a=0.5']
    for n, _, _ in ev: inp += ['-i', f'{fx}/sfx-{n}.wav']
    rain = .035 if S.get('weather') == 'rain' and S.get('place') != 'room' else 0
    f = f"[1:a]aresample=48000,apad,atrim=0:{D},asplit=2[v][k];[2:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{D},volume=0.20[b0];[b0][k]sidechaincompress=threshold=0.03:ratio=4:attack=15:release=250[b];[3:a]highpass=f=900,lowpass=f=7000,atrim=0:{D},volume={rain}[r];"
    for i, (n, t, g) in enumerate(ev): f += f'[{i + 4}:a]aresample=48000,volume={g},adelay={int(max(0, t) * 1000)}[e{i}];'
    f += '[v][b][r]' + ''.join(f'[e{i}]' for i in range(len(ev))) + f'amix=inputs={3 + len(ev)}:normalize=0:duration=longest,atrim=0:{D},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[a]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', f, '-map', '0:v', '-map', '[a]', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-t', str(D), '-movflags', '+faststart', out], check=True)


def main():
    a = [x for x in sys.argv[1:] if x != '--no-voice']; still = '--stills' in a; S = flat.load_script(a[0]); check(S)
    if '--check' in a: print('台本チェック: 合格'); return
    W = os.path.abspath(a[a.index('--stills') + 1] if still else a[2] if len(a) > 2 else a[1] + '.work'); os.makedirs(W, exist_ok=True); real = '--no-voice' not in sys.argv
    os.environ['NODE_PATH'] = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip() + os.pathsep + H + '/node_modules'
    key = json.dumps(S, ensure_ascii=False, sort_keys=True); old = open(W + '/key').read() if os.path.exists(W + '/key') else None
    say = lambda Z: json.dumps([Z['word'], Z['mean'], Z.get('mean_yomi'), Z['goro'], [[(l['who'], l['t'], l.get('yomi')) for l in s['lines']] for s in Z['scenes']]], ensure_ascii=False, sort_keys=True)
    T = json.load(open(W + '/t.json')) if os.path.exists(W + '/t.json') else None
    keep = T and T['real'] >= real and old and say(json.loads(old)) == say(S)   # セリフが同じなら、前の声をそのまま使う
    if not keep: T = voices(S, W, real)
    if still or old != key or not keep or os.path.exists(W + '/small'): shutil.rmtree(W + '/f', ignore_errors=True)
    open(W + '/key', 'w').write(key); json.dump(S, open(W + '/s.json', 'w'), ensure_ascii=False)
    open(W + '/small', 'w').close() if still else os.path.exists(W + '/small') and os.remove(W + '/small')
    print(f"長さ {T['total']:.1f}秒 場面の変わり目 {T['scene']}" + ('' if T['real'] else '(声なしの見積もり)'))
    cs, warn = place(S, T, W); json.dump({'S': S, 'T': T, 'cols': cs, 'credit': credit(S)}, open(W + '/o.json', 'w'), ensure_ascii=False)
    if not 7 <= T['total'] <= 15: warn.append(f"長さ {T['total']:.1f}秒(7〜15秒に収める)")
    N = round(T['total'] * FPS)
    if still:
        ts = [.25, .75] + [x for L in T['lines'] for l in L for x in (l[0] + .12, l[1] - .05)] + [T['band'][0] + .3, T['total'] - .15]; fr = sorted({min(N - 1, int(t * FPS)) for t in ts}); sel = ','.join(map(str, fr))
        bpy(W, 30, 6, sel); shutil.rmtree(W + '/png', ignore_errors=True); subprocess.run(['node', H + '/overlay.js', W, W + '/png', '.35', sel], check=True)
        for o in json.load(open(W + '/texts.json')):
            for x in o['texts']:
                if x['r'][0] < 20 or x['r'][2] > 1060 or x['r'][3] > 1560: warn.append(f"{o['t']:.1f}秒 文字「{x['t']}」が画面のはしか、下の隠れる場所にかかる {x['r']}")
        r = (len(fr) + 4) // 5; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '1', '-i', W + '/png/%02d.jpg', '-vf', f'tile=5x{r}:padding=6', '-frames:v', '1', W + '/stills.jpg'], check=True)
        print('静止画の一覧:', W + '/stills.jpg', '(左上から', ' '.join(f'{x / FPS:.1f}' for x in fr), '秒)'); print('注意:\n- ' + '\n- '.join(dict.fromkeys(warn)) if warn else '注意: なし'); return
    if warn: print('注意:\n- ' + '\n- '.join(warn))
    for z in range(0, N, 12):   # 12コマごとに Blender を起動し直す(長く続けて描くと、犬が真っ黒になることがあった)
        fs = [f'{W}/f/{n:04d}.jpg' for n in range(z, min(N, z + 12))]
        for tryn in range(3):
            todo = [str(z + q) for q, f in enumerate(fs) if not os.path.exists(f)]
            if todo: bpy(W, 100, 8, ','.join(todo))
            r = subprocess.run([sys.executable, H + '/check_black.py', *fs], capture_output=True, text=True)
            if r.returncode == 0: break
            if 'BAD' not in r.stdout: raise SystemExit('色化けの検査で失敗: ' + r.stderr[-500:])
            if tryn == 2: print(f'注意: {z}コマ目あたりに黒い所が多い(起動し直しても同じなので、夜や黒い物の色とみなす。完成動画チェックで確かめる)'); break
            [os.remove(f) for f in ast.literal_eval(r.stdout.split('BAD', 1)[1].strip())]
        print(f'{min(N, z + 12)}/{N} コマ', time.strftime('%H:%M:%S'), flush=True)
    shutil.rmtree(W + '/ov', ignore_errors=True); subprocess.run(['node', H + '/overlay.js', W, W + '/ov', '1', 'all'], check=True)
    out = os.path.abspath(a[1]); os.makedirs(os.path.dirname(out), exist_ok=True); mix(S, T, W, out); print('できあがり:', out)
    print('クレジット: 音声: VOICEVOX:青山龍星 / AivisSpeech:fumifumi・ほのか(ほのかの声は x.com/dopoiro のAI) / 英語の発音: Piper(LJSpeech)')


main() if __name__ == '__main__' else None
