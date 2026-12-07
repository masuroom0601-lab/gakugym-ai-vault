"""第7話p24(おかえり)の1コマ目を、D助・ヒサの顔を直したもの(ChatGPT)で置き換える。raw v5 → v6"""
from PIL import Image
r=Image.open('ep07_p20_raw_v5.png').convert('RGB'); n=Image.open('ep07_p20_panel1_new.webp').convert('RGB')
x0,y0,x1,y1=63,51,1022,416   # コマの内側
r.paste(n.resize((x1-x0,y1-y0),Image.LANCZOS),(x0,y0)); r.save('ep07_p20_raw_v6.png')
