#!/bin/bash
# GitHub Actions 用の準備(felt-reel.yml)。draw = 絵を描くだけ / all = 声・文字・書き出しも
set -euo pipefail
sudo apt-get update -qq; sudo apt-get install -y -qq ffmpeg fonts-ipafont-gothic fonts-noto-cjk libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1
# Python 本体も同じフォルダに入れて、まるごとキャッシュする(そのため venv は --allow-existing)
PY=$HOME/.cache/goro-blender/bin/python
[ -x "$PY" ] && "$PY" -c 'import bpy' || { python3 -m pip install -q uv; export UV_PYTHON_INSTALL_DIR=$HOME/.cache/goro-blender/py; rm -rf "$HOME/.cache/goro-blender"; uv venv -q --allow-existing -p 3.13 "$HOME/.cache/goro-blender"; uv pip install -q -p "$PY" bpy==5.2.5; }
[ "${1:-all}" = draw ] || { cd "$(dirname "$0")/.."; npm ci --silent; npm i --no-save --silent playwright@1.63.0; npx playwright install --with-deps chromium; }
