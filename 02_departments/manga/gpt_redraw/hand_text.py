"""仕上げた原稿に、ノートの罫線に沿った手書き風の文字を貼る(元の絵1024x1536の座標)。
使い方: python3 hand_text.py 仕上げ.png 'x|y|角度(度。右上がりは正)|文字|大きさ|濃さ(0黒〜255白)' ...   x,yは文字の左端の中央。¶で改行"""
import sys
sys.path.insert(0, '../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
fin = sys.argv[1]; page = Image.open(fin).convert('L'); k = 889 / 1024
for s in sys.argv[2:]:
    x, y, ang, t, fs, g = s.split('|'); fs = int(int(fs) * k); f = ImageFont.truetype(pc.FONT_B, fs)
    lines = t.split('¶'); W = max(int(f.getlength(l)) for l in lines) + 20; H = int(fs * 1.4 * len(lines)) + 20
    c = Image.new('L', (W, H), 255); d = ImageDraw.Draw(c)
    for i, l in enumerate(lines): d.text((10, 10 + i * fs * 1.35), l, font=f, fill=int(g))
    r = c.rotate(float(ang), expand=True, fillcolor=255, resample=Image.BICUBIC)
    px, py = 56 + float(x) * k, 40 + float(y) * k
    pos = (int(px - 10), int(py - r.height / 2))
    reg = page.crop((pos[0], pos[1], pos[0] + r.width, pos[1] + r.height))
    from PIL import ImageChops
    page.paste(ImageChops.darker(reg, r), pos)
page.save(fin)
