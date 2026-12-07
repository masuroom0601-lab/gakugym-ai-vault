"""第7話p24(おかえり)の最後の大ゴマを、D助の髪型を直したもの(ChatGPT)で置き換える。raw v6 → v7"""
from PIL import Image
r=Image.open('ep07_p20_raw_v6.png').convert('RGB'); n=Image.open('ep07_p20_panelBottom_new.webp').convert('RGB')
x0,y0,x1,y1=63,1100,1022,1523
r.paste(n.resize((x1-x0,y1-y0),Image.LANCZOS),(x0,y0)); r.save('ep07_p20_raw_v7.png')
