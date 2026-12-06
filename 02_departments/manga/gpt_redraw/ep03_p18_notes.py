"""第3話18p 3コマ目: ノートのぐちゃぐちゃを消して「ネタリスト」のチェックリストを書く"""
import sys, os; sys.path.insert(0,'../tools'); import page_compose as pc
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
import numpy as np, cv2, math
th=math.radians(17); sh=0.45   # 行の向き(右上がり12度)と、ノートの綴じ側に沿った縦方向の傾き
M=np.float32([[math.cos(th),sh,0],[-math.sin(th),1,0]])
Wd,Hd=W+int(H*sh)+20,H+int(W*math.sin(th))+20
M[0,2]=0; M[1,2]=W*math.sin(th)+5
r=Image.fromarray(cv2.warpAffine(np.array(lay),M,(Wd,Hd),flags=cv2.INTER_CUBIC,borderValue=255))
pos=(int(os.environ.get('PX',235)),int(os.environ.get('PY',695)))
reg=a.crop((pos[0],pos[1],pos[0]+r.width,pos[1]+r.height))
mk=m.crop((pos[0],pos[1],pos[0]+r.width,pos[1]+r.height))
out=ImageChops.darker(reg,r); reg.paste(out,(0,0),mk); a.paste(reg,pos)
d2=ImageDraw.Draw(a)
d2.polygon([(466,288),(447,278),(444,296)],fill=20); d2.polygon([(466,288),(485,278),(488,296)],fill=20); d2.ellipse([461,283,471,293],fill=0)
d2.line([(466,292),(462,322)],fill=20,width=3); d2.line([(466,292),(472,320)],fill=20,width=3)
a.save('ep03_p18_final.png')
