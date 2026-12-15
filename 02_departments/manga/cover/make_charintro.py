"""キャラ紹介の見開き(2000x1414)。絵は表紙(cover_v3_noText.png)の最良カットから切り出す → charintro_spread.png / charintro_L.png / charintro_R.png"""
import numpy as np, cv2, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
BLK='/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'; MED='/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; BLD='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
art=Image.open('cover_v3_noText.png').convert('RGB')
W,H=2000,1414
# 背景: 空色→クリーム + 水玉
bg=np.zeros((H,W,3),np.float32)
t=np.linspace(0,1,H)[:,None]
top=np.array([150,205,250]); bot=np.array([255,246,226])
bg[:]= (top*(1-t)+bot*t)[:,None,:] if False else (top[None,None,:]*(1-t[:,:,None])+bot[None,None,:]*t[:,:,None])
bgi=Image.fromarray(bg.astype(np.uint8)).convert('RGBA')
d=ImageDraw.Draw(bgi)
rng=np.random.default_rng(3)
for _ in range(35):
    x,y=rng.integers(0,W),rng.integers(0,H); r=int(rng.integers(8,26))
    d.ellipse((x-r,y-r,x+r,y+r),fill=(255,255,255,45))
bgi=bgi.convert('RGB')
# (名前, 読み, 紹介文, 切り出し(x,y,w), 名札色)
RUBY={'東浜 生弦':'ひがしはま いづる','片倉 椎菜':'かたくら しいな','涼森 出井介':'すずもり でいすけ','才川 美央':'さいかわ みお','赤川 久満':'あかがわ ひさみつ'}
CH=[
('イヅル','東浜 生弦','法学部の2年生\nここぞという時には思いっきりの良いタイプ',(360,520,400),(60,110,220)),
('椎菜','片倉 椎菜','経営学部の2年生\n心に芯をもった強い女性\n思い立ったらすぐ行動するタイプ',(0,540,430),(130,90,200)),
('D助','涼森 出井介','イベント担当\n頼れる兄貴的存在\n自力で移動できないセーターさん・お鍋さん・ハニワ君の代わりに、交渉ごとや手続き関係は全て一任している',(340,262,300),(40,150,120)),
('セーターさん','','表情豊かなCAPSのリーダー\nラル〇ローレン出身\n意外に涙もろい',(680,100,376),(235,130,60)),
('美央','才川 美央','SNS担当\n包容力に溢れるCAPSの癒し枠',(720,600,336),(235,110,150)),
('ヒサ','赤川 久満','音楽担当\nノリが良い音楽好き\n口癖で後輩口調だが実は上級生',(20,215,400),(80,80,110)),
('お鍋さん','ホット〇ック','料理担当\n大手国内メーカーが社運をかけて開発した喋る全自動調理器\n材料さえあれば基本何でも作れる',(0,1179,370),(110,130,150)),
('ハニワ君','','装飾担当\nD助が公園で拾ってきた喋る埴輪\nみんなのマスコット枠\n嬉しくなったら背が伸びる',(690,1183,366),(225,150,40)),
]
CW=430; IH=int(CW/1.19)
xs=[50,520,1050,1520]  # 左ページ2列, 右ページ2列
ys=[150,805]
def rounded(im,r):
    m=Image.new('L',im.size,0); ImageDraw.Draw(m).rounded_rectangle((0,0,im.size[0]-1,im.size[1]-1),r,fill=255); return m
canvas=bgi.convert('RGBA')
dr=ImageDraw.Draw(canvas)
# 見出し
ft=ImageFont.truetype(BLK,76)
def outlined(txt,font,pos,fill,ol,w):
    x,y=pos
    for dx in range(-w,w+1):
        for dy in range(-w,w+1):
            if dx*dx+dy*dy<=w*w: dr.text((x+dx,y+dy),txt,font=font,fill=ol)
    dr.text(pos,txt,font=font,fill=fill)
title='登場人物紹介'; tw=dr.textlength(title,font=ft)
outlined(title,ft,((W-tw)/2,36),(255,255,255),(30,60,140),7)
for i,(nm,yomi,desc,(cx,cy,cw),col) in enumerate(CH):
    x=xs[i%4]; y=ys[i//4]
    ch=int(cw/1.19)
    crop=art.crop((cx,cy,cx+cw,cy+ch)).resize((CW,IH),Image.LANCZOS).convert('RGBA')
    # 影
    sh=Image.new('RGBA',(CW+30,IH+30),(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle((10,14,CW+10,IH+14),22,fill=(20,40,90,90)); sh=sh.filter(ImageFilter.GaussianBlur(7))
    canvas.alpha_composite(sh,(x-10,y-6))
    # 白縁+画像
    fr=Image.new('RGBA',(CW+16,IH+16),(255,255,255,255)); canvas.paste(fr,(x-8,y-8),rounded(fr,24))
    canvas.paste(crop,(x,y),rounded(crop,18))
    # 名札
    nf=ImageFont.truetype(BLK,44); ny=y+IH-30
    plate=Image.new('RGBA',(CW-40,78),(0,0,0,0)); pd=ImageDraw.Draw(plate)
    pd.rounded_rectangle((0,0,CW-41,63+14),16,fill=col+(255,),outline=(255,255,255,255),width=4)
    canvas.alpha_composite(plate,(x+20,ny))
    nw=dr.textlength(nm,font=nf)
    sub=f'（{yomi}）' if yomi else ''
    sf=ImageFont.truetype(BLD,22); sw=dr.textlength(sub,font=sf) if sub else 0
    tx=x+20+(CW-40-nw-sw)/2
    dr.text((tx,ny+6),nm,font=nf,fill=(255,255,255))
    if sub:
        dr.text((tx+nw+4,ny+44),sub,font=sf,fill=(255,255,255))
        rf=ImageFont.truetype(BLD,14); rt=RUBY.get(yomi,''); rw=dr.textlength(rt,font=rf)
        # ルビ: フルネームの文字(括弧を除く)の真上に中央そろえ
        fw=dr.textlength(yomi,font=sf); fx=tx+nw+4+dr.textlength('（',font=sf)
        dr.text((fx+(fw-rw)/2,ny+27),rt,font=rf,fill=(255,255,255))
    # 紹介文
    df=ImageFont.truetype(MED,22)
    lines=[]
    for seg in desc.split('\n'):
        cur=''
        for chh in seg:
            if dr.textlength(cur+chh,font=df)>CW-4: lines.append(cur);cur=chh
            else: cur+=chh
        lines.append(cur)
    ty=ny+90
    for ln in lines: dr.text((x+10,ty),ln,font=df,fill=(30,40,80)); ty+=30
canvas.convert('RGB').save('charintro_spread.png')
sp=canvas.convert('RGB')
sp.crop((0,0,1000,H)).save('charintro_L.png'); sp.crop((1000,0,2000,H)).save('charintro_R.png')
sp.resize((1000,707)).save('/tmp/ci.png')
# モノクロ版(青い背景が灰色に沈まないよう、背景を明るめにしてから変換)
import PIL.ImageOps as O, PIL.ImageEnhance as E
g=O.autocontrast(sp.convert('L'),cutoff=1); g=E.Contrast(g).enhance(1.1)
g.save('charintro_spread_mono.png'); g.crop((0,0,1000,H)).save('charintro_L_mono.png'); g.crop((1000,0,2000,H)).save('charintro_R_mono.png')
g.resize((1000,707)).save('/tmp/ci_m.png')
