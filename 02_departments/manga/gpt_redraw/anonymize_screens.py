"""スクリーン画像の「法政大学」を「○○大学」に差し替える(著作権・実在の大学名を避けるため)。ユーザー名・アイコン内の綴りも架空名にする。"""
import sys, numpy as np, cv2
sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
def fix(name, box, ):
    im=Image.open('screens/'+name).convert('RGB'); a=np.array(im)
    x0,y0,x1,y1=box; reg=a[y0:y1,x0:x1].astype(int)
    m=((reg[...,0]>190)&(reg[...,1]>80)&(reg[...,1]<160)&(reg[...,2]<100)).astype(np.uint8)
    ys,xs=np.where(m); bx0,bx1,by0,by1=xs.min(),xs.max(),ys.min(),ys.max()
    k=max(3,(by1-by0)//9)
    mm=cv2.dilate(m,np.ones((2*k+1,2*k+1),np.uint8))
    out=cv2.inpaint(a[y0:y1,x0:x1],mm,5,cv2.INPAINT_TELEA); a[y0:y1,x0:x1]=out
    im=Image.fromarray(a); d=ImageDraw.Draw(im)
    h=by1-by0; fs=int(h*1.02); f=ImageFont.truetype(pc.FONT_B,fs)
    t='○○大学'; bb=d.textbbox((0,0),t,font=f); w=bb[2]-bb[0]
    tx=x0+bx0+((bx1-bx0)-w)//2-bb[0]; ty=y0+by0-bb[1]+(h-(bb[3]-bb[1]))//2
    d.text((tx,ty),t,font=f,fill=(225,110,40),stroke_width=max(4,fs//12),stroke_fill=(255,255,255))
    im.save('screens/'+name)
    print(name,'ok',(bx0,by0,bx1,by1))
import shutil
for n in ['caps_post.jpg','caps_post_like3.png','caps_newpost.jpg','caps_insights.jpg']:
    shutil.copy('screens/'+n,'screens/'+n+'.orig_bak') if False else None
fix('caps_newpost.jpg',(380,350,830,480))
fix('caps_insights.jpg',(470,270,720,345))

# ユーザー名(hosei_caps → caps_official): 大きい画像のみ
for n in ['caps_post.jpg','caps_post_like3.png']:
    im=Image.open('screens/'+n).convert('RGB'); d=ImageDraw.Draw(im)
    d.rectangle([150,14,420,66],fill=(255,255,255)); f=ImageFont.truetype(pc.FONT_B,40)
    d.text((154,16),'caps_official',font=f,fill=(20,20,20)); im.save('screens/'+n)
fix('caps_post_like3_land.png',(300,150,1100,420))
im=Image.open('screens/caps_post_like3_land.png').convert('RGB'); d=ImageDraw.Draw(im)
d.rectangle([150,14,520,70],fill=(255,255,255)); d.text((154,16),'caps_official',font=ImageFont.truetype(pc.FONT_B,42),fill=(20,20,20)); im.save('screens/caps_post_like3_land.png')
