# ①英検・②総合型・③スマホの Instagram 自動投稿 設定手順(2026-12-29)

④保護者向け(@gakugym_parents)で実際に通った方法を、残り3アカウント用にまとめ直したもの。
1アカウントあたり10分ほど。**①→②→③の順に1つずつ**進める(途中で別のアカウントが混ざらないように)。

| | アカウント | GitHub に登録する Secret の名前 |
|---|---|---|
| ① | 英検対策 @massu_gakugym | `EIKEN_IG_ACCESS_TOKEN` |
| ② | 総合型対策 @gakugym_sougougata | `SOUGOU_IG_ACCESS_TOKEN` |
| ③ | スマホ対策 @massu_smartphone | `SUMAHO_IG_ACCESS_TOKEN` |

ユーザーIDの Secret(`〇〇_IG_USER_ID`)は**登録しなくてよい**(トークンから自動で調べる)。

> app secret のリセットは、①②③の3つ全部が終わってから最後に1回だけ。
> トークンと app secret は「パスワードと同じ」。**チャットやスクショに写さない**。GitHub の Secret にだけ貼る。

---

## 準備(最初に1回だけ)
- 3アカウントとも「プロアカウント」(クリエイターかビジネス)になっていること。
  Instagram アプリ → 設定 → 「アカウントの種類とツール」で確認。個人アカウントのままだと API で投稿できない。
- パソコンは Edge を使う(④のとき Chrome は拡張機能のせいで止まった)。

## ステップ1: テスターとして招待する(Meta の画面)
1. developers.facebook.com → マイアプリ → **gakugym-automation-IG** → 左の「ユースケース」→ Instagram API の「カスタマイズ」
   → 左の「**Instagramログインによる API設定**」
2. 「2. アクセストークンを生成する」の欄の「**アカウントを追加**」を押す
3. 出てきた「アプリに人を追加」で、一番下の「**Instagramテスター**」を選び、そのアカウントのユーザーネームを入れて「追加」

## ステップ2: 招待を承認する(Instagram 側)
1. Edge で instagram.com を開き、**そのアカウントでログイン**(右上で切り替え)
2. `https://www.instagram.com/accounts/manage_access/` を開く →「**テスターへの招待**」タブ →「gakugym-automation-IG」を「承認する」
   (出ていなければ数分待って再読み込み)

## ステップ3: 許可してアドレスをコピーする
1. Edge のアドレスバーに次を貼って開く(必ずログイン画面から始まるアドレス):
   ```
   https://www.instagram.com/oauth/authorize?force_reauth=true&client_id=3601057790059174&redirect_uri=https%3A%2F%2Fgithub.com%2F&response_type=code&scope=instagram_business_basic%2Cinstagram_business_content_publish%2Cinstagram_business_manage_comments
   ```
2. **そのアカウント**のユーザーネームとパスワードでログインし、「許可」
3. GitHub の画面に飛ぶ。アドレスバーの `https://github.com/?code=…` を丸ごとコピー(画面の中身は気にしない)
   ※ このアドレスは1回しか使えず、1時間で期限が切れる。ステップ4まで続けて進める

## ステップ4: PowerShell でトークンに引き換える
1. スタート →「PowerShell」→ Windows PowerShell を開く
2. 下の枠を**全部**貼って Enter(1つ目の質問で止まるまで待つ)
   ```powershell
   & {
     $h = 'https:' + '//'
     $appId = '3601057790059174'
     $redirect = $h + 'github.com/'
     $secret = (Read-Host 'Instagram app secret を貼って Enter').Trim()
     $url = (Read-Host 'github.com のアドレスを丸ごと貼って Enter').Trim()
     $code = ([regex]::Match($url, 'code=([^&#]+)')).Groups[1].Value
     if (-not $secret -or -not $code) { 'NG: app secret かアドレスが空です'; return }
     try {
       $short = Invoke-RestMethod -Method Post -Uri ($h + 'api.instagram.com/oauth/access_token') -Body @{client_id=$appId; client_secret=$secret; grant_type='authorization_code'; redirect_uri=$redirect; code=$code}
       $long = Invoke-RestMethod -Uri ($h + 'graph.instagram.com/access_token?grant_type=ig_exchange_token&client_secret=' + $secret + '&access_token=' + $short.access_token)
       $me = Invoke-RestMethod -Uri ($h + 'graph.instagram.com/me?fields=username,user_id&access_token=' + $long.access_token)
       $f = Join-Path ([Environment]::GetFolderPath('Desktop')) 'ig-token.txt'
       Set-Content -Path $f -Value $long.access_token -NoNewline
       notepad $f
       "OK: @$($me.username) のトークンをデスクトップの ig-token.txt に保存し、メモ帳で開きました"
     } catch { 'NG: ' + $_.Exception.Message + ' ' + $_.ErrorDetails.Message }
   }
   ```
3. 1つ目の質問: Meta の画面の「Instagram app secret」の「表示」で出る文字列を貼って Enter
4. 2つ目の質問: ステップ3でコピーしたアドレスを貼って Enter
5. 「OK: @〇〇 のトークンを…」と出る。**@〇〇 がそのアカウントか確認**(違ったらステップ3のログインからやり直し)

## ステップ5: GitHub に登録する
1. 開いたメモ帳で Ctrl+A → Ctrl+C(`IGAA…` で始まる1行)
2. GitHub のリポジトリ → Settings → Secrets and variables → **Actions** →「**Repository secrets**」の「New repository secret」
3. Name に上の表の名前(例: `EIKEN_IG_ACCESS_TOKEN`)、Secret に Ctrl+V →「Add secret」
4. デスクトップの `ig-token.txt` を削除

→ 1アカウント終わったら、チャットで「①登録した」のように教えてください。接続チェックを動かして、@名前 につながるか確認します。

---

## つまずいたとき(④で実際に起きたこと)
| 症状 | 原因と対処 |
|---|---|
| 「トークンを生成」ボタンの後、白い画面で止まる | Meta 側の不具合。ボタンは使わず、この手順書のステップ3〜4で取る |
| PowerShell で「Invalid redirect_uri」 | アプリの「ビジネスログイン設定」→「OAuthリダイレクトURI」に `https://github.com/` が入っていない(④のときに登録済みなので通常は不要) |
| PowerShell で中身の無い「NG:」だけ出る | 貼ったスクリプトのアドレスが `<https://…>` のように < > 付きになっていた(画面がリンクに変えたもの)。この手順書の枠(アドレスを 'https:' + '//' で組み立てる版)を貼り直す |
| PowerShell で「Missing required field code」 | 枠の一部だけ貼った/質問に空欄で答えた。枠を全部貼り直す |
| 「OK」に出たアカウント名が違う | ブラウザが別アカウントでログインしたままだった。ステップ3のアドレス(force_reauth 付き)で、ログイン画面でアカウントを選び直す |
| 接続チェックで「先頭 3084…・17文字」 | トークンではなく番号を貼っていた。メモ帳から貼り直す |

## 登録が終わった後(こちらでやること)
- 接続チェック(投稿はしない)で @名前 とつながるか確認
- `02_departments/creative/ig_publish/accounts.json` のそのアカウントを `enabled: true`、`start_date` を自動投稿を始める日にする
  → **その日からは手動投稿をやめる**(同じ動画が二重に出ないように)
- 毎日 07:30・12:30・19:30(JST)に各アカウント1本ずつ、校正担当に合格した動画を古い順に投稿する(`ig-publish.yml`)
