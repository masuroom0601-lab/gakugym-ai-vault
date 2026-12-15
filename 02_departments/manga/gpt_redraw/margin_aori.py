"""アオリ文を、コマの枠の外(ページ右の余白)に縦書きで入れる。
使い方: python3 margin_aori.py 画像.png 'アオリ文' [下端のy=1370] [文字サイズ=27]
ページ(1000x1414)の右余白(コマ枠の外)に、下端そろえで置く。英字は全角にして縦に積む"""
import sys, unicodedata
from PIL import Image, ImageDraw, ImageFont
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
src, text = sys.argv[1], sys.argv[2]
yb = int(sys.argv[3]) if len(sys.argv) > 3 else 1370
fs = int(sys.argv[4]) if len(sys.argv) > 4 else 27
im = Image.open(src).convert('RGB'); d = ImageDraw.Draw(im)
f = ImageFont.truetype(FONT, fs)
text = unicodedata.normalize('NFKC', text)
t = ''.join(chr(ord(c) + 0xFEE0) if 'A' <= c <= 'Z' else c for c in text)
cx = 968; y = yb - len(t) * (fs + 2)
for c in t:
    if c in 'ー…':
        g = Image.new('L', (fs * 2, fs * 2), 255); ImageDraw.Draw(g).text((fs // 2, fs // 2), c, font=f, fill=0)
        g = g.rotate(-90); im.paste(0, (int(cx - fs), int(y - fs // 2 + fs / 2)), Image.eval(g, lambda v: 255 - v))
    else:
        w = d.textlength(c, font=f); d.text((cx - w / 2, y), c, font=f, fill=0)
    y += fs + 2
im.save(src)
