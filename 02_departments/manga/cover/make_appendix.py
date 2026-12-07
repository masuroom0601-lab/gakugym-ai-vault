"""【付録】椎菜のコーデ3種類(カラーの見開き)。見本は gpt_redraw/ep07_app_shiina_3coord.webp → ep07_app_L.png(p26) / ep07_app_R.png(p27)"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
BLK='/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'; BLD='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
src=Image.open('../gpt_redraw/ep07_app_shiina_3coord.webp').convert('RGB')
W,H=2000,1414
bg=Image.new('RGB',(W,H)); a=np.zeros((H,W,3),np.float32)
t=np.linspace(0,1,H)[:,None,None]; a[:]=np.array([255,244,248])*(1-t)+np.array([236,244,255])*t
bg=Image.fromarray(a.astype(np.uint8)).convert('RGBA'); d=ImageDraw.Draw(bg)
for (x,y,r) in [(120,1250,70),(1900,140,60),(960,1330,40),(1000,80,35),(60,700,45),(1950,800,50)]:
    d.ellipse((x-r,y-r,x+r,y+r),fill=(255,255,255,120))
def card(cx,cy,w,h):
    sh=Image.new('RGBA',(w+60,h+60),(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle((20,28,w+20,h+28),40,fill=(80,80,140,70)); sh=sh.filter(ImageFilter.GaussianBlur(14))
    bg.alpha_composite(sh,(cx-w//2-20,cy-h//2-20))
    c=Image.new('RGBA',(w,h),(255,255,255,255)); m=Image.new('L',(w,h),0); ImageDraw.Draw(m).rounded_rectangle((0,0,w-1,h-1),40,fill=255); bg.paste(c,(cx-w//2,cy-h//2),m)
# 切り出し(元は1536x1024で、人物の中心が約370/780/1190)
crops=[(170,15,580,1015),(575,15,985,1015),(985,15,1395,1015)]
S=1.0; cw,ch=int(410*S),int(1000*S)
cards=[(500,300+ch//2+90,'A','やわらかカーディガン'),(1260,0,'B','きれいめワイドパンツ'),(1740,0,'C','シャツワンピース')]
cy=720
pos=[(500,'A','やわらかカーディガン'),(1250,'B','きれいめワイドパンツ'),(1750,'C','シャツワンピース')]
# 1枚目は大きめのタイトルの下、2枚目は2人並ぶ
cardH=ch+100
for (cx,key,name),box in zip(pos,crops):
    cyy=cy+ (150 if key=='A' else 0)
    card(cx,cyy,cw+60,cardH)
    im=src.crop(box).resize((cw,ch),Image.LANCZOS).convert('RGBA')
    bg.alpha_composite(im,(cx-cw//2,cyy-cardH//2+14))
    f=ImageFont.truetype(BLK,36); tw=d.textlength(f'{key}  {name}',font=f)
    d=ImageDraw.Draw(bg); d.text((cx-tw/2,cyy+cardH//2-62),f'{key}  {name}',font=f,fill=(70,70,120))
# タイトル(左ページ左上)
d=ImageDraw.Draw(bg)
ft=ImageFont.truetype(BLK,92); fs=ImageFont.truetype(BLK,60); fn=ImageFont.truetype(BLD,28)
def ol(txt,font,pos,fill,oc,w):
    x,y=pos
    for dx in range(-w,w+1):
        for dy in range(-w,w+1):
            if dx*dx+dy*dy<=w*w: d.text((x+dx,y+dy),txt,font=font,fill=oc)
    d.text(pos,txt,font=font,fill=fill)
ol('【付録】',fs,(70,40),(255,255,255),(200,80,130),6)
ol('椎菜のコーデ',ft,(70,115),(255,255,255),(200,80,130),8)
d.text((75,235),'大学生活の、椎菜の私服3種類',font=fn,fill=(120,70,110))
sp=bg.convert('RGB'); sp.save('ep07_app_spread.png')
sp.crop((0,0,1000,H)).save('ep07_app_L.png'); sp.crop((1000,0,2000,H)).save('ep07_app_R.png')
sp.resize((1000,707)).save('/tmp/app.png')
