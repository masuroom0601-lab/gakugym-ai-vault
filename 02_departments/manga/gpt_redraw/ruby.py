"""仕上げ済みページ(1000x1414)に、縦書きのルビを貼る。使い方: python3 ruby.py 画像.png x y 文字 大きさ  (x=列の中心, y=先頭の上端。ページ座標)"""
import sys; sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
f,x,y,t,fs=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4],int(sys.argv[5])
im=Image.open(f).convert('L'); d=ImageDraw.Draw(im); F=ImageFont.truetype(pc.FONT_B,fs)
for i,c in enumerate(t): d.text((x,y+i*fs*1.02),c,font=F,fill=0,anchor='mt')
im.save(f)
