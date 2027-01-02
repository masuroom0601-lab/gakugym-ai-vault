#!/usr/bin/env python3
"""④保護者リール(羊毛フェルト風3D・Blender 版)を、caps 型の台本から1本の MP4 にする。
2027-01-02 益田さん指示: Blender の3D素材・技術を生かして、従来より高品質に。台本の書き方は FELT_FORMAT.md

使い方(作業場所は絶対パスでなくてもよい):
  python3 build.py 台本 --check                           台本の書き間違いだけ調べる(すぐ終わる)
  python3 build.py 台本 --stills 作業場所 [--no-voice]    全カット1枚ずつの一覧 stills.jpg と、文字の重なりチェック(2〜4分)
  python3 build.py 台本 --plan 作業場所                   声と秒だけ決める(絵の書き出しを何台かに分ける前に1回)
  python3 build.py 台本 --part 2/8 作業場所               8つに分けたうちの2番目のコマだけ描く
  python3 build.py 台本 出力.mp4 作業場所 [--no-voice]    足りないコマを描いて、文字と音を重ねて動画にする
"""
import json, os, re, shutil, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); C = os.path.dirname(P); FPS = 12
PY = os.environ.get('BPY_PYTHON', os.path.expanduser('~/.cache/goro-blender/bin/python'))
RENDER = [str(int(os.environ.get('FELT_SCALE', 100))), str(int(os.environ.get('FELT_SAMPLES', 8)))]
os.environ['NODE_PATH'] = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip() + os.pathsep + P + '/node_modules' + os.pathsep + os.environ.get('NODE_PATH', '')


def plan(src, W, voice):
    os.makedirs(W, exist_ok=True)
    r = subprocess.run(['node', P + '/render.js', src, W, '--plan'] + ([] if voice else ['--no-voice']), capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr.strip()[-1500:])
    S = json.load(open(W + '/s.json')); bj = json.load(open(C + '/bgm/tracks.json', encoding='utf-8')); S['bgm_title'] = next((x['title'] for x in bj['tracks'] if x['file'] == S.get('bgm')), ''); json.dump(S, open(W + '/s.json', 'w'), ensure_ascii=False)
    return S


def bpy(W, pct, spp, sel, tag=''):
    r = subprocess.run([PY, '-I', H + '/scene.py', W, str(pct), str(spp), sel], capture_output=True, text=True); open(f'{W}/blender{tag}.log', 'a').write(r.stdout + r.stderr)
    if r.returncode or 'Traceback' in r.stderr: raise SystemExit('3D の場面づくりで失敗:\n' + (r.stderr.strip() or r.stdout)[-1800:])


def draw(W, frames):
    """コマを描く。12コマごとに Blender を起動し直し、色化け(まっ黒)を調べて描き直す"""
    for z in range(0, len(frames), 12):
        fs = frames[z:z + 12]; name = lambda n: f'{W}/f/{n:04d}.jpg'
        for tryn in range(3):
            todo = [str(n) for n in fs if not os.path.exists(name(n))]
            if todo: bpy(W, *RENDER, ','.join(todo))
            r = subprocess.run([sys.executable, C + '/goro_reel/blender/check_black.py', *map(name, fs)], capture_output=True, text=True)
            if r.returncode == 0: break
            if 'BAD' not in r.stdout: raise SystemExit('色化けの検査で失敗: ' + r.stderr[-500:])
            if tryn == 2: print(f'注意: {fs[0]}コマ目あたりに黒い所が多い(描き直しても同じなので、夜の場面の色とみなす)'); break
            [os.remove(f) for f in re.findall(r"'([^']+\.jpg)'", r.stdout)]
        print(f'{min(len(frames), z + 12)}/{len(frames)} コマ', time.strftime('%H:%M:%S'), flush=True)


def layout(S, W): bpy(W, 10, 1, 'layout'); json.dump({'S': S, 'L': json.load(open(W + '/layout.json'))}, open(W + '/o.json', 'w'), ensure_ascii=False)


def problems(W):
    """文字が画面のはし・Instagram のボタンの下に入っていないか、文字どうし・顔と重なっていないか"""
    Z = json.load(open(C + '/review/safe_zone.json', encoding='utf-8'))['zones']; o = json.load(open(W + '/o.json')); G = o['S']['segs']; out = []
    hit = lambda a, b, m=6: min(a[2], b[2]) - max(a[0], b[0]) > m and min(a[3], b[3]) - max(a[1], b[1]) > m
    for f in json.load(open(W + '/texts.json')):
        T = max(0, f['t'] - o['S']['cover_s']); i = max(q for q, g in enumerate(G) if T >= g['start'] - 1e-6); at = f'カット{i + 1}({f["t"]:.1f}秒)'
        for x in f['texts']:
            r = x['r']
            if r[0] < 16 or r[2] > 1064: out.append(f'{at} 文字「{x["t"]}」が画面のはしにかかる')
            out += [f'{at} 文字「{x["t"]}」が {z["name"]} にかかる' for z in Z if hit(r, (z['x0'], z['y0'], z['x1'], z['y1']))]
            if x['k'] != 'bub': out += [f'{at} 文字「{x["t"]}」が顔に重なる' for h in o['L'][i].values() if hit(r, (h[0] + 40, h[1] + 60, h[2] - 40, h[3] - 30)) and f['t'] >= o['S']['cover_s']]
        for a in range(len(f['texts'])):
            for b in range(a): p, q = f['texts'][a], f['texts'][b]; (p['b'] != q['b'] and hit(p['r'], q['r'])) and out.append(f'{at} 「{p["t"]}」と「{q["t"]}」が重なる')
    return list(dict.fromkeys(out))


def main():
    a = [x for x in sys.argv[1:] if x != '--no-voice']; voice = '--no-voice' not in sys.argv; src = os.path.abspath(a[0])
    if '--check' in a:
        import tempfile
        with tempfile.TemporaryDirectory() as W: S = plan(src, W, False)
        print(f'台本チェック: 合格(長さの見積もり {S["total"]:.1f}秒)'); return
    W = os.path.abspath(a[3] if a[1] == '--part' else a[2])
    if a[1] == '--plan': S = plan(src, W, voice); print(f'長さ {S["total"]:.1f}秒 / {round(S["total"] * FPS)}コマ'); return
    if a[1] == '--part':
        S = json.load(open(W + '/s.json')); k, n = map(int, a[2].split('/')); N = round(S['total'] * FPS); draw(W, list(range(N * (k - 1) // n, N * k // n))); return
    if a[1] == '--stills':
        S = plan(src, W, voice); shutil.rmtree(W + '/f', ignore_errors=True); layout(S, W); N = round(S['total'] * FPS)
        fr = [0] + [min(N - 1, int((g['start'] + g['dur'] * .7 + S['cover_s']) * FPS)) for g in S['segs']]; jobs = [subprocess.Popen([PY, '-I', H + '/scene.py', W, '36', '8', ','.join(map(str, fr[k::2]))], stdout=open(f'{W}/st{k}.log', 'w'), stderr=subprocess.STDOUT) for k in (0, 1)]
        if any([j.wait() for j in jobs]): raise SystemExit(open(W + '/st0.log').read()[-1200:] + open(W + '/st1.log').read()[-1200:])
        shutil.rmtree(W + '/png', ignore_errors=True); subprocess.run(['node', H + '/overlay.js', W, W + '/png', '.36', ','.join(map(str, fr))], check=True)
        r = (len(fr) + 5) // 6; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '1', '-i', W + '/png/%02d.jpg', '-vf', f'tile=6x{r}:padding=6', '-frames:v', '1', W + '/stills.jpg'], check=True)
        w = problems(W) + ([] if 30 <= S['total'] <= 48 else [f'長さ {S["total"]:.1f}秒(30〜45秒に収める)'])
        print(f'長さ {S["total"]:.1f}秒 静止画の一覧: {W}/stills.jpg(左上が表紙。そのあとカット1から順番)'); print('注意:\n- ' + '\n- '.join(w) if w else '注意: なし'); return
    S = json.load(open(W + '/s.json')) if os.path.exists(W + '/s.json') else plan(src, W, voice); out = os.path.abspath(a[1]); N = round(S['total'] * FPS)
    if not S['real'] and voice: S = plan(src, W, True); N = round(S['total'] * FPS); shutil.rmtree(W + '/f', ignore_errors=True)
    layout(S, W); draw(W, list(range(N))); shutil.rmtree(W + '/ov', ignore_errors=True); subprocess.run(['node', H + '/overlay.js', W, W + '/ov', '1', 'all'], check=True)
    os.makedirs(os.path.dirname(out), exist_ok=True); aud = ['-i', W + '/audio.wav'] if S['real'] else ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', W + '/ov/%04d.jpg', *aud, '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '19', '-preset', 'slow', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-t', f'{S["total"]:.3f}', '-movflags', '+faststart', out], check=True)
    shutil.copy(W + '/ov/0000.jpg', out[:-4] + '-cover.jpg'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', W + '/ov/0000.jpg', out[:-4] + '-cover.png'], check=True); print('できあがり:', out)


main() if __name__ == '__main__' else None
