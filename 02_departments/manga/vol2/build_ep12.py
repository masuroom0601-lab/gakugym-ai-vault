"""2巻 第12話: vol2/ep12/raw/pNN_raw.png に網点仕上げ+文字入れをして vol2/ep12/final/pNN.png を作る。
文字は vol2/ep12_name.py のセリフから作る(第一段階は自動配置。ずれたページは EXTRA/OVERRIDE で直す)。
使い方: python3 vol2/build_ep12.py [ページ番号 ...]   (省略で全ページ)"""
import sys, os, re, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ep12_name as N
MASKS = HERE + '/ep12/mask'   # 人物の切り抜きマスク(rembg isnet-anime で作る。make_masks.py)
RAW = HERE + '/ep12/raw'; OUT = os.environ.get('EP12_OUT', HERE + '/ep12/final'); os.makedirs(OUT, exist_ok=True)
FP = ROOT + '/gpt_redraw/finish_page.py'
# ネームに書かれていない囲み(場所・時間)。ページ: [(囲みの文字, x, y)]  座標は 1024x1536 の絵の上
EXTRA = {1: [('第12話¶将棋、しよ?', 890, 40)]}
# ページごとの設定の上書き: {ページ: {'env': {...}}} と、行ごとの指定 {ページ: {行の番号: (x, y)}}
# 夜のページ・黒い服が多いページは、ベタ(黒)の基準を下げて、黒つぶれを防ぐ
ENV = {}
# 位置の手直し: {ページ: {項目の番号: (x, y[, 文字の大きさ, 1列の文字数])}}。項目の番号は、EXTRA → ネームの上から順。balloonは中心、think/boxは左上の座標
POS = {5: {0: (130, 250, 34, 5), 1: (770, 90, 40, 3), 2: (905, 700, 26, 6), 3: (150, 1190, 26, 6)},
       1: {0: (150, 40), 1: (25, 110), 3: (900, 1030, 26, 9)}, 2: {1: (790, 395, 26, 9)},
       6: {0: (150, 185, 26, 8), 1: (890, 575, 26, 6), 2: (745, 475, 40, 3), 3: (955, 950, 26, 7), 4: (800, 985, 26, 7), 5: (130, 1310, 26, 8)}}
# 枠の検出が合わないページは、コマの位置(1024x1536の絵の上)を決め打ちする
PANELS = {2: [(0, 0, 1024, 350), (0, 352, 1024, 715), (0, 718, 1024, 1078), (0, 1080, 1024, 1536)],
          4: [(0, 0, 1024, 395), (0, 405, 1024, 775), (0, 788, 1024, 1170), (0, 1160, 1024, 1536)]}
# ぼんやり視界のコマは、白っぽすぎて網点に負けるので、絵を濃くしてから仕上げる: {ページ: [((x0,y0,x1,y1), 倍率, 楕円か)]}
BOOST = {2: [((0, 0, 1024, 350), 2.5, False), ((0, 718, 1024, 1078), 2.5, False)], 3: [((480, 560, 780, 1000), 1.7, True)], 4: [((0, 406, 1024, 776), 1.7, False)]}
def panel_rects(rows, pg=None):
    if pg in PANELS and len(PANELS[pg]) == sum(len(r[1]) for r in rows):
        fl = iter(PANELS[pg]); return [(p, next(fl)) for r in rows for p in r[1]]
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
            elif who == '効果音':
                kind = 'sfx'; fs = 40; per = max(3, L); x, y = x1 - 120, y0 + 60
            elif br == '(':
                ncol = max(1, math.ceil(L / 9)); per = math.ceil(L / ncol); kind = 'think'; fs = 26; x, y = cx - 40, y0 + 30
            else:
                ncol = max(1, math.ceil(L / 8)); per = math.ceil(L / ncol); kind = 'oval' if L > 18 else 'balloon'; fs = 26; x, y = cx, cy
            tx = text if (kind == 'box' and who == 'ナレーション') or kind == 'sfx' else cols(text, math.ceil(L / per) if kind != 'box' else 1)
            items.append(f'{kind}|{x:.0f}|{y:.0f}|{tx}|{fs}|{per}'); GRP.append(pidx); PRS.append((x0, y0, x1, y1)); n += 1
    return items
STORED_F = HERE + '/ep12_items.json'   # エディタで直した最終の配置(ページ番号→項目の行のリスト)。あればそれを使い、自動配置はしない
if __name__ == '__main__':
    pages = [int(a) for a in sys.argv[1:]] or [p for p in range(1, 23)]
    for pg in pages:
        if not os.path.exists(f'{RAW}/p{pg:02d}_raw.png'): print(pg, '絵がまだない'); continue
        raw = f'{RAW}/p{pg:02d}_raw.png'; out = f'{OUT}/p{pg:02d}.png'
        if pg in BOOST:
            from PIL import Image, ImageFilter; import numpy as np, tempfile
            _a = np.array(Image.open(raw).convert('L')).astype(np.float32)
            for (x0, y0, x1, y1), k, ell in BOOST[pg]:
                m = np.zeros(_a.shape, np.float32)
                if ell:
                    from PIL import ImageDraw
                    _m = Image.new('L', (_a.shape[1], _a.shape[0]), 0); ImageDraw.Draw(_m).ellipse((x0, y0, x1, y1), fill=255); m = np.array(_m.filter(ImageFilter.GaussianBlur(25))).astype(np.float32) / 255
                else: m[y0 + 6:y1 - 6, x0:x1] = 1
                b = np.clip(255 - (255 - _a) * k, 85, 255); b = np.where(_a >= 110, b, _a); _a = _a * (1 - m) + b * m
            raw = tempfile.mktemp(suffix='.png'); Image.fromarray(_a.astype(np.uint8)).convert('RGB').save(raw)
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
        if os.environ.get('EP12_LAYOUT_DIR'): env = dict(env, LAYOUT_OUT=os.environ['EP12_LAYOUT_DIR'])
        r = subprocess.run(['python3', FP, raw, out] + fin, env=env, capture_output=True, text=True, cwd=ROOT + '/gpt_redraw')
        print(pg, 'OK' if r.returncode == 0 else r.stderr[-300:])
