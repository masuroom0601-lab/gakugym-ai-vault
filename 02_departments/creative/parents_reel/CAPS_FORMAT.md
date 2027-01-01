# caps 型(CAPS navi 式)の台本の書き方

2026-12-30 作成。CAPS navi の10万回再生リール5本の分析(`../caps_navi_analysis.md`)をもとにした型。
描画は `caps.js`(セット・物・テロップ)+ `scene.html` の `T.caps` + `render.js`(声・BGM・効果音)。
④保護者(タイプ別・NG→OK→研究→用語→まとめ)も、③大学・学部研究(学問紹介・大学紹介)も、この型で書ける。

## 決まりごと
- **1カット=1フレーズ**(`nar` 26文字まで、1行13文字まで、「/」で改行)。カットは10〜26個、全体で35〜50秒。
- カットごとに `set`(場所)と `cam`(カメラ)を変える。同じ場所が続くときはカメラを変える。
- 「困った」は使わない。話は「でも」「ところが」「そこで」で転がす。
- 数字は `big`(上に大きく)か `obj`(柱など)で絵にする。出どころは `src`(字幕のすぐ下に小さく)。
- 最後は自動で出だしのカットに戻る(ループ)。`loop_nar` にコメントを誘う問いを書く。
- BGM は流しっぱなし。**自動では止めない**(2026-12-30 益田さん「BGMが一瞬途切れるのが気になる」)。止めたいカットにだけ `"pause": true` を書く。
- **Instagram の隠れる場所をよける**(2026-12-30 益田さん指示): 題・左上の札・大きな数字は上から220px より下、最後の問いは右のボタン列をよけて置く(`review/safe_zone.json`)。
  `render.js` が描きながら文字・キャラ・物の位置を調べ、重なりを `<動画>.layout.json` とログに出す。完成動画チェック担当も `zone-*.jpg` で確かめる。
- 寄りのカメラで、話していない人が画面の左右の端にかかる(一部だけ映る)ときは、そのカットではその人を映さない(自動)。黒板などの物は、カメラが寄りきった位置で画面に収まるよう自動で横にずらす。
- 学べる大学の一覧は `sum` カードで出す(例 `{"h":"行動経済学が学べる大学(例)","t":"大阪大学/明治学院大学/南山大学"}`)。大学名は公式サイト(学部・ゼミ・授業・研究所の紹介)で確かめ、`src` に出どころを書く。
- 効果音は自動: 数字・カード・一言が出る時「ポン」、用語は「ジャーン」、まとめは「キラーン」、ループは「ヒューン↑」。`"sfx": "don"` などで足せる。

## 直しの確認のしかた(2026-12-31)
**位置・文字・色の直しは静止画で確かめ、動画の書き出しは最後に1回だけ。** 静止画なら数秒、動画1本は数分かかる。

```
node render.js 台本.json 出力フォルダ --stills cuts --no-voice      # 全カット1枚ずつ
node render.js 台本.json 出力フォルダ --stills 5,17.5 --no-voice    # 秒を指定
```
- 全編の Instagram の重なりチェックも一緒に行い、ログと `出力フォルダ/layout.json` に出す。
- `--no-voice` は声を作らず、長さを文字数から見積もる(VOICEVOX がなくても動く)。本番の動画とは秒が少しずれるので、完成動画と同じ秒で見たいときは外す。
- 声の長さ・BGM・動きのなめらかさは静止画では分からない。最後の動画で確かめる。

## 全体の項目
| 項目 | 内容 |
|---|---|
| `type` | `"caps"` |
| `series` | 題の上の小さな文字(例: わが家の受験ノート / ○○学ってなに? / 大学研究) |
| `title` / `title_hl` | 題(13文字×2行まで)と赤くする語 |
| `cover` / `cover_hl` | 表紙(サムネ)の文字(9文字×2行まで) |
| `title_shots` | 題を上に出しておくカット数(既定2) |
| `cast` | 登場人物 a / b / c(3人まで)。`look`: boy / girl / mom / kid、`body`(服の色)、`label`(胸の札・6文字まで)、`lc`(札の色)、`glasses`、`voice`("名前:スタイル") |
| `sections` | 左上の札の一覧。`{"no":"その1","t":"早稲田キャンパス","c":"blue"}`。色: blue / orange / green / pink / purple / red / gray / navy |
| `loop_nar` / `loop_q` | 最後の問い(声)と、ループの画面に出す問い |
| `loop_title` | ループで大きく出す題(省略すると title) |
| `bgm` | `../bgm/tracks/` のファイル名 |
| `cap` | 画面のいちばん下の小さな注意書き(※例は創作です など) |

## カット(`shots` の1つ)の項目
| 項目 | 内容 |
|---|---|
| `nar` | ナレーション(=字幕)。必須 |
| `set` | 場所(下の表) |
| `cam` | カメラ(下の表)。`who` で寄る人を決める |
| `cast` | このカットに出る人(例 `["a"]`。`[]` で人なし)。省略で全員 |
| `pos` | 立ち位置 `{"a":[x,z]}`(x: -3〜3、z: -1〜2) |
| `act` | 動き `{"a":"run"}`(props.js の動き38種: jump cheer slump turn walk_out walk_in nod shake sleep hide think point cry panic approach proud happy run sit fall bow clap angry tremble wave look lie write facepalm shocked stretch dance tired peek dash_in spin pray giggle) |
| `mood` | 気分 `{"b":"sad"}`(happy / proud / sad / down / sleepy / panic) |
| `sec` | 左上の札(sections の番号)。次に変わるまで出しっぱなし |
| `hl` / `hlc` | 字幕で色を変える語(複数は「|」区切り)と色(red / yellow / blue / green など) |
| `big` | 上の大きな数字 `{"l":"見出し","v":"10万分の3秒","c":"yellow"}`(v は9文字まで) |
| `src` | 出どころ(44文字まで) |
| `say` | キャラの小さな一言(その人の声で読む) `{"who":"a","text":"え、そうなの?"}`(14文字まで) |
| `card` | 説明カード1〜2枚 `[{"h":"説1","i":"!","t":"力が/つく","c":"orange"}]` |
| `term` | 用語カード `{"field":"心理学","word":"成長マインドセット","yomi":"せいちょう…"}` |
| `sum` | まとめカード `{"h":"この動画のまとめ","t":"能力より/続けた行動を/ほめる","hl":"行動"}` |
| `chat` | LINE の画面(④の LINE 回)`[{"from":"kid","text":"E判定だった"},{"from":"parent","text":"..."}]`(16文字まで。最後のメッセージがポンと出る)。`"read": true` で既読。`kid_name`(全体)で相手の名前 |
| `obj` | 物(下の表)`[{"n":"money_tower","id":"t1","x":-1,"z":-1,"p":"2.2","c":"#3f7fd6"}]`。同じ id を次のカットにも書くと出たまま続き、p(高さ)は前の値から伸びる |
| `sign` | その場所の看板の文字を変える(駅の発車表示・黒板・学食の看板・掲示板のポスター「・」区切り・大学の門の名札 など) |
| `pause` | true でこのカットの直前にBGMを止める |
| `sfx` | 足したい効果音(pop / don / jaan / kira / boing / clap / dash / down / chime / rise) |

## 場所(set)
新しく作ったもの(caps.js): `plaza` 広場(夕方の街) / `station` 駅のホーム / `train` 電車の中 / `lecture` 大教室(階段教室・黒板) / `library` 図書館 / `cafeteria` 学食 / `famires` ファミレス(夜) / `oneroom` ワンルーム(夜景の窓) / `clubroom` サークルの掲示板 / `office` 会社のビル / `lab` 研究室 / `space` 宇宙 / `map` 見下ろしの町(cam は top / high) / `campus` 時計塔と大講堂・レンガの門のキャンパス(早稲田「風」。実在の建物の複製ではない) / `citynight` 夜の街(横断歩道)

これまでのもの(direction.js): `living` 居間 / `kitchen` 台所 / `study` 勉強部屋 / `bedroom` 寝室 / `outside` 外 / `classroom` 教室 / `juku` 塾 / `shrine` 神社 / `gate` 校門 / `night` 夜道

## カメラ(cam)
`wide` 全体 / `far` 場所が分かる引き / `two` 2人 / `med` 上半身 / `close` 顔(`who` の人) / `low` あおり / `high` 見下ろし / `top` 真上に近い見下ろし(地図) / `side` `side2` 斜め / `orbit` 回り込み / `dutch` 傾き(驚き) / `obj` 物の全体(柱グラフなど) / `up` 物を見上げる / `sky` 背景の高い所(時計塔)を見上げる

## 物(obj)
`money_tower` 札束の柱(p=億円。1億=4段。帯の色は c) / `pole` 1億・2億・3億の目盛りの柱 / `chalkboard` 黒板(p=文字) / `resume` 履歴書(p=学歴の文字) / `envelope` 封筒(p=札の文字、c=札の色) / `departure` 発車表示(p) / `digital` デジタル時計(p) / `phone_call` ビデオ通話のスマホ(p=相手の名前) / `shoes` 玄関にあふれる靴 / `sign` 立て看板(p、c) / `ring` 大きなレールの輪 / `clock` 大きな時計 / `board_posters` 掲示板(p=「・」区切り) / `money_stack` 札束 / `pin` 地図のピン(p=地名、c)

## 語呂合わせ型(①英単語語呂合わせ。2026-12-30 追加)
全体に `"goro": {"level","word","mean","reading","line","hit","mean_part"}` を入れると語呂合わせ型になる。
- 上に黄色い帯(英検〇級)と白い札(英単語+「意味」)がずっと出る。題の帯・字幕・左上の札は出ない。
- shots は3〜8カット。`nar` は無くてよく、`say`(20文字まで、「/」で縦の列を分ける)が**縦書きの大きなセリフ**になる(顔に重ならない場所に自動で置く)。`boom` で大きな効果文字。
- 気持ちのマーク: act から自動(angry→💢、shocked→びっくり線、tremble/tired→汗、slump→しょんぼり、cheer/dance→キラキラ、think→?)。`"emo": {"a":"anger"}` で直接指定、`"none"` で消す。種類: anger / sweat / shock / sad / joy / question / heart。
- 締め(自動): 最後のカットの絵の上に黄緑の帯で語呂の文。音の部分(hit)に赤い下線が伸び、意味の部分(mean_part)は赤字。
- 声(2026-12-30〜): 動物・人・地の文は AivisSpeech(`creative/voices/goro_voices.json`。全部 ACML 1.0)。動画を作る時に `voices/install_aivis.py` が使う声のモデルだけ入れる。AivisSpeech はモーラごとの高さを使わないので、`hit_stress` は「強く読む最後のモーラの直後で下がる」アクセントとして効かせる
- 締めの読み上げは自動: 語呂の文(速さ1.2)→音の部分(1.5)→音の部分(1.5・`hit_stress` のモーラを高く長めに＝英単語のイントネーション)→英単語(Piper・LJSpeech の英語の声。PIPER_BIN / PIPER_MODEL が必要)。読み間違えやすい字は goro の `line_yomi` / `hit_yomi` で読みを指定。loop_nar は書かない。
- 声: `voice` に `aivis:話者名:スタイル` と書くと AivisSpeech で読む(AIVIS_URL。既定 http://127.0.0.1:10101)。動物ごとの既定の声は creative/voices/goro_voices.json で上書き。
- `"felt": true` でフェルト風の表面。`"narrator": "春日部つむぎ:ノーマル"` で地の文の声を変える。
- 動物の cast: `look` に dog / cat / boar / squirrel / bear / rabbit(`hat`: chef / police)。声は 犬=白上虎太郎、猫=猫使ビィ、イノシシ=玄野武宏、リス=雨晴はう、クマ=剣崎雌雄、うさぎ=もち子さん(`voice` で変えられる)。
- 物: shrimp(p=大きさ。1→0.4で縮む)/ umbrella(p "old" でボロボロ)/ rain / mailbox / pan

## 裏技シリーズ(③テストの解き方。2027-01-01 追加)
お手本: `samples/urawaza/01-minaoshi.json`・`02-markmiss.json`。決まりと根拠: `../urawaza_analysis.md`。
- 全体に `"drift": 0.35` を書くと、カットの間ずっとカメラが少しずつ寄る。カットに `"whip": 1` で横ぶれの切り替え。`title_shots` は 0(上に立体文字を出すため)。
- 場所: `exam` 試験会場(`sign` で黒板の字) / `desk` 机の上 / `blue` 青い背景(数字・グラフ用)
- カメラ: `mark` マークの寄り / `desk` マークシート全体 / `bars` 棒グラフ
- 物: `word3` 立体の大きな文字(p、c=色、w=幅) / `bar` 棒グラフ(p=％、l=下の名前。同じ id で伸びる。0 なら出ない) / `xmark` 大きな× / `marksheet`(p: keep 迷う・change 消してぬり直す・smudge 消し跡・wipe 残った消し跡を消す・clean きれい・blank) / `kamoku` 解答科目の欄(p: blank まだ・zero ぬり忘れて「0点」のはんこ・two 2つぬって「0点」・one 1つだけぬる) / `bango` 受験票と受験番号の欄を見比べる / `sheets` 答案の束(p=1〜40) / `paper` 論文の紙(p=「/」区切り、上3行が題。実際の題を書く) / `btn` 押せるボタン(at=押される秒)
- 出典(`src`)は動画の中に薄い文字で小さく入れる(2027-01-01 益田さん指示)。全体に `"src_faint": true` を書く。

- 動画の細かい作り方: 効果音は `whip`(シュッ)・`bar`(ポン)・`marksheet`・`btn` に自動で付く。読みを直したいカットは `"yomi"` に読み上げ用の文を書く(字幕は `nar` のまま)。
- **試験中・勉強中の場面は、キャラを椅子に座らせて机に向かわせる**(2027-01-01 益田さん指摘)。カットに `"seat": {"a": "write"}`(write 書く・think 考える・worry 頭をかかえる・shock のけぞる・aha 気づく・stop 手を止める)。椅子・机・答案・鉛筆は自動で出る。カメラは `seat`(斜め)・`seat2`(反対側)・`seatc`(寄り)、2人並べる時は `wide`。
- **台本は「問い → 答え → 理由 → 使い方(具体例) → まとめ」の順に、話を1本にしぼる**(同日 益田さん指摘「構成が整理されておらずわかりにくい」)。別の裏技は次の回に回す。
- `"loop_cam": "wide"` で最後の題の画面のカメラを変える(立体文字は消える)。`"card_top": 330` でカードの高さ、`"say": {"yomi": …}` でセリフの読みを直せる。
- `"cover_down": 330` で表紙の絵だけ下げる(px)。題の枠が主人公の顔を隠す時に使う。
- 言い回し: 後輩に話しかけるようなくだけた口調(「〜だよ」「〜しちゃえ」)にはしない(2027-01-01 益田さん。一度直したが、前の版に戻した)。お手本は今の `01-minaoshi.json`。
