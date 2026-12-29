"""GPTで描いたページ(1024x1536)を、網点で仕上げて文字を入れ、原稿の大きさ(1000x1414)にする。
使い方: python3 finish_page.py 元の絵.png 出力.png 'balloon|cx|cy|文字' 'box|x|y|文字' ...
  balloon = だ円のフキダシ(中心の座標)、box = ナレーションの四角、think = 心の声(角の丸い四角)。座標は元の絵(1024x1536)の上で指定する
  末尾に |fs をつけると文字の大きさ(既定 30)、|per で1列の文字数(既定 8)"""
import sys, cv2, os, numpy as np, cv2
HERE = sys.path[0]; sys.path.insert(0, HERE + '/../tools')
import page_compose as pc
from manga_finish import xdog, halftone
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
src, out, items = sys.argv[1], sys.argv[2], sys.argv[3:]
im = Image.open(src).convert('RGB').resize((1024, 1536), Image.LANCZOS)
# エディタの「コマの絵を貼り付け」: paste_ops.json の操作を、網点仕上げの前に元絵へ反映する
_pf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'paste_ops.json')
if os.path.exists(_pf):
    import json as _json
    for _o in _json.load(open(_pf)).get(os.path.basename(out), []):
        _s = Image.open(os.path.join(os.path.dirname(_pf), _o['src'])).convert('RGB').resize((1024, 1536), Image.LANCZOS)
        im.paste(_s.crop((_o['sx'], _o['sy'], _o['sx'] + _o['sw'], _o['sy'] + _o['sh'])).resize((_o['w'], _o['h']), Image.LANCZOS), (_o['x'], _o['y']))
def finish_gpt(gray, cell=int(os.environ.get('CELL', 4)), black=40, white=int(os.environ.get('WHITE', 215))):
    """今の原稿と同じ網点の仕上げ。GPTの絵は灰色が細かく揺れるので、濃さを段に分けると境目がまだらになる。
    そこで段に分けず、灰色の濃さに比例した大きさの網点にする(白っぽい所は白、真っ黒な所はベタ)"""
    lines = xdog(gray) < 0.97
    # FINE=1: 顔が小さいコマで細い線(口・目の線)が消えないよう、2倍に拡大して細い線を拾い足す
    if float(os.environ.get('FINE', 0)):
        up = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        l2 = (xdog(up, sigma=0.9, p=float(os.environ.get('FINEP', 20))) < 0.97).astype(np.uint8) * 255
        dk = float(os.environ.get('FINEDARK', 0))  # 2倍の絵で、この濃さより暗い細い点(口など)も線にする
        if dk: l2 = l2 | ((up < dk).astype(np.uint8) * 255)
        lines = lines | (cv2.resize(l2, (gray.shape[1], gray.shape[0]), interpolation=cv2.INTER_AREA) > int(os.environ.get('FINET', 90)))
    sm = cv2.GaussianBlur(cv2.bilateralFilter(gray, 9, 40, 9), (0, 0), 1.5)
    # GAMMA(1未満)で、黒以外の灰色を明るくする。全体が灰色っぽい絵を、今の原稿の白っぽさに寄せるため
    gm = float(os.environ.get('GAMMA', 1.0))
    # AUTO(既定オン): 絵ごとの暗さのちがいを、ガンマで自動でそろえる(第5話14ページの見え方=網点がうすく、白っぽく見やすい、を基準にした。2026-11-30 益田さん指定)
    # 灰色の平均が TARGET(既定207)になるガンマを探す。NOAUTO=1 で従来どおり GAMMA を手で指定
    if os.environ.get('NOAUTO') != '1':
        _m = sm >= black
        _lo, _hi = 0.25, 1.0
        if (sm[_m] / 255.0).mean() * 255 >= float(os.environ.get('TARGET', 207)): gm = 1.0
        else:
            for _ in range(24):
                _g = (_lo + _hi) / 2
                if (255 * (sm[_m] / 255.0) ** _g).mean() < float(os.environ.get('TARGET', 207)): _hi = _g
                else: _lo = _g
            gm = max(0.25, (_lo + _hi) / 2)
    lt = (255 * (sm / 255.0) ** gm).astype(np.uint8) if gm != 1.0 else sm
    soft = float(os.environ.get('SOFT', 1.0))  # 1より小さいと網点が小さく・うすくなる(網点の主張をおさえる)
    if soft != 1.0: lt = (255 - (255 - lt.astype(np.float32)) * soft).astype(np.uint8)
    out = halftone(lt, cell=cell)
    out[lt >= white] = 255; out[sm < black] = 0
    out[lines] = 0
    return out
# BLACK: これより暗い所はベタ(黒)にする。イヅルの黒髪が灰色に描かれたときは、上げて黒くする(例: BLACK=90)
import os
_src_gray = np.array(im.convert('L'))
if os.environ.get('MASK') and os.path.exists(os.environ['MASK']):
    # 人物(マスク内)と背景(マスク外)で、網点のかけ方を変える。人物は色(影)をモノクロの網点で付け、背景はペンの線中心にする(2026-12-16 益田さん指定)
    _mk = np.array(Image.open(os.environ['MASK']).convert('L').resize((1024, 1536), Image.LANCZOS)).astype(np.float32) / 255
    _mk = cv2.GaussianBlur(cv2.dilate((_mk > 0.12).astype(np.uint8), np.ones((11, 11), np.uint8)).astype(np.float32), (0, 0), 2.5) > 0.5
    _fg = finish_gpt(_src_gray, black=int(os.environ.get('BLACK', 75)), white=int(os.environ.get('WHITE', 200)))
    _save = {k: os.environ.get(k) for k in ('SOFT', 'TARGET')}
    os.environ['SOFT'] = os.environ.get('BG_SOFT', '0.5'); os.environ['TARGET'] = os.environ.get('BG_TARGET', '240')
    _bg = finish_gpt(_src_gray, black=int(os.environ.get('BG_BLACK', 45)), white=int(os.environ.get('BG_WHITE', 170)))
    for k, v in _save.items():
        if v is None: os.environ.pop(k, None)
        else: os.environ[k] = v
    im = Image.fromarray(np.where(_mk, _fg, _bg).astype(np.uint8)).convert('L')
else:
    im = Image.fromarray(finish_gpt(_src_gray, black=int(os.environ.get('BLACK', 40)))).convert('L')
# ---- 文字の自動拡大と位置さがし(第5話14ページ=文字30を基準にそろえる。2026-11-30 益田さん指定) ----
AUTOFS = int(os.environ.get('AUTOFS', 28))      # これより小さい文字は、この大きさに引き上げる(0で無効)
AUTOPLACE = os.environ.get('AUTOPLACE', '1') == '1'
AUTOFIT = os.environ.get('AUTOFIT', '1') == '1'   # 拡大後、顔・ほかの吹き出しを避けて位置と大きさを自動調整
FSCALE = float(os.environ.get('FSCALE', 1.25))   # 吹き出し・モノローグ全体の文字拡大率(2026-12-08 益田さん指定: 読みにくいので大きく)
_ln = (xdog(_src_gray) < 0.97).astype(np.float32)
_ln = cv2.GaussianBlur(_ln, (0, 0), 2.0)
_dk = (1 - cv2.GaussianBlur(_src_gray.astype(np.float32) / 255, (0, 0), 4)) * 0.25
_cost_map = _ln + _dk
_ii = cv2.integral(_cost_map)
_white = (_src_gray > 244).astype(np.uint8)
_nw = cv2.erode(1 - _white, np.ones((5, 5), np.uint8))
_ncomp, _lab, _st, _ = cv2.connectedComponentsWithStats(_nw, 4)
_placed = []   # すでに置いた吹き出しの外接長方形
_faces = []    # アニメ顔検出(lbpcascade_animeface, MIT)で見つけた顔の外接長方形
try:
    _cc = cv2.CascadeClassifier(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lbpcascade_animeface.xml'))
    _gg = cv2.equalizeHist(_src_gray.astype(np.uint8))
    for _fx, _fy, _fw, _fh in _cc.detectMultiScale(_gg, 1.05, 2, minSize=(50, 50)):
        _m = 0.08 * _fw
        _faces.append((_fx + _m, _fy + _m, _fx + _fw - _m, _fy + _fh - _m))
except Exception as _e:
    print('顔検出なし', _e)
for _r in os.environ.get('AVOID', '').split(';'):   # 後から画面(スマホ・PC)の絵が重なる領域は、吹き出しを避ける
    if _r.strip(): _placed.append(tuple(float(v) for v in _r.split(',')))
def _rect_cost(x0, y0, x1, y1):
    x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(1024, int(x1)), min(1536, int(y1))
    if x1 <= x0 or y1 <= y0: return 1e9
    return (_ii[y1, x1] - _ii[y0, x1] - _ii[y1, x0] + _ii[y0, x0]) / ((x1 - x0) * (y1 - y0))
def _panel_of(cx, cy):
    l = _lab[int(min(max(cy, 0), 1535)), int(min(max(cx, 0), 1023))]
    if l == 0:
        return (0, 0, 1024, 1536)
    return (_st[l, 0], _st[l, 1], _st[l, 0] + _st[l, 2], _st[l, 1] + _st[l, 3])
def _shr0(r, k=0.85):
    cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2; hw, hh = (r[2] - r[0]) / 2 * k, (r[3] - r[1]) / 2 * k
    return (cx - hw, cy - hh, cx + hw, cy + hh)
def _extent(kind, w, h, fs, pad=14):
    # 中心から見た半幅・半高(吹き出しの外形)
    if kind == 'balloon': return w / 2 + fs * 1.4, h / 2 + fs * 1.4
    if kind in ('oval', 'dark', 'spike'): return (w / 2 + fs * 0.6) * 1.42, (h / 2 + fs * 0.6) * 1.42
    if kind == 'think': return (w / 2 + fs * 0.6) * 1.38, (h / 2 + fs * 0.6) * 1.38
    return (w + pad * 2) / 2, (h + pad * 2) / 2
def _overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h)
d = ImageDraw.Draw(im)
_LAY = []; _AORI = []   # _AORI: コマの枠の外(ページの余白)に置くアオリ文。ページに貼ったあとで書く
for it in items:
    p = it.split('|'); kind, x, y, text = p[0], float(p[1]), float(p[2]), p[3]; _ap_done = False
    fs = int(p[4]) if len(p) > 4 else 30; per = int(p[5]) if len(p) > 5 else 8
    if kind == 'face':   # 顔スタンプ(誰のセリフか分かるよう、吹き出しの近くに置く小さな丸い顔)。x,y=中心、fs=直径、text=キャラ名
        _fp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layout_editor', 'faces', text + '.png')
        _D = max(20, fs)
        if os.path.exists(_fp) and Image.open(_fp).mode == 'LA':   # サングラスのみ(透過): 白ふち付きで貼る
            _g = Image.open(_fp); _gw = max(20, fs); _gh = max(8, round(_gw * _g.height / _g.width)); _g = _g.resize((_gw, _gh), Image.LANCZOS)
            _a = _g.getchannel('A'); _l = _g.getchannel('L')
            _halo = _a.resize((_gw, _gh)).filter(ImageFilter.MaxFilter(9))
            _ox, _oy = int(x - _gw / 2), int(y - _gh / 2)
            im.paste(255, (_ox, _oy), _halo); im.paste(_l, (_ox, _oy), _a); d = ImageDraw.Draw(im)
            _D = _gw
        elif os.path.exists(_fp):
            _fi = Image.open(_fp).convert('L').resize((_D, _D), Image.LANCZOS)
            _mk = Image.new('L', (_D * 4, _D * 4), 0); ImageDraw.Draw(_mk).ellipse((0, 0, _D * 4 - 1, _D * 4 - 1), fill=255); _mk = _mk.resize((_D, _D), Image.LANCZOS)
            _R = _D // 2; _ring = Image.new('L', (_D + 14, _D + 14), 0); _dr = ImageDraw.Draw(_ring)
            _dr.ellipse((0, 0, _D + 13, _D + 13), fill=255); _rm = _ring.copy()
            _bl = Image.new('L', _ring.size, 0); ImageDraw.Draw(_bl).ellipse((0, 0, _D + 13, _D + 13), fill=255)
            _w = Image.new('L', _ring.size, 0); ImageDraw.Draw(_w).ellipse((4, 4, _D + 9, _D + 9), fill=255)
            im.paste(0, (int(x - _D / 2 - 7), int(y - _D / 2 - 7)), _bl)   # 黒い外枠
            im.paste(255, (int(x - _D / 2 - 7), int(y - _D / 2 - 7)), _w)  # 白いふち
            im.paste(_fi.convert(im.mode) if im.mode != 'L' else _fi, (int(x - _D / 2), int(y - _D / 2)), _mk)
            d = ImageDraw.Draw(im)
        else: print('顔画像なし', text)
        if os.environ.get('LAYOUT_OUT'):
            _LAY.append(dict(i=len(_LAY), kind='face', x=round(x, 1), y=round(y, 1), fs=fs, per=per, text=text, cols=[], w=_D, h=_D))
        print('face', text, int(x), int(y)); continue
    _fsT = AUTOFS if kind != 'box' else int(os.environ.get('AUTOFS_BOX', 22))
    _fs0 = fs
    _xx = len(p) > 6 and p[6] == 'xx'   # xx: 位置も文字の大きさも、書いたとおり(位置エディタ用)
    if kind != 'sfx' and not _xx:
        fs = max(int(round(fs * FSCALE)), {'balloon': 26, 'oval': 26, 'dark': 26, 'spike': 26, 'think': 24, 'box': 22}.get(kind, 0)); _fsT = int(round(_fsT * FSCALE))   # 最小サイズも確保   # 囲み・ナレーションの四角は22
    _raised = AUTOFS and fs < _fsT and not (len(p) > 6 and p[6] in ('x', 'xx')) and kind in ('balloon', 'oval', 'think', 'box', 'dark', 'spike')
    if _raised:
        fs = _fsT
    f = ImageFont.truetype(pc.FONT_B if kind in ('balloon', 'oval', 'dark', 'spike') else pc.FONT, fs)
    cols, w, h = pc.text_box_size(text, f, per)
    if kind == 'aori':   # アオリ文: 枠の外(ページの余白)に縦書き。x,y は文字ブロックの左上(元絵1024x1536の座標。0より左・1024より右も可)
        if os.environ.get('LAYOUT_OUT'): _LAY.append(dict(i=len(_LAY), kind=kind, x=round(x, 1), y=round(y, 1), fs=fs, per=per, text=text, cols=cols, w=round(w, 1), h=round(h, 1)))
        _AORI.append((x, y, text, fs, per)); print('aori', int(x), int(y)); continue
    _nofit = len(p) > 6 and p[6] in ('x', 'xx')   # 7番目が x のものは、位置・大きさを自動調整しない
    _fit = AUTOFIT and not _nofit and kind in ('balloon', 'oval', 'think', 'box', 'dark', 'spike')
    if _fit: _fsT = fs   # (引き上げ済みのfs)
    if ((_raised and AUTOPLACE) or _fit) and kind in ('balloon', 'oval', 'think', 'box', 'dark', 'spike'):
        # 元の位置の近くで、線(顔・髪・服)が少なく、同じコマの中に収まり、ほかの吹き出しと重ならない所を探す
        best = None
        for relax in (0, 1):   # 1回目: 同じコマの中だけ / 2回目(収まらないとき): コマをまたいでもよい(ページの中なら)
            for fsx in ([_fsT, _fsT - 2, _fsT - 4, _fsT - 6] if not _fit else sorted({max(10, v) for v in range(_fsT, max(14, int(_fsT * 0.72)) - 1, -2)}, reverse=True)):
                for perx in (sorted({max(4, per + k) for k in (-6, -4, -2, 0, 2, 4, 6)}) if not (os.environ.get('KEEPCOLS') == '1' and '¶' in text) else [max(len(_s) for _s in text.split('¶'))]):
                    fx = ImageFont.truetype(pc.FONT_B if kind in ('balloon', 'oval', 'dark', 'spike') else pc.FONT, fsx)
                    cx_, wx, hx = pc.text_box_size(text, fx, perx)
                    rw_, rh_ = _extent(kind, wx, hx, fsx)
                    ox, oy = (x, y) if kind not in ('think', 'box') else (x + (wx + 28) / 2, y + (hx + 28) / 2)
                    pl, pt, pr, pb = _panel_of(ox, oy) if not relax else (0, 0, 1024, 1536)
                    _rg = 360 if kind != 'box' else 90   # 囲み・ナレーションは、元の位置の近くだけで探す
                    for dy in range(-_rg, _rg + 1, 16):
                        for dx in range(-_rg, _rg + 1, 16):
                            cx, cy = ox + dx, oy + dy
                            r = (cx - rw_, cy - rh_, cx + rw_, cy + rh_)
                            if r[0] < pl + 6 or r[1] < pt + 6 or r[2] > pr - 6 or r[3] > pb - 6: continue
                            c = _rect_cost(*r) * (500 if _fit else 100) + (abs(dx) + abs(dy)) * (0.03 if _fit else 0.012) + (_fsT - fsx) * (1.5 if _fit else 1.2) + abs(perx - per) * 0.3 + (relax * 6)
                            c += sum(_overlap(_shr0(r), _shr0(q)) for q in _placed) / (4.0 if _fit else 400.0)
                            if _fit: c += sum(_overlap(r, q) for q in _faces) / 20.0
                            if best is None or c < best[0]: best = (c, fsx, perx, cx, cy, r)
            if best: break
        if not best:
            open('/tmp/autoplace_fail.log', 'a').write(src + ' ' + text[:20] + '\n')
        if best:
            _, fs, per, cx, cy, r = best
            f = ImageFont.truetype(pc.FONT_B if kind in ('balloon', 'oval', 'dark', 'spike') else pc.FONT, fs)
            cols, w, h = pc.text_box_size(text, f, per)
            if kind in ('think', 'box'): x, y = cx - (w + 28) / 2, cy - (h + 28) / 2
            else: x, y = cx, cy
            print('  自動配置', kind, 'fs', fs, 'per', per, '位置', int(cx), int(cy), '線の多さ', round(_rect_cost(*r), 3))
            _placed.append(r); _ap_done = True
    elif False and kind == 'box':
        # 囲み・ナレーションは、元の位置から動かさず、はみ出す分だけ中へ寄せる
        bw, bh = w + 28, h + 28
        x = min(max(x, 8), 1024 - bw - 8); y = min(max(y, 8), 1536 - bh - 8)
    if kind != 'sfx':
        # 拡大でページの外にはみ出す場合は、中へ寄せる(入りきらないときは文字を少し小さく)
        _M = 12
        def _ext_now():
            if kind in ('think', 'box'): return (w + 28) / 2, (h + 28) / 2
            return _extent(kind, w, h, fs)
        while True:
            _rw, _rh = _ext_now()
            if (_rw * 2 <= 1024 - 2 * _M and _rh * 2 <= 1536 - 2 * _M) or fs <= 12: break
            fs -= 1
            f = ImageFont.truetype(pc.FONT_B if kind in ('balloon', 'oval', 'dark', 'spike') else pc.FONT, fs)
            cols, w, h = pc.text_box_size(text, f, per)
        _rw, _rh = _ext_now()
        if kind in ('think', 'box'):
            x = min(max(x, _M), 1024 - _M - 2 * _rw); y = min(max(y, _M), 1536 - _M - 2 * _rh)
        else:
            x = min(max(x, _M + _rw), 1024 - _M - _rw); y = min(max(y, _M + _rh), 1536 - _M - _rh)
    if kind != 'sfx' and not _ap_done:
        # ほかの吹き出し・モノローグと重なるときは、近くの空いた所へずらす(拡大で重なるのを防ぐ)
        def _rect_of(px, py):
            if kind in ('think', 'box'): return (px, py, px + w + 28, py + h + 28)
            _a, _b = _ext_now(); return (px - _a, py - _b, px + _a, py + _b)
        def _shr(r, k=0.82):
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2; hw, hh = (r[2] - r[0]) / 2 * k, (r[3] - r[1]) / 2 * k
            return (cx - hw, cy - hh, cx + hw, cy + hh)
        def _ovl(r): return sum(_overlap(_shr(r), _shr(q)) for q in _placed)
        r0 = _rect_of(x, y)
        if _ovl(r0) > 100:
            bestn = None
            for dy in range(-160, 161, 10):
                for dx in range(-160, 161, 10):
                    rr = _rect_of(x + dx, y + dy)
                    if rr[0] < _M or rr[1] < _M or rr[2] > 1024 - _M or rr[3] > 1536 - _M: continue
                    c = _ovl(rr) / 50.0 + _rect_cost(*rr) * 100 + (abs(dx) + abs(dy)) * 0.06
                    if bestn is None or c < bestn[0]: bestn = (c, dx, dy)
            if bestn and _ovl(_rect_of(x + bestn[1], y + bestn[2])) < _ovl(r0):
                x += bestn[1]; y += bestn[2]; print('  ずらし', kind, bestn[1], bestn[2])
        _placed.append(_rect_of(x, y))
    if os.environ.get('LAYOUT_OUT'):   # 位置調整ページ用: 実際に置いた位置・大きさを書き出す
        _rec = dict(i=len(_LAY), kind=kind, x=round(x, 1), y=round(y, 1), fs=fs, per=per, text=text, cols=pc.vcols(text, per), w=round(w, 1), h=round(h, 1))
        if kind in ('balloon', 'oval', 'dark', 'spike'):
            _a, _b = (_extent(kind, w, h, fs) if kind not in ('dark', 'spike') else ((w / 2 + fs * 0.7) * 1.42, (h / 2 + fs * 0.7) * 1.42)); _rec.update(rw=round(_a, 1), rh=round(_b, 1))
        _LAY.append(_rec)
    if kind == 'sfx':  # 効果音: 太い字を白でふちどって、絵の上に直接置く(縦書き)
        f = ImageFont.truetype(pc.FONT_B, fs); cols = pc.vcols(text, per); lay = Image.new('L', im.size, 0); dl = ImageDraw.Draw(lay)
        pc.draw_vtext(dl, cols, x, y, f, fill=255)
        from PIL import ImageFilter
        halo = lay.filter(ImageFilter.MaxFilter(9)); im.paste(255, (0, 0), halo); im.paste(0, (0, 0), lay); d = ImageDraw.Draw(im)
        print(kind, int(x), int(y)); continue
    if kind in ('dark', 'spike'):
        rw, rh = (w / 2 + fs * 0.7) * 1.42, (h / 2 + fs * 0.7) * 1.42
        import math, random
        random.seed(int(x) + int(y))
        _n = 40 if kind == 'dark' else 30; _amp = fs * (0.45 if kind == 'dark' else 1.0)
        pts = [(x + (rw + (random.uniform(0, _amp) if kind == 'dark' else random.uniform(0.6, 1.0) * _amp) * (1 if k % 2 else 0)) * math.cos(2 * math.pi * k / _n), y + (rh + (random.uniform(0, _amp) if kind == 'dark' else random.uniform(0.6, 1.0) * _amp) * (1 if k % 2 else 0)) * math.sin(2 * math.pi * k / _n)) for k in range(_n)]
        if kind == 'dark': d.polygon(pts, fill=0)
        else: d.polygon(pts, fill=255, outline=0); d.line(pts + [pts[0]], fill=0, width=4, joint='curve')   # ギザギザ吹き出し: 白地に黒い枠
        pc.draw_vtext(d, cols, x + w / 2, y - h / 2, f, fill=255 if kind == 'dark' else 0); print(kind, int(x - rw), int(y - rh), int(x + rw), int(y + rh))
    elif kind in ('balloon', 'oval'):
        # oval: 文字の四すみまでだ円の内側に収まる大きさ(長いセリフ用)
        rw, rh = (w / 2 + fs * 1.4, h / 2 + fs * 1.4) if kind == 'balloon' else ((w / 2 + fs * 0.6) * 1.42, (h / 2 + fs * 0.6) * 1.42)
        d.ellipse([x - rw, y - rh, x + rw, y + rh], fill=255, outline=0, width=3)
        pc.draw_vtext(d, cols, x + w / 2, y - h / 2, f); print(kind, int(x - rw), int(y - rh), int(x + rw), int(y + rh))
    else:
        pad = 14
        if kind == 'think' and os.environ.get('THINK_BALLOON') != '1':
            # 心の声(モノローグ)は、吹き出しなし。白いふちどりの太い字を、絵の上に直接置く(2026-12-06 益田さん指定)
            from PIL import ImageFilter
            fb = ImageFont.truetype(pc.FONT_B, fs); cb, wb, hb = pc.text_box_size(text, fb, per)
            lay = Image.new('L', im.size, 0); dl = ImageDraw.Draw(lay)
            pc.draw_vtext(dl, cb, x + wb + pad, y + pad, fb, fill=255)
            halo = lay.filter(ImageFilter.MaxFilter(9)); im.paste(255, (0, 0), halo); im.paste(0, (0, 0), lay); d = ImageDraw.Draw(im)
            print('think', int(x), int(y), int(x + wb + pad * 2), int(y + hb + pad * 2)); continue
        if kind == 'think':
            # 心の声: 丸い(だ円の)吹き出し(しっぽなし)
            import math
            cx, cy = x + (w + pad * 2) / 2, y + (h + pad * 2) / 2
            rw, rh = (w / 2 + fs * 0.6) * 1.38, (h / 2 + fs * 0.6) * 1.38
            per_len = math.pi * (3 * (rw + rh) - math.sqrt((3 * rw + rh) * (rw + 3 * rh)))
            n = max(10, int(per_len / (fs * 1.5))); br = fs * 0.85
            d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh], fill=255, outline=0, width=3)  # 本体は、ふつうの丸(だ円)
            # しっぽは付けない(2026-11-29 益田さん指定)。丸い(だ円の)吹き出しのみ
        else: d.rectangle([x, y, x + w + pad * 2, y + h + pad * 2], fill=255, outline=0, width=3)
        pc.draw_vtext(d, cols, x + w + pad, y + pad, f); print(kind, int(x), int(y), int(x + w + pad * 2), int(y + h + pad * 2))
# 今の原稿と同じく、まわりに白い余白(約40px)を残す
pg = Image.new('L', (1000, 1414), 255); pg.paste(im.resize((889, 1334), Image.LANCZOS), (56, 40))
_K = 889 / 1024; _dp = ImageDraw.Draw(pg)
for _x, _y, _t, _fs, _per in _AORI:
    _f = ImageFont.truetype(pc.FONT_B, max(8, int(round(_fs * _K)))); _c, _w, _h = pc.text_box_size(_t, _f, _per)
    pc.draw_vtext(_dp, _c, 56 + _x * _K + _w, 40 + _y * _K, _f)
pg.save(out)
if os.environ.get('LAYOUT_OUT'):
    import json; os.makedirs(os.environ['LAYOUT_OUT'], exist_ok=True); json.dump(dict(raw=src, items=_LAY), open(os.path.join(os.environ['LAYOUT_OUT'], os.path.basename(out) + '.json'), 'w'), ensure_ascii=False)
