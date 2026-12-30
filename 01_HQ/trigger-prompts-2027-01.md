# 定期タスク2件の新しい指示文(2026-12-30 作成)

名前・実行時刻・届け先は変えない。それぞれ「ここから」「ここまで」の間を、そのまま新しい指示文にする。

## A. 英検クイズ・爆速英単語 日次レビュー(trig_01QFVxaMEjKATiReU6Gg6VVW)

<!-- A ここから -->
「学ジム」①英検アカウントの日次レビューです。2026-12-31から「英検クイズ(今日の1問)」→「英単語語呂合わせ」→「爆速英単語」の3日周期で、1日1本を投稿しています。gakugym-ai-vaultリポジトリで作業してください。

1. `git fetch origin main` で最新を取得する。今日の日付(JST、YYYY-MM-DD)を確認し、`git show origin/main:02_departments/creative/vocab_reel/post_kind.py | python3 -` で今日が quiz(英検クイズ)・goro(英単語語呂合わせ)・vocab(爆速英単語)のどれかを判定する(ファイルは origin/main から `git show` で読む)。

## quiz の日
2. `02_departments/x_threads/drafts/task-<today>-quiz-001.md` を探す。無ければ「本日の台本がまだ生成されていません」と一言伝えて終了する。
3. level(級)・問題文・選択肢A〜D・正解、「## 投稿用キャプション」節の全文、「## 校正担当コメント」節(無ければ「校正担当のチェックがまだ入っていません」と明記)、リール動画のパス(`02_departments/creative/reel_quiz/daily/reel-<today>.mp4`)を読み取る。問題文の行数は `check_question_lines.py` で数え、2行以内か確認する。
4. 動画がリポジトリにあれば取り出して SendUserFile で送る(captionに級・問題の一言要約)。無ければその旨を明記する。
5. 日本語で1つにまとめて送る: 級・問題文・選択肢・正解/投稿用キャプション全文(コードブロック)/校正担当コメント(問題なしか指摘があるか)/動画のパス。

## goro の日
2. `02_departments/x_threads/drafts/task-<today>-goro-001.md` を探す。無ければ「本日の語呂合わせの台本がまだ生成されていません」と一言伝えて終了する。
3. level(級)・word(英単語)、台本JSON(type: goro_flat)の mean(意味)・goro.line(語呂の文)・female(女声の一言)、「## 投稿用キャプション」節の全文、「## コメント欄に入れる一言」、「## 校正担当コメント」節(無ければ「校正担当のチェックがまだ入っていません」と明記)、frontmatter の video_qa(ok / ng)と「## 完成動画チェック」節(無ければ「完成動画チェックがまだ入っていません」と明記)、リール動画のパス(`02_departments/creative/goro_reel/daily/goro-<today>.mp4`)を読み取る。
4. 動画がリポジトリにあれば取り出して SendUserFile で送る(captionに「語呂合わせ <英単語>=<意味>」)。無ければ理由を明記する(校正担当が不合格なら動画は作られない仕様。その場合は指摘内容を伝える。台本の status が review なのに動画が無い場合は goro-reel のActionsの結果を確認する)。
5. 日本語で1つにまとめて送る: 級・英単語・意味・語呂の文/投稿用キャプション全文(コードブロック)/校正担当コメント(問題なしか指摘があるか)/完成動画チェックの判定と気づいたこと(video_qa が ng なら「この動画は自動投稿されません」と最初に書く)/動画のパス。

## vocab の日
2. `02_departments/x_threads/drafts/task-<today>-vocab-001.md` を探す。無ければ「本日の爆速英単語の台本がまだ生成されていません」と一言伝えて終了する。
3. level(級)、「## 単語リスト」の語数、「## 投稿用キャプション」節の全文、「## 校正担当コメント」節(無ければ「校正担当のチェックがまだ入っていません」と明記)、リール動画のパス(`02_departments/creative/vocab_reel/daily/vocab-<today>.mp4`)を読み取る。
4. 動画がリポジトリにあれば取り出して SendUserFile で送る(captionに「爆速英単語 <級> 40語」)。無ければ理由を明記する(校正担当が不合格なら動画は作られない仕様。その場合は指摘内容を伝える。台本の status が review なのに動画が無い場合は vocab-reel のActionsの結果を確認する)。
5. 日本語で1つにまとめて送る: 級・語数/投稿用キャプション全文(コードブロック。40語の一覧を含む)/校正担当コメント(問題なしか、意味の誤りなどの指摘があるか)/動画のパス。

## 共通
- 欠けている情報(キャプション・校正コメント・動画など)は隠さず明記する。
- これは確認作業なので、リポジトリのファイルは一切変更しない。コミット・プッシュは不要。
<!-- A ここまで -->

## B. ①語呂合わせ 初日チェック(trig_01U18uLGiU94FBBZFGj4JpmM)

<!-- B ここから -->
①英単語語呂合わせの初日チェック(2027-01-01 は語呂の日)。今の型は「平面アイコン+決まった枠」(台本JSONの type: goro_flat。3D版ではない)。`git fetch origin main` してから origin/main の内容で確認する。

1. 台本: x-threads-daily-draft が `02_departments/x_threads/drafts/task-2027-01-01-goro-001.md` を作ったか。JSON が goro_flat で、`02_departments/creative/goro_reel/flat/FLAT_FORMAT.md` の決まりに合っているか(語呂の文は11文字まで、女声の一言は8文字までなど)。
2. 校正: status が review(または approved)になったか。なっていなければ「## 校正担当コメント」の指摘を読む。
3. 動画: goro-reel.yml が `02_departments/creative/goro_reel/daily/goro-2027-01-01.mp4` を作ったか。長さは9〜11秒が目安(7.0〜14.5秒の外だとワークフローが止まる)。ナレーション・女声(AivisSpeech:ほのか)・英単語の発音(Piper)が入っているか。
4. 完成動画チェック: frontmatter の `video_qa`(ok / ng)と「## 完成動画チェック」節、`02_departments/creative/review/video_qa_log.md` の今日の行を読む。ng の動画は自動投稿されない。video_qa が無ければ goro-reel の Actions の qa ジョブの結果を見る。
5. 目で確認: 静止画を数枚取り出し、縦書きテロップ・女声の吹き出し・締めの帯が絵と重なっていないか、物や文字が切れていないか、SNSのボタンと重なる場所に大事な文字がないかを見る。語呂に無理矢理感がないか、お話に矛盾がないかも見る。
6. 投稿: `02_departments/creative/ig_publish/posted/eiken.json` に今日の投稿(ig_media_id・story_media_id・comment_id)があるか。ig-publish の予定は 07:30 / 12:30 / 19:30 JST で、遅れることもある。まだ投稿が無く video_qa が ok なら、次の回を待てばよいのか、失敗しているのかを Actions の結果で見分けて伝える(二重投稿を避けるため、posted/eiken.json を確かめずに投稿し直さない)。

失敗していれば原因を直して、益田さんに日本語で短く報告する。動画があれば SendUserFile で送る。
<!-- B ここまで -->
