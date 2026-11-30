from PIL import Image, ImageDraw, ImageFont
import sys
sys.path.insert(0,'../tools'); import page_compose as pc
im=Image.open('ep01_p24_final.png').convert('L')
k=889/1024
x0,y0,x1,y1=[int(v) for v in (835*k+56,1158*k+40,975*k+56,1258*k+40)]
d=ImageDraw.Draw(im)
f=ImageFont.truetype(pc.FONT_B,max(12,int((x1-x0)*0.20)))
for i,t in enumerate(['学生団体','CAPS']):
    bb=d.textbbox((0,0),t,font=f)
    d.text((x0+((x1-x0)-(bb[2]-bb[0]))//2-bb[0], y0+8+i*int(f.size*1.25)-bb[1]),t,font=f,fill=0)
im.save('ep01_p24_final.png')
