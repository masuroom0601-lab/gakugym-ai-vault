"""vol2/ep08_name.py から、ChatGPTに貼る指示文を作る: python3 vol2/make_prompts.py  → vol2/ep08/指示文/pNN.md"""
import importlib.util, os, re
here = os.path.dirname(os.path.abspath(__file__)); EP = os.environ.get('EP', '08'); out = os.path.join(here, 'ep' + EP, '指示文')
spec = importlib.util.spec_from_file_location('n', os.path.join(here, 'ep%s_name.py' % EP)); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
R5 = 'refs_ep05/'
REFS = [('イヅル', [(R5 + 'ref_イヅル.jpg', 'イヅル(少しくせのある黒髪、前髪あり、穏やかな目、グレーのフード付きパーカー。眼鏡なし)')] if EP < '11' else [(R5 + 'ref_イヅル.jpg', 'イヅルの顔(少しくせのある黒髪、前髪あり、穏やかな目。眼鏡なし。※服はこの絵ではなく、次の「スーツ姿」の見本に合わせる)'), ('vol2_izuru_suit_ref.png', 'イヅルのスーツ姿(インターン中はずっとこの服。紺のスーツ、白シャツ、ネクタイ、肩にバッグ)')]),
        ('椎菜', [(R5 + 'ref_椎菜_全身.jpg', '椎菜の全身(白に近い髪、前髪ぱっつん、後ろの黒いリボン、黒いチョーカー。白いブラウスに首元の細い黒いリボン、黒いベルト、グレーのワイドパンツ、ローファー。ネクタイとスカートはなし)'), (R5 + 'ref_椎菜_首上.jpg', '椎菜の顔(首から上だけ)')]),
        ('美央', [(R5 + 'ref_美央.jpg', '美央の顔(ゆるく波打つ長い髪、アホ毛、花の髪かざり)'), ('vol2_mio_casual_ref.png', '美央の私服(第8話はこの服。白黒のトーンで、ケーブル編みのニットとフレアスカート)')]),
        ('ヒサ', [(R5 + 'ref_ヒサ_新しい服.jpg', 'ヒサ(ライトグレーのMA-1型ブルゾン+黒いTシャツ、首にヘッドホン)。フード付きの服・パーカー・チェック柄は着ない。ヘッドホンは画面にただ1つ(ヒサだけ)')]),
        ('D助', [(R5 + 'ref_D助.jpg', 'D助(金髪のツンツン髪、丸いサングラス、明るい上着、白Tシャツ。ヘッドホンはしない)')]),
        ('セーター', [(R5 + 'ref_セーター笑顔_ep01p26.jpg', 'セーターさん(椅子の背にかかった服だけの姿。笑顔。目が2つ、1着だけ)')]),
        ('鍋さん', [(R5 + 'ref_鍋さん・ハニワ君.jpg', '鍋さんとハニワ君')]), ('ハニワ', [(R5 + 'ref_鍋さん・ハニワ君.jpg', '鍋さんとハニワ君')]),
        ('シロ', [(R5 + 'ref_シロ.jpg', 'シロ(勇者サークルの代表)')]), ('アイミ', [(R5 + 'ref_アイミ.jpg', 'アイミ')]), ('リュウセイ', [(R5 + 'ref_リュウセイ.jpg', 'リュウセイ')]), ('タマキ', [(R5 + 'ref_タマキ.jpg', 'タマキ')]),
        ('中村仁', [('vol2_nakamura_ref.png', '中村仁(黒に近い短髪、細身、シャツにベスト、鋭い目つき)')]), ('桐谷', [('vol2_kiritani_ref.png', '桐谷(ショートボブの女性。ブラウスにカーディガン)')]),
        ('実春', [('vol2_ut_ref.png', '実春(西城院実春。明るい色の外ハネ髪、ピアス、ネックレス、扇子)')])]
SHOT = {'扉': '扉絵', '大ゴマ': '大きなコマ', 'L': '引きの絵(全身・背景まで)', 'M': '腰から上', 'B': '胸から上', 'UP': '顔や物のアップ', '想像': '想像の絵(淡い囲み)', '回想': '回想の絵(細い枠)', '黒ベタ': '真っ黒なコマ'}
HEAD = """添付した絵を参考に、日本の漫画の1ページを描いてください。縦長(2:3)の画像にしてください。
{att}
1枚目は私が描いている漫画のコマを集めたもので、これと【まったく同じ画風】(細めの線、アニメ調の顔、白っぽい肌、灰色の平坦なトーン)で描いてください。キャラクターの顔・髪型・服は、それぞれの見本のとおりにそろえてください。{extra}
"""
TAIL = """
【守ってほしいこと】
- 顔と髪は1枚目の見本と同じく線画中心で描く。目の中の細かいハイライト、頬や髪のなめらかなグラデーション、つやのある塗りは使わない(いわゆるAIイラストの「マスターピース顔」にしない)。影は灰色の平坦なトーンだけにする
- 文字・セリフ・フキダシ・効果音は一切描かない。あとで文字を入れるので、各コマに少し空いたところを残す
- 墨の飛び散り、しみ、黒い筆の跡を描かない
- コマの枠線は黒くはっきり、コマの間は白い余白。「裁ち切り」と書いたコマは、ページの端まで絵を広げる
- 1つのコマに描く人物は、書いてある人数だけ。ほかの人物を足さない
- 日本の漫画なので、右から左、上から下に読む
"""
os.makedirs(out, exist_ok=True)
for pno in sorted(m.PAGES):
    if EP == '08' and pno in (2, 3, 4): continue
    rows = m.PAGES[pno]; text = ' '.join(p[2] + ' ' + ' '.join(p[3]) for r in rows for p in r[1]); atts = []
    if EP == '12':   # 第12話: 見本の選択は絵の説明だけで決める(セリフ・白紙コマは除く)。白紙コマの説明からはファイル名を消す
        import re as _re
        text = ' '.join(p[2] for r in rows for p in r[1] if '【別描き】' not in p[2])
        rows = [(r[0], [(p[0], p[1], _re.sub(r'(。?)(vol2/\S+?\.png)?(。)?このコマは白紙にする', '。このコマは白紙(空のコマ)にする', _re.sub(r'(\(|、)vol2/ep12/raw/blur/\w+\.png', '', p[2])), p[3]) + tuple(p[4:]) for p in r[1]]) + tuple(r[2:]) for r in rows]
    for key, fl in REFS:
        if key == '美央' and False: pass
        if key in text:
            if EP == '12' and key == 'イヅル' and pno < 18: fl = [(R5 + 'ref_イヅル.jpg', 'イヅル(少しくせのある黒髪、前髪あり、穏やかな目、グレーのフード付きパーカー。眼鏡なし)')]
            for f, d in fl:
                if f not in [x[0] for x in atts]: atts.append((f, d))
    if 'オフィス' in text or (EP == '11' and pno <= 16) or (EP == '12' and pno >= 18): atts.append(('vol2_office_ref.png', 'Maspicaのオフィスの背景(デスクの並び・窓・会議スペースはこのとおり)'))
    if (any(w in text for w in ('部室', 'ソファ', 'ドア')) or (EP == '12' and 7 <= pno <= 16)) and 'オフィス' not in text and not (EP == '11' and pno <= 16) and not (EP == '12' and pno >= 18): atts.append(('ref_部室.jpg', 'CAPSの部室の背景(窓・ソファ・テーブルの配置はこのとおり)'))
    if EP == '08' and pno == 1: atts.insert(0, ('vol2_cover.png', '2巻の表紙(カラー)。構図・人物の位置・夕方の光はこのとおりに、白黒の漫画の絵にする'))
    att = '\n'.join('%d枚目(添付%d): %s' % (i + 2, i + 2, d) for i, (f, d) in enumerate(atts))
    files = ', '.join(['style_ref_gpt.jpg'] + [f for f, _ in atts])
    lay = []
    tot = sum(r[0] for r in rows)
    for ri, r in enumerate(rows, 1):
        hh = round(r[0] / tot * 10, 1); ps = r[1]; tw = sum(p[0] for p in ps)
        head = '%d段目(高さ約%s割)' % (ri, hh)
        if len(ps) > 1: head += ': %d等分ではなく幅の比 ' % len(ps) + ':'.join(str(round(p[0] / tw * 10, 1)) for p in ps) + '(右のコマから)'
        if r[2:] and r[2].get('tilt'): head += '。この段の下の境目は少し斜め'
        lay.append(head)
        for n, p in enumerate(ps, 1):
            o = p[4] if len(p) > 4 else {}; tag = ''.join(t for t, k in (('・ページの端まで絵を広げる(裁ち切り)', 'bleed'), ('・枠なしで背景にとけこむ', 'noframe'), ('・キャラクターが枠から少しはみ出す', 'breakout')) if o.get(k))
            sl = '・左の境目を斜めにする' if o.get('slant') else ''
            lay.append('  - %s[%s]%s%s: %s' % ('右のコマ' if len(ps) > 1 and n == 1 else ('左のコマ' if len(ps) > 1 and n == len(ps) else ('まん中のコマ' if len(ps) > 1 else 'コマ')), SHOT.get(p[1], p[1]), tag, sl, p[2]))
    extra = ''
    if EP == '12' and '【別描き】' in text: extra += '\n「【別描き】」と書いたコマは、絵を描かず、枠線だけの【真っ白な空のコマ】にする(あとで私が別の絵を貼る)。そのコマの中に、人物・背景・文字は何も描かない。'
    if 'アドバイザー' in text: extra += '\nアドバイザーは、黒髪をひとつ結びにした眼鏡の女性(紺のスーツ、落ち着いた大人)。このページに出る同一人物なので、全コマで同じ顔・服にそろえる。'
    if EP == '08' and pno == 1: extra = '\nこれは第8話の扉絵(白黒)です。2巻の表紙(別に描いたカラーの絵。01_表紙.md)と同じ構図で、白黒の漫画の絵にしてください。表紙ができてから、その絵を2枚目に添付して描く。'
    open(os.path.join(out, 'p%02d.md' % pno), 'w').write('# 第%d話 %s\n添付する絵(この順): %s\n\n## ChatGPTに貼る文\n' % (int(EP), '8ページと9ページの間の追加ページ(保存名 p23_raw.png)' if EP == '08' and pno == 23 else '6ページと7ページの間の追加ページ(保存名 p24_raw.png)' if EP == '08' and pno == 24 else '%dページ' % pno, files) + HEAD.format(att=att, extra=extra) + '\n【コマ割り】\n' + '\n'.join(lay) + '\n' + TAIL)
print(len(os.listdir(out)), '個')
