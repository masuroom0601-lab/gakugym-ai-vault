# masupica 静的サイト（独自ドメイン版）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 「PR漫画 制作 依頼」で検索される6ページの静的サイト `site/` と、Cloudflare Pages・独自ドメイン・Search Console の公開手順書を作る。

**Architecture:** `site-src/` にページ本文(HTML断片)・共通レイアウト・設定を置き、`build.mjs` がレイアウトに差し込んで `site/<path>/index.html`、`sitemap.xml`、`robots.txt`、`404.html` を生成する。Playwright+`node --test` が、SEO項目（title/description/canonical/OGP/h1/alt/リンク/構造化データ）、禁止文言、390px/1280px の表示崩れ、容量を全ページ一括で検証する。

**Tech Stack:** 素のHTML/CSS（JSは使わない）、Node 22 の自作ビルド、Playwright（導入済み）、ImageMagick（画像変換）。

**Spec:** `docs/superpowers/specs/2026-12-11-masupica-static-site-design.md`（引き継ぎ元: `docs/superpowers/specs/2026-12-10-masupica-portfolio-design.md`）

## Global Constraints

- ページと狙う言葉: `/` トップ、`/pr-manga/` PR漫画の制作を依頼したい方へ（主力SEO）、`/web/` Webページ（HP・LP）制作を依頼したい方へ、`/works/` 実績一覧、`/flow-faq/` 制作の流れ・よくある質問、`/contact/` 相談する。
- 屋号表記: 「maspica」（サイト名・ロゴ・title）。
- 肩書: 「“AI感”を省き“人間らしさ”を表現するオールラウンドクリエイター」。キャッチ: 「伝えたいを、物語に。」
- 載せない文言: `日本で最も売れた` `Gritters` `僕を壊した` `勇者サークル②` `1,700` `1700` `アニメ` `ASMR`。料金・納期の数値は書かない（「お見積り（ご相談ください）」）。
- 載せる数値: `総フォロワー2,000人以上` `最高12.9万ビュー`（自主運用）。SNSは `https://www.instagram.com/Massuenglish5/` のみ。
- 連絡先: `maspica74maspica@gmail.com`、mailto件名 `PR制作のご相談`（`subject=PR%E5%88%B6%E4%BD%9C%E3%81%AE%E3%81%94%E7%9B%B8%E8%AB%87`）。
- 星のデザイン（おとめ座スピカ）: 夜空 `#0a0e24` / 星の白 `#f5f7ff` / スピカの青白 `#9fc2ff` / 星の金 `#ffe9a8` / 明るい面 `#eef1fb`。CSSのみの星空背景（まばたきアニメ）、ページ先頭の大きなスピカ（十字の輝き）、おとめ座の星座線SVG（`aria-hidden`、トップとCONTACT）、番号は `✦ 01`。巨大英字見出し・番号つき実績・巨大CONTACT・ホバー拡大は参考サイト踏襲。アニメは `prefers-reduced-motion` で停止、本文コントラスト比 4.5:1 以上。
- 各ページ: 固有の `<title>`(≤45字)・`meta description`(50〜160字)・`h1`が1つ・`canonical`・OGP(`og:title/description/image/url`)・`<html lang="ja">`。本文は通常のHTMLテキスト（iframe・画像内文字だけにしない）。
- 内部リンクは必ず末尾 `/` つきの絶対パス（例 `/pr-manga/`）。外部リンクは `target="_blank" rel="noopener"`。
- 画像はwebp、1枚 ≤ 250KB、`width`/`height`/`alt` 必須。ページHTML+CSSは各 ≤ 100KB。JSは使わない。
- 設定は `site-src/site.config.json`（`siteUrl` 仮値 `https://example.com`、`siteName` `maspica`、`email`、`instagram`）。canonical・sitemap・OGPのURLは全て `siteUrl` から生成。
- コミットメッセージ末尾に `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` と `Claude-Session: https://claude.ai/code/session_019pMkaYnuKJ1HvdX1TY3ZUU`。ブランチは `claude/sharp-brown-rtsits`。

## Review Focus

- `siteUrl` が仮値のまま公開され、canonicalやsitemapが `example.com` を指す（Task 8の `release-check` で公開前に落とす）。
- 内部リンクの末尾 `/` 抜けや存在しないページへのリンクで404になる（全ページのリンク解決テスト）。
- 長い日本語・長いURL・メールアドレスが390px幅で横スクロールを起こす（全ページ×2幅テスト）。
- ページ間でtitle/descriptionが重複し、検索エンジンに区別されない（重複検出テスト）。
- 画像の寸法未指定で表示が跳ねる、画像が重くて遅い（寸法・容量テスト）。

## File Structure

- `site-src/site.config.json` 設定、`site-src/pages.json` ページ一覧（`path, file, title, description, ogImage?, jsonld?`）
- `site-src/layout.html` 共通レイアウト（head・ヘッダー・フッター）、`site-src/pages/*.html` 本文断片
- `site-src/style.css` 全ページ共通CSS（1ファイル、`<style>`にインライン展開）
- `site-src/assets/*.webp` 画像、`site-src/build.mjs` 生成、`site-src/release-check.mjs` 公開前検査
- `site-src/tests/site.test.mjs` 検証、`site/` 生成物（コミットする）、`DEPLOY.md` 公開手順

### Task 1: ビルド基盤と共通検証

**Files:** Create `site-src/{site.config.json,pages.json,layout.html,style.css,build.mjs}`, `site-src/pages/index.html`, `site-src/assets/*`, `site-src/tests/site.test.mjs`

**Interfaces:**
- Produces: `node site-src/build.mjs` → `site/<path>/index.html`（`/` は `site/index.html`）、`site/sitemap.xml`、`site/robots.txt`、`site/404.html`（`noindex`）、`site/assets/*`。レイアウトのプレースホルダ: `{{title}} {{description}} {{canonical}} {{ogImage}} {{siteName}} {{jsonld}} {{content}} {{email}}`。
- Produces: テスト内ヘルパー `pages(): {path, html, file}[]`（`pages.json`と`site/`から）、`render(path, width): Promise<{page}>`（`file://`で開く）。

- [ ] **Step 1:** `portfolio/assets/` の `cover caps-art sample-02 sample-03 book-ganbaru poster-crimeito caps-flyer web-fes web-gakugym web-english-lp` を `site-src/assets/` にコピー（各 ≤ 250KB に再圧縮）。ファビコン `site-src/assets/favicon.svg`（蛍光グリーン地に「m」）を作る。
- [ ] **Step 2: 失敗するテストを書く**（`site.test.mjs`、全ページ共通）: (a) `pages.json` の全 `path` に `site/<path>/index.html` が存在、(b) 各ページで `<title>` ≤45字・`meta description` 50〜160字・`h1`がちょうど1つ・`<html lang="ja">`、(c) 全ページの title と description が互いに重複しない、(d) `link[rel=canonical]` が `siteUrl + path`、`og:title/og:description/og:image/og:url` が揃う、(e) 全 `img` に非空 `alt`・`width`・`height`、(f) 内部リンク（`href` が `/` 始まり）は `site/` に実在し末尾が `/`（ファイル拡張子つきを除く）、(g) 外部リンクの `target=_blank` に `rel` `noopener`、(h) 禁止文言が本文・alt・metaに無い、(i) `sitemap.xml` が全 `path` を `siteUrl` つきで列挙、`robots.txt` が `Sitemap: <siteUrl>/sitemap.xml` を含む、(j) `404.html` が `noindex`、(k) 配色トークン `--night #0a0e24` `--star #f5f7ff` `--spica #9fc2ff` が `style.css` に定義され、旧配色 `#e2fb85` `#18171e` が残っていない、`@media (prefers-reduced-motion: reduce)` が存在、(m) 1280/390px で `scrollWidth <= innerWidth`・全画像 `naturalWidth>0`、(l) 各ページHTML ≤100KB、各画像 ≤250KB、`<script` が無い。
- [ ] **Step 3:** `node --test site-src/tests/site.test.mjs` → FAIL（`site/` 無し）。
- [ ] **Step 4:** 実装: `build.mjs`（レイアウトに差し込み、`style.css` を `<style>` にインライン、`siteUrl`起点のURL生成、sitemap/robots/404、assetsコピー）、`layout.html`（共通ヘッダー: ロゴ「maspica.」＋ナビ6本＋「相談する」ボタン、フッター）、`style.css`（星空背景・スピカ・巨大タイポ・ボタン・星印の番号、レスポンシブ。`portfolio/src/base.css` の構造を踏襲し配色は星のデザインに置換）。`pages.json` は `/` のみで、`pages/index.html` は h1 とキャッチだけの最小本文。
- [ ] **Step 5:** build+test → PASS。
- [ ] **Step 6: Commit** `feat(site): static site build pipeline and shared SEO tests`

### Task 2: トップページ `/`

**Files:** Modify `site-src/pages/index.html`, `site-src/pages.json`, `site-src/build.mjs`（JSON-LD）; extend test

**Interfaces:** Consumes `pages.json` の `jsonld: true` フラグ。Produces: トップに `<script type="application/ld+json">`（Person＋Service の`@graph`、`siteUrl`起点）。※ 「JSは使わない」制約の例外はJSON-LDのみで、テストの `<script` 検査は `type="application/ld+json"` を除く。

- [ ] **Step 1: テスト追加** 本文に肩書全文・「伝えたいを、物語に。」・`総フォロワー2,000人以上`・`最高12.9万ビュー`を含む。`/pr-manga/` `/web/` `/works/` `/contact/` へのリンクがある。JSON-LDがJSONとして解釈でき `@graph` に `Person` と `Service` を含み、`url` が `siteUrl` で始まる。title は `maspica｜PR漫画・Webページ制作`。
- [ ] **Step 2:** FAIL確認 → 実装: ヒーロー（星空とスピカ、キャッチ、肩書、2つのCTA「PR漫画を依頼したい」→`/pr-manga/`、「Webページを依頼したい」→`/web/`）、実績の抜粋（勇者サークル・学ジムHP・書籍）、SNS実績の数値2つ、星座線SVGと屋号の由来（「屋号「maspica」は、おとめ座の一等星「スピカ」にちなんでいます。」）、巨大「相談する」帯 → `/contact/`。テストに `svg[aria-hidden=true]` の存在と由来文を追加。meta descriptionは「企業・商品・団体の魅力を読みたくなる漫画に」を含め50〜160字。
- [ ] **Step 3:** build+test → PASS。Playwrightで1280/390のスクリーンショットを `site/_preview/`（コミットしない）に保存して目視確認。
- [ ] **Step 4: Commit** `feat(site): top page with structured data`

### Task 3: PR漫画ページ `/pr-manga/`（主力SEO）

**Files:** Create `site-src/pages/pr-manga.html`; Modify `pages.json`; extend test

- [ ] **Step 1: テスト追加** h1 が `PR漫画の制作を依頼したい方へ`。title が `PR漫画の制作を依頼｜企画・脚本・作画まで｜maspica`。本文に `PR漫画` が5回以上、`依頼` `企画` `脚本` `ネーム` `写植` `編集` を含む。`h2` が4つ以上。勇者サークル①の画像（`cover` と本文2枚、alt に「勇者サークル」）と書籍のAmazonリンク `https://www.amazon.co.jp/dp/B0HVHG7JF5` がある。`/contact/` と `/flow-faq/` へのリンクがある。購入ボタンは勇者サークルに無い。
- [ ] **Step 2:** FAIL確認 → 実装。構成: 課題（広報を「読んでもらう」難しさ）→ PR漫画で解決 → 担当範囲（企画・原作・脚本・ネーム・AI作画・画像修正・写植・編集・公開）→ 実績（勇者サークル①: 目的「学生団体CAPSを知ってもらい、書籍版の購入やSNSフォローにつなげる」、書籍）→ 向いている依頼（商品・サービス紹介、団体・イベント告知、採用広報）→ 流れの要約と「お見積り（ご相談ください）」→ 相談CTA。事実でない成果の数値は書かない。
- [ ] **Step 3:** build+test → PASS、スクリーンショット目視。
- [ ] **Step 4: Commit** `feat(site): PR manga service page`

### Task 4: Webページ制作 `/web/`

**Files:** Create `site-src/pages/web.html`; Modify `pages.json`; extend test

- [ ] **Step 1: テスト追加** h1 が `Webページ（HP・LP）の制作を依頼したい方へ`。title が `HP・LP制作を依頼｜maspica`。3件の実績が番号 `01/02/03` で並び、外部リンクが `https://campanion.jp/event/fes/2027-winter/`、`https://readdy.cc/preview/c9f71243-45d6-4dcc-bba3-084d11f4fe39/11751732`、`https://england-mdtjig.manus.space/` に一致（`rel=noopener`）、画像に alt。本文に `HP` `LP` `依頼` を含む。
- [ ] **Step 2:** FAIL確認 → 実装: 提供範囲（企画・構成・デザイン・公開）、実績3件（CAPS ENTERTAINMENT FES／オンライン個別指導塾「学ジム」／学ジム（英語）LP、いずれも「個別指導サービス「学ジム」様」）、向いている依頼、相談CTA。
- [ ] **Step 3:** build+test → PASS。
- [ ] **Step 4: Commit** `feat(site): web production page`

### Task 5: 実績一覧 `/works/`

**Files:** Create `site-src/pages/works.html`; Modify `pages.json`; extend test

- [ ] **Step 1: テスト追加** h1 が `制作実績一覧`。分類見出し（漫画・書籍／Webページ／ポスター・リーフレット／動画／SNS運用）がある。リンク: ポスター `https://drive.google.com/file/d/17iXK9w2PzjmmPxKNamDlizUoi-yVii_r/view`、リーフレット `https://onedrive.live.com/` 始まり、動画 `https://www.instagram.com/reel/Dgr3cqjTOd0/` と `https://www.instagram.com/reel/DcGklzFTyZC/`、`https://www.instagram.com/Massuenglish5/`。`href=""`/`#`が0件。
- [ ] **Step 2:** FAIL確認 → 実装: `portfolio/src/{others,sns}.html` の構成・文言を踏襲（番号つき、ホバーで画像拡大）。きゃっぷす塾ポスターは文字のみ、記事執筆は載せない。
- [ ] **Step 3:** build+test → PASS。
- [ ] **Step 4: Commit** `feat(site): works page`

### Task 6: 制作の流れ・FAQ `/flow-faq/`

**Files:** Create `site-src/pages/flow-faq.html`; Modify `pages.json`; extend test

- [ ] **Step 1: テスト追加** h1 が `制作の流れとよくある質問`。流れの見出し5つ以上（番号つき）、`<details>` ではなく通常の `h3`+段落でFAQが3問以上（検索に読ませるため）。本文に数字の料金・納期（`円`・`日以内`・`営業日`）が**含まれない**。「お見積り」を含む。
- [ ] **Step 2:** FAIL確認 → 実装（たたき台。ユーザー確認前提で冒頭コメントに記録）: 流れ = ご相談 → ヒアリング → 企画・構成 → ネーム → 作画・仕上げ → 確認・修正 → 納品・公開。FAQ = どんな漫画に向く？／AIで作画していますか？（担当範囲どおり「AI作画」を使い、人間らしさを重視した調整・修正を行う旨）／料金と納期は？（「お見積り（ご相談ください）」）／修正は？（「ご相談ください」）／Webページだけの依頼は？
- [ ] **Step 3:** build+test → PASS。
- [ ] **Step 4: Commit** `feat(site): flow and FAQ page`

### Task 7: 相談ページ `/contact/` と仕上げ

**Files:** Create `site-src/pages/contact.html`; Modify `pages.json`, `site-src/layout.html`; extend test

- [ ] **Step 1: テスト追加** h1 が `制作のご相談・お問い合わせ`。`a[href^="mailto:maspica74maspica@gmail.com?subject="]` が1つで件名が `PR制作のご相談`。メールアドレスが表示される。ヘッダーナビに6ページ全てへのリンクがあり、現在ページに `aria-current="page"`。
- [ ] **Step 2:** FAIL確認 → 実装: 巨大「相談する」、依頼時に書いてほしい項目（PR対象・届けたい相手・希望時期・予算感）の箇条書き、メールボタン。レイアウトのナビに `aria-current` を付ける処理を `build.mjs` に追加。
- [ ] **Step 3:** build+全テスト → PASS。
- [ ] **Step 4: Commit** `feat(site): contact page and nav state`

### Task 8: 公開手順と公開前検査

**Files:** Create `DEPLOY.md`, `site-src/release-check.mjs`; extend test

**Interfaces:** Produces: `node site-src/release-check.mjs` は `siteUrl` が `example.com` を含む、または `site/` に `example.com` が残る場合に終了コード1で失敗し、理由を出力する。

- [ ] **Step 1: テスト追加** `release-check` のテスト: 仮値設定では終了コード1、`siteUrl` を `https://masupica.com` に書き換えた一時設定＋再ビルドでは0（一時ディレクトリで実行し、リポジトリの設定は変えない）。
- [ ] **Step 2:** FAIL確認 → `release-check.mjs` を実装（`build.mjs` に出力先と設定パスを引数で渡せるようにする）。
- [ ] **Step 3:** `DEPLOY.md` を書く: (1) ドメイン取得（お名前.comの.com初年度キャンペーン約1円、2年目以降は更新料＋維持調整費で年約2,000円前後、購入時に表示価格を確認。有料オプション・レンタルサーバー・自動更新の付帯サービスは外す。完全無料の.comは存在しない）、(2) Cloudflare Pages の Direct Upload で `site/` をアップロード、(3) 独自ドメインの接続とDNS（`www` をCNAME、ルートドメインはwwwへ転送）、(4) `siteUrl` を本番ドメインに変更→再ビルド→`release-check`→再アップロード、(5) Google Search Console でドメイン所有を確認し `sitemap.xml` を送信、(6) SNSプロフィール・note等からのリンク設置、(7) 公開前チェックリスト。順位は保証できない旨も明記。
- [ ] **Step 4:** 全テスト `node --test site-src/tests/site.test.mjs` PASS、`grep -rE "日本で最も売れた|Gritters|僕を壊した|1,700|ASMR" site site-src` が0件。
- [ ] **Step 5: Commit** `docs(site): deployment guide and release check`
