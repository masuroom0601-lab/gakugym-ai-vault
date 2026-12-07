"""第7話p24(おかえり)の最後の大ゴマを、D助の髪型を直し浮いた腕を消したもの(ChatGPT)で置き換える。raw v6 → v7"""
from PIL import Image
from paste_cover_fit import cover_paste
r=Image.open('ep07_p20_raw_v6.png').convert('RGB'); n=Image.open('ep07_p20_panelBottom_new.webp').convert('RGB')
cover_paste(r,n,(17,1021,1008,1506)); r.save('ep07_p20_raw_v7.png')
