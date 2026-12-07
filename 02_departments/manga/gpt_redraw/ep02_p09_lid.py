"""第2話9ページ1コマ目: ノートPCの画面がイヅル側を向いているので、画面を消してフタの裏(背面)を見せる(画面はCAPSメンバー側を向く)"""
import cv2, numpy as np
from PIL import Image
R=np.array(Image.open('ep02_p09_raw.png').convert('L'))
x0,y0,x1,y1=330,200,660,340
b=(R[y0:y1,x0:x1]>235).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(b,4)
i=1+np.argmax(st[1:,4]); m=(lab==i).astype(np.uint8); m=cv2.dilate(m,np.ones((5,5),np.uint8))
yy=np.linspace(0,1,m.shape[0])[:,None]
lid=(150-45*yy)*np.ones((1,m.shape[1]))
a=np.array(Image.open('ep02_p09_raw.png').convert('L')).astype(np.float32)
reg=a[y0:y1,x0:x1]; reg=np.where(m>0,lid,reg); a[y0:y1,x0:x1]=reg
Image.fromarray(a.astype('uint8')).convert('RGB').save('ep02_p09_raw_lid.png')
