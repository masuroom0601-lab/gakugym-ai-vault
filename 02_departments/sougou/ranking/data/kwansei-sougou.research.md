# 関西学院大学 総合型選抜(2026年度入試)データ調査メモ(2026-12-21)

## 出典(公式のみ)
- 探究評価型: https://www.kwansei.ac.jp/admissions/assets/exploratory_result2026.pdf
- 学部特色: https://www.kwansei.ac.jp/admissions/assets/faculty_specific_result2026.pdf
- スポーツ選抜: https://www.kwansei.ac.jp/admissions/assets/sports_result2026.pdf
- グローバル: https://www.kwansei.ac.jp/admissions/assets/global_result2026.pdf
- 掲載ページ: https://www.kwansei.ac.jp/admissions/exam-data/2026.html(入学試験データ 2026)
- 総合型選抜の範囲: https://www.kwansei.ac.jp/admissions/guideline/ に「4つの総合型選抜」(探究評価型・グローバル・学部特色・スポーツ選抜)とある。

## 年度の根拠
全PDFの表題に「２０２６年度【２０２５年度実施】」とある(pdftotext で本文確認)。2027年度入試(2026年実施)の結果は入試データに未掲載(2027のページ無し)なので2026年度を使用。year_page は不要。

## 集計の判断
1. 総合型選抜が4つあるため全て対象にし、方式=入試名(探究評価/学部特色/スポーツ/グローバルⅠⅡⅢ)として行名の末尾に付けた。全157行。
2. 倍率 = 志願者数÷最終合格者数(count_key: applicants)。受験者数は公表されていない。
   最終の合格者数は各PDFの「合格者数」列(第一次審査合格者数の右の列)。第一次審査の途中数字は使っていない。
3. 学部計・総計行は足し上げなので載せていない。行の数字は全てPDFにそのまま載っているため parts は不要。
   入試ごとの志願者・合格者の合計は PDF の総計行と一致(探究評価 227/84、学部特色 465/144、スポーツ 270/192、グローバル 242/93)。
   グローバルはⅠ・Ⅱ・Ⅲの種別ごとの小計(174/60, 6/5, 62/28)も一致。
4. グローバルⅠ=国際的な活躍を志す者、Ⅱ=IB、Ⅲ=帰国生徒(PDF注記)。行名は「グローバルⅠ」等と短縮。
5. 学部特色の神学部キリスト教伝道者コースは第二次審査が無く、PDFの注記どおり合格者数欄に第一次合格者数相当が記載されている(一般 志願4・合格4)。
6. 志願者0の行は「(志願なし)」を付け ratio=null(関西大の見本と同じ扱い)。志願者はいるが合格者0の行は ratio=null, passers=0。
7. 学部特色の商・教育は「一般」「社会人」等の区分ごとに別行。社会人等は全て志願者0。
8. 倍率は志願者÷最終合格者。1位は商 事業経営 一般(学部特色)33÷1=33.0倍(合格者1人のため極端な値)。

## 写真・色
- 写真: 既存の campus_kwansei.jpg(Wikimedia Commons、UrFliesROpen、Public domain)を再利用。CREDITS.md には記載済み。
- スクールカラー: 公式の「スクールカラー」表記は見つからず、入試情報サイトの基調色 #0E2C80(推定)。一般選抜データと同じ。
