"""2巻 第8話冒頭のダイジェスト(1巻のコマの切り抜き。文字なし=文字は益田さんがエディタで入れる)を作る
元絵は gpt_redraw の文字を入れる前の絵(raw)を、1024x1536の1ページに組み、他のページと同じ網点の仕上げ(finish_page.py)をかける。
出力: vol2/ep08/digest_p1〜p3.png (1000x1414)。ページ1の2コマ目はスマホの画面(グループLINEの退会通知)をはめこむ
"""
import os, subprocess, numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); GR = os.path.join(HERE, '..', 'gpt_redraw')
W, H = 1024, 1536; G = 16; B = 5
def src(f, box): return Image.open(os.path.join(GR, f)).convert('L').crop(box)
S = {  # id: (raw, box(x0,y0,x1,y1))
 'oust':   ('ep01_p06_raw_v3_izuruhair.png', (0, 1145, 1024, 1536)),   # 追放: 勇者サークルの4人とイヅルの背中
 'leave':  ('ep01_p09_raw.png', (0, 1195, 1024, 1536)),                # 勇者サークルのグループLINEを退会した画面
 'trap':   ('ep01_p12_raw.png', (8, 8, 1016, 593)),                    # 椎菜が絡まれる
 'glare':  ('ep01_p15_raw.png', (0, 462, 1024, 691)),                  # チンピラをにらむイヅル(ハッタリ)
 'hand':   ('ep01_p18_gpt_raw.png', (15, 511, 1011, 1518)),            # 手を取る
 'bench':  ('ep01_p20_raw.png', (0, 0, 1024, 497)),                    # 椎菜の笑顔(ベンチ)
 'welcome':('ep01_p32_raw.png', (0, 325, 1024, 1070)),                 # ようこそCAPSへ
 'kids':   ('ep04_p10_raw.png', (8, 293, 1018, 683)),                  # 理科実験教室(子どもたち)
 'crowd':  ('ep04_p12_raw.png', (10, 1088, 1017, 1516)),               # フェス(観客)
 'cheer':  ('ep04_p15_raw.png', (2, 859, 1024, 1536)),                 # 次の"想像"へ(みんなで手を上げる)
 'hifive': ('ep07_new_p09_raw.webp', (8, 7, 1048, 451)),               # 模擬面接のあとのハイタッチ
 'shiro':  ('ep07_p09_raw.png', (11, 8, 1014, 594)),                   # シロの激怒
 'four':   ('ep07_p10_raw.webp', (12, 1038, 1013, 1522)),              # うなだれる勇者サークル
 'thanks': ('ep07_new_p22_raw.webp', (6, 0, 918, 244)),                # 「ありがとう、残ってくれて」の椎菜とイヅル
 'near':   ('ep07_new_p22_raw.webp', (6, 257, 918, 476)),              # 手を近づける
 'party':  ('ep07_p20_raw_v12.png', (12, 1031, 1014, 1510)),           # 祝福(みんなで)
}
# ページ: 行のリスト。行=(高さの重み, [(パネルid, 幅の重み, 注目位置(fx,fy)) ...])
PAGES = {
 1: [(30, [('oust', 1, (.5, .5))]), (26, [('leave', 1, (.5, .5))]),
     (30, [('trap', 1, (.5, .4)), ('glare', 1, (.5, .5))]), (36, [('hand', 1, (.5, .4)), ('bench', 1, (.75, .3))])],
 2: [(60, [('welcome', 1, (.5, .5))]),
     (26, [('kids', 1, (.5, .5)), ('crowd', 1, (.5, .6))]), (30, [('cheer', 1, (.5, .4))])],
 3: [(32, [('hifive', 1, (.5, .4))]), (22, [('shiro', 1, (.5, .3)), ('four', 1.7, (.5, .5))]),
     (28, [('thanks', 1, (.5, .4)), ('near', 1, (.5, .5))]), (42, [('party', 1, (.5, .5))])],
}
def cover(im, w, h, fx, fy):
    s = max(w / im.width, h / im.height); im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x = round((im.width - w) * fx); y = round((im.height - h) * fy); return im.crop((x, y, x + w, y + h)), s, x, y
def page(rows, tf):
    pg = Image.new('L', (W, H), 255); d = ImageDraw.Draw(pg)
    tot_h = H - G * (len(rows) - 1); sw = sum(r[0] for r in rows); y = 0
    for k, (wt, cells) in enumerate(rows):
        h = round(tot_h * wt / sw) if k < len(rows) - 1 else H - y
        cw = W - G * (len(cells) - 1); sc = sum(c[1] for c in cells); x = 0
        for j, (pid, cwt, (fx, fy)) in enumerate(cells):
            w = round(cw * cwt / sc) if j < len(cells) - 1 else W - x
            f, box = S[pid]; im, s, cx, cy = cover(src(f, box), w, h, fx, fy); pg.paste(im, (x, y))
            tf[pid] = (s, x - cx, y - cy, box)  # 元の絵(rawの座標)→組んだページの座標: p' = s*(p - box原点) + (x-cx, y-cy)
            d.rectangle((x, y, x + w - 1, y + h - 1), outline=0, width=B); x += w + G
        y += h + G
    return pg
if __name__ == '__main__':
    env = dict(os.environ, GAMMA='0.6', BLACK='60')
    for n, rows in PAGES.items():
        tf = {}; pg = page(rows, tf); raw = os.path.join(HERE, 'ep08', f'_digest_p{n}_raw.png'); out = os.path.join(HERE, 'ep08', f'digest_p{n}.png'); pg.save(raw)
        import json; sf = os.path.join(HERE, 'ep08_items.json'); items = (json.load(open(sf)) if os.path.exists(sf) else {}).get(str(n + 1), [])   # エディタで入れた文字(ページ番号=n+1)
        if os.environ.get('EP08_LAYOUT_DIR'): env = dict(env, LAYOUT_OUT=os.environ['EP08_LAYOUT_DIR'])
        import shutil; shutil.copy(raw, os.path.join(HERE, 'ep08', 'raw', f'd{n + 1:02d}_raw.png'))
        subprocess.run(['python3', 'finish_page.py', raw, out] + items, cwd=GR, env=env, check=True, stdout=subprocess.DEVNULL)
        if 'leave' in tf:  # スマホの画面をはめこむ(元の絵の四隅 370,1210 / 572,1176 / 652,1534 / 434,1534 を、組んだページの座標へ)
            s, ox, oy, box = tf['leave']
            q = [(370, 1210), (572, 1176), (652, 1534), (434, 1534)]; q = [(s * (a - box[0]) + ox, s * (b - box[1]) + oy) for a, b in q]
            # 画面の下側は元の絵のページの端で切れていたので、コマの下端にそろえる
            ybot = max(v[1] for v in q); xs = [v[0] for v in q]
            e = dict(env, QUAD=','.join('%.1f' % v for p in q for v in p))
            x0, y0, x1, y1 = int(min(xs)) - 40, int(min(v[1] for v in q)) - 40, int(max(xs)) + 40, min(H - 1, int(ybot) + 5)
            subprocess.run(['python3', 'phone_screen.py', raw, out, str(x0), str(y0), str(x1), str(y1), 'leave'], cwd=GR, env=e, check=True)
    print('ok')
    for n in PAGES: os.remove(os.path.join(HERE, 'ep08', f'_digest_p{n}_raw.png'))
