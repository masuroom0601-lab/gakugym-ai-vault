"""5話1ページ1コマ目: 手前のセーター(顔つき)の顔の輪郭を描き足す。白い服に白い顔で、輪郭が無かったため"""
from PIL import Image, ImageDraw
import math, random
im = Image.open('ep05_p01_final.png').convert('L'); S = 4
big = Image.new('L', (im.width*S, 480*S), 255); d = ImageDraw.Draw(big)
cx, cy, rx, ry = 326, 452, 92, 52
random.seed(3); pts = []
for i in range(0, 181):
    a = math.radians(180 + i)   # 上半分の弧(コマの下端で切れる)
    w = 1 + 0.012*math.sin(i/9.0) + random.uniform(-0.004, 0.004)
    pts.append(((cx + rx*w*math.cos(a))*S, (cy + ry*w*math.sin(a))*S))
# 両脇は下に向かって少しすぼめて、コマの下端まで伸ばす
pts = [(cx-rx-2)*S and ((cx-rx+4)*S, 470*S)] + [(((cx-rx)*S), cy*S)] + pts[1:-1] + [((cx+rx)*S, cy*S), ((cx+rx-4)*S, 470*S)]
d.line(pts, fill=0, width=int(2.6*S), joint='curve')
small = big.resize((im.width, 480), Image.LANCZOS)
a = im.crop((0,0,im.width,480)); 
from PIL import ImageChops
im.paste(ImageChops.darker(a, small), (0,0)); im.save('ep05_p01_final.png')
