import sys
from PIL import Image
pg=[int(a) for a in sys.argv[2:]]; ims=[Image.open(f"vol2/ep08/final/p{n:02d}.png").convert("L") for n in pg]
w=sum(i.width for i in ims); s=Image.new("L",(w,ims[0].height),255); x=0
for i in ims: s.paste(i,(x,0)); x+=i.width
k=1400/w if w>1400 else 1; s.resize((int(w*k),int(ims[0].height*k))).save(sys.argv[1])
