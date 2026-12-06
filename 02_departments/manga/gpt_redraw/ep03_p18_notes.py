"""第3話18p 3コマ目: ノートのぐちゃぐちゃを消して「ネタリスト」のチェックリストを書く"""
import sys; sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont, ImageChops
a=Image.open('ep03_p18_final.png').convert('L')
poly=[(165,778),(310,726),(600,726),(704,868),(704,916),(232,916)]
m=Image.new('L',a.size,0); ImageDraw.Draw(m).polygon(poly,fill=255)
a.paste(255,(0,0),m)
W,H=290,145; lay=Image.new('L',(W,H),255); d=ImageDraw.Draw(lay)
F=lambda s: ImageFont.truetype(pc.FONT_B,s)
d.text((10,3),'ネタリスト',font=F(25),fill=30); d.line([10,34,160,34],fill=60,width=2)
items=[('バズる動画',1),('流行りの音源',1),('新入生ウケする企画',1),('サークルの映え写真',0)]
y=40
for t,c in items:
    d.rectangle([14,y+3,32,y+21],outline=40,width=2)
    if c: d.line([17,y+12,23,y+19],fill=20,width=3); d.line([23,y+19,36,y-2],fill=20,width=3)
    d.text((46,y),t,font=F(19),fill=45); y+=26
r=lay.rotate(8,expand=True,fillcolor=255,resample=Image.BICUBIC)
pos=(265,736)
reg=a.crop((pos[0],pos[1],pos[0]+r.width,pos[1]+r.height))
mk=m.crop((pos[0],pos[1],pos[0]+r.width,pos[1]+r.height))
out=ImageChops.darker(reg,r); reg.paste(out,(0,0),mk); a.paste(reg,pos)
a.save('ep03_p18_final.png')
