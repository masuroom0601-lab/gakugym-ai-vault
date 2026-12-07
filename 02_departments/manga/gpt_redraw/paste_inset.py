"""仕上げ済みページ(1000x1414)の指定位置に、小コマ画像を貼る。使い方: paste_inset.py ページ.png 小コマ画像 x0 y0 x1 y1"""
import sys
from PIL import Image
p,src=sys.argv[1:3]; x0,y0,x1,y1=map(int,sys.argv[3:7])
f=Image.open(p).convert('L'); s=Image.open(src).convert('L').resize((x1-x0,y1-y0),Image.LANCZOS)
f.paste(s,(x0,y0)); f.save(p)
