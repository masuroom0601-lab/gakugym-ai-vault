"""第5話16ページ: YouTubeの再生画面。インタビュー中のイヅル(マイクを向けている)と学生を、動画の中に入れる。出力: screens/video_player_izuru.png"""
from PIL import Image, ImageDraw
import numpy as np
g0=Image.open('ep03_p17_raw_new.png').convert('L').crop((40,722,500,1090))
i=Image.open('ep05_p10_raw.png').convert('L').resize((1024,1536)).crop((235,120,520,620))
W,H=1170,590
vid=Image.new('L',(W,H),200)
g=g0.resize((int(g0.width*1.62),int(g0.height*1.62)),Image.LANCZOS); vid.paste(g,(0,H-g.height))
i=i.resize((int(i.width*1.5),int(i.height*1.5)),Image.LANCZOS)
a=np.full((i.height,i.width),255.0); w=90
for x in range(w): a[:,x]=255*x/w
vid.paste(i,(W-i.width,-15),Image.fromarray(a.astype('uint8')))
# マイクを持つ手を、イヅルの前に重ねる(学生の画像の右端の部分)
hand=g.crop((540,0,g.width,g.height)); ha=np.full((hand.height,hand.width),255.0)
for x in range(40): ha[:,x]=255*x/40
vid.paste(hand,(540,H-g.height),Image.fromarray(ha.astype('uint8')))
d=ImageDraw.Draw(vid); d.rectangle([0,H-8,W,H],fill=90); d.rectangle([0,H-8,430,H],fill=40)
p=Image.open('screens/video_player_caps.png').convert('L')
p.paste(vid,(0,0)); p.save('screens/video_player_izuru.png')
