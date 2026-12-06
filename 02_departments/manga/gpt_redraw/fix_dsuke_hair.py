"""4話15p 3コマ目: D助の黒い髪を、金髪(明るい髪、線は残す)にする"""
import numpy as np, cv2
from PIL import Image, ImageDraw
im=Image.open('ep04_p15_raw_gpt.png').convert('L').resize((1024,1536)); a=np.array(im).astype(np.float32)
m=Image.new('L',(1024,1536),0)
ImageDraw.Draw(m).polygon([(80,1040),(95,990),(140,960),(200,955),(240,985),(272,1035),(270,1095),(248,1085),(238,1045),(215,1038),(180,1030),(130,1040),(100,1090),(88,1075)],fill=255)
m=np.array(m).astype(np.float32)/255; m=cv2.GaussianBlur(m,(0,0),1.5)
dark=np.clip((150-a)/150,0,1)       # 暗い所ほど、線として残す
light=235-110*dark**2.2             # 髪の面は明るく、細い線だけ暗く
out=a*(1-m)+np.minimum(a*0+light,255)*m
out=np.where(m>0.01,np.maximum(out,np.minimum(a,light)),a)
Image.fromarray(np.clip(out,0,255).astype('uint8')).convert('RGB').save('ep04_p15_raw_gpt.png')
