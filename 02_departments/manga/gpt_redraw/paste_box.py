"""元の絵に、指定した枠(x0 y0 x1 y1)ぴったりに新画像を貼る(はみ出しは中央、cx/cyで位置調整)。使い方: paste_box.py 元 出力 新 x0 y0 x1 y1 [cx cy]"""
import sys
from PIL import Image
src,dst,new=sys.argv[1:4]; x0,y0,x1,y1=map(int,sys.argv[4:8]); cx=float(sys.argv[8]) if len(sys.argv)>8 else .5; cy=float(sys.argv[9]) if len(sys.argv)>9 else .5
im=Image.open(src).convert('L'); n=Image.open(new).convert('L'); w,h=x1-x0,y1-y0; ar=w/h; nw,nh=n.size
if nw/nh>ar: cw=int(nh*ar); l=int(min(max(cx*nw-cw/2,0),nw-cw)); n=n.crop((l,0,l+cw,nh))
else: ch=int(nw/ar); t=int(min(max(cy*nh-ch/2,0),nh-ch)); n=n.crop((0,t,nw,t+ch))
im.paste(n.resize((w,h),Image.LANCZOS),(x0,y0)); im.convert('RGB').save(dst)
