"""D助のサングラスのレンズを濃く塗る(目が透けるのを防ぐ)。
使い方: python3 darken_lens.py 元.png 出力.png cx,cy,rx,ry[,角度] ...  (座標は1024x1536の元画像)
レンズ内を暗いグレーで塗り、左上に小さな反射の白線を残す。"""
import sys, math
from PIL import Image, ImageDraw, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
for spec in sys.argv[3:]:
    v = [float(t) for t in spec.split(',')]
    cx, cy, rx, ry = v[:4]
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).ellipse((cx-rx, cy-ry, cx+rx, cy+ry), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.2))
    dark = Image.new('RGB', im.size, (28, 28, 30))
    im = Image.composite(dark, im, m)
    d = ImageDraw.Draw(im)
    # 反射(左上の短い白い弧)
    d.arc((cx-rx*0.7, cy-ry*0.7, cx+rx*0.1, cy+ry*0.1), 200, 255, fill=(235, 235, 235), width=max(2, int(rx/9)))
im.save(dst)
