"""仕上げた原稿の一部分(帯)を、別に仕上げた版で差し替える。使い方: python3 paste_band.py 原稿.png 帯版.png y0 y1 (仕上げ後の座標)"""
import sys
from PIL import Image
a=Image.open(sys.argv[1]).convert('L'); b=Image.open(sys.argv[2]).convert('L'); y0,y1=int(sys.argv[3]),int(sys.argv[4])
a.paste(b.crop((0,y0,a.width,y1)),(0,y0)); a.save(sys.argv[1])
