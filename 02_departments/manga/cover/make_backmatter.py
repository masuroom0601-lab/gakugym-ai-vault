"""奥付(発行元・発行日)→ あとがき → 裏表紙 の3ページを作る(1000x1414)。
出力: backmatter_okuduke.png / backmatter_atogaki.png / backmatter_back.png
CAPSの紹介の事実は https://campanion.jp/ (2026-12-15時点)から。実在のSNSアカウントを新しく作ることはしない。
使い方: cd cover && python3 make_backmatter.py
"""
import numpy as np, qrcode
from PIL import Image, ImageDraw, ImageFont, ImageFilter
BLK = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
BLD = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
MED = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'
W, H = 1000, 1414
NAVY = (36, 58, 120); PINK = (214, 84, 132); INK = (60, 60, 90)
F = lambda p, s: ImageFont.truetype(p, s)

TITLE = '勇者サークルを追放されたけど、新しく入ったSNSサークルが楽し過ぎるのでそのまま幸せになります!'
ISSUER = '学生団体CAPS'
AUTHOR = 'maspica'
COMMENT = ('最後まで読んでくれて、ありがとうございます!\n'
           '「追放」されても、居場所はまたつくれる。イヅルたちを描きながら、そんな気持ちを込めました。\n'
           'CAPSには、「あとで」を言い訳にしないで、やりたいことを今やってみる仲間がたくさんいます。'
           '少しでも気になったら、のぞいてみてください。きっと、同じ熱量の人がいます。')
DATE = '2026年12月'   # 仮(益田さんに確認)
URL = 'https://campanion.jp/'

def gradient():
    a = np.zeros((H, W, 3), np.float32); t = np.linspace(0, 1, H)[:, None, None]
    a[:] = np.array([255, 244, 248]) * (1 - t) + np.array([226, 240, 255]) * t
    bg = Image.fromarray(a.astype(np.uint8)).convert('RGBA'); d = ImageDraw.Draw(bg)
    for (x, y, r) in [(80, 1300, 70), (930, 120, 60), (520, 1370, 40), (900, 760, 45), (60, 560, 38)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, 130))
    return bg

def card(bg, box, r=36, fill=(255, 255, 255, 235)):
    x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    sh = Image.new('RGBA', (w + 80, h + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 38, w + 30, h + 38), r, fill=(80, 80, 140, 60)); sh = sh.filter(ImageFilter.GaussianBlur(14))
    bg.alpha_composite(sh, (x0 - 30, y0 - 30))
    c = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(c).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=fill)
    bg.alpha_composite(c, (x0, y0))

def wrap(d, text, font, width):
    lines, cur = [], ''
    for ch in text:
        if ch == '\n': lines.append(cur); cur = ''; continue
        if d.textlength(cur + ch, font=font) > width: lines.append(cur); cur = ch
        else: cur += ch
    if cur: lines.append(cur)
    return lines

def para(d, x, y, text, font, width, fill, gap=1.65):
    for ln in wrap(d, text, font, width):
        d.text((x, y), ln, font=font, fill=fill); y += int(font.size * gap)
    return y

def ctext(d, cx, y, text, font, fill, stroke=0, sf=None):
    w = d.textlength(text, font=font); d.text((cx - w / 2, y), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=sf)

def qr(url, size):
    q = qrcode.QRCode(border=1, box_size=10); q.add_data(url); q.make()
    return q.make_image(fill_color=NAVY, back_color='white').convert('RGB').resize((size, size), Image.NEAREST)

# ============ 文章はすべて backmatter_items.json(エディタの「巻末」で直せる)。背景(カードなど)だけここで描く ============
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ITEMS = os.path.join(HERE, 'backmatter_items.json')
OFF = (12, 61)   # エディタは1024x1536の座標。完成ページ(1000x1414)を (12,61) に置いた形で表示する
SER = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'; SERB = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
GRAY = (110, 110, 140); PAPER = (250, 250, 246)
# 種類 → (フォント, 色, 中央か)
STYLE = {'txt': (MED, INK, 0), 'txth': (BLK, PINK, 0), 'txtn': (BLK, NAVY, 1), 'txtc': (BLD, INK, 1), 'ttl': (BLK, PINK, 1), 'txtg': (MED, GRAY, 0),
         'stxt': (SER, (30, 30, 30), 0), 'stxtb': (SERB, (30, 30, 30), 0)}

def bg_atogaki():
    bg = gradient()
    ImageDraw.Draw(bg)
    card(bg, (70, 200, 930, 590)); card(bg, (70, 625, 930, 1170))
    d = ImageDraw.Draw(bg); x = 110
    for _ in range(3):
        d.rounded_rectangle((x, 930, x + 250, 1050), 22, fill=(236, 243, 255)); x += 270
    bg.paste(qr(URL, 170), (730, 700))
    return bg.convert('RGB')

def bg_okuduke():
    return Image.new('RGB', (W, H), PAPER)

def draw_items(bg, items):
    d = ImageDraw.Draw(bg)
    for it in items:
        fp, col, ctr = STYLE[it['kind']]; f = F(fp, it['fs']); wid = it['per'] * it['fs']
        x = it['x'] - OFF[0]; y = it['y'] - OFF[1]
        for ln in wrap(d, it['text'].replace('¶', '\n'), f, wid + it['fs'] * 0.01):
            if it['kind'] == 'ttl': ctext(d, x, y, ln, f, (255, 255, 255), stroke=9, sf=PINK)
            elif ctr: ctext(d, x, y, ln, f, col)
            else: d.text((x, y), ln, font=f, fill=col)
            y += it['fs'] * 1.6

def default_items():
    I = lambda kind, x, y, fs, per, text: dict(kind=kind, x=x + OFF[0], y=y + OFF[1], fs=fs, per=per, text=text)
    ato = [I('ttl', 500, 70, 78, 10, 'あとがき'),
           I('txth', 110, 228, 32, 20, '作者より'),
           I('txt', 110, 285, 27, 29, COMMENT.replace('\n', '¶')),
           I('txth', 110, 653, 32, 20, '学生団体CAPSって?'),
           I('txt', 110, 710, 25, 22, '大学の枠を越えた、リアルな学生コミュニティです。就活・インターン・サークル・留学、なんでも話せる場所。参加無料・退会自由。'),
           I('txtn', 235, 944, 40, 8, '12万人+'), I('txtn', 505, 944, 40, 8, '10万人+'), I('txtn', 775, 944, 40, 8, '2万人+'),
           I('txtc', 235, 1006, 19, 14, '学生コミュニティ'), I('txtc', 505, 1006, 19, 16, 'LINEオープンチャット'), I('txtc', 775, 1006, 19, 16, 'Instagramフォロワー'),
           I('txt', 110, 1080, 22, 35, '早慶・MARCH・日東駒専・関関同立など、大学ごとのInstagramとLINEオープンチャットがあります。運営メンバーも随時募集中です。'),
           I('txtc', 815, 874, 22, 12, 'campanion.jp'),
           I('txtg', 70, 1200, 19, 45, '※本作はフィクションです。登場する人物・出来事は創作で、実在の人物・団体とは関係ありません(CAPSの紹介部分を除く)。')]
    oku = [I('stxtb', 130, 150, 36, 20, 'maspica'),
           I('stxt', 130, 200, 29, 28, '学生団体CAPS。'),
           I('stxtb', 130, 500, 31, 24, '勇者サークルを追放されたけど、¶新しく入ったSNSサークルが楽し過ぎる¶のでそのまま幸せになります!'),
           I('stxt', 130, 688, 29, 25, f'{DATE}　初版発行'),
           I('stxtb', 130, 808, 32, 20, f'著者／{AUTHOR}'), I('stxtb', 130, 870, 32, 20, f'発行／{ISSUER}'),
           I('stxt', 130, 932, 24, 30, URL),
           I('stxt', 130, 1032, 20, 38, '本書の無断複製(コピー、スキャン、デジタル化等)並びに¶無断複製物の譲渡及び配信は、著作権法上での例外を除き禁じられています。'),
           I('stxtb', 130, 1120, 20, 20, '●お問い合わせ'),
           I('stxt', 130, 1154, 20, 45, f'{URL}(「その他のお問い合わせ」へお進みください)¶※内容によっては、お答えできない場合があります。¶※Japanese text only'),
           I('stxt', 130, 1270, 20, 40, '©maspica / 学生団体CAPS 2026')]
    return {'01': ato, '02': oku}

def load_items():
    if not os.path.exists(ITEMS): json.dump(default_items(), open(ITEMS, 'w'), ensure_ascii=False, indent=1)
    return json.load(open(ITEMS))

# ---------- 裏表紙: 絵・タイトル・CAPSの文字はなし。やわらかいグラデーションだけ ----------
L_ = ['0001101','0011001','0010011','0111101','0100011','0110001','0101111','0111011','0110111','0001011']
G_ = ['0100111','0110011','0011011','0100001','0011101','0111001','0000101','0010001','0001001','0010111']
R_ = [''.join('1' if c == '0' else '0' for c in p) for p in L_]
PAR = ['LLLLLL','LLGLGG','LLGGLG','LLGGGL','LGLLGG','LGGLLG','LGGGLL','LGLGLG','LGLGGL','LGGLGL']
def ean_check(d12): return str((10 - sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(d12)) % 10) % 10)
def ean13(code, w=3, h=150, guard=30, font_px=26):
    """EAN-13(書籍JAN)のバーコード画像。数字つき(ダミー番号。読み取っても何にもならない)"""
    pat = '101' + ''.join((L_ if t == 'L' else G_)[int(c)] for c, t in zip(code[1:7], PAR[int(code[0])])) + '01010' + ''.join(R_[int(c)] for c in code[7:]) + '101'
    pad = 9 * w; im = Image.new('RGB', (len(pat) * w + pad * 2, h + font_px + 8), 'white'); d = ImageDraw.Draw(im)
    for i, b in enumerate(pat):
        if b == '1':
            x = pad + i * w; ext = i < 3 or 45 <= i < 50 or i >= 92
            d.rectangle((x, 0, x + w - 1, h + (guard // 2 if ext else 0) - (0 if ext else 0)), fill='black')
    f = ImageFont.truetype(MED, font_px)
    d.text((pad - 8 * w // 2 - 4, h + 4), code[0], font=f, fill='black', anchor='ma')
    d.text((pad + 3 * w + 21 * w, h + 4), code[1:7], font=f, fill='black', anchor='ma')
    d.text((pad + 50 * w + 21 * w, h + 4), code[7:], font=f, fill='black', anchor='ma')
    return im

def back():
    bg = gradient(); d = ImageDraw.Draw(bg)
    d.rounded_rectangle((60, 60, W - 60, H - 60), 40, outline=(255, 255, 255, 200), width=6)
    # 商業本の裏表紙ふう: 右下に日本図書コード・ISBN・書籍JANの2段バーコード(すべてダミー)
    isbn12 = '978499999999'; isbn = isbn12 + ean_check(isbn12)
    c2 = '192' + '0079' + '00000'; c2 = c2 + ean_check(c2)   # 図書分類0079(コミック)・価格欄は0円
    bx, by = W - 60 - 40 - 440, H - 60 - 40
    box = Image.new('RGB', (440, 395), 'white'); bd = ImageDraw.Draw(box)
    t = ImageFont.truetype(MED, 25)
    bd.text((20, 14), 'ISBN978-4-99999-999-%s' % isbn[-1], font=t, fill='black')
    bd.text((20, 46), 'C0079  \u00a50E', font=t, fill='black')
    b1 = ean13(isbn, w=4, h=110, font_px=22)
    box.paste(b1.resize((400, int(b1.height * 400 / b1.width))), (20, 82))
    b2 = ean13(c2, w=4, h=110, font_px=22)
    box.paste(b2.resize((400, int(b2.height * 400 / b2.width))), (20, 82 + int(b1.height * 400 / b1.width) + 14))
    bg.paste(box, (bx, by - 395)); return bg.convert('RGB')

def editor_data():
    """エディタ用: 背景(文字なし)を1024x1536の中に置いた画像と、文章の位置データ(layout_editor/layout_ep9.json)"""
    ed = os.path.join(HERE, '..', 'gpt_redraw', 'layout_editor'); out = {}
    items = load_items()
    for pg, bg in (('01', bg_atogaki()), ('02', bg_okuduke())):
        cv = Image.new('RGB', (1024, 1536), (236, 236, 240)); cv.paste(bg, OFF)
        cv.resize((480, 720)).save(os.path.join(ed, 'img', 'e9_p%s.jpg' % pg), quality=70)
        out[pg] = dict(ep='9', page=pg, img='img/e9_p%s.jpg' % pg, screens=[],
                       items=[dict(i=n, kind=it['kind'], x=it['x'], y=it['y'], fs=it['fs'], per=it['per'], text=it['text'], cols=[], w=0, h=0) for n, it in enumerate(items[pg])])
    json.dump(out, open(os.path.join(ed, 'layout_ep9.json'), 'w'), ensure_ascii=False)

if __name__ == '__main__':
    items = load_items()
    a = bg_atogaki(); draw_items(a, items['01']); a.save(os.path.join(HERE, 'backmatter_atogaki.png'))
    o = bg_okuduke(); draw_items(o, items['02']); o.save(os.path.join(HERE, 'backmatter_okuduke.png'))
    back().save(os.path.join(HERE, 'backmatter_back.png'))
    editor_data(); print('ok')
