"""仕上げ済みのページ(1000x1414)に、効果音(sfx)だけを重ねる。座標は、元の絵(1024x1536)の座標。
使い方: python3 mark_only.py ページ.png 'sfx|x|y|文字|大きさ|1列の文字数' ..."""
import sys
sys.path.insert(0, sys.path[0] + '/../tools')
import page_compose as pc
from PIL import Image, ImageDraw, ImageFont, ImageFilter
page = sys.argv[1]
im = Image.open(page).convert('L')
k = 889 / 1024
for it in sys.argv[2:]:
    p = it.split('|'); x, y, text = float(p[1]), float(p[2]), p[3]; fs = int(p[4]); per = int(p[5])
    X, Y = x * k + 56, y * k + 40; F = max(10, int(fs * k))
    f = ImageFont.truetype(pc.FONT_B, F); cols = pc.vcols(text, per)
    lay = Image.new('L', im.size, 0); dl = ImageDraw.Draw(lay)
    pc.draw_vtext(dl, cols, X, Y, f, fill=255)
    halo = lay.filter(ImageFilter.MaxFilter(9)); im.paste(255, (0, 0), halo); im.paste(0, (0, 0), lay)
im.save(page)
