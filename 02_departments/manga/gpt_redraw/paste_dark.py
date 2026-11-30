"""暗いコマだけ、別に焼いた暗い版に差し替える。
使い方: python3 paste_dark.py 仕上げ.png 暗い版.png コマの上端(元画像1536高さの座標)"""
import sys
from PIL import Image
a=Image.open(sys.argv[1]).convert('RGB'); b=Image.open(sys.argv[2]).convert('RGB')
y=int(int(sys.argv[3])*a.height/1536)+6
a.paste(b.crop((0,y,a.width,a.height)),(0,y)); a.save(sys.argv[1])
