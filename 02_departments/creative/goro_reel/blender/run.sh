#!/bin/bash
# 語呂リール Blender 版。使い方は BLENDER_FORMAT.md
#   run.sh setup               最初の1回(Blender の Python 版と文字の書体を入れる)
#   run.sh stills  [作業場所]  主なコマだけ小さく描いて、文字を重ねた一覧 stills.png を作る(1分弱)
#   run.sh video   出力.mp4 [作業場所]  全コマを描いて動画にする(約1時間。裏で動かす。止まっても同じ作業場所で続きから)
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd); cd "$H"; V=$H/borrow; PY=${BPY_PYTHON:-$HOME/.cache/goro-blender/bin/python}
export NODE_PATH=$(npm root -g); CREDIT=$(cat "$V/credit.txt")
draw() { "$PY" -I anim.py scene-borrow.blend "$V" "$1" "$2" "$3" "$4" >> "$1.log" 2>&1; }
case "$1" in
ci-setup)   # GitHub Actions 用(goro-reel.yml から呼ぶ)
  sudo apt-get update -qq; sudo apt-get install -y -qq ffmpeg fonts-ipafont-gothic fonts-noto-cjk libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1
  python3 -m pip install -q piper-tts uv; mkdir -p ~/piper
  for f in en_US-ljspeech-high.onnx en_US-ljspeech-high.onnx.json; do [ -s ~/piper/$f ] || curl -sfL -o ~/piper/$f "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/ljspeech/high/$f"; done
  bash "$H/run.sh" setup; npm i --no-save --no-package-lock playwright@1.63.0; npx playwright install --with-deps chromium;;
setup) [ -x "$PY" ] || { uv venv -q -p 3.13 "$(dirname "$(dirname "$PY")")" && uv pip install -q -p "$PY" bpy==5.2.5; }; npm i --no-save --no-package-lock;;
stills) W=$(realpath -m "${2:-$(mktemp -d)}"); rm -rf "$W/lo" "$W/png"; mkdir -p "$W/lo" "$W/png"; L=4,12,22,34,50,66,80,86,98,108,120,150
  draw "$W/lo" 30 6 $L; CUTS=$(grep -o 'cuts.*' "$W/lo.log" | tail -1 | cut -c6-)
  node stills.js "$V" "$W/lo" "$CUTS" "$CREDIT" $L "$W/png"; ffmpeg -v error -y -pattern_type glob -i "$W/png/*.png" -vf tile=6x2 "$W/stills.png"; echo "$W/stills.png";;
video) O=$(realpath -m "$2"); W=$(realpath -m "${3:-$(mktemp -d)}"); mkdir -p "$W/hi"; echo "作業場所: $W"
  N=$(python3 -c "import json;print(int(round(json.load(open('$V/t.json'))['total']*12)))")
  for a in $(seq 0 12 $((N-1))); do   # 12コマごとに Blender を起動し直す(色化け対策)
    z=$((a+11<N-1?a+11:N-1)); F=(); L=(); for n in $(seq $a $z); do f=$W/hi/$(printf %04d $n).jpg; F+=("$f"); [ -s "$f" ] || L+=($n); done
    [ ${#L[@]} = 0 ] || draw "$W/hi" 100 8 "$(IFS=,; echo "${L[*]}")"
    python3 check_black.py "${F[@]}" || { echo "色化け: $a〜$z。該当のコマを消してやり直す"; exit 1; }
  done
  CUTS=$("$PY" -c "import json;T=json.load(open('$V/t.json'));print([round(x,2) for x in (T['s2a'][0]-.5,T['s3'][0]-.1,T['s4a'][0]-.16,T['band'][0]-.2)])")
  rm -rf "$W/ov"; node movie.js "$V" "$W/hi" "$W/ov" 1 "$CUTS" "$CREDIT"; python3 mix.py "$V" "$W/ov" "$O" "$CUTS";;
*) sed -n 2,6p "$0";;
esac
