"""仕上げ済み(網点・文字入り)の別画像の1コマ目を、現在の原稿ページの1コマ目に、そのまま貼る。
使い方: python3 paste_finished_top.py 対象ページ.png 取り込み元.png sx0 sy0 sx1 sy1 dx0 dy0 dx1 dy1(元の枠の外側→対象の枠の外側)"""
import sys
from PIL import Image
t,s=sys.argv[1],sys.argv[2]; sx0,sy0,sx1,sy1,dx0,dy0,dx1,dy1=map(int,sys.argv[3:11])
a=Image.open(t).convert('L'); b=Image.open(s).convert('L')
a.paste(255,(dx0-4,dy0-4,dx1+5,dy1+14))
a.paste(b.crop((sx0,sy0,sx1+1,sy1+1)).resize((dx1-dx0+1,dy1-dy0+1),Image.LANCZOS),(dx0,dy0)); a.save(t)
