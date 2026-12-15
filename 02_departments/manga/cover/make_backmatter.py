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

# ---------- 奥付(書籍風: 著者プロフィール + 書誌情報) ----------
SER = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc'
SERB = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
PROFILE = ('maspica(ますぴか)\n学生団体CAPS。\n\n'
           'CAPSの活動を、まんがで伝えたいと思い、本作を描く。')  # 仮: 益田さんに確認
def okuduke():
    bg = Image.new('RGB', (W, H), (250, 250, 246)); d = ImageDraw.Draw(bg)
    ink = (30, 30, 30); x = 130
    f, fb = F(SER, 29), F(SERB, 31)
    y = 150
    d.text((x, y), 'maspica', font=F(SERB, 36), fill=ink); y += 50
    for ln in ['学生団体CAPS。', '', 'CAPSの活動を、まんがで伝えたいと思い、本作を描く。']:
        d.text((x, y), ln, font=f, fill=ink); y += 46
    y = 500
    for ln in ['勇者サークルを追放されたけど、', '新しく入ったSNSサークルが楽し過ぎる', 'のでそのまま幸せになります!']:
        d.text((x, y), ln, font=F(SERB, 31), fill=ink); y += 46
    y += 50
    d.text((x, y), f'{DATE}　初版発行', font=f, fill=ink); y += 120
    for k, v in (('著者', AUTHOR), ('発行', ISSUER)):
        d.text((x, y), f'{k}／{v}', font=F(SERB, 32), fill=ink); y += 62
    d.text((x, y), URL.replace('https://', 'https://'), font=F(SER, 24), fill=ink); y += 100
    fs = F(SER, 20)
    for ln in ['本書の無断複製(コピー、スキャン、デジタル化等)並びに', '無断複製物の譲渡及び配信は、著作権法上での例外を除き禁じられています。']:
        d.text((x, y), ln, font=fs, fill=ink); y += 32
    y += 24
    d.text((x, y), '●お問い合わせ', font=F(SERB, 20), fill=ink); y += 34
    d.text((x, y), f'{URL}(「その他のお問い合わせ」へお進みください)', font=fs, fill=ink); y += 32
    d.text((x, y), '※内容によっては、お答えできない場合があります。', font=fs, fill=ink); y += 32
    d.text((x, y), '※Japanese text only', font=fs, fill=ink); y += 60
    d.text((x, y), '©maspica / 学生団体CAPS 2026', font=fs, fill=ink)
    return bg

# ---------- あとがき ----------
COMMENT = ('最後まで読んでくれて、ありがとうございます!\n'
           '「追放」されても、居場所はまたつくれる。イヅルたちを描きながら、そんな気持ちを込めました。\n'
           'CAPSには、「あとで」を言い訳にしないで、やりたいことを今やってみる仲間がたくさんいます。'
           '少しでも気になったら、のぞいてみてください。きっと、同じ熱量の人がいます。')
def atogaki():
    bg = gradient(); d = ImageDraw.Draw(bg)
    # 見出し
    d = ImageDraw.Draw(bg)
    ctext(d, 500, 70, 'あとがき', F(BLK, 78), (255, 255, 255), stroke=9, sf=PINK)
    # 作者コメント
    card(bg, (70, 200, 930, 590)); d = ImageDraw.Draw(bg)
    d.text((110, 228), '作者より', font=F(BLK, 32), fill=PINK)
    para(d, 110, 285, COMMENT, F(MED, 27), 780, INK, 1.62)
    # CAPS紹介
    card(bg, (70, 625, 930, 1170)); d = ImageDraw.Draw(bg)
    d.text((110, 653), '学生団体CAPSって?', font=F(BLK, 32), fill=PINK)
    y = para(d, 110, 710, '大学の枠を越えた、リアルな学生コミュニティです。就活・インターン・サークル・留学、なんでも話せる場所。参加無料・退会自由。', F(MED, 25), 560, INK, 1.6)
    stats = [('12万人+', '学生コミュニティ'), ('10万人+', 'LINEオープンチャット'), ('2万人+', 'Instagramフォロワー')]
    x = 110; y2 = 930
    for n, l in stats:
        d.rounded_rectangle((x, y2, x + 250, y2 + 120), 22, fill=(236, 243, 255))
        ctext(d, x + 125, y2 + 14, n, F(BLK, 40), NAVY); ctext(d, x + 125, y2 + 76, l, F(BLD, 19), INK); x += 270
    para(d, 110, y2 + 150, '早慶・MARCH・日東駒専・関関同立など、大学ごとのInstagramとLINEオープンチャットがあります。運営メンバーも随時募集中です。', F(MED, 22), 780, INK, 1.55)
    q = qr(URL, 170); bg.paste(q, (730, 700))
    ctext(d, 815, 874, 'campanion.jp', F(BLD, 22), INK)
    # 注意書き
    para(d, 70, 1200, '※本作はフィクションです。登場する人物・出来事は創作で、実在の人物・団体とは関係ありません(CAPSの紹介部分を除く)。', F(MED, 19), 860, (110, 110, 140), 1.5)
    return bg.convert('RGB')

# ---------- 裏表紙 ----------
def back():
    base = Image.open('cover_v3_noText.png').convert('RGB').resize((W, H), Image.LANCZOS)
    bg = base.filter(ImageFilter.GaussianBlur(5)).convert('RGBA')
    veil = Image.new('RGBA', (W, H), (255, 255, 255, 120)); bg.alpha_composite(veil)
    d = ImageDraw.Draw(bg)
    # あおり
    ctext(d, 500, 90, '追放された先に、', F(BLK, 64), (255, 255, 255), stroke=8, sf=NAVY)
    ctext(d, 500, 175, 'もっと楽しい居場所があった。', F(BLK, 64), (255, 255, 255), stroke=8, sf=NAVY)
    # 絵(表紙の人物を切り抜き表示)
    pic = base.crop((60, 390, 996, 1330)).resize((760, 763), Image.LANCZOS)
    card(bg, (110, 290, 890, 1080), r=30, fill=(255, 255, 255, 255))
    bg.paste(pic.convert('RGBA'), (120, 303))
    d = ImageDraw.Draw(bg)
    # 帯
    d.rectangle((0, 1250, W, 1414), fill=(32, 52, 112, 255)); d.rectangle((0, 1244, W, 1252), fill=(240, 190, 70, 255))
    ctext(d, 500, 1272, 'ついでに強いガクチカも作ります', F(BLK, 46), (255, 255, 255))
    ctext(d, 500, 1344, f'{AUTHOR} ／ {ISSUER}', F(BLD, 28), (230, 235, 255))
    # 紹介ひとこと
    card(bg, (140, 1100, 860, 1225), r=26); d = ImageDraw.Draw(bg)
    ctext(d, 500, 1112, 'やりたいことは、やった方がいい。', F(BLK, 40), NAVY)
    ctext(d, 500, 1168, '12万人の学生コミュニティ「CAPS」　campanion.jp', F(BLD, 26), INK)
    return bg.convert('RGB')

if __name__ == '__main__':
    okuduke().save('backmatter_okuduke.png'); atogaki().save('backmatter_atogaki.png'); back().save('backmatter_back.png')
    print('ok')
