# masupica ポートフォリオ（Googleサイト）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Googleサイトの「埋め込みコード」に貼る自己完結HTML（ヒーロー／漫画／Web／その他＋SNS／CONTACT）と、サイト組み立て手順書を作る。

**Architecture:** `portfolio/src/` に埋め込みごとのHTMLと共通CSSを置き、`build.mjs` が画像をdata URIに埋め込んだ `portfolio/dist/<name>.embed.html` を生成する。Playwrightのテストが PC(1280px)/スマホ(390px) で崩れ・禁止文言・リンクを検証し、実測高さを `dist/sizes.json` に出力する。ヘッダー・ナビ・文章はGoogleサイト標準部品で、手順書(`GUIDE.md`)に従いユーザーが組む。

**Tech Stack:** 静的HTML/CSS（JSは試し読みダイアログ程度）、Node 18+、Playwright（導入済み）、`node --test`、cwebp/sharp または ImageMagick（画像変換）、pdftoppm（PDF→画像）。

**Spec:** `docs/superpowers/specs/2026-12-10-masupica-portfolio-design.md`

## Global Constraints

- 肩書は「“AI感”を省き“人間らしさ”を表現するオールラウンドクリエイター」。HEROのキャッチは「伝えたいを、物語に。」
- 配色: ダーク `#18171e` / 蛍光グリーン `#e2fb85` / ペーパー `#f4f0e9`。巨大英字見出し(MANGA/WEB/OTHERS/SNS/CONTACT)、番号つき実績(01, 02…)、画像ホバー拡大、巨大CONTACT。
- 載せない文言: `日本で最も売れた` `Gritters` `僕を壊した` `勇者サークル②` `1,700` `1700` `アニメ` `ASMR`（音楽は文脈に出さない）。
- 載せる数値: `総フォロワー2,000人以上` `最高12.9万ビュー`（自主運用）。
- SNSは Instagram `https://www.instagram.com/Massuenglish5/` の1アカウントのみ。lit.linkは置かない。
- 連絡先: `maspica74maspica@gmail.com`（mailto、件名「PR制作のご相談」）。
- 外部リンクは `target="_blank" rel="noopener"`、サイト内遷移は `target="_top"`（iframe内のため）。
- 各embedはJS無効でも内容が読める。`prefers-reduced-motion` で演出を止める。画像は必ず `alt` つき。
- 各embedのdata URI埋め込み後サイズ ≤ 1.5MB（Googleサイト側の上限は未確認、Task 7で実機確認）。
- コミットメッセージ末尾に `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` と `Claude-Session: https://claude.ai/code/session_019pMkaYnuKJ1HvdX1TY3ZUU`。作業ブランチは `claude/sharp-brown-rtsits`。

## Review Focus

- 長い日本語・長い英単語（学ジム名、書籍名）が390px幅で横スクロールを起こさないこと。
- 画像が1枚でも読み込めない場合にレイアウトが崩れず、alt文字が見えること。
- 外部サイト（Instagram・Amazon・学ジム等）へのリンクが全て `rel="noopener"` で、iframe内で開かれて白画面にならないこと（`target` 指定）。
- iframeの高さ固定でも、フォント遅延読込後に内容が切れないこと（`sizes.json` は余白を含めて実測）。
- 未公開・出版前の項目（勇者サークル②、母父の書籍、動画/漫画の購入リンク）が、リンク切れの空ボタンとして残らないこと。

## File Structure

- `portfolio/assets-src/` 元素材（受領した画像・PDF）
- `portfolio/assets/` 変換後の画像（webp/jpg）
- `portfolio/src/base.css` 共通スタイル、`portfolio/src/links.json` リンク定義
- `portfolio/src/{hero,manga,web,others,sns,contact}.html` 各embed
- `portfolio/build.mjs` 生成スクリプト、`portfolio/dist/` 生成物（コミットする）
- `portfolio/tests/embeds.test.mjs` 検証、`portfolio/GUIDE.md` 組み立て手順

### Task 1: 素材整理とビルド基盤

**Files:** Create `portfolio/assets-src/*`, `portfolio/assets/*`, `portfolio/src/base.css`, `portfolio/src/links.json`, `portfolio/build.mjs`, `portfolio/tests/embeds.test.mjs`

**Interfaces:**
- Produces: `node portfolio/build.mjs` → 各 `src/<name>.html` の `<!--@base-->` を `base.css` に、`src="assets/…"` を data URI に置換して `dist/<name>.embed.html` を出力。`links.json` のキー `{{key}}` を置換。
- Produces: テストヘルパー `renderEmbed(name, width): Promise<{page, height}>`（`tests/embeds.test.mjs` 内）。

- [ ] **Step 1:** 素材をコピーして変換する。ポスター画像`images/1.webp`→`assets/poster-crimeito.webp`、書籍表紙`images/2.jpg`→`assets/book-ganbaru.webp`、現行zipの`cover.webp, caps-art.webp, sample-02.jpg, sample-03.jpg`を`assets/`へ。CAPSチラシPDFは`pdftoppm -r 100 -png -f 1 -l 1`で1ページ目を`assets/caps-flyer.webp`に。各画像は長辺1200px以下、webp品質80。
- [ ] **Step 2: 失敗するテストを書く** `embeds.test.mjs`: 全 `dist/*.embed.html` について (a) 1280/390幅で `document.documentElement.scrollWidth <= innerWidth`、(b) 全`img`が`naturalWidth>0`、(c) Global Constraintsの禁止文言が本文に無い、(d) ファイルサイズ ≤ 1.5MB、(e) 全`a[target=_blank]`に`rel`が`noopener`を含む。最後に各embedの`scrollHeight`を`dist/sizes.json`（`{name:{pc,sp}}`）へ書く。
- [ ] **Step 3:** `node --test portfolio/tests` を実行 → FAIL（dist無し）。
- [ ] **Step 4:** `build.mjs` と最小の `src/hero.html`（`<!--@base-->`を含む空のスケルトン）、`base.css`（CSS変数、タイポ、`.btn`、`.reveal`）を実装。画像は元の`assets/`相対パスで書いたimgを置換。
- [ ] **Step 5:** `node portfolio/build.mjs && node --test portfolio/tests` → PASS。
- [ ] **Step 6: Commit** `git add portfolio && git commit -m "feat(portfolio): asset pipeline and embed build"`

### Task 2: HERO embed

**Files:** Create/Modify `portfolio/src/hero.html`; extend test.

**Interfaces:** Consumes `links.json` キー `ctaManga`, `ctaWeb`（既定は `#manga` `#web`、Task 7で確定）。

- [ ] **Step 1: テスト追加** hero: 本文に肩書全文と「伝えたいを、物語に。」を含み、`a[href="{ctaManga}"]`（テキスト「PR漫画を依頼したい」）と`a[href="{ctaWeb}"]`（「Webページを依頼したい」）が各1つ、`target=_top`。
- [ ] **Step 2:** 実行してFAIL。
- [ ] **Step 3:** `hero.html` を実装: 巨大見出し、肩書、2つのCTA、`caps-art.webp`を背景にした右側ビジュアル（390pxでは縦積み）、SCROLL表示、入場アニメ。
- [ ] **Step 4:** build+test → PASS。Playwrightで1280/390のスクリーンショットを`portfolio/dist/preview/hero-*.png`に保存して目視確認。
- [ ] **Step 5: Commit** `feat(portfolio): hero embed`

### Task 3: MANGA embed

**Files:** Create `portfolio/src/manga.html`; extend test.

- [ ] **Step 1: テスト追加** 本文に `01` `勇者サークル` `受験生へ、「頑張る」のをやめましょう` を含む。`a[href^="https://www.amazon.co.jp/dp/B0HVHG7JF5"]`が1つ。「購入」「試し読み」ボタンは勇者サークルに**無い**（購入リンク未定）。「試し読み」ボタンで`<dialog>`が開き`sample-02/03`が表示される。
- [ ] **Step 2:** FAIL確認。
- [ ] **Step 3:** 実装。`#manga`アンカー。01=勇者サークル①（表紙＋本文画像、担当範囲: 企画・原作・脚本・ネーム・AI作画・画像修正・写植・編集・公開、目的文は現行サイトのものを流用）。02=書籍（表紙、Amazonへ）。試し読みは`<dialog>`＋小さなインラインJS。全17ページPDFは`links.json`の`readerPdf`（Drive共有URL、Task 7で確定）へのリンク。
- [ ] **Step 4:** build+test → PASS、スクリーンショット確認。
- [ ] **Step 5: Commit** `feat(portfolio): manga embed`

### Task 4: WEB embed

**Files:** Create `portfolio/src/web.html`, `portfolio/assets/web-*.webp`; extend test.

- [ ] **Step 1:** Playwrightで次3 URLのファーストビューを1440×900で撮影し`assets/web-fes.webp`, `assets/web-gakugym.webp`, `assets/web-english-lp.webp`に保存: `https://campanion.jp/event/fes/2027-winter/`、`https://readdy.cc/preview/c9f71243-45d6-4dcc-bba3-084d11f4fe39/11751732`、`https://england-mdtjig.manus.space/`。取得不可・ログイン壁なら撮影せずユーザーにスクリーンショットを依頼して止まる。
- [ ] **Step 2: テスト追加** 3件が番号 `01/02/03` つきで並び、各カードの`href`が上記URLと一致、`target=_blank`。サムネ`alt`あり。
- [ ] **Step 3:** FAIL確認 → 実装（`#web`アンカー、番号・タイトル・依頼元表記、ホバーで画像拡大、390pxは1列）。表記の対応: FES=「CAPS ENTERTAINMENT FES（個別指導サービス「学ジム」様）」、readdy=「オンライン個別指導塾「学ジム」」、manus=「学ジム（英語）LP」。**どのURLがどの作品かは撮影画像で確認して対応付け、不明ならユーザーに質問**。
- [ ] **Step 4:** build+test → PASS。
- [ ] **Step 5: Commit** `feat(portfolio): web works embed`

### Task 5: OTHERS + SNS embeds

**Files:** Create `portfolio/src/others.html`, `portfolio/src/sns.html`; extend test.

- [ ] **Step 1: テスト追加** others: 「ポスター」「リーフレット」「動画」を含み、ポスターDrive `https://drive.google.com/file/d/17iXK9w2PzjmmPxKNamDlizUoi-yVii_r/view`、リーフレットOneDrive、`https://www.instagram.com/reel/Dgr3cqjTOd0/`（MISSCON KING）へのリンクあり。sns: `総フォロワー2,000人以上` `最高12.9万ビュー` を含み、`https://www.instagram.com/Massuenglish5/` のみがSNSリンク（`tiktok.com` `note.com` `lit.link` を含まない）。
- [ ] **Step 2:** FAIL確認。
- [ ] **Step 3:** 実装。others: 03番号つきでポスター（くりめいと／CAPS理科実験教室チラシ画像）、リーフレット（くりめいと紹介冊子）、動画（MISSCON KING＝Instagramへ、夏休み理科実験教室PR動画＝URL未受領のため`links.json`の`scienceVideo`が空ならサムネのみでボタン非表示）。sns: 数値2つを巨大数字で、アカウント紹介カード1つ。リーフレットOneDriveのURLは`links.json`の`leaflet`に全文を入れる。
- [ ] **Step 4:** build+test → PASS。
- [ ] **Step 5: Commit** `feat(portfolio): others and sns embeds`

### Task 6: CONTACT embed

**Files:** Create `portfolio/src/contact.html`; extend test.

- [ ] **Step 1: テスト追加** `a[href^="mailto:maspica74maspica@gmail.com?subject="]` が存在し件名が `PR制作のご相談`（URLエンコード）。メールアドレス文字列が本文に表示される。
- [ ] **Step 2:** FAIL確認 → 実装（蛍光グリーン背景、巨大「相談する」、参考サイト風に文字が分割ホバーで動く程度の演出、`prefers-reduced-motion`対応）。
- [ ] **Step 3:** build+test → PASS。
- [ ] **Step 4: Commit** `feat(portfolio): contact embed`

### Task 7: Googleサイト組み立て手順と最終検証

**Files:** Create `portfolio/GUIDE.md`; Modify `portfolio/src/links.json`

- [ ] **Step 1:** 先にユーザーに次を確認する: (a) Googleサイトでテスト用ページを作り、`dist/hero.embed.html`を貼れるか（サイズ上限）、(b) 見出しのページ内リンクが使えるか（使えなければ`ctaManga`/`ctaWeb`を別ページURL `/manga` `/web` に変更して構成を複数ページ化）、(c) 勇者サークル全17ページPDFを置くDrive共有URLを`readerPdf`に設定。
- [ ] **Step 2:** `GUIDE.md` に順番を書く: テーマ設定（ダーク背景、フォント）、ヘッダーナビ（作品／相談）、各セクションの「埋め込み→埋め込みコード」への貼り付け手順、`dist/sizes.json` の実測高さ（PC/SP）に合わせた高さ設定、公開前チェックリスト。
- [ ] **Step 3:** `node portfolio/build.mjs && node --test portfolio/tests` を全実行 → 全PASS。`grep -rE "日本で最も売れた|Gritters|僕を壊した|1,700|ASMR" portfolio/dist portfolio/src` が0件。
- [ ] **Step 4: Commit** `docs(portfolio): Google Sites assembly guide`
