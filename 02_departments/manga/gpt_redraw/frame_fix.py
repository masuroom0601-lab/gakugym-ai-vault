import sys
from PIL import Image, ImageDraw
f,y0,y1=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
im=Image.open(f).convert('L');d=ImageDraw.Draw(im)
for x in (56,944): d.rectangle([x-1,y0,x+1,y1],fill=0)
im.save(f)
