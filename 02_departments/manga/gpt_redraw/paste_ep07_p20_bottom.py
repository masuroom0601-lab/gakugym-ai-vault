"""第7話p24(おかえり)の最後の大ゴマを、D助の髪型を直したもの(ChatGPT)で置き換える。raw v6 → v7"""
from PIL import Image
r=Image.open('ep07_p20_raw_v6.png').convert('RGB'); n=Image.open('ep07_p20_panelBottom_new.webp').convert('RGB')
x0,y0,x1,y1=63,1100,1022,1523
r.paste(n.resize((x1-x0,y1-y0),Image.LANCZOS),(x0,y0)); r.save('ep07_p20_raw_v7.png')
# 最終コマ右上の宙に浮いた右腕(こぶし〜袖)を、背景でなじませて消す
import numpy as np, cv2
a=cv2.imread('ep07_p20_raw_v7.png')
poly=np.array([(350,30),(608,30),(608,310),(480,300),(430,235),(350,205)],np.float32)/3+np.array([820,1090],np.float32)
m=np.zeros(a.shape[:2],np.uint8); cv2.fillPoly(m,[poly.astype(np.int32)],255); m=cv2.dilate(m,np.ones((7,7),np.uint8))
m[:1100]=0  # コマ枠より上は触らない
cv2.imwrite('ep07_p20_raw_v7.png',cv2.inpaint(a,m,6,cv2.INPAINT_TELEA))
