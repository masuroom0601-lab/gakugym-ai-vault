"""インスタ画面のアイコン(実在の大学名「HOSEI」入りロゴ)を、名前のない「C」のアイコンに差し替える。一度だけ実行(処理済みの画像に再実行しない)"""
import sys
sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
S=4
def logo(im,cx,cy,R):
    box=int(R*2.6); x0,y0=int(cx-box/2),int(cy-box/2)
    big=Image.new('RGBA',(box*S,box*S),(0,0,0,0)); d=ImageDraw.Draw(big); c=box*S/2; r=R*S
    d.ellipse([c-r-2*S,c-r-2*S,c+r+2*S,c+r+2*S],fill=(255,255,255,255))
    w=int(r*0.16)
    d.ellipse([c-r,c-r,c+r,c+r],outline=(236,110,40,255),width=w)
    d.ellipse([c-r+w,c-r+w,c+r-w,c+r-w],outline=(150,60,200,255),width=max(2,w//3))
    f=ImageFont.truetype(pc.FONT_B,int(r*1.25)); bb=d.textbbox((0,0),'C',font=f)
    d.text((c-(bb[0]+bb[2])/2,c-(bb[1]+bb[3])/2),'C',font=f,fill=(236,110,40,255))
    small=big.resize((box,box),Image.LANCZOS); im.paste(small,(x0,y0),small)
def run(fn,items):
    im=Image.open('screens/'+fn).convert('RGB')
    for cx,cy,R in items: logo(im,cx,cy,R)
    return im
for fn,items in [('caps_post.jpg',[(80,64,60),(1079,230,60)]),('caps_post_like3.png',[(80,64,60),(1079,230,60)]),('caps_post_like3_land.png',[(299,45,41),(993,160,41)])]:
    run(fn,items).save('screens/'+fn,quality=95) if fn.endswith('jpg') else run(fn,items).save('screens/'+fn)
im=run('caps_newpost.jpg',[(328,230,30),(838,315,30)])
d=ImageDraw.Draw(im); d.rectangle([364,204,520,231],fill=(255,255,255)); d.text((366,205),'caps_official',font=ImageFont.truetype(pc.FONT_B,22),fill=(30,30,30))
im.save('screens/caps_newpost.jpg',quality=95)
im=run('caps_insights.jpg',[(749,239,19)]); im.save('screens/caps_insights.jpg',quality=95)
