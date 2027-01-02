# ④保護者リール 羊毛フェルト風3D(Blender 版)の書き方

2027-01-02 益田さん指示「Blender の3D素材・技術をふんだんに生かし、従来よりも高品質な動画作成を」。
台本は今までの **caps 型のまま**(`../CAPS_FORMAT.md`)。JSON に `"style": "felt"` を足し、下の「増えた項目」を使う。お手本: `../samples/felt-2027-01-02/sample.json`。

## 台本で気をつけること(caps 型との違い)
- **12〜16カット・30〜40秒**。平均の視聴は12〜16秒なので、**最初の10秒(1〜4カット目)でいちばん大事な場面(NG の一言)まで見せる**。taipu のタイプは2個。
- **話に出た物は、必ず手に持たせるか置く**(スマホの話なら `"item": {"b": "phone"}`)。言葉と絵を合わせる。
- `title_shots` は 1(題は1カット目だけ)。
- 人の出ないカット(`"cast": []`)では、部屋の中なら解説役の**フクロウ博士**が自動で出る(研究・用語・数字のカット向き。出したくない時は `"owl": false`)。
- `big` が NG / OK のときは右上にハンコで出る。`say` は話している人の頭の上に吹き出しで出る。位置は自動。

## 増えた項目(shots の1つの中)
| 項目 | 内容 |
|---|---|
| `item` | 手に持つ物 `{"b":"phone"}`。phone スマホ / book 本 / paper 模試の紙 / test 42点の答案 / cup 湯のみ / bento お弁当 / pen えんぴつ / ladle おたま / letter 封筒 / omamori お守り / timer タイマー。act が write なら自動でえんぴつ、台所のお母さんは自動でおたま |
| `obj` | 置く物に追加: `bars` フェルトの棒グラフ `{"n":"bars","p":"現役生:85.1,既卒生:14.9","u":"%"}`(2〜4本。数字は出典どおり)/ `crowd` 10人の小さな人のうち何人か `{"n":"crowd","p":"6/10"}` / `books` 本の山。今までの money_tower・chalkboard・sign・clock・pin も使える |
| `fx` | `"confetti"` で紙ふぶき(まとめのカットは自動) |

## 場所(set)
作り込んである場所: living 居間 / kitchen 台所 / study 勉強部屋 / bedroom 寝室(夜)/ classroom 教室(lecture 大教室・juku 塾も同じ部屋)/ library 図書館 / lab 研究室 / cafeteria 食堂 / shrine 神社 / gate 校門・試験会場(campus 大学も)/ station 駅 / night 夜の道 / plaza 街(outside も)。ほかの名前は近い場所になる。
- 机のある場所(study / kitchen / classroom / library / cafeteria)では、はるとは自動で机につく。bedroom で `lie` / `sleep` にすると布団に入る。
- 教室・研究室の黒板の字は `sign`(12文字まで。`big` や card を出すカットでは自動で消える)。

## カメラ(cam)
人と物が必ず枠の中に入る距離を自動で決めるので、見切れない。`close` は `who` の1人だけを大きく映す。`two` と `wide` を中心に、`close` `med` `low` `high` `side` `orbit` をまぜる。

## 作り方・直し方
```
python3 build.py 台本 --check                          # 書き間違いだけ
python3 build.py 台本 --stills 作業場所 --no-voice      # 全カットの静止画と文字の重なりチェック(1〜2分)
```
動画は `.github/workflows/felt-reel.yml` が8台に分けて描く(1台だと2時間以上かかる)。手で試す時も同じ workflow を動かす。
