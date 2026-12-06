"""第3話9ページ: 2コマ目右(へたり込む4人)だけ、線を立てて濃く仕上げた版に差し替える(顔が網点で薄くなるのを防ぐ)"""
import subprocess, os, sys
from PIL import Image
import numpy as np, cv2
src=np.array(Image.open('ep03_p09_raw_new.png').convert('L')).astype(np.float32)
x0,y0,x1,y1=482,600,1016,929
reg=255*(src[y0:y1,x0:x1]/255)**0.6; bl=cv2.GaussianBlur(reg,(0,0),2.0)
out=src.copy(); out[y0:y1,x0:x1]=np.clip(reg+1.8*(reg-bl),0,255)
Image.fromarray(out.astype('uint8')).convert('RGB').save('ep03_p09_raw_sharp.png')
env=dict(os.environ,WHITE='220',AUTOFS='0',AUTOPLACE='0',NOAUTO='1',BLACK='15',GAMMA='0.45',FINE='1',FINET='35',FINEDARK='100')
subprocess.run(['python3','finish_page.py','ep03_p09_raw_sharp.png','ep03_p09_panel.png'],env=env,check=True,capture_output=True)
k=889/1024; X0,Y0,X1,Y1=[int(v*k) for v in (x0,y0,x1,y1)]
a=Image.open('ep03_p09_final.png').convert('L'); b=Image.open('ep03_p09_panel.png').convert('L')
bx0,by0,bx1,by1=56+X0+3,40+Y0+3,56+X1-3,40+Y1-3
a.paste(b.crop((bx0,by0,bx1,by1)),(bx0,by0)); a.save('ep03_p09_final.png')
