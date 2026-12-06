"""指定した範囲(仕上げ後の原稿の座標)だけ、網点をなめらかにする。使い方: python3 smooth_region.py 画像.png x0 y0 x1 y1 [ぼかし=1.1]"""
import sys
from PIL import Image, ImageFilter
f=sys.argv[1]; x0,y0,x1,y1=map(int,sys.argv[2:6]); s=float(sys.argv[6]) if len(sys.argv)>6 else 1.1
a=Image.open(f).convert('L')
t=a.crop((x0,y0,x1,y1)).filter(ImageFilter.GaussianBlur(s)).filter(ImageFilter.UnsharpMask(1.5,110,4))
a.paste(t,(x0,y0)); a.save(f)
