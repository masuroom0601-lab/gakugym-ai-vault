"""2巻 第8話冒頭のダイジェスト(1巻のコマの切り抜き。文字なし=文字は益田さんがエディタで入れる)を作る
元絵は gpt_redraw の文字を入れる前の絵(raw)。出力: vol2/ep08/digest_p1〜p3.png (1000x1414)
"""
import os
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); GR = os.path.join(HERE, '..', 'gpt_redraw')
W, H = 1000, 1414; X0, Y0, X1, Y1 = 56, 40, 945, 1374; G = 14; B = 4
def src(f, box): return Image.open(os.path.join(GR, f)).convert('L').crop(box)
S = {  # id: (raw, box(x0,y0,x1,y1))
 'oust':   ('ep01_p06_raw_v3_izuruhair.png', (0, 1145, 1024, 1536)),   # 追放: 勇者サークルの4人とイヅルの背中
 'keys':   ('ep01_p08_raw.png', (0, 330, 1024, 970)),                  # 鍵を渡す
 'trap':   ('ep01_p12_raw.png', (8, 8, 1016, 593)),                    # 椎菜が絡まれる
 'phone':  ('ep01_p13_raw.png', (0, 1108, 1024, 1536)),                # スマホを構えるイヅルの目(ハッタリ)
 'hand':   ('ep01_p18_gpt_raw.png', (15, 511, 1011, 1518)),            # 手を取る
 'bench':  ('ep01_p20_raw.png', (0, 0, 1024, 497)),                    # 椎菜の笑顔(ベンチ)
 'run':    ('ep01_p24_raw.png', (0, 0, 1024, 1010)),                   # 部室へ走る二人
 'sweater':('ep01_p26_raw.png', (0, 450, 1024, 990)),                  # セーターさん
 'welcome':('ep01_p32_raw.png', (0, 325, 1024, 1070)),                 # ようこそCAPSへ
 'kids':   ('ep04_p10_raw.png', (8, 293, 1018, 683)),                  # 理科実験教室(子どもたち)
 'crowd':  ('ep04_p12_raw.png', (10, 1088, 1017, 1516)),               # フェス(観客)
 'cheer':  ('ep04_p15_raw.png', (2, 859, 1024, 1536)),                 # 次の"想像"へ(みんなで手を上げる)
 'hifive': ('ep07_new_p09_raw.webp', (8, 7, 1048, 451)),               # 模擬面接のあとのハイタッチ
 'shiro':  ('ep07_p09_raw.png', (11, 8, 1014, 594)),                   # シロの激怒
 'four':   ('ep07_p10_raw.webp', (12, 1038, 1013, 1522)),              # うなだれる勇者サークル(※要確認)
 'smile':  ('ep07_p19_raw.webp', (13, 1126, 1011, 1524)),              # 椎菜の笑顔
 'holds':  ('ep07_new_p22_raw.webp', (7, 648, 918, 850)),             # 手を繋ぐ
 'party':  ('ep07_p20_raw_v12.png', (12, 1031, 1014, 1510)),           # 祝福(みんなで)
}
# ページ: 行のリスト。行=(高さの重み, [(パネルid, 幅の重み, 注目位置(fx,fy)) ...])
PAGES = {
 1: [(30, [('oust', 1, (.5, .5))]), (26, [('keys', 1, (.5, .5))]),
     (30, [('trap', 1, (.5, .4)), ('phone', 1, (.5, .5))]), (36, [('hand', 1, (.5, .4)), ('bench', 1, (.75, .3))])],
 2: [(40, [('run', 1, (.5, .5)), ('sweater', 1, (.5, .5))]), (34, [('welcome', 1, (.5, .5))]),
     (26, [('kids', 1, (.5, .5)), ('crowd', 1, (.5, .6))]), (30, [('cheer', 1, (.5, .4))])],
 3: [(32, [('hifive', 1, (.5, .4))]), (28, [('shiro', 1, (.5, .3)), ('four', 1.7, (.5, .5))]),
     (22, [('smile', 1, (.7, .4)), ('holds', 1, (.5, .5))]), (42, [('party', 1, (.5, .5))])],
}
def cover(im, w, h, fx, fy):
    s = max(w / im.width, h / im.height); im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x = round((im.width - w) * fx); y = round((im.height - h) * fy); return im.crop((x, y, x + w, y + h))
def page(rows):
    pg = Image.new('L', (W, H), 255); d = ImageDraw.Draw(pg)
    tot_h = Y1 - Y0 - G * (len(rows) - 1); sw = sum(r[0] for r in rows); y = Y0
    for k, (wt, cells) in enumerate(rows):
        h = round(tot_h * wt / sw) if k < len(rows) - 1 else Y1 - y
        cw = X1 - X0 - G * (len(cells) - 1); sc = sum(c[1] for c in cells); x = X0
        for j, (pid, cwt, (fx, fy)) in enumerate(cells):
            w = round(cw * cwt / sc) if j < len(cells) - 1 else X1 - x
            im = cover(src(*S[pid]), w, h, fx, fy); pg.paste(im, (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=0, width=B); x += w + G
        y += h + G
    return pg
if __name__ == '__main__':
    for n, rows in PAGES.items(): page(rows).save(os.path.join(HERE, 'ep08', f'digest_p{n}.png'))
    print('ok')
