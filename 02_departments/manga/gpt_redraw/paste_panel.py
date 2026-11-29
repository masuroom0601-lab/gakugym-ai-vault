"""仕上げ済みページの一部のコマを、別の仕上げ済み画像(ChatGPTで直してもらったもの)で置き換える。
使い方: python3 paste_panel.py 仕上げ済みページ.png 置き換え元の画像 x0 y0 x1 y1  (座標は1000x1414の原稿の上)"""
import sys
from PIL import Image
page,src=sys.argv[1],sys.argv[2]; box=tuple(map(int,sys.argv[3:7]))
f=Image.open(page).convert('L'); e=Image.open(src).convert('L').resize((1000,1414),Image.LANCZOS)
f.paste(e.crop(box),box[:2]); f.save(page)
