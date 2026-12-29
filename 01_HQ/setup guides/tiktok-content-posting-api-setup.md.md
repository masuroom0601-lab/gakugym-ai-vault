---
title: TikTok 下書き自動送信の設定手順(2026-12-29 書き直し)
status: 益田さんの作業待ち
---

# TikTok:毎日の動画を「下書き(受信箱)」に自動で届ける設定

## しくみ(先に読む)
- TikTok の投稿API は、TikTok の**アプリ審査**に通るまで、直接投稿すると「本人だけに見える」非公開になる。
- 審査なしで使える **「下書き(受信箱)に送る」** で、毎日の動画を各アカウントの TikTok に自動で届ける。
- 益田さんは TikTok の**通知を開く → 曲を付ける → キャプションを貼る → 投稿**(1本20〜30秒)。
  キャプションは「下書きに送る」では一緒に送れない(TikTok の仕様)ので、
  [投稿準備ページ](https://masuroom0601-lab.github.io/gakugym-ai-vault/post-prep/) の「文章をコピー」を使う。
- 届く動画: ①英検・④保護者 = インスタに自動投稿したのと同じ動画 / ②総合型・③スマホ = 投稿準備ページのその日の動画。

> トークンと Client Secret は「パスワードと同じ」。チャットやスクショに写さない。GitHub の Secret にだけ貼る。

---

## ステップ1: TikTok の開発者アプリを作る(最初の1回だけ・15分)
1. パソコンで https://developers.tiktok.com/ を開き、右上「Log in」(どれかの TikTok アカウントでよい)
2. 右上のメニュー →「Manage apps」→「Connect an app」(または「Create app」)
   - App name: `gakugym-automation` など / 種類は「Individual(個人)」でよい
3. 作ったアプリの画面で、左の「Products」→「Add products」から **Login Kit** と **Content Posting API** を追加
4. **Login Kit** の設定で「Redirect URI」に `https://github.com/` を登録(最後の / まで)
5. **Content Posting API** の設定で「Upload」(下書きに送る)が有効になっていることを確認
   (「Direct Post」は審査後に使う。今はオフのままでよい)
6. 画面上部の **Sandbox**(テスト環境)に切り替え →「Target users」に、使う TikTok アカウント(①〜④のうち持っているもの)を追加
   - 追加したアカウントの TikTok アプリに承認の通知が来る場合は承認する
7. 「App details」または「Credentials」にある **Client key** と **Client secret** を控える
8. GitHub → Settings → Secrets and variables → Actions → **New repository secret** で2つ登録:
   - `TIKTOK_CLIENT_KEY` … Client key
   - `TIKTOK_CLIENT_SECRET` … Client secret

## ステップ2: アカウントごとにトークンを取る(1アカウント5分)
持っている TikTok アカウントごとに、1つずつ繰り返す。

| | アカウント | GitHub に登録する名前 |
|---|---|---|
| ① | 英検対策 | `EIKEN_TIKTOK_REFRESH_TOKEN` |
| ② | 総合型対策 | `SOUGOU_TIKTOK_REFRESH_TOKEN` |
| ③ | スマホ対策 | `SUMAHO_TIKTOK_REFRESH_TOKEN` |
| ④ | 保護者向け | `PARENTS_TIKTOK_REFRESH_TOKEN` |

1. ブラウザ(Edge)の TikTok で、**そのアカウントにログインした状態**にしておく
2. スタート →「PowerShell」→ Windows PowerShell を開き、下の枠を全部貼って Enter
   ```powershell
   & {
     $h = 'https:' + '//'
     $redirect = $h + 'github.com/'
     $key = (Read-Host 'TikTok の Client key を貼って Enter').Trim()
     $secret = (Read-Host 'TikTok の Client secret を貼って Enter').Trim()
     $auth = $h + 'www.tiktok.com/v2/auth/authorize/?client_key=' + $key + '&scope=user.info.basic,video.upload&response_type=code&state=gakugym&redirect_uri=' + [uri]::EscapeDataString($redirect)
     Start-Process $auth
     'ブラウザで TikTok の許可画面が開きました。アカウントを確認して「許可」→ github.com に飛んだら、そのアドレスを丸ごとコピーしてください'
     $url = (Read-Host 'github.com のアドレスを丸ごと貼って Enter').Trim()
     $code = [uri]::UnescapeDataString(([regex]::Match($url, 'code=([^&#]+)')).Groups[1].Value)
     if (-not $key -or -not $secret -or -not $code) { 'NG: どれかが空です'; return }
     try {
       $t = Invoke-RestMethod -Method Post -Uri ($h + 'open.tiktokapis.com/v2/oauth/token/') -ContentType 'application/x-www-form-urlencoded' -Body @{client_key=$key; client_secret=$secret; code=$code; grant_type='authorization_code'; redirect_uri=$redirect}
       if (-not $t.refresh_token) { 'NG: ' + ($t | ConvertTo-Json -Compress); return }
       $u = Invoke-RestMethod -Uri ($h + 'open.tiktokapis.com/v2/user/info/?fields=display_name') -Headers @{Authorization = 'Bearer ' + $t.access_token}
       $f = Join-Path ([Environment]::GetFolderPath('Desktop')) 'tiktok-token.txt'
       Set-Content -Path $f -Value $t.refresh_token -NoNewline
       notepad $f
       "OK: 「$($u.data.user.display_name)」のトークンをデスクトップの tiktok-token.txt に保存し、メモ帳で開きました(有効 $([int]($t.refresh_expires_in/86400)) 日)"
     } catch { 'NG: ' + $_.Exception.Message + ' ' + $_.ErrorDetails.Message }
   }
   ```
3. 質問に順に答える: Client key → Client secret → (許可画面で「許可」)→ github.com のアドレス
4. 「OK: 「〇〇」のトークンを…」の〇〇が**そのアカウントの名前か確認**
5. メモ帳の1行を Ctrl+A → Ctrl+C → GitHub の New repository secret に、上の表の名前で貼る
6. デスクトップの `tiktok-token.txt` を削除
7. 次のアカウントは、ブラウザの TikTok でログインし直してから 1 に戻る

→ 終わったらチャットで「TikTok ①③登録した」のように教えてください。テストで1本、下書きに送って確認します。

---

## つまずいたとき
| 症状 | 対処 |
|---|---|
| 許可画面で「redirect_uri」のエラー | ステップ1-4 の Redirect URI に `https://github.com/` が入っているか |
| 許可画面で「scope」のエラー | ステップ1-3 で Login Kit と Content Posting API を追加したか |
| 許可できない/アカウントが選べない | ステップ1-6 の Sandbox の Target users にそのアカウントを入れたか |
| 「OK」の名前が違う | ブラウザが別アカウントのままだった。TikTok でログインし直して 2 から |

## このあと(審査)
- 審査に通れば、①英検・④保護者(BGM不要)は TikTok も全自動で投稿できる(Direct Post)。
- 審査にはアプリの説明・プライバシーポリシーのページ等が要る。必要になったら会社HP(GitHub Pages)に用意する。
- トークン(refresh token)は365日有効。期限が近づいたらお知らせする。
