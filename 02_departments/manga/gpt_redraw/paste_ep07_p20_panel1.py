"""第7話p24(おかえり)の1コマ目を、D助・ヒサの顔を直したもの(ChatGPT)で置き換える。raw v5 → v6"""
from PIL import Image
from paste_cover_fit import cover_paste
r=Image.open('ep07_p20_raw_v5.png').convert('RGB'); n=Image.open('ep07_p20_panel1_new.webp').convert('RGB')
cover_paste(r,n,(17,11,1008,428)); r.save('ep07_p20_raw_v6.png')
