"""仕上げた原稿の、白いスマホ画面に、横書きの文字を重ねる。
使い方: python3 screen_text.py 原稿.png 'x|y|文字|大きさ' ... (座標は仕上げ前の1024x1536の座標。¶で改行。太字)"""
import sys
sys.path.insert(0,'../tools')
from PIL import Image, ImageDraw, ImageFont
import page_compose as pc
im=Image.open(sys.argv[1]).convert('L'); W,H=im.size
k=889/1024; ox,oy=56,40          # finish_pageの縮小・余白(phone_screen.pyと同じ)
d=ImageDraw.Draw(im)
for a in sys.argv[2:]:
    x,y,t,s=a.split('|'); s=int(int(s)*k); f=ImageFont.truetype(pc.FONT_B,s)
    for i,line in enumerate(t.split('¶')):
        d.text((ox+int(int(x)*k),oy+int(int(y)*k)+i*int(s*1.3)),line,font=f,fill=0)
im.save(sys.argv[1])
