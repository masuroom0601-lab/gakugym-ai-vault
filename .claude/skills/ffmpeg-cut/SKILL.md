---
name: ffmpeg-cut
description: FFmpeg(無料・オープンソース)で、動画と音を切る・つなぐ・MP4 に書き出す。ナレーションの長い無音を詰め、最後の言葉で動画を終わらせ、H.264+AAC の MP4 にそろえるときに使う。
---

# ffmpeg-cut

元のページ: https://github.com/FFmpeg/FFmpeg
FFmpeg は、動画・音・字幕を扱う道具の集まり。`ffmpeg`(変換・切る・つなぐ)、`ffprobe`(中身を調べる)、`ffplay`(再生)がある。使い方の詳しい説明は https://ffmpeg.org/ と wiki(https://trac.ffmpeg.org/)にある。

## 学ジムの決まり(必ず守る)

- **0.3秒より長い無音は詰める**(0.3秒以下の間はそのまま残す)。
- **最後の言葉が終わったら、すぐ動画を終わらせる**(後ろに無音を残さない。余韻は 0.1 秒まで)。
- **書き出しは MP4。映像は H.264、音は AAC**。

## 使い方の手順

### 1. 中身を調べる
```
ffprobe -v error -show_entries format=duration:stream=codec_name,width,height,r_frame_rate -of compact in.mp4
```

### 2. 無音の場所を見つける
```
ffmpeg -i in.mp4 -af silencedetect=noise=-35dB:d=0.3 -f null - 2>&1 | grep silence_
```
`silence_start` と `silence_end` の組が、0.3 秒より長い無音。`noise` は声の大きさに合わせて -30〜-40dB で調整する。

### 3. 無音を詰める(映像と音を一緒に切る)
音だけを詰めると映像とずれるので、**残す区間を決めて、映像と音を同じ区間で切ってつなぐ**。
無音1つにつき、前後 0.15 秒ずつ(合わせて 0.3 秒)の間を残し、残りを捨てる。
```
ffmpeg -i in.mp4 -filter_complex "
 [0:v]trim=0:1.20,setpts=PTS-STARTPTS[v0];[0:a]atrim=0:1.20,asetpts=PTS-STARTPTS[a0];
 [0:v]trim=2.05:5.40,setpts=PTS-STARTPTS[v1];[0:a]atrim=2.05:5.40,asetpts=PTS-STARTPTS[a1];
 [v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" out_cut.mp4
```
(区間の秒数は手順2の結果から作る。区間が多いときは、Python などで上の文字列を組み立てる)

音だけのナレーションなら、この1行で長い無音を 0.3 秒に縮められる:
```
ffmpeg -i voice.wav -af "silenceremove=stop_periods=-1:stop_duration=0.3:stop_threshold=-35dB:stop_silence=0.3" voice_cut.wav
```

### 4. 最後の言葉で終わらせる
手順2の最後の `silence_start`(=最後の言葉が終わった時刻)に 0.1 秒足した所で切る。
```
ffmpeg -i out_cut.mp4 -t <最後の言葉の終わり+0.1> -c:v libx264 -c:a aac out_end.mp4
```

### 5. つなぐ(同じ形式の動画どうし)
```
printf "file 'a.mp4'\nfile 'b.mp4'\n" > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy joined.mp4
```
形式(大きさ・fps・音の形式)が違う動画は `-c copy` ではつなげないので、手順6の書き出し設定で作り直す。

### 6. MP4 に書き出す(最後に必ずこれ)
```
ffmpeg -i in.mp4 -c:v libx264 -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 44100 -movflags +faststart out.mp4
```
- `-pix_fmt yuv420p` がないと、スマホや Instagram で再生できないことがある。
- `-movflags +faststart` で、読み込みながらすぐ再生できる形にする。

### 7. できあがりを確かめる
- `ffprobe` で h264 / aac / 1080×1920 / 30fps になっているか。
- 手順2をもう一度かけて、0.3 秒より長い無音が残っていないか、最後に無音が残っていないか。
