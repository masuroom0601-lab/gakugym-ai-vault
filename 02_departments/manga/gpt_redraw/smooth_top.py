"""指定範囲だけ網点をなめらかにする。使い方: python3 smooth_top.py 画像.png 高さ [ぼかし=1.1]"""
import sys
from PIL import Image, ImageFilter
f=sys.argv[1]; h=int(sys.argv[2]); s=float(sys.argv[3]) if len(sys.argv)>3 else 1.1
a=Image.open(f).convert('L')
t=a.crop((0,0,a.width,h)).filter(ImageFilter.GaussianBlur(s)).filter(ImageFilter.UnsharpMask(1.5,110,4))
a.paste(t,(0,0)); a.save(f)
