"""元の絵(1024x1536)のコマ枠を探して、ChatGPTで直した画像で置き換える。
使い方: python3 paste_raw.py 元.png 出力.png 新画像 x0 y0 x1 y1 (コマのおおよその座標。±20pxで枠線を探す)"""
import sys, numpy as np
from PIL import Image
src,dst,new=sys.argv[1:4]; x0,y0,x1,y1=map(int,sys.argv[4:8]); cy=float(sys.argv[8]) if len(sys.argv)>8 else 0.5
im=Image.open(src).convert('L').resize((1024,1536)); a=np.array(im).astype(float)
def edge(vert,c,lo,hi):  # 枠線(暗い線)が最も濃い位置
    best=None
    for p in range(c-22,c+23):
        if vert: v=a[lo:hi,max(p-1,0):p+2].mean()
        else: v=a[max(p-1,0):p+2,lo:hi].mean()
        if best is None or v<best[0]: best=(v,p)
    return best[1]
X0=edge(True,x0,y0+40,y1-40); X1=edge(True,x1,y0+40,y1-40); Y0=edge(False,y0,x0+40,x1-40); Y1=edge(False,y1,x0+40,x1-40)
print('枠',X0,Y0,X1,Y1)
n=Image.open(new).convert('L'); w,h=X1-X0+1,Y1-Y0+1
ar=w/h; nw,nh=n.size
if nw/nh>ar: cw=int(nh*ar); n=n.crop(((nw-cw)//2,0,(nw-cw)//2+cw,nh))
else:
    ch=int(nw/ar); t=int(min(max(cy*nh-ch/2,0),nh-ch)); n=n.crop((0,t,nw,t+ch))
n=n.resize((w,h),Image.LANCZOS); im.paste(n,(X0,Y0)); im.convert('RGB').save(dst)
