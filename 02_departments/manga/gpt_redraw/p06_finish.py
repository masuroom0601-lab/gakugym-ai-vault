"""第1話6ページ: 上の暗いコマを差し替え、中ほどに「——はずだった」を入れる"""
import sys
sys.path.insert(0,'../tools')
from PIL import Image, ImageDraw, ImageFont
import page_compose as pc
a=Image.open('ep01_p06_final.png').convert('L'); b=Image.open('ep01_p06_top.png').convert('L')
a.paste(b.crop((0,0,1000,340)),(0,0))
W,H=a.size; d=ImageDraw.Draw(a)
f=ImageFont.truetype(pc.FONT_B,74); t='——はずだった'
bb=d.textbbox((0,0),t,font=f); w=bb[2]-bb[0]; h=bb[3]-bb[1]
d.text(((W-w)//2-bb[0],1252-h//2-bb[1]),t,font=f,fill=255)
a.save('ep01_p06_final.png')
