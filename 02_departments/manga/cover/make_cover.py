"""表紙に題名・作者名を入れる(v2: 太いフォント・多重ふちどり・グラデーション)。土台は cover_v4_noText.png
   python3 make_cover.py → cover_v3_title.png"""
import numpy as np, cv2, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SANS='/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
SERIF='/usr/share/fonts/opentype/noto/NotoSerifCJK-Black.ttc'
base=Image.open('cover_v4_noText.png').convert('RGBA'); W,H=base.size
def mask_of(txt,font,size,tracking=0):
    f=ImageFont.truetype(font,size,index=0)
    w=int(sum(f.getlength(c) for c in txt)+tracking*len(txt))+40; h=int(size*1.5)
    im=Image.new('L',(w,h),0); d=ImageDraw.Draw(im); x=20
    for c in txt:
        d.text((x,int(size*0.15)),c,font=f,fill=255); x+=f.getlength(c)+tracking
    return np.array(im)
def dil(a,r):
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); return cv2.dilate(a,k)
def rgba(mask,color):
    out=np.zeros(mask.shape+(4,),np.uint8); out[...,:3]=color; out[...,3]=mask; return out
def gradient(mask,top,bot):
    h=mask.shape[0]; ys=np.where(mask.max(1)>0)[0]; y0,y1=ys.min(),ys.max()
    t=np.clip((np.arange(h)-y0)/max(1,y1-y0),0,1)[:,None,None]
    col=(np.array(top)*(1-t)+np.array(bot)*t)
    out=np.zeros(mask.shape+(4,),np.uint8); out[...,:3]=np.broadcast_to(col,mask.shape+(3,)); out[...,3]=mask; return out
def comp(layers):
    base_=Image.new('RGBA',(layers[0].shape[1],layers[0].shape[0]),(0,0,0,0))
    for l in layers: base_.alpha_composite(Image.fromarray(l))
    return base_
def title_text(txt,font,size,fill,outlines,tracking=0,shear=0.14,shadow=True):
    m=mask_of(txt,font,size,tracking)
    pad=max(r for r,_ in outlines)+16
    m=np.pad(m,((pad,pad),(pad,pad)))
    layers=[]
    if shadow:
        sh=dil(m,max(r for r,_ in outlines)); sh=cv2.GaussianBlur(sh,(0,0),5)
        sh=np.roll(sh,(8,6),(0,1)); sh=(sh*0.5).astype(np.uint8); layers.append(rgba(sh,(10,20,50)))
    for r,c in sorted(outlines,reverse=True):
        layers.append(rgba(dil(m,r),c))
    layers.append(gradient(m,*fill) if isinstance(fill[0],(tuple,list)) else rgba(m,fill))
    im=comp(layers)
    # 斜体
    w,h=im.size
    return im.transform((w+int(h*shear),h),Image.AFFINE,(1,shear,-shear*h,0,1,0),Image.BICUBIC)
NAVY=(22,40,100); WHITE=(255,255,255); DARK=(12,24,64)

# 背景の光の筋(題名の後ろ)
import math as _m
ry=Image.new('RGBA',(W,H),(0,0,0,0)); rdw=ImageDraw.Draw(ry)
cx,cy=W*0.45,250
for i in range(24):
    a0=_m.radians(i*15); a1=a0+_m.radians(6.5); R=1600
    rdw.polygon([(cx,cy),(cx+R*_m.cos(a0),cy+R*_m.sin(a0)),(cx+R*_m.cos(a1),cy+R*_m.sin(a1))],fill=(255,248,200,95))
ry=ry.filter(ImageFilter.GaussianBlur(3))
mk=Image.new('L',(W,H),0); ImageDraw.Draw(mk).rectangle((0,0,W,260),fill=255)
for yy in range(260,420):
    ImageDraw.Draw(mk).line((0,yy,W,yy),fill=int(255*(420-yy)/160))
ry.putalpha(Image.composite(ry.getchannel('A'),Image.new('L',(W,H),0),mk))
base.alpha_composite(ry)
layer=Image.new('RGBA',(W,H),(0,0,0,0))
def place(im,x,y): layer.alpha_composite(im,(max(0,x),max(0,y))) if x>=0 and y>=0 else None
# 1行目(小)
a=title_text('勇者サークルを追放されたけど、',SANS,36,NAVY,[(7,WHITE),(11,DARK)],tracking=1)
# 2行目(中)
b=title_text('新しく入ったSNSサークルが',SANS,64,((70,140,255),(20,50,180)),[(9,WHITE),(15,DARK)],tracking=0)
# 3行目(特大)
c=title_text('楽し過ぎる',SANS,134,((255,250,90),(255,120,0)),[(10,(150,25,15)),(20,WHITE),(28,DARK)],tracking=-4)
# 4行目
d=title_text('のでそのまま',SANS,42,NAVY,[(6,WHITE),(9,DARK)],tracking=1)
e=title_text('幸せ',SANS,64,((255,110,170),(240,20,90)),[(7,WHITE),(11,DARK)])
f=title_text('になります！',SANS,42,NAVY,[(6,WHITE),(9,DARK)],tracking=1)
def crop(im):
    bb=im.getbbox(); return im.crop(bb)
a,b,c,d,e,f=[crop(im) for im in (a,b,c,d,e,f)]
x0=44; y=34
layer.alpha_composite(a,(x0,y)); y+=a.size[1]-4
layer.alpha_composite(b,(x0,y)); y+=b.size[1]-6
layer.alpha_composite(c,(x0,y)); y+=c.size[1]-10
xx=x0+4; hh=max(d.size[1],e.size[1],f.size[1])
for im in (d,e,f):
    layer.alpha_composite(im,(xx,y+(hh-im.size[1])//2)); xx+=im.size[0]-12
print('block bottom',y+hh,'right',xx, c.size, b.size)
# ブロック全体をほんの少し傾ける
layer=layer.rotate(4,resample=Image.BICUBIC,center=(0,0))
base.alpha_composite(layer)
# きらきら
dr=ImageDraw.Draw(base)
def star(cx,cy,r,col=(255,255,255,255)):
    pts=[]
    for i in range(8):
        a_=math.pi/4*i; rr=r if i%2==0 else r*0.28
        pts.append((cx+rr*math.sin(a_),cy-rr*math.cos(a_)))
    dr.polygon(pts,fill=col)
star(930,230,26); star(975,175,15)
# 下の副題リボンと作者名
rib=Image.new('RGBA',(W,92),(0,0,0,0)); rd=ImageDraw.Draw(rib)
rd.rectangle((0,10,W,82),fill=(24,44,110,235)); rd.rectangle((0,10,W,15),fill=(255,214,90,255)); rd.rectangle((0,77,W,82),fill=(255,214,90,255))
base.alpha_composite(rib,(0,H-92))
sub=title_text('ついでに強いガクチカも作ります',SANS,38,(255,246,200),[(3,(24,44,110))],shear=0.10,shadow=False)
base.alpha_composite(sub,(26,H-96))
au=ImageFont.truetype(SANS,26); t='masupica ／ 学生団体CAPS'; dr=ImageDraw.Draw(base); w=dr.textlength(t,font=au)
dr.text((W-w-28,H-62),t,font=au,fill=(255,255,255,255))
base.convert('RGB').save('cover_v3_title.png')
base.convert('RGB').resize((528,745)).save('/tmp/cvt.png')
