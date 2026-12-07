"""第2話のスマホ画面(シラバスのサイト/投稿完了/いいね通知)を作る(架空の画面)。出力: screens/syllabus.png, post_done.png, notif.png"""
import sys
sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image, ImageDraw, ImageFont
def F(s): return ImageFont.truetype(pc.FONT_B, s)
W,H=540,1000
def base():
    im=Image.new('L',(W,H),255); return im,ImageDraw.Draw(im)
# 1) シラバス検索サイト(架空の大学)
im,d=base()
d.rectangle([0,0,W,70],fill=40); d.text((24,16),'○○大学  シラバス',font=F(34),fill=255)
d.rectangle([24,100,W-24,160],outline=60,width=3); d.text((40,112),'科目名・教員名で検索',font=F(28),fill=150)
d.rectangle([W-150,100,W-24,160],fill=60); d.text((W-130,112),'検索',font=F(30),fill=255)
d.text((24,190),'2年次 履修登録のご案内',font=F(30),fill=30)
rows=['履修登録の手引き(新入生向け)','科目一覧(前期)','時間割の組み方','履修上限単位数について','必修科目と選択科目','履修登録の変更・取消']
y=250
for r in rows:
    d.rectangle([24,y,W-24,y+84],outline=150,width=2); d.text((44,y+22),r,font=F(28),fill=40); d.text((W-60,y+20),'›',font=F(40),fill=120); y+=100
d.text((24,y+10),'シラバス閲覧にはログインが必要です',font=F(22),fill=120)
im.save('screens/syllabus.png')
# 2) 投稿完了
im,d=base()
d.rectangle([0,0,W,70],fill=40); d.text((24,16),'CAPS',font=F(34),fill=255)
cx,cy=W//2,230
d.ellipse([cx-100,cy-100,cx+100,cy+100],fill=40)
d.line([cx-48,cy,cx-12,cy+40,cx+54,cy-40],fill=255,width=18)
t='投稿しました!'; bb=d.textbbox((0,0),t,font=F(52)); d.text((cx-(bb[2]-bb[0])//2,380),t,font=F(52),fill=20)
t2='新入生に届きますように'; bb=d.textbbox((0,0),t2,font=F(28)); d.text((cx-(bb[2]-bb[0])//2,460),t2,font=F(28),fill=110)
d.rectangle([60,540,W-60,840],outline=120,width=3)
d.rectangle([60,540,W-60,640],fill=225); d.text((80,568),'履修登録で失敗しない5つのコツ',font=F(26),fill=40)
d.text((80,670),'サークルの選び方',font=F(24),fill=110); d.text((80,710),'空きコマの過ごし方',font=F(24),fill=110)
d.rounded_rectangle([120,890,W-120,960],radius=16,fill=40); d.text((cx-60,903),'閉じる',font=F(36),fill=255)
im.save('screens/post_done.png')
# 3) いいね通知の一覧
im,d=base()
d.rectangle([0,0,W,70],fill=40); d.text((24,16),'通知',font=F(34),fill=255)
names=['ミサキ','ハルト','リコ','ソウタ','ナナミ','カイト','ユイ','ダイキ','アヤ','レン','ミオ','タクミ']
y=90
for i,n in enumerate(names):
    d.ellipse([24,y+6,92,y+74],fill=190-(i%4)*30); d.text((110,y+8),f'{n}さんがいいねしました',font=F(25),fill=20)
    d.text((110,y+46),f'{i*3+1}分前' if i<4 else f'{i+1}時間前',font=F(20),fill=130)
    d.rounded_rectangle([W-70,y+14,W-24,y+64],radius=8,fill=200); y+=84
im.save('screens/notif.png')

# 4) 投稿完了(横長・p12 1コマ目用)
im=Image.new('L',(1000,450),255); d=ImageDraw.Draw(im)
d.rectangle([0,0,1000,60],fill=40); d.text((24,10),'CAPS',font=F(34),fill=255)
d.ellipse([90,130,310,350],fill=40); d.line([140,240,190,290,265,190],fill=255,width=20)
d.text((350,150),'投稿しました!',font=F(78),fill=20); d.text((350,260),'新入生に届きますように',font=F(40),fill=110)
im.save('screens/post_done_wide.png')
