"""2巻の話ごとのPDF: python3 vol2/make_pdf.py → published/勇者サークル2巻_第8話.pdf など(読む順に並べる)"""
import os
from PIL import Image
h=os.path.dirname(os.path.abspath(__file__)); out=os.path.join(h,'..','published')
D='digest_p%d.png'; F='final/p%02d.png'
EP={8:('ep08',[D%1,D%2,D%3] and [F%1,D%1,D%2,D%3]+[F%n for n in (5,6,24,7,8,25,23)+tuple(range(9,18))+(20,21,22)]),
    10:('ep10',[F%n for n in range(1,23) if n!=7]),
    11:('ep11',[F%n for n in range(1,22)]),
    9:('ep09',[F%n for n in [1,2,24]+list(range(3,6))+[n for n in (25,26) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ep09','final','p%02d.png'%n))]+[6,7]+[23]+list(range(8,12))+[n for n in (12,13) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ep09','final','p%02d.png'%n))]+list(range(14,23))])}
for n,(d,pages) in EP.items():
    ims=[]
    for p in pages:
        f=os.path.join(h,d,p)
        if not os.path.exists(f): print('絵がまだない:',p); continue
        ims.append(Image.open(f).convert('L').resize((1024,1536)))
    o=os.path.join(out,'勇者サークル2巻_第%d話.pdf'%n)
    ims[0].save(o,save_all=True,append_images=ims[1:],resolution=150.0)
    print(o,len(ims),'ページ',round(os.path.getsize(o)/1e6,1),'MB')
