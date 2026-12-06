"""冒険許可書(書類)の中身を描く → screens/permit_form.png"""
import sys; sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
W,H=800,1030; im=Image.new('L',(W,H),255); d=ImageDraw.Draw(im)
F=lambda s: ImageFont.truetype(pc.FONT_B,s)
d.rectangle([20,20,W-20,H-20],outline=40,width=5)
d.text((W//2,95),'冒 険 許 可 書',font=F(78),fill=20,anchor='mm')
d.line([60,150,W-60,150],fill=40,width=4)
rows=[('サークル名','勇者サークル'),('活動日','今週の土曜日'),('目的地','北の迷宮'),('人　数','4名'),('目　的','第3層の突破'),('申請者','')]
y=215
for k,v in rows:
    d.text((70,y),k,font=F(40),fill=30); d.text((320,y),v,font=F(46),fill=60)
    d.line([310,y+62,W-70,y+62],fill=90,width=3); y+=118
d.text((70,y+10),'上記の通り、冒険を申請します。',font=F(36),fill=50)
d.text((70,y+80),'ギルド受付印',font=F(32),fill=70)
d.ellipse([W-290,y+50,W-110,y+230],outline=60,width=6)
d.text((W-200,y+140),'受理',font=F(54),fill=60,anchor='mm')
im.save('screens/permit_form.png')
