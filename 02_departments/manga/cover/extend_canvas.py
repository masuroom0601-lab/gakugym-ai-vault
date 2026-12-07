"""絵を縮めて額縁風に置き、背景はぼかした絵で埋める(題名の余白) → cover_v4_noText.png"""
import numpy as np, cv2
im=cv2.imread('cover_v3_noText.png'); H,W=im.shape[:2]
s=0.86; w,h=int(W*s),int(H*s)
art=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
bg=cv2.GaussianBlur(cv2.resize(im[:int(H*0.22)],(W,H),interpolation=cv2.INTER_AREA),(0,0),30)  # 空と木の部分だけを引き伸ばす
bg=cv2.convertScaleAbs(bg,alpha=1.05,beta=12)
top=H-h-0; side=(W-w)//2
res=bg.copy()
b=6
cv2.rectangle(res,(side-b-3,top-b-3),(side+w+b+3,H),(60,40,30),-1)
cv2.rectangle(res,(side-b,top-b),(side+w+b,H),(255,255,255),-1)
res[top:,side:side+w]=art
cv2.imwrite('cover_v4_noText.png',res)
cv2.imwrite('/tmp/v4.png',cv2.resize(res,(528,745)))
print(top,side)
