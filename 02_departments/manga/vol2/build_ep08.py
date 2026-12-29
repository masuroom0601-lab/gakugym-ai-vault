"""2巻 第8話: vol2/ep08/raw/pNN_raw.png に網点仕上げ+文字入れをして vol2/ep08/final/pNN.png を作る。
文字は vol2/ep08_name.py のセリフから作る(第一段階は自動配置。ずれたページは EXTRA/OVERRIDE で直す)。
使い方: python3 vol2/build_ep08.py [ページ番号 ...]   (省略で全ページ)"""
import sys, os, re, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ep08_name as N
MASKS = HERE + '/ep08/mask'   # 人物の切り抜きマスク(rembg isnet-anime で作る。make_masks.py)
RAW = HERE + '/ep08/raw'; OUT = os.environ.get('EP08_OUT', HERE + '/ep08/final'); os.makedirs(OUT, exist_ok=True)
FP = ROOT + '/gpt_redraw/finish_page.py'
# ネームに書かれていない囲み(場所・時間)。ページ: [(囲みの文字, x, y)]  座標は 1024x1536 の絵の上
EXTRA = {7: [('別の日', 880, 40)], 11: [('翌日・昼', 70, 50)]}
# ページごとの設定の上書き: {ページ: {'env': {...}}} と、行ごとの指定 {ページ: {行の番号: (x, y)}}
# 夜のページ・黒い服が多いページは、ベタ(黒)の基準を下げて、黒つぶれを防ぐ
ENV = {5: {'FINE': '1', 'SOFT': '0.5', 'FINEDARK': '120', 'CELL': '3'}, 23: {'FINE': '1', 'SOFT': '0.7', 'FINEDARK': '0', 'CELL': '3'}, 25: {'CELL': '3'}}  # 網点を細かく(CELL=3)=画風が粗い指摘(益田さん2026-12-29)
# 位置の手直し: {ページ: {項目の番号: (x, y[, 文字の大きさ, 1列の文字数])}}。項目の番号は、EXTRA → ネームの上から順。balloonは中心、think/boxは左上の座標
# 顔の線を濃くする範囲: {ページ: [(x0,y0,x1,y1,しきい値)]} 完成ページ(1000x1414)の座標。元絵のこれより暗い線を黒く描き足す(口・目が見えづらいとき)
# 髪を単一の濃さ(同じ網点)にする: {ページ: [(x0,y0,x1,y1, 濃さ)]} 原画(1024x1536)の座標。この枠の中の、白くない所(髪)を同じ灰色にそろえる。暗い線(毛束の線)は残す
FLATHAIR = {5: [(580, 1160, 985, 1330, 100)]}
HAIRFIX = {5: [(285, 590, 440, 700), (590, 1052, 935, 1215)]}
POS = {24: {1: (612, 1100, 26, 6)}, 23: {0: (700, 60, 24, 10), 1: (548, 440, 22, 10), 2: (395, 395, 20, 10), 3: (80, 728, 22, 11)}, 10: {0: (130, 50, 28, 9), 1: (330, 1010), 2: (150, 1060)}, 11: {1: (800, 100, 24, 7)}, 12: {1: (95, 250, 22, 9)},
       14: {0: (330, 250), 1: (170, 260)}, 15: {0: (925, 300)}, 17: {2: (95, 850)}, 19: {2: (220, 985)}}
def panel_rects(rows, pg=None):
    # 実際の絵の枠を検出して使う(ネームの高さ配分と絵がずれるため)。段ごとのコマ数が合わないページは、ネームの割合で代用する
    try:
        import panels_detect as PD
        det = PD.order(PD.detect(f'{RAW}/p{pg:02d}_raw.png'))
        if [len(r) for r in det] == [len(r[1]) for r in rows]:
            flat = [q for r in det for q in r]; i = 0; out = []
            for r in rows:
                for p in r[1]: out.append((p, flat[i])); i += 1
            return out
    except Exception as e: print('枠の検出失敗', e)
    return panel_rects0(rows)
def panel_rects0(rows):
    th = sum(r[0] for r in rows); y = 0; out = []
    for r in rows:
        h = r[0] / th * 1536; tw = sum(p[0] for p in r[1]); x = 1024
        for p in r[1]:
            w = p[0] / tw * 1024; out.append((p, (x - w, y, x, y + h))); x -= w
        y += h
    return out
def split(line):
    m = re.match(r'^(.*?)([「(])(.*)[」)]$', line)
    return m.group(1), m.group(2), m.group(3)
def cols(text, ncol):
    """ncol列に、句読点・!?・……の後ろを優先して、なるべく等しく分ける(1文字だけの列を作らない)"""
    if ncol <= 1: return text
    L = len(text); cuts = []
    ok = [i + 1 for i, c in enumerate(text[:-1]) if c in '、。!?…」' and not (text[i + 1] in '…!?」')]
    for k in range(1, ncol):
        t = L * k / ncol
        c = min(ok, key=lambda v: abs(v - t)) if ok else round(t)
        if abs(c - t) > L / ncol * 0.45: c = round(t)
        cuts.append(c)
    cuts = sorted(set(cuts)); out = []; p = 0
    for c in cuts + [L]: out.append(text[p:c]); p = c
    return '¶'.join(o for o in out if o)
PRS = []
GRP = []   # 項目ごとの、コマの番号
def build(pg):
    rows = N.PAGES[pg]; items = []; n = 0; GRP.clear(); PRS.clear(); pidx = -1
    for j, (t, x, y) in enumerate(EXTRA.get(pg, [])): items.append(f'box|{x}|{y}|{t}|30|8'); GRP.append(-1 - j); PRS.append((0, 0, 1024, 1536))
    for p, (x0, y0, x1, y1) in panel_rects(rows, pg):
        pidx += 1; lines = []
        for ln in p[3]:
            who, br, text = split(ln)
            if br == '「' and len(text) > 20 and who not in ('ナレーション', '囲み'):
                ps = [s.strip() for s in re.split(r'(?<=[。!?])(?![!?])', text) if s.strip()]
                if len(ps) > 1: lines += [f'{who}「{s}」' for s in ps]; continue
            lines.append(ln)
        k = len(lines)
        for i, ln in enumerate(lines):
            who, br, text = split(ln)
            pw, ph = x1 - x0, y1 - y0
            cx = x1 - (i + 0.5) * pw / k; cy = y0 + 0.30 * ph
            L = len(text)
            if who in ('ナレーション', '囲み'):
                per = max(8, math.ceil(L / 3)); fs = 24 if who == 'ナレーション' else 30
                kind = 'box'; x = x1 - 60 - (L // per + 1) * fs * 1.2; y = y0 + 24
            elif br == '(':
                ncol = max(1, math.ceil(L / 9)); per = math.ceil(L / ncol); kind = 'think'; fs = 26; x, y = cx - 40, y0 + 30
            else:
                ncol = max(1, math.ceil(L / 8)); per = math.ceil(L / ncol); kind = 'oval' if L > 18 else 'balloon'; fs = 26; x, y = cx, cy
            tx = text if kind == 'box' and who == 'ナレーション' else cols(text, math.ceil(L / per) if kind != 'box' else 1)
            if who == '囲み': tx = '第8話¶気づいてしまった' if '第8話' in text else text
            items.append(f'{kind}|{x:.0f}|{y:.0f}|{tx}|{fs}|{per}'); GRP.append(pidx); PRS.append((x0, y0, x1, y1)); n += 1
    return items
STORED_F = HERE + '/ep08_items.json'   # エディタで直した最終の配置(ページ番号→項目の行のリスト)。あればそれを使い、自動配置はしない
if __name__ == '__main__':
    pages = [int(a) for a in sys.argv[1:]] or [p for p in [1] + list(range(5, 26)) if p not in (18, 19) and os.path.exists(os.path.join(RAW, 'p%02d_raw.png' % p))]
    for pg in pages:
        if not os.path.exists(f'{RAW}/p{pg:02d}_raw.png'): print(pg, '絵がまだない'); continue
        raw = f'{RAW}/p{pg:02d}_raw.png'; out = f'{OUT}/p{pg:02d}.png'
        if pg in FLATHAIR:
            from PIL import Image; import numpy as np, tempfile
            _a = np.array(Image.open(raw).convert('L')).astype(np.uint8)
            for (x0, y0, x1, y1, lv) in FLATHAIR[pg]:
                _r = _a[y0:y1, x0:x1]; _m = (_r > 75) & (_r < 195); _r[_m] = lv
            raw = tempfile.mktemp(suffix='.png'); Image.fromarray(_a).convert('RGB').save(raw)
        env = dict(os.environ, KEEPCOLS='1', **ENV.get(pg, {}))  # 網点仕上げは finish_page.py の標準設定(2026-12-16 益田さん『この状態が一番いい』)。MASK=... で人物だけ網点にする試験機能もある
        items = build(pg); grp = list(GRP); prs = list(PRS); import json, tempfile
        lo = tempfile.mkdtemp(); env1 = dict(env, LAYOUT_OUT=lo)
        r = subprocess.run(['python3', FP, raw, out] + items, env=env1, capture_output=True, text=True, cwd=ROOT + '/gpt_redraw')
        if r.returncode: print(pg, r.stderr[-300:]); continue
        lay = json.load(open(f'{lo}/p{pg:02d}.png.json'))['items']
        # 1回目の配置結果。同じコマ内では、先に読むセリフ(ネームの前の行)ほど右に来るよう、位置だけ入れ替える
        pos = [(l['x'], l['y']) for l in lay]
        def cx(l): return l['x'] + (l['w'] + 28) / 2 if l['kind'] in ('think', 'box') else l['x']
        for g in set(grp):
            idx = [i for i, v in enumerate(grp) if v == g]
            if len(idx) > 1:
                srt = sorted(idx, key=lambda i: -cx(lay[i])); ps = [pos[i] for i in srt]
                for i, pp in zip(idx, ps): pos[i] = pp
        # 吹き出しが、自分のコマの外に出ていたら、コマの中へ寄せる
        for i, l in enumerate(lay):
            x0, y0, x1, y1 = prs[i]
            if l['kind'] in ('think', 'box'): hw, hh = (l['w'] + 28) / 2, (l['h'] + 28) / 2; c = (pos[i][0] + hw, pos[i][1] + hh)
            else: hw, hh = l.get('rw', l['w'] / 2), l.get('rh', l['h'] / 2); c = pos[i]
            nx = min(max(c[0], x0 + hw + 8), x1 - hw - 8) if x1 - x0 > 2 * hw + 16 else (x0 + x1) / 2
            ny = min(max(c[1], y0 + hh + 8), y1 - hh - 8) if y1 - y0 > 2 * hh + 16 else (y0 + y1) / 2
            pos[i] = (nx - (hw if l['kind'] in ('think', 'box') else 0), ny - (hh if l['kind'] in ('think', 'box') else 0))
        fin = []
        for i, l in enumerate(lay):
            ov = POS.get(pg, {}).get(i); fs_, per_ = l['fs'], l['per']; x_, y_ = pos[i]
            if ov: x_, y_ = ov[0], ov[1]; fs_, per_ = (ov[2], ov[3]) if len(ov) > 2 else (fs_, per_)
            fin.append(f"{l['kind']}|{x_:.0f}|{y_:.0f}|{l['text']}|{fs_}|{per_}|xx")
        STORED = json.load(open(STORED_F)) if os.path.exists(STORED_F) else {}
        if str(pg) in STORED: fin = STORED[str(pg)]
        if os.environ.get('EP08_LAYOUT_DIR'): env = dict(env, LAYOUT_OUT=os.environ['EP08_LAYOUT_DIR'])
        r = subprocess.run(['python3', FP, raw, out] + fin, env=env, capture_output=True, text=True, cwd=ROOT + '/gpt_redraw')
        if r.returncode == 0 and pg in HAIRFIX:   # 髪などが真っ黒になる箇所は、標準設定の仕上がり(網点のうすい灰色)に置きかえる
            from PIL import Image; import numpy as np, tempfile
            tmpo = tempfile.mktemp(suffix='.png'); env0 = {k: v for k, v in env.items() if k not in ('FINE', 'SOFT', 'FINEDARK')}
            subprocess.run(['python3', FP, raw, tmpo] + fin, env=env0, capture_output=True, text=True, cwd=ROOT + '/gpt_redraw')
            a = np.array(Image.open(out).convert('L')); bb = np.array(Image.open(tmpo).convert('L'))
            for (x0, y0, x1, y1) in HAIRFIX[pg]:
                m = np.zeros(a.shape, bool); m[y0:y1, x0:x1] = (a[y0:y1, x0:x1] == 0) & (bb[y0:y1, x0:x1] > 0); a[m] = bb[m]
            Image.fromarray(a).save(out)
        print(pg, 'OK' if r.returncode == 0 else r.stderr[-300:])
