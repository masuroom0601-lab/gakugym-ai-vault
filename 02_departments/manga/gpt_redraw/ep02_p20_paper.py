"""第2話20ページ最終コマ: 白紙の書類に、活動報告書らしい文字を遠近に合わせて重ねる(仕上げ後ページの座標)"""
import sys, cv2, numpy as np
sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
W,H=600,420
s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
f=lambda n: ImageFont.truetype(pc.FONT_B,n)
d.text((40,28),'活動報告書',font=f(54),fill=30); d.line([40,100,560,100],fill=60,width=3)
rows=['日時:○月○日(金)','参加者:0名','今期の採用案:0件','活動内容:―']
y=125
for r in rows: d.text((40,y),r,font=f(30),fill=70); d.line([40,y+44,560,y+44],fill=190,width=2); y+=58
d.rectangle([380,330,560,400],outline=90,width=3); d.text((398,342),'部長 印',font=f(34),fill=90)
dst=np.float32([[410,1207],[690,1220],[560,1355],[155,1322]])
M=cv2.getPerspectiveTransform(np.float32([[0,0],[W,0],[W,H],[0,H]]),dst)
page=np.array(Image.open('ep02_p20_final.png').convert('L')).astype(np.float32)
a=np.array(s).astype(np.float32)
warp=cv2.warpPerspective(a,M,(page.shape[1],page.shape[0]),flags=cv2.INTER_AREA,borderValue=255)
msk=cv2.warpPerspective(np.full((H,W),255,np.uint8),M,(page.shape[1],page.shape[0]))
msk=cv2.erode(msk,np.ones((7,7),np.uint8))
out=np.where(msk>128,np.minimum(page,warp*0.0+warp),page)
Image.fromarray(np.where(msk>128,np.minimum(warp,252),page).astype('uint8')).save('ep02_p20_final.png')
