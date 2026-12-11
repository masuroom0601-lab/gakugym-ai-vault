F="python3 finish_page.py"
python3 fix_dark_top.py ep05_p18_raw.png ep05_p18_raw_fix.png 1536 && python3 -c "
from PIL import Image
import numpy as np
a=np.array(Image.open('ep05_p18_raw_fix.png').convert('L')).astype(float)
reg=a[1130:1536]; lo,hi=np.percentile(reg,1),np.percentile(reg,99.5)
a[1130:1536]=np.clip((reg-lo)/(hi-lo),0,1)**0.75*255
w=a[1140:1400,300:870]; l2,h2=np.percentile(w,2),np.percentile(w,99.5); a[1140:1400,300:870]=np.clip((w-l2)/(h2-l2),0,1)**0.6*255
Image.fromarray(a.astype('uint8')).convert('RGB').save('ep05_p18_raw_fix2.png')" && AUTOPLACE=0 AUTOFS=0 WHITE=245 GAMMA=0.8 BLACK=35 $F ep05_p18_raw_fix.png ep05_p18_final.png 'oval|274|216|……っていうかさ、シロが¶あのとき、イヅルくんを¶追い出したからじゃん!|20|10|xx' 'oval|921|692|は!?¶お前だって¶「足引っ張ってる」¶って笑ってただろ!|20|9|xx' 'oval|433|705|わたくしは、¶最初から¶反対でしたよ?|20|7|xx' 'oval|776|975|……追い出すと決めたのは部長だろう|20|9|xx' >/dev/null && AUTOPLACE=0 AUTOFS=0 WHITE=245 GAMMA=0.8 BLACK=18 $F ep05_p18_raw_fix2.png ep05_p18_bot.png 'box|930|1190|責任のなすりつけ合いが、部室に響く|16|9' >/dev/null && python3 -c "
from PIL import Image
a=Image.open('ep05_p18_final.png').convert('L'); b=Image.open('ep05_p18_bot.png').convert('L')
a.paste(b.crop((0,1024,1000,1414)),(0,1024)); a.save('ep05_p18_final.png')"
python3 -c "
import cv2, numpy as np
from PIL import Image
a=np.array(Image.open('ep05_p18_final.png').convert('L'))
x0,x1,y0,y1=316,812,1030,1258   # 窓の中(4人)だけ、線と網点を太く・濃くする
r=a[y0:y1,x0:x1]; a[y0:y1,x0:x1]=cv2.erode(r,np.ones((2,2),np.uint8))
Image.fromarray(a).save('ep05_p18_final.png')"

