> 2026-12-29: ①②③も同じ仕組みで自動投稿することになった。トークンの取り方は実際に④で通った方法(PowerShell)を `instagram-api-all-accounts-setup.md` にまとめ直したので、そちらを使うこと。

---
title: ④保護者向けアカウント Instagram自動投稿 手順書
status: 益田さんの作業待ち
created: 2026-12-28
---

# ④保護者向けアカウントのリールを、Instagramに自動投稿する

毎朝できる④のリール(`02_departments/creative/parents_reel/daily/`)を、Instagram公式の
「コンテンツ公開API」で、GitHub Actions から決まった時刻に投稿できるようにします。

- 方式: **Instagram API with Instagram Login**(Facebookページとの連携は不要)
- 必要な権限: `instagram_business_basic` と `instagram_business_content_publish`
- 上限: 1アカウント24時間で100投稿まで(④は1日2〜3本なので十分)
- 費用: かからない(GitHub Actions の無料枠内)
- **最初の1〜2週間は「承認制」**: 益田さんがチャットで OK を出した動画だけを投稿する。
  問題が出なければ「全部自動」に切り替える(2026-12-28 益田さん決定)

益田さんにお願いしたい作業は **ステップ1〜4(合計20〜30分)** です。終わったら、チャットで
「④の投稿設定が終わった」と一言ください。そこから先(試し投稿・時刻の設定)はこちらでやります。

---

## ステップ1: ④のInstagramアカウントを作り、プロアカウントにする(5分)

1. Instagramアプリで新しいアカウントを作る(ハンドル名・プロフィール文の案は、チャットでお出しします)
2. アカウントの「設定とアクティビティ」→「アカウントの種類とツール」→「プロアカウントに切り替える」
3. 種類は **「クリエイター」** を選ぶ(ビジネスでも可。どちらでもAPI投稿できる)
4. カテゴリは「教育」「教育関連のウェブサイト」など近いもの
5. Facebookページとのリンクは **しなくてよい**(聞かれたら「スキップ」)

## ステップ2: Metaのアプリに④のアカウントを追加する(10分)

①③で使うために作りかけのアプリ(`instagram-graph-api-setup.md.md` の「gakugym-automation-IG」)があれば、
**それをそのまま使えます**(1つのアプリに複数のアカウントを追加できる)。無ければ新しく作ります。

### アプリが無い場合だけ: アプリを作る
1. https://developers.facebook.com/ に Facebookアカウントでログイン →「マイアプリ」→「アプリを作成」
2. アプリ名: `gakugym-automation-IG`(何でもよい)
3. ユースケースで **「Instagramでメッセージとコンテンツを管理」**(Instagram API)を選ぶ
4. ビジネスポートフォリオは「今はリンクしない」でよい → 作成

### ④のアカウントを追加する
1. アプリのダッシュボード → 左メニュー「ユースケース」→ Instagram API の「カスタマイズ」
   →「**Instagramログインによる API設定**」(Facebookログインの方ではない)
2. 「1. 必要なアクセス許可を追加」で、`instagram_business_basic` と `instagram_business_content_publish` が
   追加されているか確認(無ければ「追加」)
3. 「2. アクセストークンを生成」の **「アカウントを追加」** を押し、④のInstagramアカウントでログインして許可する
   - 「テスターの招待」が出た場合: Instagramアプリで ④のアカウントに切り替え →
     「設定」→「ウェブサイトのアクセス許可」→「アプリとウェブサイト」→「テスターへの招待」で承認してから、もう一度「アカウントを追加」

## ステップ3: アクセストークンと「InstagramユーザーID」をコピーする(3分)

1. 同じ画面「2. アクセストークンを生成」に ④のアカウントが表示されるので、その行の **「トークンを生成」** を押す
2. 表示された長い文字列(アクセストークン。**60日間有効**)をコピーして、メモ帳などに一時的に貼る
3. 同じ行に出ている **数字のID**(InstagramユーザーID。17〜18桁くらい)もコピー

※ アクセストークンは「パスワードと同じ」扱いです。**チャットには貼らないでください**。次のステップで GitHub にだけ登録します。

## ステップ4: GitHub に登録する(5分)

1. https://github.com/masuroom0601-lab/gakugym-ai-vault/settings/secrets/actions を開く
   (リポジトリ →「Settings」→ 左の「Secrets and variables」→「Actions」)
2. 「New repository secret」で、次の2つを登録する
   | Name(名前) | Secret(値) |
   |---|---|
   | `PARENTS_IG_ACCESS_TOKEN` | ステップ3のアクセストークン |
   | `PARENTS_IG_USER_ID` | ステップ3の数字のID |
3. (任意・おすすめ)トークンの60日ごとの更新も自動にする場合だけ、もう1つ登録:
   - https://github.com/settings/personal-access-tokens/new で「Fine-grained token」を作る
     - Repository access: `gakugym-ai-vault` だけ
     - Permissions: **Secrets → Read and write**(これだけ)
     - 期限: 1年
   - できた文字列を、名前 `GH_SECRETS_PAT` で同じ画面に登録する
   - 登録しない場合は、トークンが切れる10日前にチャットでお知らせするので、ステップ3〜4をやり直してください

ここまで終わったら、チャットで「④の投稿設定が終わった」と教えてください。

---

## ここから先はこちらでやること(参考)

### 投稿の流れ
- `parents-daily.yml`(毎朝06:40)が台本と動画を作る → `daily/<日付>-00N.mp4` と表紙 `-cover.jpg`
- 毎日12:50ごろ、その日の④の動画をチャットにお届けする → 益田さんが「OK」「001だけOK」などと返す
  → こちらで台本に `approved: true` を付ける(承認制の期間)
- `ig-publish.yml`(2026-12-29に4アカウント共通化)が毎日 **07:30・12:30・19:30(日本時間)** に1本ずつ投稿する
  - 承認制: `approved: true` が付いていて、まだ投稿していない動画を古い順に1本
  - 全部自動: 機械チェック・数字の確認に通った(status: review)まだ投稿していない動画を古い順に1本
  - 切り替えは `02_departments/creative/ig_publish/accounts.json` の parents の `mode`(approval / auto)を書き換えるだけ
- 投稿内容: 動画(リール。フィードにも表示)+ 台本の「投稿用キャプション」+ 表紙画像(カバー)
- 投稿できたら台本に `posted_at` と `ig_media_id` を記録してコミット(同じ動画を二重に投稿しない)

### 技術メモ
- 投稿は `POST graph.instagram.com/v27.0/<ユーザーID>/media`(media_type=REELS, video_url, caption, cover_url, share_to_feed)
  → 状態(`status_code`)が FINISHED になるまで1分ごとに確認(最大5分)→ `POST .../media_publish`
- 動画と表紙は、公開リポジトリのファイルURL(raw.githubusercontent.com)をそのまま渡す。
  Instagram側が取り込めなかった場合は、GitHub Pages(`docs/`)に置く方式に切り替える
- トークン更新: `GET graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token`(発行から24時間以上たった有効なトークンが必要)。
  `ig-token-refresh.yml` が毎月1日と15日に更新し、`GH_SECRETS_PAT` があれば GitHub の Secret を書き換える
- 参考: https://developers.facebook.com/documentation/instagram-platform/content-publishing
