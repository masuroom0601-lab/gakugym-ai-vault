"""表紙に題名・作者名を入れる。土台は cover_v3_noText.png。 python3 make_cover.py"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
base=Image.open('cover_v3_noText.png').convert('RGBA'); W,H=base.size
def text_layer(txt,size,fill,out1,out2,w1,w2,slant=0.12):
    f=ImageFont.truetype(FONT,size)
    pad=w1+w2+20
    bb=f.getbbox(txt); tw,th=bb[2]-bb[0],bb[3]-bb[1]
    L=Image.new('RGBA',(tw+pad*2+int(th*slant),th+pad*2),(0,0,0,0)); d=ImageDraw.Draw(L)
    xy=(pad-bb[0],pad-bb[1])
    d.text(xy,txt,font=f,fill=out2,stroke_width=w1+w2,stroke_fill=out2)
    d.text(xy,txt,font=f,fill=out1,stroke_width=w1,stroke_fill=out1)
    d.text(xy,txt,font=f,fill=fill)
    # 斜体(右上がり)
    L=L.transform(L.size,Image.AFFINE,(1,slant,-slant*L.size[1]*0.5,0,1,0),Image.BICUBIC)
    return L
def put(L,x,y,shadow=True):
    global base
    if shadow:
        s=Image.new('RGBA',L.size,(0,0,0,0)); s.putalpha(L.split()[3].point(lambda a:int(a*0.45)))
        s=s.filter(ImageFilter.GaussianBlur(5)); base.alpha_composite(s,(x+4,y+6))
    base.alpha_composite(L,(x,y))
NAVY=(24,48,110,255); WHITE=(255,255,255,255); YEL=(255,226,60,255); ORG=(235,110,20,255)
rows=[('勇者サークルを追放されたけど、',32,WHITE,NAVY,(255,255,255,255),5,0,18),
      ('新しく入ったサークルが',58,WHITE,NAVY,WHITE,8,3,58),
      ('楽し過ぎる',118,YEL,(180,60,20,255),WHITE,9,6,110),
      ('のでそのまま幸せになります！',36,WHITE,NAVY,WHITE,6,2,232)]
for txt,sz,fill,o1,o2,w1,w2,y in rows:
    L=text_layer(txt,sz,fill,o1,o2,w1,w2); put(L,28,y)
# 下の帯(副題と作者名)
band=Image.new('RGBA',(W,64),(20,40,100,225)); base.alpha_composite(band,(0,H-64))
d=ImageDraw.Draw(base)
f=ImageFont.truetype(FONT,32); d.text((28,H-50),'ついでに強いガクチカも作ります',font=f,fill=(255,235,120,255))
f2=ImageFont.truetype(FONT,26); t='masupica ／ 学生団体CAPS'; w=d.textlength(t,font=f2); d.text((W-w-28,H-46),t,font=f2,fill=WHITE)
base.convert('RGB').save('cover_v3_title.png')
base.convert('RGB').resize((528,745)).save('/tmp/cvt.png')
