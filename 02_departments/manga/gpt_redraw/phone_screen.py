"""網点の仕上げのあとで、スマホの白い画面に、勇者サークル公式SNSの画面をはめこむ(画面の傾きに合わせる)。
使い方: python3 phone_screen.py 元の絵 仕上げた原稿 x0 y0 x1 y1 種類(post=投稿画面 / old=半年前の投稿)
x0..y1 は、元の絵(1024x1536)の上で、スマホの画面をふくむ範囲"""
import sys,cv2,numpy as np
sys.path.insert(0,'../tools'); import page_compose as pc
from PIL import Image,ImageDraw,ImageFont
rawp,outp=sys.argv[1],sys.argv[2]; x0,y0,x1,y1=map(int,sys.argv[3:7]); kind=sys.argv[7]
raw=np.array(Image.open(rawp).convert('L').resize((1024,1536)))
pg=np.array(Image.open(outp).convert('L')); H0,W0=pg.shape
k=889/1024; A=np.float32([[k,0,56],[0,k,40]])
b=(raw[y0:y1,x0:x1]>int(__import__('os').environ.get('THR',232))).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(b,4)
i=1+np.argmax(st[1:,4]); m=np.zeros(raw.shape,np.uint8); m[y0:y1,x0:x1]=(l==i)*255
m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8))
cnt,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
box=cv2.boxPoints(cv2.minAreaRect(max(cnt,key=cv2.contourArea)))
c=box.mean(0); ang=np.arctan2(box[:,1]-c[1],box[:,0]-c[0])
tl,tr,br,bl=[box[np.argmin(np.abs(((ang-a+np.pi)%(2*np.pi))-np.pi))] for a in (-2.4,-0.7,0.7,2.4)]
import os
if os.environ.get('QUAD'):  # 四隅(左上,右上,右下,左下)を元の絵の座標で指定。白い部分との重なりだけに文字を入れる
    q=list(map(float,os.environ['QUAD'].split(','))); tl,tr,br,bl=[np.float32(q[i:i+2]) for i in (0,2,4,6)]
    qm=np.zeros(raw.shape,np.uint8); cv2.fillPoly(qm,[np.int32([tl,tr,br,bl])],255); m=cv2.bitwise_and(m,qm)
def _scr_out(tl,tr,br,bl):   # エディター用: 使った四隅(元の絵の座標)を書き出す
    if os.environ.get('SCREEN_OUT'):
        import json; f=os.environ['SCREEN_OUT']; L=json.load(open(f)) if os.path.exists(f) else []
        L.append(dict(kind=kind,quad=[round(float(v),1) for p in (tl,tr,br,bl) for v in p])); json.dump(L,open(f,'w'))
_scr_out(tl,tr,br,bl)
W,H=300,int(300*np.linalg.norm(bl-tl)/np.linalg.norm(tr-tl))
s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
B=lambda n:ImageFont.truetype(pc.FONT_B,n); R=lambda n:ImageFont.truetype(pc.FONT,n)
d.text((18,20),'勇者サークル 公式',font=B(24),fill=0); d.line([0,62,W,62],fill=0,width=2)
if kind=='post':
    d.text((18,80),'新しい投稿',font=B(22),fill=0)
    d.rectangle([18,120,W-18,320],outline=0,width=2); d.line([18,320,110,230,170,280,220,240,W-18,320],fill=0,width=2)
    d.text((18,336),'今日の冒険 第2層へ!',font=R(20),fill=0)
    d.rounded_rectangle([W-130,H-70,W-18,H-26],radius=10,fill=40); d.text((W-112,H-62),'投稿する',font=B(20),fill=255)
if kind=='login':
    d.text((18,90),'ログイン',font=B(26),fill=0)
    d.rectangle([18,140,W-18,186],outline=0,width=2); d.text((28,150),'yusha_circle',font=R(20),fill=0)
    d.rectangle([18,206,W-18,252],outline=0,width=2); d.text((28,216),'●●●●●●',font=R(20),fill=0)
    d.text((18,266),'パスワードが違います',font=B(20),fill=0)
    d.rounded_rectangle([18,316,W-18,366],radius=10,fill=40); d.text((W//2-44,326),'ログイン',font=B(22),fill=255)
if kind=='selfie':  # シロの個人アカウントの投稿(元の絵の1コマ目の自撮りを写真に使う)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.ellipse([10,8,38,36],outline=0,width=2); d.text((46,12),'shiro_hero',font=B(16),fill=0); d.line([0,44,W,44],fill=0,width=2)
    ph=Image.fromarray(raw[30:330,480:820]).resize((136,120)); s.paste(ph,(10,52)); d.rectangle([10,52,146,172],outline=0,width=2)
    d.text((156,60),'第1層、',font=B(17),fill=0); d.text((156,82),'余裕だった',font=B(17),fill=0)
    d.text((156,140),'♡ 2',font=B(18),fill=0)
    d.line([0,182,W,182],fill=0,width=1)
    d.text((70,186),'【コメント】',font=R(13),fill=0); d.text((70,205),'いつも19時にアップしているのに',font=R(13),fill=0)
    d.text((70,224),'早くない? もしかして第1層コケた?w',font=R(13),fill=0)
if kind=='caps':  # CAPS公式の履修登録の投稿。作った人の名前は、下のほう(アイミの指の下)に置いて隠す。左の画面のふちで切れないよう、左を広めにあける
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s); L=34
    d.ellipse([L,12,L+36,48],outline=0,width=2); d.text((L+46,16),'CAPS 公式',font=B(22),fill=0); d.line([0,60,W,60],fill=0,width=2)
    d.rectangle([L,74,W-16,250],outline=0,width=3)
    d.text((L+14,90),'履修登録で',font=B(25),fill=0); d.text((L+14,126),'失敗しない',font=B(25),fill=0); d.text((L+14,162),'5つのコツ',font=B(29),fill=0)
    for k in range(3): d.rectangle([L+14+k*76,210,L+72+k*76,240],outline=0,width=2)
    d.text((L,266),'インプレッション 13.2万',font=B(19),fill=0)
    d.text((L,298),'いいね 481  シェア 120',font=R(18),fill=0)
    import os; d.text((L+int(os.environ.get('AX',0)),H-int(os.environ.get('AY',56))),'作成: 東浜イヅル',font=R(int(os.environ.get('AS',18))),fill=0)
if kind=='apply':  # 理科実験教室の申し込み一覧(ノートPCの画面。横長。W=300,Hは縦横比で決まる)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([0,0,W,30],fill=40); d.text((10,5),'夏休み 親子理科実験教室 申し込み',font=B(15),fill=255)
    rows=[('申し込み 1','受付済'),('申し込み 2','受付済'),('……',''),('申し込み 19','受付済')]
    if H<190: rows=rows[:3]  # 低い画面では行数を減らして、下の囲みと重ならないようにする
    y0=38; step=max(17,(H-y0-56)//len(rows))
    for i,(nm,st) in enumerate(rows):
        y=y0+i*step-2; d.text((14,y),nm,font=R(13),fill=0); d.text((W-70,y),st,font=R(13),fill=0)
    d.rectangle([8,H-50,W-8,H-6],outline=0,width=2)
    d.text((14,H-46),'申し込み',font=B(13),fill=0); d.text((14,H-26),'目標30人',font=R(12),fill=0); d.text((110,H-52),'19人',font=B(32),fill=0)
if kind=='count':  # フェスの来場者数(タブレットの画面)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([0,0,W,30],fill=40); d.text((34,6),'来場者数',font=B(13),fill=255)
    d.text((W//2-70,H//2-14),'123',font=B(70),fill=0); d.text((W//2+50,H-44),'人',font=B(26),fill=0)
if kind=='cedit':  # 動画編集ソフトの画面(ノートパソコン。横長)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([0,0,W,26],fill=40); d.text((10,4),'動画編集',font=B(15),fill=255)
    pw=int(W*0.62); d.rectangle([12,36,pw,H-62],outline=0,width=2); d.polygon([(pw//2-14,(H-24)//2-16),(pw//2-14,(H-24)//2+16),(pw//2+16,(H-24)//2)],fill=0)
    d.text((pw+16,40),'〇〇大生の1日に',font=R(13),fill=0); d.text((pw+16,58),'密着してみた',font=R(13),fill=0)
    d.rectangle([pw+16,96,W-12,122],fill=40); d.text((pw+22,100),'書き出し完了',font=B(14),fill=255)
    for k in range(3): d.rectangle([12+k*int(pw*0.34),H-48,12+k*int(pw*0.34)+int(pw*0.3),H-18],outline=0,width=2)
if kind=='cpost':  # スマホの投稿画面(CAPS公式)。左のふちが斜めに切れるので、左を広くあける
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s); L=44
    d.ellipse([L,14,L+34,48],outline=0,width=2); d.text((L+42,18),'CAPS 公式',font=B(20),fill=0); d.line([0,62,W,62],fill=0,width=2)
    d.text((L,84),'〇〇大生の1日に',font=B(21),fill=0); d.text((L,112),'密着してみた',font=B(21),fill=0)
    d.text((L,148),'書き出し完了',font=R(15),fill=0)
    d.rounded_rectangle([L+90,H-52,L+190,H-20],radius=9,fill=40); d.text((L+104,H-48),'投稿する',font=B(17),fill=255)
if kind=='cvideo':  # 動画の再生画面(再生数とコメント)。下は指で隠れるので、コメントは上に詰める
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s); L=26
    d.ellipse([L,10,L+26,36],outline=0,width=2); d.text((L+34,12),'CAPS 公式',font=B(16),fill=0); d.line([0,44,W,44],fill=0,width=2)
    d.rectangle([L,54,W-L,128],outline=0,width=2); d.polygon([(W//2-11,76),(W//2-11,106),(W//2+15,91)],fill=0)
    d.text((L,134),'〇〇大生の1日に密着してみた',font=B(12),fill=0)
    d.text((L,154),'再生数  240万回',font=B(17),fill=0); d.line([L,180,W-L,180],fill=0,width=1)
    for i,t in enumerate(['大学生活、楽しみになった','次は理系の人も見たい','出てみたい!']):
        y=188+i*26; d.ellipse([L,y,L+18,y+18],outline=0,width=2); d.text((L+26,y),t,font=R(13),fill=0)
if kind=='status':  # ステータス表示の窓(ゲーム画面風)。QUAD環境変数で四隅(左上,右上,右下,左下)を指定する
    W,H=900,230; s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([4,4,W-5,H-5],outline=0,width=4); d.rectangle([14,14,W-15,H-15],outline=0,width=1)
    d.text((30,22),'ステータス',font=B(24),fill=0); d.line([26,58,W-26,58],fill=0,width=2)
    d.text((30,72),'努力値が一定量を超えました',font=B(28),fill=0)
    d.text((30,118),'スキル【無限想像】が、エクストラスキル【無限創造】に',font=B(26),fill=0)
    d.text((30,162),'進化しました',font=B(26),fill=0)
    import os
    if os.environ.get('QUAD'):
        q=list(map(float,os.environ['QUAD'].split(','))); tl,tr,br,bl=[np.float32(q[i:i+2]) for i in (0,2,4,6)]
        m=np.zeros(raw.shape,np.uint8); cv2.fillPoly(m,[np.int32([tl,tr,br,bl])],255)
if kind=='banner':  # ステージの横断幕(横書きの大きな文字)。QUAD=四隅(左上,右上,右下,左下)を元の絵の座標で指定
    import os
    W,H=1200,240; s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([8,8,W-9,H-9],outline=0,width=5)
    t='CAPS ENTERTAINMENT FES'; sz=104
    while True:
        f1=B(sz); bb=d.textbbox((0,0),t,font=f1)
        if bb[2]-bb[0]<W-150 or sz<30: break
        sz-=4
    d.text(((W-(bb[2]-bb[0]))//2-bb[0],(H-(bb[3]-bb[1]))//2-bb[1]),t,font=f1,fill=0)
    q=list(map(float,os.environ['QUAD'].split(','))); tl,tr,br,bl=[np.float32(q[i:i+2]) for i in (0,2,4,6)]
    m=np.zeros(raw.shape,np.uint8); cv2.fillPoly(m,[np.int32([tl,tr,br,bl])],255)
if kind=='cnavi':  # CAPSナビ リリースのスマホ画面
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([0,0,W,60],fill=40); d.text((18,16),'CAPSナビ',font=B(26),fill=255)
    d.rounded_rectangle([20,90,W-20,200],radius=12,outline=0,width=3); d.text((36,108),'リリースしました',font=B(24),fill=0); d.text((36,150),'時間割・空きコマ・イベント',font=R(17),fill=0)
    for k in range(3): d.rectangle([20,230+k*46,W-20,266+k*46],outline=0,width=2)
    d.rounded_rectangle([W//2-60,H-70,W//2+60,H-26],radius=10,fill=40); d.text((W//2-44,H-62),'はじめる',font=B(20),fill=255)

if kind=='p17':  # 第5話17ページ 2段目: シロが奪い取ったスマホ(横長の画面。高さが小さい)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.ellipse([8,6,26,24],outline=0,width=2); d.text((32,6),'CAPS 公式',font=B(16),fill=0); d.line([0,30,W,30],fill=0,width=2)
    d.text((10,36),'CAPS ENTERTAINMENT FES',font=B(17),fill=0)
    d.text((10,60),'企画・制作:イヅル',font=B(15),fill=0)
    d.text((10,84),'いいね 481  シェア 120',font=R(13),fill=0)

if kind=='p19':  # 第5話19ページ 1段目: OBからのメッセージ(縦長の画面)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([0,0,W,int(H*0.1)],fill=40); d.text((14,int(H*0.012)),'勇者サークル OB',font=B(max(14,int(H*0.06))),fill=255)
    top=int(H*0.14); fs=max(13,int(H*0.058)); gap=int((H-top-int(H*0.05))/7)
    d.rounded_rectangle([10,top-8,W-10,H-int(H*0.03)],radius=12,outline=0,width=3)
    t=['去年は春のうちに','第3層まで行ったのに、','今年はまだ第1層だって?','公式SNSも、全然','更新されてないぞ。','部長として、','しっかりしろよ']
    for k,x in enumerate(t): d.text((22,top+k*gap),x,font=B(fs),fill=0)

if kind=='p09':  # 第1話9ページ 4コマ目: 退出の通知(縦長の画面)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([0,0,W,int(H*0.09)],fill=40); d.text((16,int(H*0.012)),'メッセージ',font=B(max(14,int(H*0.05))),fill=255)
    fs=max(14,int(H*0.058)); top=int(H*0.22)
    d.rounded_rectangle([12,top-12,W-12,top+int(fs*4.6)],radius=14,outline=0,width=3)
    for k,t in enumerate(['勇者サークル','(グループ)から','退出させられ','ました']): d.text((26,top+k*int(fs*1.1)),t,font=B(fs),fill=0)

if kind=='leave':  # 2巻 第8話ダイジェスト: グループLINEの退会通知(縦長の画面)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([0,0,W,int(H*0.09)],fill=40); d.text((16,int(H*0.012)),'トーク',font=B(max(14,int(H*0.05))),fill=255)
    fs=max(13,int(H*0.052)); top=int(H*0.24)
    d.rounded_rectangle([10,top-12,W-10,top+int(fs*5.7)],radius=int(fs*0.9),outline=0,width=3)
    for k,t in enumerate(['「勇者サークル」','のグループLINE','を退会しました']): d.text((20,top+k*int(fs*1.15)),t,font=B(fs),fill=0)

if kind=='rec':  # スマホの録画画面(白紙の画面に、左上の「●REC」だけ)
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    f=B(max(16,int(H*0.16))); d.ellipse([int(W*0.05),int(H*0.10),int(W*0.05)+int(H*0.14),int(H*0.10)+int(H*0.14)],fill=0); d.text((int(W*0.05)+int(H*0.2),int(H*0.07)),'REC',font=f,fill=0)
if kind=='skill':  # 「スキル:【無限想像】」(ゲーム画面風の小さな窓。QUADで位置を指定)
    W,H=900,180; s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s)
    d.rectangle([4,4,W-5,H-5],outline=0,width=5); d.rectangle([14,14,W-15,H-15],outline=0,width=1)
    d.text((34,18),'ステータス',font=B(30),fill=0); d.line([30,60,W-30,60],fill=0,width=2)
    d.text((40,72),'スキル:【無限想像】',font=B(62),fill=0)
    import os
    q=list(map(float,os.environ['QUAD'].split(','))); tl,tr,br,bl=[np.float32(q[i:i+2]) for i in (0,2,4,6)]
    m=np.zeros(raw.shape,np.uint8); cv2.fillPoly(m,[np.int32([tl,tr,br,bl])],255)

CRED='企画・制作:イヅル'
if kind=='p16a':  # 第5話16ページ 画面2: 履修登録の投稿
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s); L=26; cy=74
    d.ellipse([L,16,L+36,52],outline=0,width=3); d.text((L+46,20),'CAPS 公式',font=B(26),fill=0); d.line([0,66,W,66],fill=0,width=3)
    d.rectangle([L,104,W-20,300],outline=0,width=4)
    d.text((L+14,116),'履修登録で',font=B(30),fill=0); d.text((L+14,160),'失敗しない',font=B(30),fill=0); d.text((L+14,206),'5つのコツ',font=B(36),fill=0)
    d.text((L,330),'いいね 481  シェア 120',font=R(20),fill=0)
if kind=='p16b':  # 画面3: 〇〇大生の1日に密着してみた
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s); L=44; cy=48; credx=44
    d.ellipse([L,10,L+26,36],outline=0,width=2); d.text((L+34,12),'CAPS 公式',font=B(16),fill=0); d.line([0,44,W,44],fill=0,width=2)
    d.rectangle([L,68,W-L,132],outline=0,width=2); d.polygon([(W//2-10,86),(W//2-10,114),(W//2+14,100)],fill=0)
    d.text((L,138),'〇〇大生の1日に',font=B(19),fill=0); d.text((L,162),'密着してみた',font=B(19),fill=0)
if kind=='p16c':  # 画面4: フェスの告知
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s); L=22; cy=56
    d.rectangle([5,5,W-6,H-6],outline=0,width=3)
    d.text((L,14),'告知',font=B(18),fill=0); d.line([L,48,W-L,48],fill=0,width=2)
    for k,t in enumerate(['CAPS','ENTERTAINMENT','FES']):
        d.text((L,82+k*34),t,font=B(28 if k!=1 else 20),fill=0)
if kind=='p16d':  # 画面5: アプリ「CAPSナビ」の紹介
    s=Image.new('L',(W,H),255); d=ImageDraw.Draw(s); cy=58
    d.rectangle([0,0,W,52],fill=40); d.text((16,12),'CAPSナビ',font=B(24),fill=255)
    d.rounded_rectangle([18,86,W-18,178],radius=12,outline=0,width=3); d.text((32,98),'アプリ紹介',font=B(22),fill=0); d.text((32,134),'時間割・空きコマ・イベント',font=R(15),fill=0)
if kind in ('p16a','p16b','p16c','p16d'):
    d=ImageDraw.Draw(s); f=B(14 if kind=='p16a' else 12); bb=d.textbbox((0,0),CRED,font=f)
    d.text((credx if 'credx' in dir() else W-(bb[2]-bb[0])-14,cy),CRED,font=f,fill=0)
dst=(np.c_[np.float32([tl,tr,br,bl]),np.ones(4)]@A.T).astype(np.float32)
Mx=cv2.getPerspectiveTransform(np.float32([[0,0],[W,0],[W,H],[0,H]]),dst)
w=cv2.warpPerspective(np.array(s),Mx,(W0,H0),flags=cv2.INTER_AREA,borderValue=255)
mm=cv2.erode(cv2.warpAffine(m,A,(W0,H0)),np.ones((3,3),np.uint8)); pg[mm>0]=w[mm>0]
Image.fromarray(pg).save(outp)
