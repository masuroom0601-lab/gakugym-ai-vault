"""1話34ページ1コマ目(椎菜のネクタイなし版)を原画に差し替える。ep01_p33_raw_old_before344.png が元"""
from PIL import Image
raw=Image.open('ep01_p33_raw_old_before344.png').convert('RGB')
new=Image.open('ep01_p34_panel1_new.webp').convert('RGB'); w,h=new.size
new=new.crop((10,10,w-10,h-10)).resize((972-35,386),Image.LANCZOS)
raw.paste(new,(35,0)); raw.save('ep01_p33_raw.png')
