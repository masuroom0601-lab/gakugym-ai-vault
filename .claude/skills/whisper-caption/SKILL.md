---
name: whisper-caption
description: Whisper(OpenAI の無料・オープンソースの音声認識)で、ナレーションの声を文字に起こし、言葉の切れ目で区切った字幕(SRT)を作る。動画の字幕を作るとき、声と字幕のずれを確かめるときに使う。
---

# whisper-caption

元のページ: https://github.com/openai/whisper
Whisper は、声を文字にする音声認識の道具。日本語にも対応している。モデルは tiny・base・small・medium・large・turbo があり、大きいほど正確で遅い。
音声は**このパソコンの中だけで処理する**(外のサービスに送らない)。

## 学ジムの決まり(必ず守る)

- **字幕は、言葉の切れ目で区切る**(単語や文節の途中で切らない。「今日の/メニューは」はよいが「今日のメ/ニューは」はだめ)。
- **1回に出すのは2行まで**。
- **声と字幕がずれていないか、最後に確かめる**。

## 使い方の手順

### 1. 入れる(初回だけ)
```
pip install -U openai-whisper
sudo apt update && sudo apt install ffmpeg      # Whisper は ffmpeg も使う
```

### 2. 文字に起こす(言葉ごとの時刻つき)
```
whisper voice.wav --language Japanese --model small --word_timestamps True \
  --output_format srt --max_line_width 16 --max_line_count 2
```
- `--language Japanese` を必ず付ける(付けないと言語の見分けで間違えることがある)。
- `--word_timestamps True` で、言葉ごとの始まりと終わりの時刻が取れる。字幕を言葉の切れ目で区切るのに使う。
- `--max_line_width`(1行の字数)と `--max_line_count 2`(行数)で、1回に出す字幕を2行までにする。1行の字数は、画面の文字の大きさに合わせて 12〜16 にする。
- 速さを優先するなら `--model turbo`、正確さを優先するなら `medium` か `large`。

Python から使う場合:
```python
import whisper
model = whisper.load_model("small")
r = model.transcribe("voice.wav", language="ja", word_timestamps=True)
for seg in r["segments"]:
    for w in seg["words"]:
        print(w["start"], w["end"], w["word"])
```

### 3. 字幕の区切りを整える
Whisper が出した区切りをそのまま使わず、次の順で直す。
1. 台本(読み上げた文)がある場合は、**文字は台本の文に置きかえる**(聞き間違いを字幕に出さない)。時刻だけを Whisper から使う。
2. 区切る場所は、句読点・「!」「?」・0.2 秒以上の間・助詞(は・が・を・に・で・も・の など)の後ろ、の順に選ぶ。言葉の途中では切らない。
3. 1回分が2行に収まらないときは、2つに分ける。1文字だけの行や、「!」「ー」で始まる行を作らない。
4. 1回分の表示は 0.7 秒以上にする(短すぎると読めない)。

### 4. 声と字幕のずれを確かめる(最後に必ず)
- 字幕1つごとに、始まりの時刻が、その言葉の声の始まり(Whisper の言葉の時刻)と **0.2 秒以内**か。
- 字幕の終わりが、次の字幕の始まりより後になっていないか(重なりがないか)。
- 最後の字幕が、声の終わりより後まで残りすぎていないか。
- 動画に焼き込んだ後は、完成した動画の音をもう一度 Whisper にかけ、字幕の文と聞き取りを見比べる。ずれ・抜けがあれば直して作り直す。
