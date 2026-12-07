"""第5話のスマホ画面(勇者サークルSNSの運用画面/○○大新聞のネットニュース)を作る(架空の画面)。出力: screens/yusha_sns_admin.png, news_site.png"""
import sys
sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
def F(s): return ImageFont.truetype(pc.FONT_B, s)
W,H=540,1000
def base():
    im=Image.new('L',(W,H),255); return im,ImageDraw.Draw(im)
# 1) 勇者サークルのSNSアカウント運用画面
im,d=base()
d.rectangle([0,0,W,70],fill=40); d.text((24,16),'アカウント運用',font=F(32),fill=255)
d.ellipse([24,96,104,176],outline=60,width=4); d.text((124,100),'勇者サークル公式',font=F(30),fill=20); d.text((124,142),'@yusha_circle',font=F(22),fill=110)
cards=[('フォロワー','312','先月比 -18'),('今月の投稿','0','件'),('最終投稿','半年前','')]
x=24
for t,v,s in cards:
    d.rectangle([x,210,x+156,350],outline=100,width=3); d.text((x+12,222),t,font=F(20),fill=100); d.text((x+12,256),v,font=F(40),fill=20); d.text((x+12,312),s,font=F(18),fill=100); x+=166
d.rectangle([24,376,W-24,450],fill=225); d.text((40,394),'更新が止まっています',font=F(28),fill=20)
d.text((24,478),'予約投稿',font=F(28),fill=20); d.line([24,520,W-24,520],fill=150,width=2)
d.text((40,560),'予約中の投稿はありません',font=F(24),fill=130)
d.text((24,640),'最近の投稿',font=F(28),fill=20); d.line([24,682,W-24,682],fill=150,width=2)
for i,t in enumerate(['冒険の記録 第3層到達!','新歓イベントのお知らせ']):
    y=700+i*92; d.rectangle([24,y,104,y+72],fill=200); d.text((120,y+8),t,font=F(24),fill=40); d.text((120,y+44),'半年前' if i==0 else '1年前',font=F(20),fill=130)
d.rounded_rectangle([60,900,W-60,968],radius=14,fill=40); d.text((W//2-70,914),'新規投稿',font=F(34),fill=255)
im.save('screens/yusha_sns_admin.png')
# 2) ○○大新聞のネットニュース
im,d=base()
d.rectangle([0,0,W,84],fill=40); d.text((24,18),'○○大新聞',font=F(40),fill=255); d.text((W-130,36),'ONLINE',font=F(22),fill=255)
x=24
for t in ['トップ','学内','サークル','スポーツ']:
    d.text((x,100),t,font=F(24),fill=40 if t=='サークル' else 130); x+=118
d.line([24,140,W-24,140],fill=150,width=2); d.rectangle([24,140,142+24,144],fill=40)
d.rectangle([24,164,W-24,430],fill=215)
d.polygon([(24,430),(150,300),(240,380),(340,250),(W-24,430)],fill=140)
d.text((24,452),'名門勇者サークル、',font=F(44),fill=10); d.text((24,506),'第1層攻略失敗か？',font=F(44),fill=10)
d.text((24,574),'学内ニュース',font=F(20),fill=120)
d.text((24,614),'昨年は第3層まで進んだ同サークル。今季は…',font=F(22),fill=70)
d.line([24,670,W-24,670],fill=150,width=2)
for i,t in enumerate(['学食の新メニューが話題に','図書館の開館時間を延長へ','春の新歓、各サークルが盛況']):
    y=690+i*92; d.rectangle([24,y,134,y+72],fill=205); d.text((150,y+8),t,font=F(24),fill=30); d.text((150,y+44),'学内ニュース',font=F(18),fill=130)
im.save('screens/news_site.png')
