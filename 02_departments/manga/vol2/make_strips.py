"""添付順の画像: EP=10 python3 vol2/make_strips.py → vol2/ep10/添付順/pNN.png と 指示文/_全ページまとめ.md"""
import os, re, glob
from PIL import Image, ImageDraw, ImageFont
here=os.path.dirname(os.path.abspath(__file__)); EP=os.environ.get('EP','10'); G=os.path.join(here,'..','gpt_redraw')
out=os.path.join(here,'ep'+EP,'添付順'); os.makedirs(out,exist_ok=True)
fp=[f for f in glob.glob('/usr/share/fonts/**/*CJK*',recursive=True)+glob.glob('/usr/share/fonts/**/*Noto*JP*',recursive=True)+glob.glob('/usr/share/fonts/**/*Gothic*',recursive=True)]
font=ImageFont.truetype(fp[0],34) if fp else ImageFont.load_default()
H=420; mds=sorted(glob.glob(os.path.join(here,'ep'+EP,'指示文','p[0-9]*.md')),key=lambda f:int(re.findall(r'p(\d+)',os.path.basename(f))[0]))
allmd=[]
for md in mds:
    t=open(md).read(); allmd.append(t)
    names=[x.strip() for x in t.split('\n')[1].split(':',1)[1].split(',')]
    ims=[]
    for i,n in enumerate(names,1):
        f=os.path.join(G,n)
        im=Image.open(f).convert('RGB') if os.path.exists(f) else Image.new('RGB',(300,H),(235,235,235));
        if not os.path.exists(f): ImageDraw.Draw(im).text((10,H//2-40),'(先に描く見本)\n'+os.path.basename(n),fill=(0,0,0),font=font)
        w=int(im.width*H/im.height); im=im.resize((w,H)); c=Image.new('RGB',(w,H+50),'white'); c.paste(im,(0,50)); ImageDraw.Draw(c).text((8,4),'添付%d'%i,fill=(220,0,0),font=font); ims.append(c)
    W=sum(i.width for i in ims)+10*len(ims); s=Image.new('RGB',(W,H+50),(200,200,200)); x=0
    for i in ims: s.paste(i,(x,0)); x+=i.width+10
    s.save(os.path.join(out,os.path.basename(md)[:-3]+'.png'))
open(os.path.join(here,'ep'+EP,'指示文','_全ページまとめ.md'),'w').write('\n\n---\n\n'.join(allmd))
print(len(mds))
