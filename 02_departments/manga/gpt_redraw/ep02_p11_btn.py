"""第2話11ページ 2コマ目: 「投稿する」ボタンが薄くて読みにくいので、ボタンを濃くする"""
import numpy as np
from PIL import Image
a=np.array(Image.open('ep02_p11_raw.png').convert('L')).astype(np.float32)
x0,y0,x1,y1=170,470,700,660
r=a[y0:y1,x0:x1]; m=(r>90)&(r<175)
r=np.where(m,r*0.45,r); a[y0:y1,x0:x1]=r
Image.fromarray(a.astype('uint8')).convert('RGB').save('ep02_p11_raw_btn.png')
