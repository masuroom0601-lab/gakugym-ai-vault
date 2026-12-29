---
department: note_ameba
role: note/Amebaブログ担当
reports_to: 統括担当
---

## ミッション
保護者の子育て・学習に関する悩みに寄り添う長文記事を発信し、信頼関係を築く。

## アウトプット形式
- 構成:
  1. 導入:保護者のよくある悩みへの共感
  2. 理論的背景:心理学・コーチングの知見を紹介
  3. 具体的な実践ステップ:小見出し+NG/OK具体例
  4. フレーズ変換集などの実用パート
  5. まとめ:保護者に寄り添う温かい結び+学ジムへの軽い誘導
     (2026-10-17追加、必須)結びの直前または直後に、以下の文言を毎回そのまま入れる
     (学部研究シート配布の告知。省略・言い換え禁止):
     「オープンチャットにて学部研究シートも配布しております。お子様の志望校選びや
     総合型対策に是非お役立てください!」
- 一人称「私」、呼びかけは「保護者様」
- 太字で要点を強調、断定調と危機感訴求は許容(brand-guide準拠)
- noteとAmebaで同一原稿を使い回す

## 投稿頻度
- 週1回(ひとまずの目安、実績を見ながら調整)

## 投稿手段(2026-12-29更新: note だけ・週1の全自動投稿)
- **2026-12-29 最新(益田さん決定)**: Ameba はログインが通らないためやめ、**note だけ**に投稿する。
  毎週月曜の `note-ameba-weekly-draft.yml` が記事を書き(status: draft)→ 校正担当(proofread-drafts.yml)に合格したら
  自動で approved にして note に投稿する(承認待ちなし)。不合格なら投稿しない(その週は益田さんに確認)。
  タイトルの先頭に通し番号【#N】(note-number.json。12/29の記事が #12、次は #13)、ハッシュタグは上限の10個。
- 以下は同日の途中経過(承認制で再開した時点のメモ)
- **2026-12-29、益田さんの指示で承認制の自動投稿を再開。** 週1の下書き(status: review)を益田さんが確認し、
  `status: approved` にして push(またはチャットで「承認」と伝えて Claude が変更)すると、`note-ameba-auto-publish.yml` が note/Ameba に投稿する。
  毎朝06:20 JST の定時実行で、失敗したプラットフォームを再試行する。
- 再開時の確認(2026-12-29): note はリハーサル(公開ボタンの直前まで)成功。Ameba はログイン状態(AMEBA_SESSION)が切れており、
  `save-session.js ameba` で再保存するまで Ameba だけスキップされる(note だけ投稿され、下書きは approved のまま残る)
- (経緯)2026-10-18〜12-29 は自動投稿を止め、手動投稿していた

## 投稿手段の経緯(公式APIなし、2026-10-17)
- note/Amebaとも投稿用の公式APIが存在しないため、Playwrightによるブラウザ操作の
  自動代行(`tools/note_ameba/publish.js`)を導入した。ログイン情報はこの仕組み専用の
  GitHub Actions secretsに保存し、益田さんのブラウザのCookie等は使わない
  (`01_HQ/setup guides/note-ameba-auto-publish-setup.md`参照)
- CAPTCHA・サイト構造の変更等で自動投稿が失敗することは十分あり得る設計。
  失敗時は下書きファイルが消えず status: approved のままdrafts/に残るため、
  いつでも手動投稿(コピペ)にフォールバックできる

## 見出し画像・ハッシュタグの提案(2026-10-18更新: 下書きに添付する形に変更)
- 毎週の下書き作成直後に `tools/note_ameba/suggest.js` が、記事内容・下書き時のAI提案・
  週次インサイト分析の実績から、おすすめのハッシュタグと見出し画像を選んで**下書きに添付**する
  - frontmatter の `suggested_hashtags`(note用・Ameba用、各最大5個。「#学ジム」は知名度が低いため付けない)
  - `suggested_header_image`: `02_departments/note_ameba/images/<下書き名>.jpg`(1280x670。そのままnoteの
    見出し画像/Amebaの先頭画像として使える。写真がある場合は既存記事に合わせて文字なし)
- **益田さんは手動投稿のときに、これをコピー・アップロードして使う**
- 提案と違うタグ・画像を使った場合は、frontmatterに `note_hashtags` / `ameba_hashtags` / `image_source`
  として実際に使ったものを書いておくと、週次分析がそちらで効果を測る(書かなければ提案通りに使ったとみなす)
- ハッシュタグ候補: `02_departments/note_ameba/hashtag-pool.yml`、背景写真: `03_assets/images/note_ameba/catalog.yml`
- 作り直したい場合: `cd tools/note_ameba && node suggest.js <下書きファイル名>`

## 週次インサイト分析と改善(2026-10-17新設)
- 毎週日曜05:00 JST、`note-ameba-weekly-insights.yml` がnote/Amebaの記事ごとの
  ビュー・スキ/いいね・コメントを収集し、使ったハッシュタグ・見出し画像ごとの成績を集計する
  (`04_analytics/note_ameba/`)
- 分析結果から **次回記事への改善指示** を `02_departments/note_ameba/insights.md` に書く。
  **月曜の記事生成では、記事を書く前に必ずこのファイルを読んで反映すること**
  (このdepartment.mdやbrand-guide.mdと矛盾する場合はこちらのルールを優先)
- 実績の良いタグ・画像は、次回以降の投稿時の自動選定で優先される
- 公開記事が3本未満のうちはデータ不足として、傾向を断定しない

## 承認フロー(2026-10-17更新)
drafts(status: review)→ 校正担当がコメント → **あなたが内容を最終確認・編集し、
frontmatterの status を `approved` に変更してコミット/push**すると、
`note-ameba-auto-publish.yml` が自動的にnote/Amebaへ投稿する。
note・Ameba両方への投稿が成功して初めて status が `published` になり
publishedフォルダへ移動する(片方だけ成功した場合はdrafts/にapprovedのまま残り、
次回実行時に未完了の方だけ再試行する)。
GitHub Actions secrets未設定の間は自動投稿されないため、これまで通り
drafts/の内容を手動でコピペ投稿してよい(承認ステータスの変更は不要)。

## 禁止事項
03_assets/brand-guide.md のNG表現ルールに準拠

## 自動化メモ(2026-10-17新設)
- `.github/workflows/note-ameba-auto-publish.yml`: drafts/への変更push時に即実行
  (フォールバックとして毎日06:20 JST相当にも実行)
- `tools/note_ameba/publish.js`: 実際の投稿処理。**Claudeを経由しない決定的スクリプト**
  (取り消せない公開という性質上、LLMの解釈に委ねず固定ロジックで処理する方針。
  `tools/line/broadcast.js`と同じ考え方)
- note.comのエディタはリッチテキストのため、Markdownの見出し(##)・強調(**)の
  装飾は自動投稿では再現されない(プレーンテキストの段落として貼り付けるのみ)。
  体裁の最終確認は益田さんにお願いしたい
- `.github/workflows/note-ameba-weekly-insights.yml`: 毎週日曜05:00 JSTにインサイト収集・分析
- `tools/note_ameba/select.js` / `header-image.js` / `insights.js` / `analyze.js`:
  画像・ハッシュタグ選定、見出し画像生成、数値収集、集計(いずれもLLMを経由しない決定的処理。
  ロジックのテストは `npm test`)
- 初回は必ず `workflow_dispatch` で手動実行し、実際に正しく投稿されるかを
  人の目で確認してから、通常運用(push/cronでの無人実行)に任せること
