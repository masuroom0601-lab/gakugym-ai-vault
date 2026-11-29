"""仕上げ済みページの、横長コマを縦線で左右に分ける(白い溝+左右の枠線)。
使い方: python3 split_panel.py ページ.png x y0 y1  (x=溝の中心、y0..y1=コマの上端と下端。座標は1000x1414の原稿)"""
import sys
from PIL import Image, ImageDraw
p,x,y0,y1=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])
im=Image.open(p).convert('L'); d=ImageDraw.Draw(im)
d.rectangle([x-7,y0,x+7,y1],fill=255); d.rectangle([x-7,y0,x-5,y1],fill=0); d.rectangle([x+5,y0,x+7,y1],fill=0)
im.save(p)
