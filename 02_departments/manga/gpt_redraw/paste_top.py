"""仕上げ済みページの1コマ目(上の段)だけを、別の仕上げ済みページのものに差し替える。
使い方: python3 paste_top.py 対象ページ.png 取り込み元ページ.png y_start y_end(取り込み元の範囲) white_to(対象側で白く消す下端)"""
import sys
from PIL import Image
t,s,y0,y1,wt=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5])
a=Image.open(t).convert('L'); b=Image.open(s).convert('L')
a.paste(255,(0,y1,a.size[0],wt)); a.paste(b.crop((0,y0,b.size[0],y1)),(0,y0)); a.save(t)
