---
name: hyperframes-animation
description: HTML でアニメーションを作り、HyperFrames(HeyGen の無料・オープンソース。Apache 2.0)で縦の MP4 動画にする。学ジムのリール(語呂合わせ・解説など)の絵と動きを作るときに使う。
---

# hyperframes-animation

元のページ: https://github.com/heygen-com/hyperframes
HyperFrames は「HTML・CSS・JavaScript で作った画面を、1コマずつ止めて撮り、FFmpeg で MP4 にする」道具。同じ HTML からは毎回同じ動画ができる。
細かい決まりは、このリポジトリに入っている公式スキル `/hyperframes`(作り方の約束)と `/hyperframes-cli`(コマンド)にある。迷ったらそちらを読む。

## 学ジムの決まり(必ず守る)

- **大きさと速さ**: 縦 1080×1920、1秒30コマ(30fps)。
- **場面の長さ**: 1場面は2〜4秒で切りかえる。4秒を超えて同じ絵を続けない。
- **文字**: 大きく。本文の字は 64px 以上、見出しは 96px 以上が目安。画面の左右に 80px 以上の余白をあけ、文字を端まで置かない。
- **入れないもの**: 実在の人(顔写真・似顔絵・名前を出した人物)、企業やサービスのロゴ、既存のキャラクター(アニメ・ゲーム・マスコットなど)。絵は自分で描いた図形・アイコン(SVG)だけにする。

## 使い方の手順

1. **準備**(初回だけ): Node.js 22.19 以上と FFmpeg が要る。
   ```
   npx hyperframes init my-video     # 新しい動画のフォルダを作る
   cd my-video
   ```
2. **HTML を書く**: `index.html` の一番外の箱に、動画の名前と大きさを書く。
   ```html
   <div id="stage" data-composition-id="goro" data-start="0" data-width="1080" data-height="1920">
     <div id="s1" class="clip" data-start="0" data-duration="3" data-track-index="1">…場面1…</div>
     <div id="s2" class="clip" data-start="3" data-duration="3" data-track-index="1">…場面2…</div>
     <audio data-start="0" data-duration="9" data-track-index="2" src="voice.wav"></audio>
   </div>
   ```
   - 画面に出す物には `class="clip"` と `data-start`(何秒目から)・`data-duration`(何秒間)・`data-track-index`(重なり順の段)を付ける。
   - 場面ごとに `data-duration` を 2〜4 にする。
3. **動きを付ける**: GSAP などで「止められる(シークできる)」タイムラインを作り、`window.__timelines` に登録する。時計で動く `setTimeout` や `requestAnimationFrame` だけの動きは、撮るたびにずれるので使わない。
   ```html
   <script src="https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js"></script>
   <script>
     const tl = gsap.timeline({ paused: true });
     tl.from("#s1 .icon", { scale: 0, duration: 0.3 }, 0);
     window.__timelines = window.__timelines || {};
     window.__timelines.goro = tl;
   </script>
   ```
4. **見る**: `npx hyperframes preview` でブラウザに出して、文字の大きさ・余白・場面の長さを確かめる。
5. **書き出す**: `npx hyperframes render` で MP4 にする。できたら `ffprobe` で 1080×1920・30fps になっているかを確かめる。
6. **できあいの部品**: 文字の出し方・切りかえなどは `npx hyperframes add <名前>` で入る部品集(カタログ)がある。使う前に、上の「入れないもの」に当たらないかを見る。

## 仕上げ

- 声の無音を詰める・最後を切る・MP4 の形式をそろえるのは `/ffmpeg-cut`。
- 字幕を作るのは `/whisper-caption`。
