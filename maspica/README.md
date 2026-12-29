# maspica / Instagram 半自動投稿

`gakugym-ai-vault` リポジトリ内の `maspica/` フォルダ。ワークフローは `.github/workflows/maspica-*.yml`。

Instagram（@maspica_maspica74）の**半自動投稿**リポジトリ。**このリポジトリは必ず非公開のまま、maspica用のSecretsを見られる人を限定すること。**

## しくみ

1. `posts/` に投稿を1件1ファイルで置く（Claudeが下書きを作る）
2. 前日21時（JST）に、**承認待ち**の投稿がSlack/LINEに通知される
3. あなたが Actions →「Approve post」で `id` を入れて**承認**する（`approved: true`になる）
4. 予定時刻を過ぎた承認済みの投稿を、毎時5分に自動投稿する。結果もSlack/LINEに通知
5. 失敗しても最大3回で停止し、通知する（無限に再試行しない）

承認していない投稿は、絶対に公開されません。

## 投稿ファイル（`posts/<id>.json`）

```json
{
  "id": "2027-01-05-intro",
  "type": "REELS",                       // IMAGE / REELS / CAROUSEL
  "caption": "…",
  "media": ["https://…/video.mp4"],      // 公開されたhttps URL（CAROUSELは2〜10件）
  "scheduled_at": "2027-01-05T19:00:00+09:00",
  "approved": false,
  "ai_generated": false                  // REELSのみ。trueでAI生成の自己申告フラグ
}
```

- メディアは**公開URL**が必要（Instagram側が取りに来る）。`maspica-studio.pages.dev` に置く運用を想定
- `config/blocklist.txt` の語（他アカウントを連想させる語）を含む投稿は、検証で止まる

## 初期設定（GitHub Secrets）

Settings → Secrets and variables → Actions に登録（**値はチャットに貼らない**）。

| Secret | 内容 |
|---|---|
| `MASPICA_IG_ACCESS_TOKEN` | Unified Loginで発行したアクセストークン（約60日） |
| `MASPICA_IG_USER_ID` | InstagramプロアカウントのID |
| `MASPICA_SLACK_WEBHOOK_URL` | Slack通知を使う場合（任意。未設定ならログのみ） |

Variables（Secretsの隣のタブ）: `MASPICA_IG_TOKEN_ISSUED_AT` にトークン発行日（YYYY-MM-DD）を登録。45日経つと通知が来ます。

通知は、設定したものだけに送られます（両方でも、片方でもよい）。

IDが分からないとき: `MASPICA_IG_ACCESS_TOKEN` 登録後に Actions →「Show Instagram account ID」を実行すると、ログに `IG_USER_ID=…` が出る。

## ローカル確認

```bash
cd maspica && npm test            # 単体テスト
npm run validate    # posts/ の検証
npm run dry-run     # APIを呼ばずに実行内容を表示
```

## 注意

- Instagramの規約と、APIの最新仕様（Meta for Developers）を優先すること
- トークンは約60日で失効。自動更新はせず、45日経過で通知するので、再発行してSecretsと`MASPICA_IG_TOKEN_ISSUED_AT`を更新する
- APIホストは既定で `graph.facebook.com`（Unified Login）。Instagram Loginのアプリなら `IG_GRAPH_HOST=graph.instagram.com` を環境変数に
- 実アカウントでの初回投稿は、**必ずテスト投稿（非公開に近い内容）で確認**してから本番運用する
